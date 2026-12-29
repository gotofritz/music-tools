"""A track set's loops: two of its markers, worked out each time from them."""

from datetime import datetime

import pytest

from music_tools.db import repository as repo
from music_tools.domain import loops, markers, undo

NOW = datetime(2026, 12, 29, 3, 0)

pytestmark = pytest.mark.usefixtures("cache_home")


@pytest.fixture
def bars(conn, stems):
    """Bars M1 to M8, half a second apart from 0.5 s: their ids, M1 first."""
    markers.add_many(
        conn,
        group_id=stems,
        taps=[("bar", 500 * at) for at in range(1, 9)],
        now=NOW,
    )
    return [named.marker.id for named in markers.for_group(conn, group_id=stems)]


def shown(conn, group_id) -> list[tuple[str, int, int]]:
    return [
        (one.name, one.start_ms, one.end_ms)
        for one in loops.for_group(conn, group_id=group_id)
    ]


# One loop


# @openspec loops#made
def test_a_loop_runs_between_its_two_markers(conn, stems, bars):
    made = loops.create(conn, group_id=stems, start=bars[1], end=bars[3], now=NOW)

    assert made.start_marker_id == bars[1]
    assert shown(conn, stems) == [("M2 – M4", 1000, 2000)]
    assert undo.undo(conn, now=NOW) == "add loop M2 – M4"
    assert shown(conn, stems) == []


# @openspec loops#from-the-start
def test_a_loop_may_run_from_the_start_or_to_the_end(conn, stems, bars):
    loops.create(conn, group_id=stems, start=None, end=bars[2], now=NOW)
    loops.create(conn, group_id=stems, start=bars[6], end=None, now=NOW)

    assert shown(conn, stems) == [("START – M3", 0, 1500), ("M7 – END", 3500, 4000)]


# @openspec loops#order
def test_loops_are_in_the_order_of_their_starts_then_ends(conn, stems, bars):
    for start, end in [(4, 7), (0, 2), (0, 1)]:
        loops.create(conn, group_id=stems, start=bars[start], end=bars[end], now=NOW)

    assert [name for name, _, _ in shown(conn, stems)] == [
        "M1 – M2",
        "M1 – M3",
        "M5 – M8",
    ]


# @openspec loops#follows-its-markers
def test_a_loop_follows_a_moved_marker_and_renumbering(conn, stems, bars):
    loops.create(conn, group_id=stems, start=bars[2], end=bars[4], now=NOW)

    markers.move(conn, marker_id=bars[4], at_ms=2700, now=NOW)
    markers.add(conn, group_id=stems, kind="bar", at_ms=1200, now=NOW)

    assert shown(conn, stems) == [("M4 – M6", 1500, 2700)]


# @openspec loops#crossed
def test_a_marker_moved_past_the_other_end_keeps_the_loop(conn, stems, bars):
    loops.create(conn, group_id=stems, start=bars[0], end=bars[1], now=NOW)

    markers.move(conn, marker_id=bars[0], at_ms=1200, now=NOW)

    assert [(start, end) for _, start, end in shown(conn, stems)] == [(1000, 1200)]


# @openspec loops#deleted-marker
def test_a_deleted_marker_takes_its_loops_and_undo_brings_both_back(conn, stems, bars):
    loops.create(conn, group_id=stems, start=bars[1], end=bars[3], now=NOW)

    markers.delete_many(conn, group_id=stems, marker_ids=[bars[3]], now=NOW)
    assert shown(conn, stems) == []

    undo.undo(conn, now=NOW)
    assert shown(conn, stems) == [("M2 – M4", 1000, 2000)]


# @openspec loops#backwards
def test_a_loop_that_does_not_run_forwards_is_refused(conn, stems, bars):
    with pytest.raises(loops.BadLoop):
        loops.create(conn, group_id=stems, start=bars[3], end=bars[1], now=NOW)
    with pytest.raises(loops.BadLoop):
        loops.create(conn, group_id=stems, start=bars[1], end=bars[1], now=NOW)

    assert shown(conn, stems) == []


