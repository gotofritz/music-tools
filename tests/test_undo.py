"""The undo journal: before images caught by triggers, put back on undo.

These tests write through plain SQL inside a step, so they are about the
journal alone; `test_session.py` and friends undo the real writes.
"""

from datetime import datetime, timedelta

import pytest

from music_tools.db.connection import open_db
from music_tools.db.migrate import migrate
from music_tools.domain import undo

NOW = datetime(2026, 7, 5, 22, 27)


def rows(conn):
    """Every row of every journaled table, to compare before and after."""
    return {
        table: [tuple(row) for row in conn.execute(f"SELECT * FROM {table} ORDER BY id")]
        for table in undo.JOURNALED
    }


def add_module(conn, name, position=1):
    return conn.execute(
        "INSERT INTO module (name, slug, log_group, position) VALUES (?,?,?,?)",
        (name, name.lower(), "TECHNIQUE", position),
    ).lastrowid


def add_exercise(conn, module_id, name):
    return conn.execute(
        "INSERT INTO exercise (module_id, name, practiced_count) VALUES (?,?,0)",
        (module_id, name),
    ).lastrowid


def add_media(conn, exercise_id):
    group = conn.execute(
        "INSERT INTO media_group (exercise_id, position, added_at) VALUES (?, 0, ?)",
        (exercise_id, NOW.isoformat()),
    ).lastrowid
    conn.execute(
        "INSERT INTO media_source (exercise_id, group_id, kind, path, position, added_at)"
        " VALUES (?, ?, 'file', '/t/a.wav', 0, ?)",
        (exercise_id, group, NOW.isoformat()),
    )


@pytest.fixture
def stocked(db):
    slap = add_module(db, "SLAP")
    stomp = add_exercise(db, slap, "Stomp!")
    add_media(db, stomp)
    return db


def test_undo_takes_back_an_insert(stocked):
    before = rows(stocked)
    with undo.step(stocked, label="add SONGS", now=NOW):
        add_module(stocked, "SONGS", position=2)

    undo.undo(stocked, now=NOW)

    assert rows(stocked) == before


def test_undo_puts_back_an_update(stocked):
    before = rows(stocked)
    with undo.step(stocked, label="edit", now=NOW):
        stocked.execute("UPDATE exercise SET name = 'Stomp', notes = 'x', speed = '80%'")

    undo.undo(stocked, now=NOW)

    assert rows(stocked) == before


def test_undo_brings_back_a_cascaded_delete_with_its_ids(stocked):
    before = rows(stocked)
    with undo.step(stocked, label="delete Stomp!", now=NOW):
        stocked.execute("DELETE FROM exercise")
    assert rows(stocked)["media_source"] == []

    undo.undo(stocked, now=NOW)

    assert rows(stocked) == before


def test_a_failed_step_records_nothing(stocked):
    with pytest.raises(RuntimeError), undo.step(stocked, label="x", now=NOW):
        add_module(stocked, "SONGS", position=2)
        raise RuntimeError("boom")

    assert undo.newest(stocked, now=NOW) == undo.Newest(None, None)


def test_a_step_that_changes_nothing_is_not_kept(stocked):
    with undo.step(stocked, label="nothing", now=NOW):
        pass

    assert undo.newest(stocked, now=NOW).undo is None


def test_a_step_inside_a_step_is_part_of_it(stocked):
    with undo.step(stocked, label="outer", now=NOW):
        add_module(stocked, "SONGS", position=2)
        with undo.step(stocked, label="inner", now=NOW):
            add_module(stocked, "JAZZ", position=3)

    assert undo.newest(stocked, now=NOW).undo == "outer"
    undo.undo(stocked, now=NOW)
    assert undo.newest(stocked, now=NOW).undo is None


def test_the_label_can_be_set_once_the_names_are_known(stocked):
    with undo.step(stocked, label="add", now=NOW) as current:
        add_module(stocked, "SONGS", position=2)
        current.label = "add SONGS"

    assert undo.newest(stocked, now=NOW).undo == "add SONGS"


