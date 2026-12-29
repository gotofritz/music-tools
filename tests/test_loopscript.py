"""The loop script language: text in, a timeline of clips out.

No database and no audio: a score is built straight from marker rows, and a timeline
is plain data.
"""

import math

import pytest

from music_tools.domain.loopscript import (
    Clip,
    ScriptError,
    compile_script,
    parse,
)
from music_tools.domain.loopscript.score import Score
from music_tools.domain.models import Marker

BEAT = 0.5  # seconds; four beats to a bar, so a bar is 2 s
BARS = 8


def mark(kind: str, at: float, name: str | None = None) -> Marker:
    return Marker(id=0, group_id=1, kind=kind, at_ms=round(at * 1000), name=name)


def markers(*, names: dict[float, str] | None = None) -> list[Marker]:
    """Eight bars of four beats, bar 3 called VERSE; `names` names more by time."""
    names = {4.0: "VERSE", **(names or {})}
    out: list[Marker] = []
    for bar in range(BARS):
        at = bar * 4 * BEAT
        out.append(mark("bar", at, names.get(at)))
        out.extend(
            mark("beat", at + beat * BEAT, names.get(at + beat * BEAT))
            for beat in range(1, 4)
        )
    return out


@pytest.fixture
def score() -> Score:
    return Score.of(markers(), BARS * 4 * BEAT)


@pytest.fixture
def run(score):
    def compile_(source: str, *, tracks=("bass", "drums"), target_bpm=None):
        return compile_script(source, score=score, tracks=tracks, target_bpm=target_bpm)

    return compile_


def spans(timeline) -> list[tuple[float, float]]:
    return [(clip.start, clip.end) for clip in timeline.clips]


def levels(timeline) -> list[tuple[float | None, ...]]:
    return [clip.levels for clip in timeline.clips]


def error(run, source: str, **kwargs) -> str:
    with pytest.raises(ScriptError) as raised:
        run(source, **kwargs)
    return str(raised.value)


# Addresses and ranges


# @openspec loop-scripts#bars
def test_a_range_runs_from_the_start_of_one_bar_to_the_end_of_another(run):
    assert spans(run("[BAR2:BAR6]")) == [(2.0, 12.0)]


# @openspec loop-scripts#beats
def test_a_single_bar_is_the_same_as_its_first_to_last_beat(run):
    assert spans(run("[BAR2]")) == spans(run("[BAR2.B1:BAR2.B4]")) == [(2.0, 4.0)]


# @openspec loop-scripts#beats
def test_a_beat_range_inside_a_bar(run):
    assert spans(run("[BAR2.B2:BAR2.B3]")) == [(2.5, 3.5)]


# @openspec loop-scripts#labels
def test_a_bar_can_be_called_by_its_label_in_any_case(run):
    assert spans(run("[VERSE]")) == spans(run("[verse]")) == [(4.0, 6.0)]


def test_start_and_end_are_points_at_the_ends_of_the_tune(run):
    assert spans(run("[BAR7:END]")) == [(12.0, 16.0)]
    assert spans(run("[START:BAR1]")) == [(0.0, 2.0)]


# @openspec loop-scripts#intro
def test_start_reaches_back_past_the_first_bar_to_an_intro():
    late = [mark("bar", 2.0), mark("bar", 4.0)]
    timeline = compile_script(
        "[START:BAR1]", score=Score.of(late, 6.0), tracks=("bass",)
    )

    assert spans(timeline) == [(0.0, 4.0)]


# @openspec loop-scripts#labels
def test_a_quoted_label_may_hold_spaces(score):
    timeline = compile_script(
        '["big hit":END]',
        score=Score.of(markers(names={7.0: "big hit"}), BARS * 4 * BEAT),
        tracks=("bass",),
    )

    assert spans(timeline) == [(7.0, 16.0)]


