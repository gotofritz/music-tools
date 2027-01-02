"""The migration runner and the pragmas every connection is opened with."""

import sqlite3

import pytest

from music_tools.db.connection import open_db, transaction
from music_tools.db.migrate import (
    MIGRATIONS_DIR,
    MigrationError,
    available_migrations,
    latest_version,
    migrate,
)

TABLES = {
    "module",
    "exercise",
    "practice_day",
    "practice_entry",
    "media_group",
    "media_source",
}
INDEXES = {
    "exercise_due",
    "exercise_name",
    "entry_day",
    "media_source_group",
    "media_source_exercise",
    "media_group_exercise",
}


def names(conn, kind):
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type = ?", (kind,)).fetchall()
    return {row[0] for row in rows}


def user_version(conn):
    return conn.execute("PRAGMA user_version").fetchone()[0]


def migrate_to(conn, version):
    """`migrate`, stopping at `version`, for what a later one would undo."""
    for number, path in available_migrations():
        if user_version(conn) < number <= version:
            conn.executescript(f"BEGIN;{path.read_text()}PRAGMA user_version = {number};COMMIT;")


# @openspec practice-database#new-file
def test_migrate_creates_the_schema_and_stamps_the_version(memory_db):
    migrate(memory_db)

    assert user_version(memory_db) == latest_version()
    assert names(memory_db, "table") >= TABLES
    assert names(memory_db, "index") >= INDEXES


def test_the_module_table_does_not_track_an_instrument(db):
    # The plan's schema sketch had one, against a second instrument turning up
    # some day. One player, one instrument, and nothing would have read it.
    columns = {row[1] for row in db.execute("PRAGMA table_info(module)")}

    assert "instrument" not in columns
    assert {"name", "slug", "log_group", "position"} <= columns


# @openspec practice-database#older-file
def test_a_score_attached_before_the_rename_is_carried_over(memory_db):
    # The kind was `musescore` until a PDF turned out to be just as good a
    # score; 003 renames what is already attached rather than stranding it.
    memory_db.executescript(
        "BEGIN;"
        + (MIGRATIONS_DIR / "001_initial.sql").read_text()
        + (MIGRATIONS_DIR / "002_media.sql").read_text()
        + "PRAGMA user_version = 2;COMMIT;"
    )
    with transaction(memory_db):
        memory_db.execute(
            "INSERT INTO module (name, slug, log_group, position)"
            " VALUES ('SONGS', 'songs', 'REPERTOIRE', 0)"
        )
        memory_db.execute(
            "INSERT INTO exercise (module_id, name, practiced_count) VALUES (1, 'le freak', 0)"
        )
        memory_db.execute(
            "INSERT INTO media_source (exercise_id, kind, path, position, added_at)"
            " VALUES (1, 'musescore', '/tunes/le-freak.mscz', 0, '2026-08-20T21:00')"
        )

    migrate_to(memory_db, 3)  # 011 deletes every score

    kinds = [row[0] for row in memory_db.execute("SELECT kind FROM media_source")]
    assert kinds == ["score"]


# @openspec practice-database#older-file
def test_an_end_a_day_out_from_its_start_is_brought_back(memory_db):
    # Before an edited time was read within its practice day, moving an end
    # back across midnight (00:05 to 23:58) wrote it a day in the future, and
    # one forward across it (23:55 to 00:10) a day in the past. 005 puts both
    # back within a day of the start; a line that was right is left alone.
    memory_db.executescript(
        "BEGIN;"
        + "".join(
            (MIGRATIONS_DIR / name).read_text()
            for name in (
                "001_initial.sql",
                "002_media.sql",
                "003_score_kind.sql",
                "004_day_ended.sql",
            )
        )
        + "PRAGMA user_version = 4;COMMIT;"
    )
    with transaction(memory_db):
        memory_db.execute("INSERT INTO practice_day (day) VALUES ('2026-10-12')")
        memory_db.executemany(
            "INSERT INTO practice_entry (day_id, started_at, ended_at, description)"
            " VALUES (1, ?, ?, ?)",
            [
                ("2026-10-12T23:40:00", "2026-10-13T23:58:00", "future"),
                ("2026-10-12T23:30:00", "2026-10-12T00:10:00", "past"),
                ("2026-10-12T23:59:00", "2026-10-13T00:20:00.000001", "right"),
            ],
        )

    migrate(memory_db)

    ends = dict(memory_db.execute("SELECT description, ended_at FROM practice_entry"))
    assert ends == {
        "future": "2026-10-12T23:58:00",
        "past": "2026-10-13T00:10:00",
        "right": "2026-10-13T00:20:00.000001",
    }


