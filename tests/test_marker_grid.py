"""The grid's markers, worked out from two bar times and a meter."""

import pytest

from music_tools.domain.marker_grid import BadGridError, lay


def times(grid, kind: str) -> list[int]:
    return [at for one, at in grid if one == kind]


# @openspec track-markers#laid
def test_a_grid_lays_bars_beats_off_beats_and_phrases():
    grid = lay(
        first_ms=1000,
        second_ms=3000,
        bars=1,
        beats=4,
        offbeats=True,
        phrase_every=4,
        length_ms=8000,
    )

    assert times(grid, "phrase") == [1000]
    assert times(grid, "bar") == [3000, 5000, 7000]
    assert times(grid, "beat")[:5] == [0, 500, 1500, 2000, 2500]
    assert times(grid, "offbeat")[:3] == [250, 750, 1250]
    assert [at for _, at in grid] == sorted(at for _, at in grid)


# @openspec track-markers#backwards-to-the-start
def test_a_grid_runs_back_to_the_start():
    grid = lay(
        first_ms=5000,
        second_ms=7000,
        bars=1,
        beats=4,
        offbeats=False,
        phrase_every=0,
        length_ms=8000,
    )

    assert times(grid, "bar") == [1000, 3000, 5000, 7000]
    assert times(grid, "beat")[:3] == [0, 500, 1500]


# @openspec track-markers#bars-between
def test_far_picks_give_bars_without_drift():
    grid = lay(
        first_ms=0,
        second_ms=32000,
        bars=16,
        beats=3,
        offbeats=False,
        phrase_every=4,
        length_ms=64000,
    )

    assert times(grid, "phrase") == list(range(0, 64000, 8000))
    assert len(times(grid, "bar")) == 32 - 8
    assert times(grid, "beat")[-1] == round(62000 + 2 * 2000 / 3)


def test_a_beat_that_rounds_to_a_thousandth_of_a_third_does_not_drift():
    grid = lay(
        first_ms=0,
        second_ms=1000,
        bars=3,
        beats=4,
        offbeats=False,
        phrase_every=0,
        length_ms=10000,
    )

    assert len(times(grid, "bar")) == 30
    assert times(grid, "bar")[-1] == 9667  # 29 bars of 333.33 ms, not 29 of 333
    assert all(isinstance(at, int) for _, at in grid)


# @openspec track-markers#refused
@pytest.mark.parametrize(
    ("first", "second", "bars", "beats", "message"),
    [
        (1000, 1100, 1, 4, "200 ms"),
        (1000, 1000, 1, 4, "200 ms"),
        (1000, 3000, 0, 4, "bars between"),
        (1000, 3000, 1, 0, "beats"),
    ],
)
def test_a_grid_that_cannot_be_laid(first, second, bars, beats, message):
    with pytest.raises(BadGridError, match=message):
        lay(
            first_ms=first,
            second_ms=second,
            bars=bars,
            beats=beats,
            offbeats=False,
            phrase_every=4,
            length_ms=8000,
        )


def test_the_picks_may_come_in_either_order():
    one = lay(
        first_ms=3000,
        second_ms=1000,
        bars=1,
        beats=2,
        offbeats=False,
        phrase_every=2,
        length_ms=6000,
    )

    assert times(one, "phrase") == [1000, 5000]


def test_an_off_beat_before_the_first_beat_when_there_is_room():
    grid = lay(
        first_ms=1300,
        second_ms=3300,
        bars=1,
        beats=4,
        offbeats=True,
        phrase_every=0,
        length_ms=4000,
    )

    assert grid[:2] == [("offbeat", 50), ("beat", 300)]