# @openspec loop-scripts#ends-before-it-starts
def test_an_empty_range_plays_nothing_and_says_so(run):
    timeline = run("[BAR6:BAR2]\n[BAR1]")

    assert spans(timeline) == [(0.0, 2.0)]
    assert timeline.warnings == [
        "line 1: [BAR6:BAR2] ends before it starts, so it plays nothing"
    ]


# Repeats


# @openspec loop-scripts#count
def test_a_passage_repeated_a_number_of_times(run):
    timeline = run("[BAR2:BAR6] * 8")

    assert spans(timeline) == [(2.0, 12.0)] * 8
    assert timeline.duration == pytest.approx(80.0)


# @openspec loop-scripts#time
def test_a_passage_repeated_for_a_duration_never_stops_mid_pass(run):
    timeline = run("[BAR2:BAR8] * 2m")  # 14 s a pass

    assert len(timeline.clips) == math.ceil(120 / 14)
    assert len(run("[BAR2:BAR8] * 90s").clips) == math.ceil(90 / 14)
    assert len(run("[BAR2:BAR8] * 1.5m").clips) == math.ceil(90 / 14)


# @openspec loop-scripts#block
def test_a_block_repeats_a_sequence(run):
    timeline = run(
        "repeat 8:\n"
        "    [BAR2:BAR8]  bass=100 drums=100\n"
        "    [BAR2:BAR8]  bass=0   drums=100\n"
    )

    assert spans(timeline) == [(2.0, 16.0)] * 16
    assert levels(timeline) == [(1.0, 1.0), (0.0, 1.0)] * 8


# @openspec loop-scripts#time
def test_a_block_can_repeat_for_a_duration(run):
    timeline = run("repeat 1m:\n    [BAR1]\n    [BAR2] silent\n")  # 4 s a pass

    assert len(timeline.clips) == 2 * 15


# @openspec loop-scripts#block
def test_blocks_nest(run):
    timeline = run("repeat 2:\n    [BAR1]\n    repeat 3:\n        [BAR2]\n")

    assert spans(timeline) == ([(0.0, 2.0)] + [(2.0, 4.0)] * 3) * 2


# @openspec loop-scripts#order
def test_statements_play_top_to_bottom(run):
    timeline = run("[BAR1]\n[BAR3] * 2\n[BAR2]")

    assert spans(timeline) == [(0.0, 2.0), (4.0, 6.0), (4.0, 6.0), (2.0, 4.0)]


# @openspec loop-scripts#order
def test_comments_and_blank_lines_are_ignored(run):
    timeline = run("# warm up\n\n[BAR1]   # the pickup\n\n")

    assert spans(timeline) == [(0.0, 2.0)]


# @openspec loop-scripts#named-range
def test_a_named_range(run):
    timeline = run("let verse = [BAR2:BAR8]\nverse * 2\nverse bass=0")

    assert spans(timeline) == [(2.0, 16.0)] * 3
    assert levels(timeline)[-1] == (0.0, None)


# Levels


# @openspec loop-scripts#track-not-named
def test_a_track_not_named_plays_the_mixers_level(run):
    assert levels(run("[BAR1]")) == [(None, None)]


# @openspec loop-scripts#percent-and-decibels
def test_a_level_is_a_percentage_or_decibels(run):
    timeline = run("[BAR1] bass=50 drums=-6dB")

    bass, drums = timeline.clips[0].levels
    assert bass == pytest.approx(0.5)
    assert drums == pytest.approx(10 ** (-6 / 20))


# @openspec loop-scripts#percent-and-decibels
def test_tracks_are_named_by_label_or_by_place(run):
    assert levels(run("[BAR1] t2=0")) == levels(run("[BAR1] DRUMS=0")) == [(None, 0.0)]


# @openspec loop-scripts#words
def test_silent_mute_and_solo_are_levels_in_words(run):
    four = ("bass", "drums", "keys", "click")

    assert levels(run("[BAR1] silent", tracks=four)) == [(0.0,) * 4]
    assert levels(run("[BAR1] mute bass, keys", tracks=four)) == [
        (0.0, None, 0.0, None)
    ]
    assert levels(run("[BAR1] solo drums", tracks=four)) == [(0.0, 1.0, 0.0, 0.0)]
    assert levels(run("[BAR1] all=50", tracks=four)) == [(0.5,) * 4]