# @openspec practice-database#older-file
def test_a_loop_script_stored_before_the_rename_is_a_drill(memory_db):
    # "Loop" is to name a span between two markers; 008 renames the stored
    # scripts to drills in place, so a script written before it still opens.
    memory_db.executescript(
        "BEGIN;"
        + "".join(path.read_text() for path in sorted(MIGRATIONS_DIR.glob("00[1-7]_*.sql")))
        + "PRAGMA user_version = 7;COMMIT;"
    )
    with transaction(memory_db):
        memory_db.execute(
            "INSERT INTO module (name, slug, log_group, position)"
            " VALUES ('SONGS', 'songs', 'REPERTOIRE', 0)"
        )
        memory_db.execute("INSERT INTO exercise (module_id, name) VALUES (1, 'x')")
        memory_db.execute(
            "INSERT INTO media_group (exercise_id, position, added_at)"
            " VALUES (1, 0, '2026-12-28T21:00')"
        )
        memory_db.execute(
            "INSERT INTO media_source"
            " (exercise_id, group_id, kind, path, position, added_at)"
            " VALUES (1, 1, 'file', '/tunes/x.wav', 0, '2026-12-28T21:00')"
        )
        memory_db.execute(
            "INSERT INTO loop_script"
            " (id, group_id, name, source, marker_path, created_at, updated_at)"
            " VALUES (4, 1, 'verse', '[BAR1:BAR4]', '/tunes/x.txt',"
            " '2026-12-28T21:00', '2026-12-28T21:00')"
        )

    migrate(memory_db)

    row = memory_db.execute("SELECT id, group_id, name, source FROM drill").fetchone()
    assert tuple(row) == (4, 1, "verse", "[BAR1:BAR4]")
    assert "loop_script" not in names(memory_db, "table")
    assert "drill_group" in names(memory_db, "index")


# @openspec practice-database#new-file
def test_migrate_is_idempotent(memory_db):
    migrate(memory_db)
    before = user_version(memory_db)

    migrate(memory_db)

    assert user_version(memory_db) == before


# @openspec practice-database#newer-file
def test_a_newer_database_is_refused_rather_than_migrated(memory_db):
    memory_db.execute(f"PRAGMA user_version = {latest_version() + 1}")

    with pytest.raises(MigrationError):
        migrate(memory_db)

    assert TABLES.isdisjoint(names(memory_db, "table"))


# @openspec practice-database#references
def test_open_db_turns_foreign_keys_on_and_uses_wal(tmp_path):
    conn = open_db(tmp_path / "practice.db")

    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    conn.close()


# @openspec practice-database#references
def test_deleting_a_module_with_exercises_fails_on_the_foreign_key(db):
    db.execute(
        "INSERT INTO module (name, slug, log_group, position) VALUES (?,?,?,?)",
        ("SLAP", "slap", "TECHNIQUE", 1),
    )
    db.execute("INSERT INTO exercise (module_id, name) VALUES (1, 'Stomp!')")

    with pytest.raises(sqlite3.IntegrityError):
        db.execute("DELETE FROM module WHERE id = 1")


def test_media_goes_when_the_exercise_it_hangs_off_goes(db):
    # ON DELETE CASCADE, which needs the foreign_keys pragma open_db sets:
    # media is part of an exercise rather than a record of its own.
    db.execute(
        "INSERT INTO module (name, slug, log_group, position) VALUES (?,?,?,?)",
        ("SONGS", "songs", "REPERTOIRE", 1),
    )
    db.execute("INSERT INTO exercise (module_id, name) VALUES (1, 'le freak')")
    db.execute(
        "INSERT INTO media_group (exercise_id, position, added_at)"
        " VALUES (1, 0, '2026-08-17T21:05:00')"
    )
    db.execute(
        "INSERT INTO media_source"
        " (exercise_id, group_id, kind, path, position, added_at)"
        " VALUES (1, 1, 'file', '/tunes/loop.wav', 0, '2026-08-17T21:05:00')"
    )

    db.execute("DELETE FROM exercise WHERE id = 1")

    assert db.execute("SELECT count(*) FROM media_source").fetchone()[0] == 0
    assert db.execute("SELECT count(*) FROM media_group").fetchone()[0] == 0


