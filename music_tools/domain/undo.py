"""One undo stack, in the database, for every write the player makes.

Each write runs as a **step**. While a step is open, `TEMP` triggers on the
journaled tables copy each row it touches, once, as it was before: the row as
JSON, or NULL for a row the step added (`undo_row`). Undo puts those images
back. Nobody writes an inverse by hand, so a new write, or a new column, is
undoable with nothing added here.

Undoing a step is itself recorded, as a step of kind `redo`: its images are the
rows as the step had left them, so redo is the same restore the other way.
Recording any other step empties the redo stack.

The stack holds the current practice day only. Every entry point first deletes
steps of an earlier day, so after 4am it is empty with no job to run.
"""

import json
import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import NamedTuple

from music_tools.db.connection import transaction
from music_tools.domain.scheduling import practice_day_for

#: The tables the player edits. A table added later is journaled by adding it
#: here; its columns are read when the triggers are made.
JOURNALED = (
    "module",
    "exercise",
    "practice_day",
    "practice_entry",
    "media_group",
    "media_source",
    "drill",
    "marker",
    "loop",
)


class NothingToUndo(LookupError):
    """The undo stack is empty."""


class NothingToRedo(LookupError):
    """The redo stack is empty."""


class Newest(NamedTuple):
    """The labels of the steps undo and redo would take, or None."""

    undo: str | None
    redo: str | None


@dataclass
class Step:
    """The open step. Its label may be set once the names are known."""

    id: int
    label: str


@contextmanager
def step(conn: sqlite3.Connection, *, label: str, now: datetime) -> Generator[Step]:
    """Run a block as one undoable step, in one transaction.

    A step opened inside another is part of it: the outer label stands. A step
    that changed no row is not kept, so the button never offers a no-op.
    """
    _ensure_triggers(conn)
    outer = conn.execute("SELECT step_id FROM undo_open").fetchone()
    if outer is not None:
        with transaction(conn):
            yield Step(outer[0], label)
        return
    with transaction(conn):
        _prune(conn, now=now)
        conn.execute("DELETE FROM undo_step WHERE kind = 'redo'")
        current = Step(_open(conn, label=label, kind="undo", now=now), label)
        try:
            yield current
        finally:
            conn.execute("DELETE FROM undo_open")
        _close(conn, current)


def undo(conn: sqlite3.Connection, *, now: datetime) -> str:
    """Undo the newest step, and put it on the redo stack. Returns its label."""
    label = _restore(conn, take="undo", record="redo", now=now)
    if label is None:
        raise NothingToUndo("there is nothing to undo")
    return label


def redo(conn: sqlite3.Connection, *, now: datetime) -> str:
    """Make the newest undone step again. Returns its label."""
    label = _restore(conn, take="redo", record="undo", now=now)
    if label is None:
        raise NothingToRedo("there is nothing to redo")
    return label


def newest(conn: sqlite3.Connection, *, now: datetime) -> Newest:
    """What undo and redo would take now."""
    with transaction(conn):
        _prune(conn, now=now)
    return Newest(_top(conn, "undo"), _top(conn, "redo"))


def _top(conn: sqlite3.Connection, kind: str) -> str | None:
    row = conn.execute(
        "SELECT label FROM undo_step WHERE kind = ? ORDER BY id DESC LIMIT 1", (kind,)
    ).fetchone()
    return row[0] if row else None


def _restore(
    conn: sqlite3.Connection, *, take: str, record: str, now: datetime
) -> str | None:
    """Put back the images of the newest `take` step, recording a `record` one.

    Rows go back newest image first, with foreign keys checked at commit, so a
    child can return before its parent. Never `INSERT OR REPLACE`: a replace is
    a delete, and the cascade would take the children with it.
    """
    _ensure_triggers(conn)
    with transaction(conn):
        _prune(conn, now=now)
        top = conn.execute(
            "SELECT id, label FROM undo_step WHERE kind = ? ORDER BY id DESC LIMIT 1",
            (take,),
        ).fetchone()
        if top is None:
            return None
        conn.execute("PRAGMA defer_foreign_keys = ON")
        current = Step(
            _open(conn, label=top["label"], kind=record, now=now), top["label"]
        )
        try:
            images = conn.execute(
                "SELECT tbl, row_id, before FROM undo_row WHERE step_id = ?"
                " ORDER BY id DESC",
                (top["id"],),
            ).fetchall()
            for image in images:
                _put_back(conn, image["tbl"], image["row_id"], image["before"])
        finally:
            conn.execute("DELETE FROM undo_open")
        conn.execute("DELETE FROM undo_step WHERE id = ?", (top["id"],))
        _close(conn, current)
        return top["label"]


