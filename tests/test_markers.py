"""A track set's markers: kept, kept tidy, and named the way a score is."""

from datetime import datetime

import pytest

from music_tools.db import repository as repo
from music_tools.domain import markers, undo
from music_tools.domain.marker_names import changes, names
from music_tools.domain.models import Marker
from tests.conftest import journaled_rows

NOW = datetime(2026, 12, 29, 3, 0)


@pytest.fixture
def group(db):
    module = repo.create_module(db, name="SONGS", log_group="REPERTOIRE")
    exercise = repo.create_exercise(db, module_id=module.id, name="le freak")
    return repo.create_media_group(
        db, exercise_id=exercise.id, position=0, added_at=NOW
    ).id


def add(db, group, kind, at_ms):
    return markers.add(db, group_id=group, kind=kind, at_ms=at_ms, now=NOW)


def shown(db, group) -> list[str]:
    return [named.name for named in markers.for_group(db, group_id=group)]


def marker(kind: str, at_ms: int, name: str | None = None) -> Marker:
    return Marker(id=at_ms, group_id=1, kind=kind, at_ms=at_ms, name=name)


# The table


# @openspec track-markers#set-removed
def test_markers_go_with_their_set(db, group):
    add(db, group, "bar", 0)

    repo.delete_media_group(db, group)

    assert db.execute("SELECT COUNT(*) FROM marker").fetchone()[0] == 0


def test_the_table_refuses_an_unknown_kind_and_a_negative_time(db, group):
    import sqlite3

    with pytest.raises(sqlite3.IntegrityError):
        repo.create_marker(db, group_id=group, kind="downbeat", at_ms=0)
    with pytest.raises(sqlite3.IntegrityError):
        repo.create_marker(db, group_id=group, kind="bar", at_ms=-1)


# Names


# @openspec track-markers#numbering
def test_the_counters_never_reset_and_carry_down():
    kinds = ["section", "beat", "beat", "beat", "bar", "beat", "beat", "beat"]
    kinds += ["phrase", "beat", "beat", "beat", "bar"]
    score = [marker(kind, at * 500) for at, kind in enumerate(kinds)]

    assert [named.name for named in names(score)] == [
        "S1", "B2", "B3", "B4", "M2", "B6", "B7", "B8",
        "P2", "B10", "B11", "B12", "M4",
    ]  # fmt: skip


# @openspec track-markers#aliases
def test_a_marker_answers_to_every_name_at_and_below_its_kind():
    kinds = ["section", "beat", "beat", "beat", "bar", "beat", "beat", "beat"]
    score = [marker(kind, at * 500) for at, kind in enumerate([*kinds, "phrase"])]

    phrase = names(score)[-1]
    section = names(score)[0]

    assert phrase.aliases == ("P2", "M3", "B9")
    assert section.aliases == ("S1", "P1", "M1", "B1")


# @openspec track-markers#off-beats
def test_off_beats_count_on_their_own():
    score = [
        marker("bar", 0),
        marker("offbeat", 250),
        marker("beat", 500),
        marker("offbeat", 750),
    ]

    assert [named.name for named in names(score)] == ["M1", "O1", "B2", "O2"]
    assert names(score)[1].aliases == ("O1",)


def test_a_custom_name_is_shown_and_answered_to_first():
    named = names([marker("bar", 0, name="intro")])[0]

    assert named.name == "intro"
    assert named.aliases == ("intro", "M1", "B1")


def test_names_follow_time_not_the_order_given():
    score = [marker("bar", 1000), marker("bar", 0)]

    assert [(n.marker.at_ms, n.name) for n in names(score)] == [(0, "M1"), (1000, "M2")]


# Add


# @openspec track-markers#added
def test_a_marker_is_added_to_its_set(db, group):
    added = add(db, group, "bar", 2000)

    listed = markers.for_group(db, group_id=group)

    assert [(n.marker.id, n.marker.kind, n.marker.at_ms) for n in listed] == [
        (added.id, "bar", 2000)
    ]


