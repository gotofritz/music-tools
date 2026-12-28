"""Rendering a loop script's timeline into one sound file.

Audio is generated: tones and silence written as wav into tmp_path, so nothing binary is
checked in.
"""

import math
from pathlib import Path

import pytest
from pydub import AudioSegment
from pydub.generators import Sine

from music_tools.domain.drill_render import Member, render_timeline
from music_tools.domain.loopscript import Clip, Timeline, compile_script
from music_tools.loop import Score

RATE = 44100


def tone(ms: int) -> AudioSegment:
    return Sine(440).to_audio_segment(duration=ms).set_frame_rate(RATE).apply_gain(-6)


def silence(ms: int) -> AudioSegment:
    return AudioSegment.silent(duration=ms, frame_rate=RATE)


def loud(segment: AudioSegment) -> bool:
    return segment.max_dBFS > -40


def quiet(segment: AudioSegment) -> bool:
    return segment.max_dBFS == -math.inf or segment.max_dBFS < -60


@pytest.fixture
def cache(tmp_path) -> Path:
    return tmp_path / "cache"


@pytest.fixture
def write(tmp_path):
    def write_(name: str, audio: AudioSegment) -> Path:
        path = tmp_path / name
        audio.export(path, format="wav")
        return path

    return write_


@pytest.fixture
def bass(write) -> Path:
    """Four seconds: one second of tone, one of silence, then two of tone."""
    return write("bass.wav", tone(1000) + silence(1000) + tone(2000))


@pytest.fixture
def click(write) -> Path:
    """Four seconds of silence with a 100 ms blip at 1.0 s."""
    return write("click.wav", silence(1000) + tone(100) + silence(2900))


def timeline(*clips: Clip, tracks=("bass",), **kwargs) -> Timeline:
    return Timeline(clips=list(clips), tracks=tracks, **kwargs)


def render(line: Timeline, members: list[Member], cache: Path, **kwargs):
    path = render_timeline(line, members=members, cache=cache, **kwargs)
    return path, AudioSegment.from_file(path)


# @openspec drills#passes-in-order
def test_the_output_is_the_clips_end_to_end(bass, cache):
    line = timeline(Clip(0.0, 1.0, (None,)), Clip(2.0, 3.0, (None,)))

    _, out = render(line, [Member(bass)], cache)

    assert len(out) == 2000
    assert loud(out[100:900]) and loud(out[1100:1900])


def test_a_repeated_clip_is_repeated(bass, cache):
    line = timeline(*[Clip(1.0, 2.0, (None,))] * 3 + [Clip(0.0, 1.0, (None,))])

    _, out = render(line, [Member(bass)], cache)

    assert len(out) == 4000
    assert quiet(out[0:3000])
    assert loud(out[3100:3900])


# @openspec drills#passes-in-order
def test_a_level_of_zero_is_silence_of_the_same_length(bass, cache):
    line = timeline(Clip(0.0, 1.0, (0.0,)), Clip(2.0, 3.0, (None,)))

    _, out = render(line, [Member(bass)], cache)

    assert len(out) == 2000
    assert quiet(out[0:995])
    assert loud(out[1100:1900])


# @openspec drills#levels
def test_a_level_is_a_fraction_of_the_mixers_gain(bass, cache):
    full = render(timeline(Clip(0.0, 1.0, (None,))), [Member(bass, gain=0.5)], cache)
    half = render(timeline(Clip(0.0, 1.0, (0.5,))), [Member(bass, gain=0.5)], cache)

    assert full[1][100:900].max_dBFS == pytest.approx(-6 - 6.02, abs=0.2)
    assert half[1][100:900].max_dBFS == pytest.approx(-6 - 12.04, abs=0.2)


# @openspec drills#muted-track
def test_the_mixers_mute_holds_unless_the_script_sets_a_level(bass, cache):
    muted = Member(bass, muted=True)

    _, left_alone = render(timeline(Clip(0.0, 1.0, (None,))), [muted], cache)
    _, set_by_script = render(timeline(Clip(0.0, 1.0, (1.0,))), [muted], cache)

    assert quiet(left_alone)
    assert loud(set_by_script[100:900])


