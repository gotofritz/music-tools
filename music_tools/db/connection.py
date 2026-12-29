"""Opening the practice database, and the one transaction helper.

`sqlite3` from the standard library, no ORM. Two pragmas matter: foreign keys
are off by default in SQLite, which would silently void every `REFERENCES` in
the schema, and WAL keeps a reader (the web app, later) out of the writer's
way.
"""

import os
import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

#: Overridable with `MUSIC_TOOLS_DB`.
DEFAULT_DB_PATH = Path.home() / ".local/share/music-tools/practice.db"


def default_db_path() -> Path:
    """Where the database lives unless `MUSIC_TOOLS_DB` says otherwise."""
    override = os.environ.get("MUSIC_TOOLS_DB")
    return Path(override) if override else DEFAULT_DB_PATH


def open_db(path: str | Path, *, check_same_thread: bool = True) -> sqlite3.Connection:
    """Open (creating if needed) a practice database with the pragmas set.

    `check_same_thread=False` is for the web app, whose request handlers are
    run on a thread pool: a connection is opened and closed within one
    request, but not necessarily on the thread that opened it. Nothing shares
    a connection across requests, which is the thing the check is guarding
    against.
    """
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(
        path, isolation_level=None, check_same_thread=check_same_thread
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection) -> Generator[sqlite3.Connection]:
    """Run a block as one transaction, rolling back if it raises.

    Nested inside another it is a savepoint, so an undo step can hold a
    domain write that opens its own: only the outermost one commits.
    """
    if conn.in_transaction:
        conn.execute("SAVEPOINT nested")
        try:
            yield conn
        except Exception:
            conn.execute("ROLLBACK TO nested")
            conn.execute("RELEASE nested")
            raise
        conn.execute("RELEASE nested")
        return
    conn.execute("BEGIN")
    try:
        yield conn
    except Exception:
        conn.rollback()
        raise
    conn.commit()