# @openspec track-markers#in-time-order
def test_markers_are_listed_by_time(db, group):
    add(db, group, "bar", 2000)
    add(db, group, "bar", 0)
    add(db, group, "beat", 1000)

    assert [n.marker.at_ms for n in markers.for_group(db, group_id=group)] == [
        0,
        1000,
        2000,
    ]


# @openspec track-markers#before-the-start
def test_a_time_before_the_start_is_refused(db, group):
    kept = add(db, group, "bar", 0)

    with pytest.raises(markers.BadMarker):
        add(db, group, "bar", -1)
    with pytest.raises(markers.BadMarker):
        markers.move(db, marker_id=kept.id, at_ms=-5, now=NOW)


# @openspec track-markers#no-such-set
def test_a_marker_needs_a_set(db):
    with pytest.raises(markers.UnknownMarker):
        markers.add(db, group_id=404, kind="bar", at_ms=0, now=NOW)


def test_an_unknown_kind_is_refused(db, group):
    with pytest.raises(markers.BadMarker):
        add(db, group, "downbeat", 0)


# @openspec track-markers#inserted
def test_inserting_a_bar_renumbers_those_after_it(db, group):
    for at in (0, 1000, 2000):
        add(db, group, "bar", at)

    add(db, group, "bar", 1500)

    assert shown(db, group) == ["M1", "M2", "M3", "M4"]
    assert [n.marker.at_ms for n in markers.for_group(db, group_id=group)][3] == 2000


# The moment rule


# @openspec track-markers#lower-on-higher
def test_a_lower_kind_on_a_higher_one_changes_nothing(db, group):
    bar = add(db, group, "bar", 1000)
    before = journaled_rows(db)
    steps = db.execute("SELECT COUNT(*) FROM undo_step").fetchone()[0]

    hit = add(db, group, "beat", 1020)

    assert hit == bar
    assert journaled_rows(db) == before
    assert db.execute("SELECT COUNT(*) FROM undo_step").fetchone()[0] == steps


# @openspec track-markers#higher-on-lower
def test_a_higher_kind_on_a_lower_one_raises_it_in_place(db, group):
    beat = add(db, group, "beat", 1000)
    markers.rename(db, marker_id=beat.id, name="ghost", now=NOW)

    raised = add(db, group, "phrase", 970)

    assert (raised.id, raised.kind, raised.at_ms, raised.name) == (
        beat.id,
        "phrase",
        1000,
        "ghost",
    )
    assert len(markers.for_group(db, group_id=group)) == 1


def test_the_moment_is_fifty_milliseconds(db, group):
    add(db, group, "bar", 1000)

    add(db, group, "beat", 1050)  # the edge is still the same moment
    add(db, group, "beat", 1051)

    assert [n.marker.at_ms for n in markers.for_group(db, group_id=group)] == [
        1000,
        1051,
    ]


# @openspec track-markers#beat-on-an-off-beat
def test_a_beat_on_an_off_beat_raises_it(db, group):
    off = add(db, group, "offbeat", 500)

    raised = add(db, group, "beat", 510)

    assert (raised.id, raised.kind) == (off.id, "beat")


# @openspec track-markers#off-beat-on-a-beat
def test_an_off_beat_on_a_beat_changes_nothing(db, group):
    beat = add(db, group, "beat", 500)

    assert add(db, group, "offbeat", 490) == beat
    assert shown(db, group) == ["B1"]


# Move and delete


def test_a_marker_moves(db, group):
    bar = add(db, group, "bar", 1000)
    add(db, group, "bar", 0)

    moved = markers.move(db, marker_id=bar.id, at_ms=2500, now=NOW)

    assert moved.at_ms == 2500
    assert [n.marker.at_ms for n in markers.for_group(db, group_id=group)] == [
        0,
        2500,
    ]


def test_a_marker_moves_within_its_own_moment(db, group):
    bar = add(db, group, "bar", 1000)

    assert markers.move(db, marker_id=bar.id, at_ms=1010, now=NOW).at_ms == 1010


# @openspec track-markers#moved-onto-another
def test_a_marker_moved_onto_another_is_refused(db, group):
    add(db, group, "bar", 0)
    beat = add(db, group, "beat", 1000)

    with pytest.raises(markers.BadMarker):
        markers.move(db, marker_id=beat.id, at_ms=40, now=NOW)

    assert [n.marker.at_ms for n in markers.for_group(db, group_id=group)] == [
        0,
        1000,
    ]


