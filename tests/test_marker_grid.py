"""Which markers a detection lays between two times: pure, no I/O."""

from music_tools.domain.marker_grid import detected

BEATS = [1000, 2000, 3000, 4000, 5100]
DOWNBEATS = [1000, 3000, 5100]


def times(points, kind: str) -> list[int]:
    return [at for one, at in points if one == kind]


def lay(*, from_ms=0, to_ms=8000, beats=False, offbeats=False, phrase_every=0):
    return detected(
        beats_ms=BEATS,
        downbeats_ms=DOWNBEATS,
        from_ms=from_ms,
        to_ms=to_ms,
        beats=beats,
        offbeats=offbeats,
        phrase_every=phrase_every,
    )


# @openspec track-markers#bars-laid
def test_detected_alone_is_a_bar_on_each_downbeat():
    assert lay() == [("bar", 1000), ("bar", 3000), ("bar", 5100)]


# @openspec track-markers#between-two-markers
def test_detected_between_two_times_keeps_only_what_is_between():
    assert times(lay(from_ms=2000, to_ms=6000), "bar") == [3000, 5100]


# @openspec track-markers#beats-and-phrases-asked-for
def test_detected_with_beats_off_beats_and_phrases_lays_them_all():
    points = lay(beats=True, offbeats=True, phrase_every=2)

    assert times(points, "phrase") == [1000, 5100]
    assert times(points, "bar") == [3000]
    assert times(points, "beat") == [2000, 4000]
    assert times(points, "offbeat") == [1500, 2500, 3500, 4550]
    assert [at for _, at in points] == sorted(at for _, at in points)


def test_detected_off_beats_need_beats():
    assert times(lay(offbeats=True), "offbeat") == []


def test_detected_phrases_count_from_the_first_bar_between():
    assert times(lay(from_ms=2000, phrase_every=2), "phrase") == [3000]