# @openspec practice-database#failure
def test_a_transaction_rolls_back_on_an_exception(db):
    with pytest.raises(RuntimeError), transaction(db):
        db.execute(
            "INSERT INTO module (name, slug, log_group, position) VALUES (?,?,?,?)",
            ("SLAP", "slap", "TECHNIQUE", 1),
        )
        raise RuntimeError("boom")

    assert db.execute("SELECT count(*) FROM module").fetchone()[0] == 0


def _add_module(conn, name):
    conn.execute(
        "INSERT INTO module (name, slug, log_group, position) VALUES (?,?,?,?)",
        (name, name.lower(), "TECHNIQUE", 1),
    )


def test_a_transaction_nests_and_an_inner_failure_rolls_back_the_whole(db):
    with pytest.raises(RuntimeError), transaction(db):
        _add_module(db, "SLAP")
        with transaction(db):
            _add_module(db, "SONGS")
            raise RuntimeError("boom")

    assert db.execute("SELECT count(*) FROM module").fetchone()[0] == 0
    assert not db.in_transaction


def test_an_inner_transaction_commits_only_with_the_outer(db):
    with transaction(db):
        with transaction(db):
            _add_module(db, "SLAP")
        assert db.in_transaction
    assert not db.in_transaction
    assert db.execute("SELECT count(*) FROM module").fetchone()[0] == 1


def _at_version(conn, version: int) -> None:
    conn.executescript(
        "BEGIN;"
        + "".join(
            path.read_text()
            for path in sorted(MIGRATIONS_DIR.glob("0*.sql"))
            if int(path.name[:3]) <= version
        )
        + f"PRAGMA user_version = {version};COMMIT;"
    )


def _at_version_10(conn) -> None:
    _at_version(conn, 10)


@pytest.fixture
def attached_before_011(memory_db, tmp_path):
    """Every kind of attachment as it could be stored before sound files only."""
    _at_version_10(memory_db)
    at = "'2026-12-28T21:00'"
    lone_video = tmp_path / "lesson.MP4"
    lone_video.write_bytes(b"video")
    with transaction(memory_db):
        memory_db.execute(
            "INSERT INTO module (name, slug, log_group, position)"
            " VALUES ('SONGS', 'songs', 'REPERTOIRE', 0)"
        )
        memory_db.execute("INSERT INTO exercise (module_id, name) VALUES (1, 'x')")
        for group in (1, 2, 3):  # a lone video; a video beside a stem; a wav
            memory_db.execute(
                "INSERT INTO media_group (id, exercise_id, position, added_at)"
                f" VALUES ({group}, 1, {group}, {at})"
            )
        memory_db.executescript(
            "INSERT INTO media_source"
            " (id, exercise_id, group_id, kind, path, url, body, position, added_at)"
            " VALUES"
            f" (1, 1, 1, 'file', '{lone_video}', NULL, NULL, 0, {at}),"
            f" (2, 1, 2, 'file', '/t/take.mov', NULL, NULL, 0, {at}),"
            f" (3, 1, 2, 'file', '/t/bass.wav', NULL, NULL, 1, {at}),"
            f" (4, 1, 3, 'file', '/t/loop.wav', NULL, NULL, 0, {at}),"
            f" (5, 1, NULL, 'youtube', NULL, 'https://youtu.be/x', NULL, 4, {at}),"
            f" (6, 1, NULL, 'score', '/t/x.pdf', NULL, NULL, 5, {at}),"
            f" (7, 1, NULL, 'text', NULL, NULL, 'two octaves', 6, {at});"
            "INSERT INTO drill"
            " (group_id, name, source, marker_path, created_at, updated_at)"
            f" VALUES (1, 'gone', '[BAR1:BAR2]', '/t/m.txt', {at}, {at}),"
            f" (3, 'kept', '[BAR1:BAR2]', '/t/m.txt', {at}, {at});"
            "INSERT INTO marker (group_id, kind, at_ms)"
            " VALUES (1, 'bar', 0), (3, 'bar', 0);"
            "INSERT INTO undo_step (id, label, day, kind, created_at)"
            f" VALUES (1, 'attach x', '2026-12-28', 'undo', {at});"
            "INSERT INTO undo_row (step_id, tbl, row_id, before)"
            " VALUES (1, 'media_source', 5, NULL);"
        )
    return {"lone_video": lone_video}