# @openspec loops#twice
def test_a_second_loop_on_the_same_markers_is_refused(conn, stems, bars):
    loops.create(conn, group_id=stems, start=bars[1], end=bars[3], now=NOW)

    with pytest.raises(loops.BadLoop, match="already"):
        loops.create(conn, group_id=stems, start=bars[1], end=bars[3], now=NOW)
    loops.create(conn, group_id=stems, start=None, end=None, now=NOW)
    with pytest.raises(loops.BadLoop):
        loops.create(conn, group_id=stems, start=None, end=None, now=NOW)

    assert len(shown(conn, stems)) == 2


# @openspec loops#another-set
def test_a_loop_with_a_marker_of_another_set_is_refused(conn, stems, bars):
    group = repo.get_media_group(conn, stems)
    assert group is not None
    exercise_id = group.exercise_id
    other = repo.create_media_group(
        conn, exercise_id=exercise_id, position=99, added_at=NOW
    )
    elsewhere = markers.add(conn, group_id=other.id, kind="bar", at_ms=3000, now=NOW)

    with pytest.raises(loops.BadLoop):
        loops.create(conn, group_id=stems, start=bars[0], end=elsewhere.id, now=NOW)
    with pytest.raises(loops.UnknownLoop):
        loops.create(conn, group_id=9999, start=None, end=None, now=NOW)


# From a span


# @openspec loops#a-span-with-free-ends
def test_a_span_saved_puts_off_beats_at_its_free_ends(conn, stems, bars):
    made = loops.create_from_span(
        conn, group_id=stems, start_ms=1200, end_ms=1730, now=NOW
    )

    offbeats = [
        (named.name, named.marker.at_ms)
        for named in markers.for_group(conn, group_id=stems)
        if named.marker.kind == "offbeat"
    ]
    assert offbeats == [("O1", 1200), ("O2", 1730)]
    assert made.start_marker_id is not None
    assert shown(conn, stems) == [("O1 – O2", 1200, 1730)]
    assert undo.undo(conn, now=NOW) == "add loop O1 – O2"
    assert shown(conn, stems) == []
    assert len(markers.for_group(conn, group_id=stems)) == len(bars)


# @openspec drills#renumbered
def test_off_beats_a_span_makes_before_others_note_the_drills(conn, stems, bars):
    from music_tools.domain import drills

    loops.create_from_span(conn, group_id=stems, start_ms=2200, end_ms=2730, now=NOW)
    drill = drills.create(conn, group_id=stems, name="verse", now=NOW)

    loops.create_from_span(conn, group_id=stems, start_ms=1200, end_ms=1730, now=NOW)

    noted = repo.get_drill(conn, drill.id)
    assert noted is not None
    assert noted.note == "a new off beat before O1"


# @openspec loops#a-span-on-markers
def test_a_span_end_on_a_marker_uses_that_marker(conn, stems, bars):
    loops.create_from_span(conn, group_id=stems, start_ms=1020, end_ms=2600, now=NOW)
    loops.create_from_span(conn, group_id=stems, start_ms=0, end_ms=4000, now=NOW)

    # 4000 ms is M8, the last bar: a marker on the moment wins over END
    assert shown(conn, stems) == [("START – M8", 0, 4000), ("M2 – O1", 1000, 2600)]
    assert len(markers.for_group(conn, group_id=stems)) == len(bars) + 1


def test_a_span_with_nothing_in_it_is_refused(conn, stems, bars):
    with pytest.raises(loops.BadLoop):
        loops.create_from_span(
            conn, group_id=stems, start_ms=1000, end_ms=1030, now=NOW
        )
    with pytest.raises(loops.BadLoop):
        loops.create_from_span(conn, group_id=stems, start_ms=-5, end_ms=900, now=NOW)

    assert shown(conn, stems) == []
    assert len(markers.for_group(conn, group_id=stems)) == len(bars)


# Several


