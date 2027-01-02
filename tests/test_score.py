"""The score a script names: bars and beats built from a set's markers."""

from itertools import pairwise

import pytest

from music_tools.domain.loopscript.score import Score
from music_tools.domain.models import Marker


def marker(kind: str, at: float, name: str | None = None) -> Marker:
    return Marker(id=0, group_id=1, kind=kind, at_ms=round(at * 1000), name=name)


def four_by_four() -> list[Marker]:
    """Bars at 0, 2, 4 and 6 s, a beat every half second."""
    marks = []
    for bar in range(4):
        marks.append(marker("bar", bar * 2.0))
        marks.extend(marker("beat", bar * 2.0 + beat * 0.5) for beat in (1, 2, 3))
    return marks


# @openspec markers#four-bars-of-four
def test_bars_and_beats_from_markers():
    score = Score.of(four_by_four(), duration=8.0)

    assert [bar.name for bar in score.bars] == ["1", "2", "3", "4"]
    assert [len(bar.beats) for bar in score.bars] == [4, 4, 4, 4]
    assert score.bars[1].beats[0].start == score.bars[1].start


# @openspec markers#no-gaps
def test_bars_and_beats_tile_the_score():
    score = Score.of(four_by_four(), duration=8.0)

    for slices in (score.bar_slices(), score.beat_slices()):
        assert slices[-1][1] == pytest.approx(8.0)
        for (_, end), (start, _) in pairwise(slices):
            assert end == pytest.approx(start)
    assert len(score.beat_slices()) == 16


# @openspec markers#uneven-bar
def test_a_bar_has_as_many_beats_as_are_marked():
    marks = [marker("bar", 0.0), *(marker("beat", t) for t in (0.4, 0.8, 1.2, 1.6))]

    score = Score.of([*marks, marker("bar", 2.0)], duration=4.0)

    assert [len(bar.beats) for bar in score.bars] == [5, 1]


# @openspec markers#sections-and-phrases
def test_sections_and_phrases_open_bars_too():
    marks = [
        marker("section", 0.0),
        marker("bar", 1.0),
        marker("bar", 2.0),
        marker("phrase", 3.0),
    ]

    score = Score.of(marks, duration=4.0)

    assert [bar.start for bar in score.bars] == [0.0, 1.0, 2.0, 3.0]


# @openspec markers#off-beats
def test_off_beats_are_not_beats():
    marks = [marker("bar", 0.0), marker("offbeat", 0.25), marker("beat", 0.5)]

    score = Score.of(marks, duration=1.0)

    assert [beat.start for beat in score.bars[0].beats] == [0.0, 0.5]


# @openspec markers#cues
def test_cues_are_not_beats_but_a_script_names_them():
    from music_tools.domain.loopscript import compile_script

    marks = [marker("bar", 0.0), marker("cue", 0.25), marker("beat", 0.5), marker("cue", 0.75)]
    score = Score.of(marks, duration=1.0)

    assert [beat.start for beat in score.bars[0].beats] == [0.0, 0.5]
    timeline = compile_script("[C1:C2]", score=score, tracks=("bass",))
    assert [(clip.start, clip.end) for clip in timeline.clips] == [(0.25, 0.75)]


# @openspec markers#first-marker
def test_score_time_is_the_tunes_own():
    score = Score.of([marker("bar", 12.0), marker("bar", 14.0)], duration=16.0)

    assert score.bars[0].start == pytest.approx(12.0)
    assert score.duration == pytest.approx(16.0)


# @openspec markers#last-bar
def test_the_last_bar_ends_with_the_audio():
    score = Score.of([marker("bar", 0.0), marker("bar", 2.0)], duration=7.5)

    assert score.bars[-1].end == pytest.approx(7.5)
    assert score.bars[-1].beats[-1].end == pytest.approx(7.5)


# @openspec markers#beats-before-the-first-bar
def test_beats_before_the_first_bar_belong_to_no_bar():
    marks = [marker("beat", 0.5), marker("beat", 1.0), marker("bar", 1.5)]

    score = Score.of(marks, duration=3.0)

    assert len(score.bars) == 1
    assert [beat.start for beat in score.beats] == [1.5]


# @openspec markers#numbered
def test_bars_count_from_one_and_beats_within_their_bar():
    score = Score.of(four_by_four()[:12], duration=6.0)

    assert score.numbered_from == 1
    assert [bar.name for bar in score.bars] == ["1", "2", "3"]
    assert score.bars[1].beats[0].start == pytest.approx(2.0)


# @openspec markers#custom-name
def test_a_custom_name_names_its_bar_or_beat():
    marks = [
        marker("bar", 0.0),
        marker("beat", 0.5, name="JOHN"),
        marker("phrase", 1.0, name="chorus"),
    ]

    score = Score.of(marks, duration=2.0)

    assert [bar.name for bar in score.bars] == ["1", "chorus"]
    assert score.bars[0].beats[1].label == "JOHN"


def test_markers_need_not_come_in_order():
    score = Score.of(list(reversed(four_by_four())), duration=8.0)

    assert [bar.start for bar in score.bars] == [0.0, 2.0, 4.0, 6.0]


def test_a_set_with_no_bars_has_no_score():
    with pytest.raises(ValueError, match="no bars"):
        Score.of([marker("beat", 0.5)], duration=2.0)