# @openspec media#stored-link-score-and-text
# @openspec media#stored-video
def test_migrate_011_deletes_what_is_not_a_sound_file(memory_db, attached_before_011):
    migrate(memory_db)

    def ids(table):
        return [row[0] for row in memory_db.execute(f"SELECT id FROM {table} ORDER BY id")]

    assert ids("media_source") == [3, 4]
    assert ids("media_group") == [2, 3]
    assert [row[0] for row in memory_db.execute("SELECT name FROM drill")] == ["kept"]
    assert [row[0] for row in memory_db.execute("SELECT group_id FROM marker")] == [3]
    assert ids("exercise") == [1]
    assert ids("module") == [1]


# @openspec media#files-on-disk
def test_migrate_011_leaves_the_files_alone(memory_db, attached_before_011):
    migrate(memory_db)

    assert attached_before_011["lone_video"].read_bytes() == b"video"


def test_migrate_011_clears_the_undo_journal(memory_db, attached_before_011):
    migrate(memory_db)

    assert memory_db.execute("SELECT count(*) FROM undo_step").fetchone()[0] == 0
    assert memory_db.execute("SELECT count(*) FROM undo_row").fetchone()[0] == 0


# @openspec drills#new-drill-name-only
def test_migrate_012_keeps_the_drills_and_drops_their_marker_files(memory_db):
    _at_version(memory_db, 11)
    at = "'2026-12-29T19:00'"
    memory_db.executescript(
        "INSERT INTO module (name, slug, log_group, position)"
        " VALUES ('SONGS', 'songs', 'REPERTOIRE', 0);"
        "INSERT INTO exercise (module_id, name) VALUES (1, 'x');"
        "INSERT INTO media_group (id, exercise_id, position, added_at)"
        f" VALUES (1, 1, 0, {at});"
        "INSERT INTO drill"
        " (id, group_id, name, source, marker_path, created_at, updated_at)"
        f" VALUES (3, 1, 'verse', '[BAR1:BAR2]', '/t/m.txt', {at}, {at});"
        "INSERT INTO undo_step (id, label, day, kind, created_at)"
        f" VALUES (1, 'rename', '2026-12-29', 'undo', {at});"
        "INSERT INTO undo_row (step_id, tbl, row_id, before) VALUES"
        " (1, 'drill', 3,"
        " json_object('id', 3, 'name', 'v', 'marker_path', '/t/m.txt'));"
    )

    migrate_to(memory_db, 14)  # 016 clears the undo history

    row = memory_db.execute("SELECT * FROM drill").fetchone()
    assert dict(row) == {
        "id": 3,
        "group_id": 1,
        "name": "verse",
        "source": "[BAR1:BAR2]",
        "note": None,
        "created_at": "2026-12-29T19:00",
        "updated_at": "2026-12-29T19:00",
    }
    before = memory_db.execute("SELECT before FROM undo_row").fetchone()[0]
    assert "marker_path" not in before


@pytest.fixture
def off_beats_before_016(memory_db):
    """Two sets at version 15: one with off beats placed by hand, one with laid ones only."""
    _at_version(memory_db, 15)
    at = "'2027-01-02T10:00'"
    memory_db.executescript(
        "INSERT INTO module (name, slug, log_group, position)"
        " VALUES ('SONGS', 'songs', 'REPERTOIRE', 0);"
        "INSERT INTO exercise (module_id, name) VALUES (1, 'x');"
        "INSERT INTO media_group (id, exercise_id, position, added_at)"
        f" VALUES (1, 1, 0, {at}), (2, 1, 1, {at});"
        "INSERT INTO marker (id, group_id, kind, at_ms, name, laid) VALUES"
        " (1, 1, 'section', 0, NULL, 0),"
        " (2, 1, 'phrase', 1000, NULL, 0),"
        " (3, 1, 'bar', 2000, NULL, 1),"
        " (4, 1, 'beat', 2500, NULL, 1),"
        " (5, 1, 'offbeat', 2750, NULL, 1),"
        " (6, 1, 'offbeat', 3100, 'fill', 0),"
        " (7, 1, 'offbeat', 3900, NULL, 0),"
        " (8, 2, 'bar', 0, NULL, 0),"
        " (9, 2, 'offbeat', 250, NULL, 1);"
        "INSERT INTO loop (id, group_id, start_marker_id, end_marker_id, created_at)"
        f" VALUES (1, 1, 6, 7, {at});"
        "INSERT INTO drill (id, group_id, name, source, note, created_at, updated_at) VALUES"
        f" (1, 1, 'verse', '[O2:O3]', NULL, {at}, {at}),"
        f" (2, 1, 'chorus', '[M1]', 'M2 is now M3', {at}, {at}),"
        f" (3, 2, 'intro', '[M1]', NULL, {at}, {at});"
        "INSERT INTO undo_step (id, label, day, kind, created_at)"
        f" VALUES (1, 'add O3', '2027-01-02', 'undo', {at});"
        "INSERT INTO undo_row (step_id, tbl, row_id, before) VALUES (1, 'marker', 7, NULL);"
    )