# @openspec drills#levels
def test_a_set_is_mixed_down_with_a_level_each(bass, click, cache):
    line = timeline(
        Clip(0.0, 2.0, (None, None)),
        Clip(0.0, 2.0, (0.0, None)),
        tracks=("bass", "click"),
    )

    _, out = render(line, [Member(bass), Member(click)], cache)

    assert loud(out[100:900])  # the bass, first pass
    assert loud(out[2000 + 1000 : 2000 + 1100])  # the click alone, second pass
    assert quiet(out[2000 + 100 : 2000 + 900])  # no bass there


# @openspec drills#shifted-track
def test_a_shifted_track_plays_later_by_its_shift(click, cache):
    line = timeline(Clip(0.0, 2.0, (None,)), tracks=("click",))

    _, out = render(line, [Member(click, offset_ms=250)], cache)

    assert quiet(out[1000:1240])
    assert loud(out[1260:1340])


def test_a_track_shifted_earlier_than_its_file_starts_is_silent_there(click, cache):
    line = timeline(Clip(0.0, 1.0, (None,)), tracks=("click",))

    _, out = render(line, [Member(click, offset_ms=-950)], cache)

    assert len(out) == 1000
    assert loud(out[60:140])  # the blip, brought forward to 0.05 s


# @openspec drills#tune-with-an-intro
def test_score_time_starts_at_the_origin_in_the_file(bass, cache):
    # The score's first marker sits 1.0 s into the file: score 0.0 is file 1.0.
    line = timeline(Clip(0.0, 1.0, (None,)))

    _, out = render(line, [Member(bass)], cache, origin=1.0)

    assert quiet(out[50:950])


def test_a_clip_past_the_end_of_the_file_is_padded_with_silence(bass, cache):
    line = timeline(Clip(3.0, 5.0, (None,)))

    _, out = render(line, [Member(bass)], cache)

    assert len(out) == 2000
    assert loud(out[100:900])
    assert quiet(out[1100:1900])


# @openspec drills#cuts
def test_cuts_are_faded_so_they_do_not_click(bass, cache):
    line = timeline(Clip(0.0, 0.5, (None,)), Clip(0.0, 0.5, (0.0,)))

    _, out = render(line, [Member(bass)], cache)

    # A hard cut from a sine at -6 dB is a full-scale step; a 5 ms fade is not.
    assert out[498:500].max_dBFS < out[200:205].max_dBFS - 3
    assert out[0:2].max_dBFS < out[200:205].max_dBFS - 3


# @openspec drills#speed
def test_speed_stretches_the_whole_drill_at_the_same_pitch(bass, cache):
    line = timeline(Clip(0.0, 1.0, (None,)), Clip(2.0, 3.0, (None,)), speed=0.5)

    _, out = render(line, [Member(bass)], cache)

    assert len(out) == pytest.approx(4000, abs=20)
    assert loud(out[200:1800]) and loud(out[2200:3800])


def test_the_same_timeline_and_files_are_one_cache_entry(bass, cache):
    line = timeline(Clip(0.0, 1.0, (None,)))

    first, _ = render(line, [Member(bass)], cache)
    again, _ = render(line, [Member(bass)], cache)
    other, _ = render(line, [Member(bass, gain=0.5)], cache)

    assert first == again
    assert other != first
    assert len(list(cache.glob("*.wav"))) == 2


def test_members_must_match_the_timelines_tracks(bass, cache):
    line = timeline(Clip(0.0, 1.0, (None, None)), tracks=("bass", "click"))

    with pytest.raises(ValueError, match="2 tracks"):
        render_timeline(line, members=[Member(bass)], cache=cache)


def test_an_empty_timeline_is_nothing_to_render(bass, cache):
    with pytest.raises(ValueError, match="plays nothing"):
        render_timeline(timeline(), members=[Member(bass)], cache=cache)


# @openspec drills#passes-in-order
def test_a_script_renders_end_to_end(bass, click, cache):
    marks = [(float(bar), "measure", "") for bar in range(4)]
    score = Score.build(marks, 4.0)  # four one-second bars
    line = compile_script(
        "repeat 2:\n    [BAR1:BAR2] click=0\n    [BAR1:BAR2] bass=0\n",
        score=score,
        tracks=("bass", "click"),
    )

    _, out = render(line, [Member(bass), Member(click)], cache)

    assert len(out) == 8000
    assert loud(out[100:900])  # bass, bar 1
    assert quiet(out[1000:1100])  # the click is out on the first pass
    assert loud(out[3000:3100])  # and in on the second, with the bass gone
    assert quiet(out[2100:2900])