def test_writes_outside_a_step_are_not_journaled(stocked):
    add_module(stocked, "SONGS", position=2)

    assert stocked.execute("SELECT count(*) FROM undo_row").fetchone()[0] == 0


def test_undo_with_nothing_to_undo_refuses(stocked):
    with pytest.raises(undo.NothingToUndo):
        undo.undo(stocked, now=NOW)
    with pytest.raises(undo.NothingToRedo):
        undo.redo(stocked, now=NOW)


# @openspec undo#undo-then-redo
def test_redo_makes_the_step_again(stocked):
    with undo.step(stocked, label="edit", now=NOW):
        stocked.execute("UPDATE exercise SET name = 'Stomp'")
        add_module(stocked, "SONGS", position=2)
    after = rows(stocked)

    undo.undo(stocked, now=NOW)
    assert undo.newest(stocked, now=NOW) == undo.Newest(None, "edit")
    undo.redo(stocked, now=NOW)

    assert rows(stocked) == after
    assert undo.newest(stocked, now=NOW) == undo.Newest("edit", None)


# @openspec undo#a-write-empties-redo
def test_a_new_step_empties_redo(stocked):
    with undo.step(stocked, label="edit", now=NOW):
        stocked.execute("UPDATE exercise SET name = 'Stomp'")
    undo.undo(stocked, now=NOW)

    with undo.step(stocked, label="note", now=NOW):
        stocked.execute("UPDATE exercise SET notes = 'n'")

    assert undo.newest(stocked, now=NOW) == undo.Newest("note", None)


def test_undo_is_newest_first(stocked):
    with undo.step(stocked, label="first", now=NOW):
        add_module(stocked, "SONGS", position=2)
    with undo.step(stocked, label="second", now=NOW):
        add_module(stocked, "JAZZ", position=3)

    undo.undo(stocked, now=NOW)

    names = [row[0] for row in stocked.execute("SELECT name FROM module ORDER BY id")]
    assert names == ["SLAP", "SONGS"]
    assert undo.newest(stocked, now=NOW).undo == "first"


# @openspec undo#stops-at-the-day
def test_the_stack_stops_at_the_start_of_the_practice_day(stocked):
    with undo.step(stocked, label="late", now=datetime(2026, 7, 5, 23, 0)):
        add_module(stocked, "SONGS", position=2)
    after_midnight = datetime(2026, 7, 6, 3, 59)
    assert undo.newest(stocked, now=after_midnight).undo == "late"

    morning = datetime(2026, 7, 6, 4, 30)
    assert undo.newest(stocked, now=morning) == undo.Newest(None, None)
    with pytest.raises(undo.NothingToUndo):
        undo.undo(stocked, now=morning)
    assert stocked.execute("SELECT count(*) FROM undo_step").fetchone()[0] == 0


# @openspec practice-database#pruned
def test_a_step_on_a_new_day_prunes_the_old_ones(stocked):
    with undo.step(stocked, label="yesterday", now=NOW):
        add_module(stocked, "SONGS", position=2)

    with undo.step(stocked, label="today", now=NOW + timedelta(days=1)):
        add_module(stocked, "JAZZ", position=3)

    labels = [row[0] for row in stocked.execute("SELECT label FROM undo_step")]
    assert labels == ["today"]
    assert stocked.execute(
        "SELECT count(*) FROM undo_row WHERE step_id NOT IN (SELECT id FROM undo_step)"
    ).fetchone()[0] == 0


# @openspec undo#survives-a-reload
def test_a_step_survives_a_new_connection(tmp_path):
    path = tmp_path / "practice.db"
    conn = open_db(path)
    migrate(conn)
    with undo.step(conn, label="add SLAP", now=NOW):
        add_module(conn, "SLAP")
    conn.close()

    again = open_db(path)
    assert undo.newest(again, now=NOW).undo == "add SLAP"
    undo.undo(again, now=NOW)
    assert again.execute("SELECT count(*) FROM module").fetchone()[0] == 0
    again.close()