# @openspec loop-scripts#later-wins
def test_later_words_win_over_earlier_ones(run):
    assert levels(run("[BAR1] silent drums=100")) == [(0.0, 1.0)]


# @openspec loop-scripts#silent-passage
def test_a_silent_passage_still_takes_its_time(run):
    timeline = run("[BAR1]\n[BAR2] silent\n[BAR3]")

    assert timeline.duration == pytest.approx(6.0)
    assert timeline.clips[1] == Clip(start=2.0, end=4.0, levels=(0.0, 0.0))


# The header


# @openspec loop-scripts#speed-and-pitch
def test_speed_and_pitch_are_for_the_whole_loop(run):
    timeline = run("speed 80%\npitch -2\n[BAR1]")

    assert (timeline.speed, timeline.pitch) == (0.8, -2)


# @openspec loop-scripts#no-speed
def test_without_a_header_the_exercise_decides_the_speed(run):
    timeline = run("[BAR1]")

    assert (timeline.speed, timeline.pitch) == (None, 0)


# @openspec loop-scripts#speed-and-pitch
def test_a_bare_speed_is_bpm_against_the_exercises_target(run):
    assert run("speed 88\n[BAR1]", target_bpm=110).speed == pytest.approx(0.8)


# @openspec loop-scripts#big-set
def test_a_bigger_set_names_the_four_tracks_it_uses(run):
    six = ("bass", "drums", "keys", "gtr", "vox", "click")

    timeline = run("tracks bass, drums, vox, click\n[BAR1] bass=50", tracks=six)

    assert timeline.tracks == six
    assert levels(timeline) == [(0.5, None, 0.0, 0.0, None, None)]


# Errors: line, column, and what was wrong, in the CLI's voice


# @openspec loop-scripts#unknown-bar
def test_an_unknown_bar_names_the_bars_there_are(run):
    assert error(run, "[BAR1]\n[BAR19]") == (
        "line 2, column 2: no bar called BAR19; the score has BAR1–BAR8"
    )


# @openspec loop-scripts#unknown-bar
def test_an_unknown_beat(run):
    assert error(run, "[BAR2.B5]") == (
        "line 1, column 2: bar 2 has no beat 5; it has B1–B4"
    )


# @openspec loop-scripts#unknown-bar
def test_an_unknown_name(run):
    assert error(run, "[CHORUS]") == (
        "line 1, column 2: no bar, beat or name called CHORUS"
    )


# @openspec loop-scripts#unknown-track
def test_an_unknown_track_names_the_tracks_there_are(run):
    assert error(run, "[BAR1] piano=0") == (
        "line 1, column 8: no track called piano; this set has bass, drums"
    )


def test_start_alone_is_a_point_not_a_range(run):
    assert error(run, "[START]") == (
        "line 1, column 2: START is a point, not a span;"
        " give it an end, like [START:END]"
    )


# @openspec loop-scripts#wrong-shape
def test_a_level_out_of_range(run):
    assert error(run, "[BAR1] bass=150") == (
        "line 1, column 13: a level runs from 0 to 100, not 150"
    )


# @openspec loop-scripts#wrong-shape
def test_a_missing_colon_after_repeat(run):
    assert error(run, "repeat 3\n    [BAR1]") == (
        "line 1, column 9: expected ':' after repeat 3"
    )


def test_an_indent_with_nothing_to_belong_to(run):
    assert error(run, "    [BAR1]") == (
        "line 1, column 5: this line is indented, but nothing above it opens a block"
    )


def test_an_indent_under_a_passage_is_a_level_lane(run):
    assert error(run, "[BAR1]\n    [BAR2]") == (
        "line 2, column 5: a line indented under a passage sets one track's"
        " levels, like: bass: [BAR2]=0"
    )