def _put_back(
    conn: sqlite3.Connection, table: str, row_id: int, before: str | None
) -> None:
    if table not in JOURNALED:  # pragma: no cover - only the triggers write tbl
        raise ValueError(f"not a journaled table: {table}")
    if before is None:
        conn.execute(f"DELETE FROM {table} WHERE id = ?", (row_id,))
        return
    values = json.loads(before)
    columns = list(values)
    exists = conn.execute(f"SELECT 1 FROM {table} WHERE id = ?", (row_id,)).fetchone()
    if exists:
        assignments = ", ".join(f"{column} = ?" for column in columns)
        conn.execute(
            f"UPDATE {table} SET {assignments} WHERE id = ?",
            [*values.values(), row_id],
        )
    else:
        marks = ", ".join("?" for _ in columns)
        conn.execute(
            f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({marks})",
            list(values.values()),
        )


def _open(conn: sqlite3.Connection, *, label: str, kind: str, now: datetime) -> int:
    step_id = conn.execute(
        "INSERT INTO undo_step (label, day, kind, created_at) VALUES (?, ?, ?, ?)",
        (label, practice_day_for(now).isoformat(), kind, now.isoformat()),
    ).lastrowid
    assert step_id is not None
    conn.execute("INSERT INTO undo_open (step_id) VALUES (?)", (step_id,))
    return step_id


def _close(conn: sqlite3.Connection, current: Step) -> None:
    """Keep the step with its final label, or drop it if it touched nothing."""
    touched = conn.execute(
        "SELECT 1 FROM undo_row WHERE step_id = ? LIMIT 1", (current.id,)
    ).fetchone()
    if touched is None:
        conn.execute("DELETE FROM undo_step WHERE id = ?", (current.id,))
    else:
        conn.execute(
            "UPDATE undo_step SET label = ? WHERE id = ?", (current.label, current.id)
        )


def _prune(conn: sqlite3.Connection, *, now: datetime) -> None:
    conn.execute(
        "DELETE FROM undo_step WHERE day != ?", (practice_day_for(now).isoformat(),)
    )


def _ensure_triggers(conn: sqlite3.Connection) -> None:
    """Make the temp table and triggers on this connection, once.

    `TEMP` and per connection, rather than in a migration, so they always
    match the columns the tables have now.
    """
    made = conn.execute(
        "SELECT 1 FROM sqlite_temp_master WHERE type = 'table' AND name = 'undo_open'"
    ).fetchone()
    if made:
        return
    script = ["CREATE TEMP TABLE undo_open (step_id INTEGER NOT NULL);"]
    for table in JOURNALED:
        columns = [row[1] for row in conn.execute(f"PRAGMA main.table_info({table})")]
        image = ", ".join(f"'{column}', OLD.{column}" for column in columns)
        record = (
            "INSERT OR IGNORE INTO undo_row (step_id, tbl, row_id, before)"
            f" SELECT step_id, '{table}', {{row}}, {{before}} FROM undo_open;"
        )
        when = "WHEN EXISTS (SELECT 1 FROM undo_open)"
        script.append(
            f"CREATE TEMP TRIGGER undo_{table}_insert AFTER INSERT ON main.{table} "
            f"{when} BEGIN {record.format(row='NEW.id', before='NULL')} END;"
        )
        for event in ("UPDATE", "DELETE"):
            body = record.format(row="OLD.id", before=f"json_object({image})")
            script.append(
                f"CREATE TEMP TRIGGER undo_{table}_{event.lower()} AFTER {event} "
                f"ON main.{table} {when} BEGIN {body} END;"
            )
    for statement in script:
        conn.execute(statement)