# @openspec track-markers#deleted
def test_deleting_a_bar_renumbers_those_after_it(db, group):
    first, second, _ = (add(db, group, "bar", at) for at in (0, 1000, 2000))

    markers.delete(db, marker_id=second.id, now=NOW)

    assert shown(db, group) == ["M1", "M2"]
    assert repo.get_marker(db, second.id) is None
    assert repo.get_marker(db, first.id) is not None


def test_an_unknown_marker_is_refused(db, group):
    with pytest.raises(markers.UnknownMarker):
        markers.move(db, marker_id=404, at_ms=0, now=NOW)
    with pytest.raises(markers.UnknownMarker):
        markers.delete(db, marker_id=404, now=NOW)
    with pytest.raises(markers.UnknownMarker):
        markers.rename(db, marker_id=404, name="x", now=NOW)


# Custom names


@pytest.fixture
def phrase(db, group):
    """The plan's example up to its phrase, P2: M3 and B9 too."""
    kinds = ["section", "beat", "beat", "beat", "bar", "beat", "beat", "beat"]
    for at, kind in enumerate(kinds):
        add(db, group, kind, at * 500)
    return add(db, group, "phrase", 4000)


# @openspec track-markers#renamed
def test_a_renamed_marker_keeps_its_kind_and_its_counted_names(db, group, phrase):
    markers.rename(db, marker_id=phrase.id, name="chorus", now=NOW)

    named = markers.for_group(db, group_id=group)[-1]

    assert named.name == "chorus"
    assert named.marker.kind == "phrase"
    assert named.aliases == ("chorus", "P2", "M3", "B9")


# @openspec track-markers#sticks
def test_a_custom_name_survives_renumbering(db, group, phrase):
    markers.rename(db, marker_id=phrase.id, name="chorus", now=NOW)

    add(db, group, "bar", 3000)

    named = markers.for_group(db, group_id=group)[-1]
    assert named.name == "chorus"
    assert named.aliases == ("chorus", "P2", "M4", "B9")


# @openspec track-markers#cleared
def test_a_blank_name_clears_the_custom_one(db, group, phrase):
    markers.rename(db, marker_id=phrase.id, name="chorus", now=NOW)

    markers.rename(db, marker_id=phrase.id, name="  ", now=NOW)

    assert shown(db, group)[-1] == "P2"
    cleared = repo.get_marker(db, phrase.id)
    assert cleared is not None and cleared.name is None


def test_its_own_counted_name_clears_the_custom_one(db, group, phrase):
    markers.rename(db, marker_id=phrase.id, name="chorus", now=NOW)

    markers.rename(db, marker_id=phrase.id, name="m3", now=NOW)

    assert shown(db, group)[-1] == "P2"


def test_a_name_is_trimmed(db, group, phrase):
    renamed = markers.rename(db, marker_id=phrase.id, name="  chorus ", now=NOW)

    assert renamed.name == "chorus"


# @openspec track-markers#name-refused
@pytest.mark.parametrize("name", ["END", "start", "M7", "b12", "o3", "S1", "intro"])
def test_a_name_that_could_mean_another_marker_is_refused(db, group, phrase, name):
    first = markers.for_group(db, group_id=group)[0].marker
    markers.rename(db, marker_id=first.id, name="Intro", now=NOW)

    with pytest.raises(markers.BadMarker):
        markers.rename(db, marker_id=phrase.id, name=name, now=NOW)


def test_a_marker_may_keep_its_own_custom_name(db, group, phrase):
    markers.rename(db, marker_id=phrase.id, name="chorus", now=NOW)

    assert markers.rename(db, marker_id=phrase.id, name="Chorus", now=NOW).name == (
        "Chorus"
    )


# Undo


def undone(db, write) -> None:
    """Run `write`, undo it, and find every journaled row as it was."""
    before = journaled_rows(db)
    write()
    assert journaled_rows(db) != before
    undo.undo(db, now=NOW)
    assert journaled_rows(db) == before