# @openspec loop-scripts#wrong-shape
def test_an_empty_block(run):
    assert error(run, "repeat 2:\n[BAR1]") == (
        "line 2, column 1: repeat 2 needs an indented block under it"
    )


def test_an_unknown_range_name(run):
    assert error(run, "chorus * 2") == (
        "line 1, column 1: chorus is not a range; name one with let chorus = [...]"
    )


# @openspec loop-scripts#out-of-range-or-place
def test_a_header_after_the_first_passage(run):
    assert error(run, "[BAR1]\nspeed 80%") == (
        "line 2, column 1: speed belongs at the top, before the first passage"
    )


# @openspec loop-scripts#out-of-range-or-place
def test_speed_and_pitch_out_of_range(run):
    assert error(run, "speed 40%") == (
        "line 1, column 7: a speed runs from 50% to 100%, not 40%"
    )
    assert error(run, "pitch 13") == (
        "line 1, column 7: a pitch runs from -12 to +12 semitones, not 13"
    )


# @openspec loop-scripts#out-of-range-or-place
def test_a_bpm_speed_needs_a_target(run):
    assert error(run, "speed 88") == (
        "line 1, column 7: speed 88 is a BPM, and this exercise has no target "
        "BPM; write a percentage, like speed 80%"
    )


# @openspec loop-scripts#big-set-none-named
def test_a_big_set_without_a_tracks_line(run):
    six = ("bass", "drums", "keys", "gtr", "vox", "click")

    assert error(run, "[BAR1]", tracks=six) == (
        "line 1, column 1: this set has 6 tracks and a script uses 4 at most; "
        "name them first, like: tracks bass, drums, keys, gtr"
    )


def test_a_duration_repeat_of_nothing(run):
    assert error(run, "[BAR6:BAR2] * 2m") == (
        "line 1, column 13: [BAR6:BAR2] plays nothing, so it cannot fill 2m"
    )


def test_a_stray_character(run):
    assert error(run, "[BAR1] ; [BAR2]") == "line 1, column 8: unexpected ';'"


# @openspec loop-scripts#wrong-shape
def test_an_unclosed_range(run):
    assert error(run, "[BAR1:BAR2") == "line 1, column 11: expected ']'"


# The parse on its own


def test_the_parse_needs_no_score():
    script = parse("speed 80%\nlet v = [BAR2:BAR8]\nrepeat 2:\n    v bass=0\n")

    assert script.speed is not None
    assert len(script.body) == 2  # the let, then the repeat


# @openspec loop-scripts#wrong-shape
@pytest.mark.parametrize(
    ("source", "message"),
    [
        (
            "[BAR1] * 2 * 3",
            "line 1, column 12: a passage repeats once; this one already has a count",
        ),
        (
            "[BAR1] * 2.5",
            "line 1, column 10: a count is a whole number from 1, not 2.5",
        ),
        ("[BAR1] * 0", "line 1, column 10: a count is a whole number from 1, not 0"),
        (
            "[BAR1] * 0m",
            "line 1, column 10: a time to fill is more than nothing, not 0m",
        ),
        (
            "[BAR1] * bass",
            "line 1, column 10: expected a count, like 8, or a time, like 2m, after *",
        ),
        ("[BAR1] bass=3dB", "line 1, column 13: a level in dB is 0 or below, not 3dB"),
        ("[BAR1] bass=loud", "line 1, column 13: expected a level, like 100 or -6dB"),
        ("[BAR1] bass", "line 1, column 12: expected '=' after bass"),
        ("[BAR1] 3", "line 1, column 8: unexpected '3'"),
        ("[BAR1] mute 3", "line 1, column 13: expected a track's name"),
        ("[]", "line 1, column 2: expected a bar, beat or name"),
        ("* 3", "line 1, column 1: unexpected '*'"),
        ("let = [BAR1]", "line 1, column 5: expected a name after let"),
        ("let v [BAR1]", "line 1, column 7: expected '=' after let v"),
        ("let v = [BAR1] * 2", "line 1, column 16: unexpected '*'"),
        ("speed fast", "line 1, column 7: expected a number after speed"),
        ("speed 2m", "line 1, column 7: a speed is a percentage or a BPM, not 2m"),
        (
            "pitch 1.5",
            "line 1, column 7: a pitch runs from -12 to +12 semitones, not 1.5",
        ),
        (
            "repeat 2:\n        [BAR1]\n    [BAR2]",
            "line 3, column 5: this line's indent matches no block above it",
        ),
    ],
)
def test_what_is_out_of_shape_says_where(run, source, message):
    assert error(run, source) == message