NOTE_016 = "off beats placed by hand are now cues: O names are now C names"


# @openspec track-markers#off-beats-sorted
def test_migrate_016_makes_hand_placed_off_beats_cues(memory_db, off_beats_before_016):
    migrate(memory_db)

    rows = memory_db.execute("SELECT id, group_id, kind, at_ms, name, laid FROM marker ORDER BY id")
    assert [tuple(row) for row in rows] == [
        (1, 1, "section", 0, None, 0),
        (2, 1, "phrase", 1000, None, 0),
        (3, 1, "bar", 2000, None, 1),
        (4, 1, "beat", 2500, None, 1),
        (5, 1, "offbeat", 2750, None, 1),
        (6, 1, "cue", 3100, "fill", 0),
        (7, 1, "cue", 3900, None, 0),
        (8, 2, "bar", 0, None, 0),
        (9, 2, "offbeat", 250, None, 1),
    ]
    loop = memory_db.execute("SELECT group_id, start_marker_id, end_marker_id FROM loop")
    assert [tuple(row) for row in loop] == [(1, 6, 7)]
    assert "marker_group" in names(memory_db, "index")


# @openspec track-markers#drills-told
def test_migrate_016_notes_the_drills_of_a_set_with_hand_placed_off_beats(
    memory_db, off_beats_before_016
):
    migrate(memory_db)

    rows = memory_db.execute("SELECT id, source, note FROM drill ORDER BY id")
    assert [tuple(row) for row in rows] == [
        (1, "[O2:O3]", NOTE_016),
        (2, "[M1]", f"M2 is now M3\n{NOTE_016}"),
        (3, "[M1]", None),
    ]


# @openspec track-markers#nothing-to-sort
def test_migrate_016_notes_no_drill_without_hand_placed_off_beats(memory_db):
    _at_version(memory_db, 15)
    at = "'2027-01-02T10:00'"
    memory_db.executescript(
        "INSERT INTO module (name, slug, log_group, position)"
        " VALUES ('SONGS', 'songs', 'REPERTOIRE', 0);"
        "INSERT INTO exercise (module_id, name) VALUES (1, 'x');"
        f"INSERT INTO media_group (id, exercise_id, position, added_at) VALUES (1, 1, 0, {at});"
        "INSERT INTO marker (group_id, kind, at_ms, laid) VALUES (1, 'offbeat', 250, 1);"
        "INSERT INTO drill (group_id, name, source, created_at, updated_at)"
        f" VALUES (1, 'intro', '[O1]', {at}, {at});"
    )

    migrate(memory_db)

    assert memory_db.execute("SELECT note FROM drill").fetchone()[0] is None


def test_migrate_016_clears_the_undo_history(memory_db, off_beats_before_016):
    migrate(memory_db)

    assert memory_db.execute("SELECT count(*) FROM undo_step").fetchone()[0] == 0
    assert memory_db.execute("SELECT count(*) FROM undo_row").fetchone()[0] == 0


def test_migrate_016_keeps_foreign_keys_on_afterwards(memory_db, off_beats_before_016):
    migrate(memory_db)

    assert memory_db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert memory_db.execute("PRAGMA foreign_key_check").fetchall() == []
    memory_db.execute("DELETE FROM marker WHERE id = 6")  # the loop still follows its ends
    assert memory_db.execute("SELECT count(*) FROM loop").fetchone()[0] == 0


def test_a_migration_with_foreign_keys_off_fails_on_a_broken_reference(
    memory_db, tmp_path, monkeypatch
):
    from music_tools.db import migrate as migrate_module

    newest = latest_version()
    for _, path in available_migrations():
        (tmp_path / path.name).write_text(path.read_text())
    (tmp_path / "999_broken.sql").write_text(
        "-- foreign keys: off\nINSERT INTO exercise (module_id, name) VALUES (404, 'orphan');\n"
    )
    monkeypatch.setattr(migrate_module, "MIGRATIONS_DIR", tmp_path)

    with pytest.raises(MigrationError, match=r"999_broken\.sql"):
        migrate(memory_db)

    assert user_version(memory_db) == newest
    assert memory_db.execute("SELECT count(*) FROM exercise").fetchone()[0] == 0
    assert memory_db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