# @openspec undo#marker-edit-undone
def test_each_marker_edit_is_undone(db, group):
    beat = add(db, group, "beat", 1000)

    undone(db, lambda: add(db, group, "bar", 0))
    undone(db, lambda: add(db, group, "phrase", 1010))
    undone(db, lambda: markers.move(db, marker_id=beat.id, at_ms=2000, now=NOW))
    undone(db, lambda: markers.rename(db, marker_id=beat.id, name="hit", now=NOW))
    undone(db, lambda: markers.delete(db, marker_id=beat.id, now=NOW))


def test_the_undo_labels_name_the_marker(db, group, phrase):
    def label():
        return undo.newest(db, now=NOW).undo

    bar = add(db, group, "bar", 4500)
    assert label() == "add M4"
    add(db, group, "section", 4500)
    assert label() == "raise M4 to S2"
    markers.move(db, marker_id=bar.id, at_ms=4600, now=NOW)
    assert label() == "move S2"
    markers.rename(db, marker_id=phrase.id, name="chorus", now=NOW)
    assert label() == "rename P2 to chorus"
    markers.rename(db, marker_id=phrase.id, name="", now=NOW)
    assert label() == "rename chorus to P2"
    markers.delete(db, marker_id=bar.id, now=NOW)
    assert label() == "delete S2"


# Several at once


@pytest.fixture
def other_group(db, group):
    first = repo.get_media_group(db, group)
    assert first is not None
    return repo.create_media_group(
        db, exercise_id=first.exercise_id, position=1, added_at=NOW
    ).id


def steps(db) -> int:
    return db.execute("SELECT COUNT(*) FROM undo_step").fetchone()[0]


# @openspec track-markers#added-together
def test_a_batch_is_added_in_one_step(db, group):
    before = steps(db)

    added = markers.add_many(
        db,
        group_id=group,
        taps=[("beat", 500), ("beat", 1000), ("beat", 1500)],
        now=NOW,
    )

    assert [marker.at_ms for marker in added] == [500, 1000, 1500]
    assert shown(db, group) == ["B1", "B2", "B3"]
    assert steps(db) == before + 1
    assert undo.newest(db, now=NOW).undo == "tap 3 markers"
    undo.undo(db, now=NOW)
    assert shown(db, group) == []


def test_a_batch_of_one_is_named_as_an_add(db, group):
    markers.add_many(db, group_id=group, taps=[("bar", 0)], now=NOW)

    assert undo.newest(db, now=NOW).undo == "add M1"


def test_a_batch_follows_the_moment_rule_in_order(db, group):
    markers.add_many(
        db,
        group_id=group,
        taps=[("beat", 1000), ("bar", 1020), ("offbeat", 1010)],
        now=NOW,
    )

    listed = markers.for_group(db, group_id=group)
    assert [(n.marker.kind, n.marker.at_ms) for n in listed] == [("bar", 1000)]


def test_a_batch_with_a_bad_tap_adds_none(db, group):
    with pytest.raises(markers.BadMarker):
        markers.add_many(
            db, group_id=group, taps=[("beat", 500), ("beat", -3)], now=NOW
        )

    assert shown(db, group) == []


# @openspec track-markers#nudged-together
def test_markers_are_nudged_together(db, group):
    one, two, still = (add(db, group, "beat", at) for at in (0, 500, 2000))

    markers.nudge(db, group_id=group, marker_ids=[one.id, two.id], by_ms=10, now=NOW)

    assert [n.marker.at_ms for n in markers.for_group(db, group_id=group)] == [
        10,
        510,
        2000,
    ]
    assert undo.newest(db, now=NOW).undo == "nudge 2 markers"


def test_markers_next_to_each_other_can_be_nudged_into_each_others_place(db, group):
    one, two = (add(db, group, "beat", at) for at in (1000, 1060))

    markers.nudge(db, group_id=group, marker_ids=[one.id, two.id], by_ms=40, now=NOW)

    assert [n.marker.at_ms for n in markers.for_group(db, group_id=group)] == [
        1040,
        1100,
    ]