# @openspec loop-scripts#big-set-none-named
def test_a_tracks_line_names_four_at_most(run):
    six = ("bass", "drums", "keys", "gtr", "vox", "click")

    assert error(run, "tracks bass, drums, keys, gtr, vox\n[BAR1]", tracks=six) == (
        "line 1, column 32: a script uses 4 tracks at most"
    )


def test_a_tracks_line_names_tracks_the_set_has(run):
    assert error(run, "tracks bass, piano\n[BAR1]") == (
        "line 1, column 14: no track called piano; this set has bass, drums"
    )


# @openspec loop-scripts#unknown-track
def test_a_track_left_out_of_the_tracks_line_cannot_be_set(run):
    three = ("bass", "drums", "keys")

    assert error(run, "tracks bass, drums\n[BAR1] keys=0", tracks=three) == (
        "line 2, column 8: no track called keys; this set has bass, drums"
    )


# @openspec loop-scripts#nothing-written
def test_an_empty_script_is_an_empty_timeline(run):
    timeline = run("# nothing yet\n")

    assert (timeline.clips, timeline.duration) == ([], 0)


# @openspec loop-scripts#past-the-end
def test_a_range_past_the_end_stops_at_the_end(score):
    timeline = compile_script(
        "[BAR7:BAR8]", score=Score.of(markers(), 15.0), tracks=("bass",)
    )

    assert spans(timeline) == [(12.0, 15.0)]


# @openspec loop-scripts#labels
def test_a_beat_label_names_that_beat(score):
    timeline = compile_script(
        "[AND]",
        score=Score.of(markers(names={2.5: "and"}), BARS * 4 * BEAT),
        tracks=("bass",),
    )

    assert spans(timeline) == [(2.5, 3.0)]


# Loop variables and level lanes (step 6)


def test_a_whole_passage_level_indented_says_where_it_goes(run):
    assert error(run, "[BAR1] bass=0\n    drums=100") == (
        "line 2, column 5: drums=100 is for the whole passage, so it goes on the"
        " passage's own line, after the range. An indented line sets one track"
        " over part of it, like: bass: [BAR2]=0"
    )


# @openspec loop-scripts#counting
def test_a_loop_variable_counts_through_its_range(run):
    timeline = run("repeat n in 1..3:\n    [BAR{n}]\n")

    assert spans(timeline) == [(0.0, 2.0), (2.0, 4.0), (4.0, 6.0)]


# @openspec loop-scripts#counting
def test_a_loop_variable_can_count_down(run):
    timeline = run("repeat n in 3..1:\n    [BAR{n}]\n")

    assert spans(timeline) == [(4.0, 6.0), (2.0, 4.0), (0.0, 2.0)]


# @openspec loop-scripts#arithmetic
def test_arithmetic_on_a_loop_variable(run):
    timeline = run("repeat n in 1..2:\n    [BAR{2*n}:BAR{2*n + 1}]\n")

    assert spans(timeline) == [(2.0, 6.0), (6.0, 10.0)]


# @openspec loop-scripts#arithmetic
def test_a_loop_bound_can_come_from_the_loop_around_it(run):
    timeline = run(
        "repeat w in 1..2:\n    repeat s in 1..{3-w}:\n        [BAR{s}:BAR{s+w-1}]\n"
    )

    assert spans(timeline) == [(0.0, 2.0), (2.0, 4.0), (0.0, 4.0)]