# @openspec loops#from-a-run
def test_loops_are_made_from_each_adjacent_pair_of_a_run(conn, stems, bars):
    made = loops.create_run(
        conn, group_id=stems, marker_ids=[bars[3], bars[0], bars[1], bars[2]], now=NOW
    )

    assert len(made) == 3
    assert [name for name, _, _ in shown(conn, stems)] == [
        "M1 – M2",
        "M2 – M3",
        "M3 – M4",
    ]
    assert undo.undo(conn, now=NOW) == "add 3 loops"
    assert shown(conn, stems) == []


# @openspec loops#a-run-from-the-start
def test_a_run_may_take_start_and_end_as_its_ends(conn, stems, bars):
    loops.create_run(
        conn, group_id=stems, marker_ids=[bars[2]], start=True, end=True, now=NOW
    )

    assert [name for name, _, _ in shown(conn, stems)] == ["START – M3", "M3 – END"]


def test_a_run_skips_pairs_that_have_a_loop_and_needs_two(conn, stems, bars):
    loops.create(conn, group_id=stems, start=bars[0], end=bars[1], now=NOW)

    loops.create_run(conn, group_id=stems, marker_ids=bars[:3], now=NOW)

    assert len(shown(conn, stems)) == 2
    with pytest.raises(loops.BadLoop):
        loops.create_run(conn, group_id=stems, marker_ids=[bars[0]], now=NOW)
    with pytest.raises(loops.BadLoop, match="already"):
        loops.create_run(conn, group_id=stems, marker_ids=bars[:3], now=NOW)


# @openspec loops#merged
def test_merging_replaces_loops_with_one_from_first_start_to_last_end(
    conn, stems, bars
):
    one = loops.create(conn, group_id=stems, start=bars[0], end=bars[1], now=NOW)
    two = loops.create(conn, group_id=stems, start=bars[2], end=bars[4], now=NOW)

    merged = loops.merge(conn, group_id=stems, loop_ids=[two.id, one.id], now=NOW)

    assert (merged.start_marker_id, merged.end_marker_id) == (bars[0], bars[4])
    assert [name for name, _, _ in shown(conn, stems)] == ["M1 – M5"]
    assert undo.undo(conn, now=NOW) == "merge 2 loops"
    assert [name for name, _, _ in shown(conn, stems)] == ["M1 – M2", "M3 – M5"]


# @openspec loops#merged-onto-one-that-is-there
def test_merging_onto_a_loop_that_is_there_keeps_that_one(conn, stems, bars):
    there = loops.create(conn, group_id=stems, start=bars[0], end=bars[2], now=NOW)
    one = loops.create(conn, group_id=stems, start=bars[0], end=bars[1], now=NOW)
    two = loops.create(conn, group_id=stems, start=bars[1], end=bars[2], now=NOW)

    merged = loops.merge(conn, group_id=stems, loop_ids=[one.id, two.id], now=NOW)

    assert merged.id == there.id
    assert [name for name, _, _ in shown(conn, stems)] == ["M1 – M3"]


def test_merging_needs_two_loops_of_the_set(conn, stems, bars):
    one = loops.create(conn, group_id=stems, start=bars[0], end=bars[1], now=NOW)

    with pytest.raises(loops.BadLoop):
        loops.merge(conn, group_id=stems, loop_ids=[one.id], now=NOW)
    with pytest.raises(loops.UnknownLoop):
        loops.merge(conn, group_id=stems + 1, loop_ids=[one.id, one.id], now=NOW)


# @openspec loops#loops-deleted-together
def test_loops_are_deleted_together_in_one_step(conn, stems, bars):
    one = loops.create(conn, group_id=stems, start=bars[0], end=bars[1], now=NOW)
    two = loops.create(conn, group_id=stems, start=bars[2], end=bars[4], now=NOW)

    loops.delete_many(conn, group_id=stems, loop_ids=[one.id, two.id], now=NOW)

    assert shown(conn, stems) == []
    assert undo.undo(conn, now=NOW) == "delete 2 loops"
    assert len(shown(conn, stems)) == 2
    loops.delete_many(conn, group_id=stems, loop_ids=[one.id], now=NOW)
    assert undo.undo(conn, now=NOW) == "delete loop M1 – M2"
    with pytest.raises(loops.BadLoop):
        loops.delete_many(conn, group_id=stems, loop_ids=[], now=NOW)