# @openspec track-markers#nudge-refused
def test_a_nudge_onto_a_still_marker_or_before_the_start_moves_none(db, group):
    one, two, _ = (add(db, group, "beat", at) for at in (0, 500, 600))
    before = journaled_rows(db)

    with pytest.raises(markers.BadMarker):
        markers.nudge(
            db, group_id=group, marker_ids=[one.id, two.id], by_ms=80, now=NOW
        )
    with pytest.raises(markers.BadMarker):
        markers.nudge(db, group_id=group, marker_ids=[one.id], by_ms=-1, now=NOW)

    assert journaled_rows(db) == before


# @openspec track-markers#deleted-together
def test_markers_are_deleted_together(db, group):
    kept, *gone = (add(db, group, "bar", at) for at in (0, 1000, 2000, 3000))
    last = add(db, group, "bar", 4000)

    markers.delete_many(
        db, group_id=group, marker_ids=[marker.id for marker in gone], now=NOW
    )

    assert [n.marker.id for n in markers.for_group(db, group_id=group)] == [
        kept.id,
        last.id,
    ]
    assert shown(db, group) == ["M1", "M2"]
    assert undo.newest(db, now=NOW).undo == "delete 3 markers"


# @openspec track-markers#another-set-s-marker
def test_another_sets_marker_is_refused(db, group, other_group):
    mine = add(db, group, "bar", 0)
    theirs = add(db, other_group, "bar", 0)
    before = journaled_rows(db)

    with pytest.raises(markers.UnknownMarker):
        markers.nudge(
            db, group_id=group, marker_ids=[mine.id, theirs.id], by_ms=10, now=NOW
        )
    with pytest.raises(markers.UnknownMarker):
        markers.delete_many(db, group_id=group, marker_ids=[theirs.id], now=NOW)

    assert journaled_rows(db) == before


def test_one_marker_nudged_or_deleted_is_named(db, group):
    bar = add(db, group, "bar", 0)

    markers.nudge(db, group_id=group, marker_ids=[bar.id], by_ms=10, now=NOW)
    assert undo.newest(db, now=NOW).undo == "nudge M1"
    markers.delete_many(db, group_id=group, marker_ids=[bar.id], now=NOW)
    assert undo.newest(db, now=NOW).undo == "delete M1"


# What a change to the markers means for a script


def changed(before: list[Marker], after: list[Marker]) -> list[str]:
    return changes(names(before), names(after))


def test_changes_a_bar_added_before_others_renumbers_them():
    bars = [marker("bar", at) for at in (0, 1000, 2000)]

    assert changed(bars, [*bars, marker("bar", 500)]) == ["a new bar before M2"]


def test_changes_a_bar_added_at_the_end_changes_nothing():
    bars = [marker("bar", at) for at in (0, 1000)]

    assert changed(bars, [*bars, marker("bar", 2000)]) == []


def test_changes_a_deleted_marker_is_named():
    bars = [marker("bar", at) for at in (0, 1000, 2000)]

    assert changed(bars, [bars[0], bars[2]]) == ["M2 was deleted"]


def test_changes_a_rename_and_a_retype_are_named():
    bars = [marker("bar", at) for at in (0, 1000)]
    renamed = [bars[0], marker("bar", 1000, name="chorus")]
    retyped = [bars[0], marker("phrase", 1000)]

    assert changed(bars, renamed) == ["M2 is now called chorus"]
    assert changed(renamed, bars) == ["chorus is now M2"]
    assert changed(bars, retyped) == ["M2 is now a phrase"]


def test_changes_a_move_past_another_renumbers_both():
    before = [marker("bar", 0), marker("bar", 1000), marker("bar", 2000)]
    moved = Marker(id=1000, group_id=1, kind="bar", at_ms=2500)

    assert changed(before, [before[0], moved, before[2]]) == [
        "M2 is now M3",
        "M3 is now M2",
    ]


def test_changes_a_move_that_keeps_the_order_changes_nothing():
    before = [marker("bar", 0), marker("bar", 1000)]
    moved = Marker(id=1000, group_id=1, kind="bar", at_ms=1500)

    assert changed(before, [before[0], moved]) == []


# The grid