# @openspec loop-scripts#not-arithmetic
def test_a_loop_bound_names_a_loop_that_exists(run):
    assert error(run, "repeat s in 1..{w}:\n    [BAR1]") == (
        "line 1, column 16: no loop variable called w in {w}"
    )
    assert error(run, "repeat s in {/}..2:\n    [BAR1]") == (
        "line 1, column 13: cannot read {/}: use whole numbers, loop variables,"
        " + - * and brackets"
    )


# @openspec loop-scripts#counting
def test_loop_variables_nest(run):
    timeline = run(
        "repeat a in 1..2:\n    repeat b in 1..2:\n        [BAR{(a - 1) * 2 + b}]\n"
    )

    assert spans(timeline) == [(0.0, 2.0), (2.0, 4.0), (4.0, 6.0), (6.0, 8.0)]


# @openspec loop-scripts#arithmetic
def test_a_named_range_uses_the_variable_where_it_is_played(run):
    timeline = run("let here = [BAR{n}]\nrepeat n in 1..2:\n    here\n")

    assert spans(timeline) == [(0.0, 2.0), (2.0, 4.0)]


# @openspec loop-scripts#one-bar-of-the-range
def test_a_lane_sets_one_track_over_part_of_a_passage(run):
    timeline = run("[BAR1:BAR2] drums=100\n    bass: [BAR2]=0\n")

    assert spans(timeline) == [(0.0, 2.0), (2.0, 4.0)]
    assert levels(timeline) == [(None, 1.0), (0.0, 1.0)]
    assert [clip.opens_pass for clip in timeline.clips] == [True, False]


# @openspec loop-scripts#one-bar-of-the-range
def test_a_lane_split_still_takes_the_passages_time(run):
    timeline = run("[BAR1:BAR2] * 2\n    bass: [BAR1.B3:BAR1.B4]=50\n")

    assert timeline.duration == pytest.approx(8.0)
    assert spans(timeline) == [(0.0, 1.0), (1.0, 2.0), (2.0, 4.0)] * 2
    assert levels(timeline)[:3] == [(None, None), (0.5, None), (None, None)]


# @openspec loop-scripts#every-bar
def test_each_bar_repeats_a_lane_in_every_bar(run):
    timeline = run("[BAR1:BAR2]\n    bass each bar: [B3:B4]=0\n")

    assert spans(timeline) == [(0.0, 1.0), (1.0, 2.0), (2.0, 3.0), (3.0, 4.0)]
    assert levels(timeline) == [(None, None), (0.0, None)] * 2


# @openspec loop-scripts#shrinking-beat
def test_the_shrinking_beat_example(run):
    timeline = run(
        "repeat n in 1..4:\n"
        "    [BAR2:BAR3]  drums=100\n"
        "        bass each bar: [B1:B{5-n}]=100  [B{6-n}:B4]=0\n"
    )

    def bass_heard(pass_clips):
        return [(clip.start, clip.end) for clip in pass_clips if clip.levels[0] == 1.0]

    passes: list[list] = []
    for clip in timeline.clips:
        if clip.opens_pass:
            passes.append([])
        passes[-1].append(clip)
    assert len(passes) == 4
    assert all(clip.levels[1] == 1.0 for clip in timeline.clips)
    # Bar 2 runs 2.0–4.0 and bar 3 4.0–6.0, half a second a beat.
    assert bass_heard(passes[0]) == [(2.0, 4.0), (4.0, 6.0)]
    assert bass_heard(passes[1]) == [(2.0, 3.5), (4.0, 5.5)]
    assert bass_heard(passes[2]) == [(2.0, 3.0), (4.0, 5.0)]
    assert bass_heard(passes[3]) == [(2.0, 2.5), (4.0, 4.5)]
    assert timeline.duration == pytest.approx(16.0)
    assert timeline.warnings == []  # the empty [B5:B4] is meant


# @openspec loop-scripts#overlap
def test_later_lanes_win_where_they_overlap(run):
    timeline = run("[BAR1]\n    all: [BAR1]=0\n    drums: [BAR1.B1]=100\n")

    assert levels(timeline) == [(0.0, 1.0), (0.0, 0.0)]


# @openspec loop-scripts#overlap
def test_a_lane_after_a_silent_passage_brings_one_track_back(run):
    timeline = run("[BAR1] silent\n    drums each bar: [B1]=100\n")

    assert levels(timeline) == [(0.0, 1.0), (0.0, 0.0)]


# @openspec loop-scripts#outside-the-range
@pytest.mark.parametrize(
    ("source", "message"),
    [
        (
            "[BAR{m}]",
            "line 1, column 2: no loop variable called m in BAR{m}",
        ),
        (
            "repeat n in 1..2:\n    [BAR{n/2}]",
            "line 2, column 6: cannot read BAR{n/2}: use whole numbers, loop"
            " variables, + - * and brackets",
        ),
        (
            "repeat n in 1..2:\n    [BAR{n + }]",
            "line 2, column 6: cannot read BAR{n + }: use whole numbers, loop"
            " variables, + - * and brackets",
        ),
        (
            "repeat n in 1..2.5:\n    [BAR1]",
            "line 1, column 16: a loop runs between whole numbers, not 2.5",
        ),
        (
            "repeat n of 1..2:\n    [BAR1]",
            "line 1, column 10: expected 'in' after repeat n",
        ),
        (
            "repeat n in 1:\n    [BAR1]",
            "line 1, column 14: expected '..' after repeat n in 1",
        ),
        (
            "repeat n in 1..2:\n    repeat n in 1..2:\n        [BAR1]",
            "line 2, column 12: n is already counting in the loop around this one",
        ),
        (
            "[BAR1:BAR2]\n    bass: [BAR3]=0",
            "line 2, column 11: [BAR3] is outside this passage, [BAR1:BAR2]",
        ),
        (
            "[BAR1]\n    bass each bar: [BAR1]=0",
            "line 2, column 21: in each bar, a range is written in beats, like [B1:B2]",
        ),
        (
            "[BAR1]\n    bass each bar: [B5]=0",
            "line 2, column 21: bar 1 has no beat 5; it has B1–B4",
        ),
        (
            "[BAR1]\n    bass each phrase: [B1]=0",
            "line 2, column 15: each bar is the only one so far; phrases and"
            " beats need markers the score does not have yet",
        ),
        (
            "[BAR1]\n    bass: [BAR1]",
            "line 2, column 17: expected '=' after [BAR1]",
        ),
        (
            "[BAR1]\n    bass:",
            "line 2, column 10: expected a range and its level, like [BAR2]=0",
        ),
        (
            "[BAR1]\n    piano: [BAR1]=0",
            "line 2, column 5: no track called piano; this set has bass, drums",
        ),
    ],
)
def test_what_step_six_refuses_says_where(run, source, message):
    assert error(run, source) == message


# @openspec loop-scripts#arithmetic
def test_arithmetic_takes_a_minus_sign_and_brackets(run):
    timeline = run("repeat n in 1..1:\n    [BAR{-(0 - 3) - n}]\n")

    assert spans(timeline) == [(2.0, 4.0)]


# @openspec loop-scripts#not-arithmetic
@pytest.mark.parametrize("inside", ["(n", "n )", "*n", "n $ 1"])
def test_arithmetic_that_does_not_read(run, inside):
    assert "cannot read" in error(run, f"repeat n in 1..2:\n    [BAR{{{inside}}}]")


# @openspec loop-scripts#shrinking-beat
def test_an_empty_range_in_a_lane_is_nothing_and_no_warning(run):
    timeline = run("[BAR1:BAR2]\n    bass: [BAR2:BAR1]=0\n")

    assert levels(timeline) == [(None, None)]
    assert timeline.warnings == []