def picks(conn, stems) -> list[int]:
    """Two bars a second apart, at 0.5 s and 1.5 s of the four second stems."""
    return [
        markers.add(conn, group_id=stems, kind="bar", at_ms=at, now=NOW).id
        for at in (500, 1500)
    ]


def lay(conn, stems, ids, *, bars=1, beats=4, offbeats=False, phrase_every=2):
    return markers.lay_grid(
        conn,
        group_id=stems,
        marker_ids=ids,
        bars=bars,
        beats=beats,
        offbeats=offbeats,
        phrase_every=phrase_every,
        now=NOW,
    )


def kinds_at(conn, stems) -> dict[int, str]:
    return {
        one.marker.at_ms: one.marker.kind
        for one in markers.for_group(conn, group_id=stems)
    }


# @openspec track-markers#laid
def test_a_grid_is_laid_from_two_bars_in_one_step(conn, stems):
    ids = picks(conn, stems)

    lay(conn, stems, ids, offbeats=True)

    at = kinds_at(conn, stems)
    assert [t for t, kind in at.items() if kind == "phrase"] == [500, 2500]
    assert [t for t, kind in at.items() if kind == "bar"] == [1500, 3500]
    assert at[750] == "beat" and at[875] == "offbeat" and at[0] == "beat"
    assert undo.undo(conn, now=NOW) == "lay a grid of 4 bars"
    assert kinds_at(conn, stems) == {500: "bar", 1500: "bar"}


# @openspec track-markers#hand-markers-kept
def test_a_grid_keeps_the_markers_placed_by_hand(conn, stems):
    ids = picks(conn, stems)
    hit = markers.add(conn, group_id=stems, kind="beat", at_ms=2510, now=NOW)
    markers.rename(conn, marker_id=hit.id, name="hit", now=NOW)
    markers.add(conn, group_id=stems, kind="bar", at_ms=1760, now=NOW)

    lay(conn, stems, ids, phrase_every=0)

    raised = repo.get_marker(conn, hit.id)
    assert raised is not None
    assert (raised.kind, raised.at_ms, raised.name, raised.laid) == (
        "bar",
        2510,
        "hit",
        False,
    )
    at = kinds_at(conn, stems)
    assert at[1760] == "bar" and 1750 not in at


# @openspec track-markers#laid-again
def test_laying_again_replaces_only_the_last_grid(conn, stems):
    ids = picks(conn, stems)
    lay(conn, stems, ids, beats=4)

    lay(conn, stems, ids, beats=2)

    at = kinds_at(conn, stems)
    assert 750 not in at and at[1000] == "beat"
    assert len(at) == len(set(at))


# @openspec track-markers#edited-grid-marker-stays
def test_an_edited_grid_marker_is_the_players(conn, stems):
    ids = picks(conn, stems)
    lay(conn, stems, ids, phrase_every=0)
    found = {
        one.marker.at_ms: one.marker for one in markers.for_group(conn, group_id=stems)
    }
    markers.move(conn, marker_id=found[2500].id, at_ms=2600, now=NOW)
    markers.rename(conn, marker_id=found[3500].id, name="out", now=NOW)
    markers.nudge(conn, group_id=stems, marker_ids=[found[750].id], by_ms=-10, now=NOW)

    lay(conn, stems, ids, phrase_every=0)

    kept = {
        one.marker.at_ms: one.marker for one in markers.for_group(conn, group_id=stems)
    }
    assert not kept[2600].laid and kept[3500].name == "out" and not kept[740].laid
    assert kept[2500].laid


# @openspec track-markers#grid-cleared
def test_clearing_the_grid_leaves_the_players_markers(conn, stems):
    ids = picks(conn, stems)
    lay(conn, stems, ids)
    laid = len(markers.for_group(conn, group_id=stems))

    markers.clear_grid(conn, group_id=stems, now=NOW)

    assert sorted(kinds_at(conn, stems)) == [500, 1500]
    assert undo.undo(conn, now=NOW) == "clear the grid"
    assert len(markers.for_group(conn, group_id=stems)) == laid


def test_clearing_with_no_grid_is_refused(conn, stems):
    with pytest.raises(markers.BadMarker, match="no grid"):
        markers.clear_grid(conn, group_id=stems, now=NOW)


# @openspec track-markers#refused
def test_a_grid_needs_two_bar_markers_of_the_set(conn, stems, le_freak):
    ids = picks(conn, stems)
    group = repo.create_media_group(
        conn, exercise_id=le_freak.id, position=1, added_at=NOW
    ).id
    beat = markers.add(conn, group_id=stems, kind="beat", at_ms=3000, now=NOW)
    other = markers.add(conn, group_id=group, kind="bar", at_ms=0, now=NOW)

    with pytest.raises(markers.BadMarker, match="two bar markers"):
        lay(conn, stems, [ids[0]])
    with pytest.raises(markers.BadMarker, match="two bar markers"):
        lay(conn, stems, [ids[0], beat.id])
    with pytest.raises(markers.UnknownMarker):
        lay(conn, stems, [ids[0], other.id])
    with pytest.raises(markers.BadMarker, match="200 ms"):
        lay(conn, stems, ids, bars=8)
    assert len(markers.for_group(conn, group_id=stems)) == 3


def test_a_grid_needs_a_track_to_lay_over(db, group):
    ids = [
        markers.add(db, group_id=group, kind="bar", at_ms=at, now=NOW).id
        for at in (0, 1000)
    ]

    with pytest.raises(markers.BadMarker, match="no track"):
        markers.lay_grid(
            db,
            group_id=group,
            marker_ids=ids,
            bars=1,
            beats=4,
            offbeats=False,
            phrase_every=4,
            now=NOW,
        )


# Kinds


def retype(db, group, ids, kind):
    return markers.retype(db, group_id=group, marker_ids=ids, kind=kind, now=NOW)


# @openspec track-markers#lowered
def test_a_bar_made_a_beat_keeps_its_time_and_name_and_renumbers(db, group):
    bars = [add(db, group, "bar", at) for at in (0, 1000, 2000, 3000)]
    markers.rename(db, marker_id=bars[1].id, name="hit", now=NOW)

    retype(db, group, [bars[1].id], "beat")

    lowered = repo.get_marker(db, bars[1].id)
    assert lowered is not None
    assert (lowered.kind, lowered.at_ms, lowered.name) == ("beat", 1000, "hit")
    assert shown(db, group) == ["M1", "hit", "M2", "M3"]
    assert undo.undo(db, now=NOW) == "make hit a beat"
    assert shown(db, group) == ["M1", "hit", "M3", "M4"]


# @openspec track-markers#several-made-bars
def test_several_markers_are_made_bars_in_one_step(db, group):
    beats = [add(db, group, "beat", at) for at in (0, 1000, 2000)]

    retype(db, group, [one.id for one in beats], "bar")

    assert shown(db, group) == ["M1", "M2", "M3"]
    assert undo.undo(db, now=NOW) == "make 3 markers bars"
    assert shown(db, group) == ["B1", "B2", "B3"]


# @openspec track-markers#kind-kept
def test_a_kind_it_has_already_changes_nothing(db, group):
    bar = add(db, group, "bar", 0)

    retype(db, group, [bar.id], "bar")

    assert undo.undo(db, now=NOW) == "add M1"


def test_a_kind_change_refuses_an_unknown_kind_or_another_sets_marker(db, group):
    bar = add(db, group, "bar", 0)
    with pytest.raises(markers.BadMarker):
        retype(db, group, [bar.id], "chorus")
    with pytest.raises(markers.UnknownMarker):
        retype(db, group, [bar.id + 99], "beat")


# @openspec track-markers#retyped-grid-marker
def test_a_retyped_grid_marker_is_the_players(conn, stems):
    ids = picks(conn, stems)
    lay(conn, stems, ids, phrase_every=0)
    beat = next(
        one.marker
        for one in markers.for_group(conn, group_id=stems)
        if one.marker.at_ms == 750
    )

    markers.retype(conn, group_id=stems, marker_ids=[beat.id], kind="offbeat", now=NOW)
    lay(conn, stems, ids, phrase_every=0)

    assert kinds_at(conn, stems)[750] == "offbeat"
