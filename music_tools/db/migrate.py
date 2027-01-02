"""Numbered `.sql` migrations, gated by `PRAGMA user_version`.

Each file is `NNN_name.sql`, applied in numeric order inside its own
transaction with the version bumped in the same transaction, so a half-applied
migration cannot exist. A database newer than this code is refused rather than
touched.

A migration whose first line is `-- foreign keys: off` runs with foreign keys
off, as SQLite's own recipe for rebuilding a table asks, and is checked before
it commits: rebuilding a table another one refers to with ON DELETE CASCADE
would otherwise delete the rows that refer to it.
"""

import re
import sqlite3
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).parent / "migrations"
_NUMBERED = re.compile(r"^(\d+)_")
_KEYS_OFF = "-- foreign keys: off"


class MigrationError(RuntimeError):
    """The database cannot be migrated by this version of the code."""


def available_migrations() -> list[tuple[int, Path]]:
    """Every migration file, as (version, path), in order."""
    found = []
    for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
        match = _NUMBERED.match(path.name)
        if match is None:
            raise MigrationError(f"migration file is not numbered: {path.name}")
        found.append((int(match.group(1)), path))
    return found


def latest_version() -> int:
    """The version an up-to-date database is stamped with."""
    migrations = available_migrations()
    return migrations[-1][0] if migrations else 0


def current_version(conn: sqlite3.Connection) -> int:
    """How many migrations this database has had."""
    return conn.execute("PRAGMA user_version").fetchone()[0]


def migrate(conn: sqlite3.Connection) -> int:
    """Bring `conn` up to the newest migration; return the version it is at."""
    version = current_version(conn)
    newest = latest_version()
    if version > newest:
        raise MigrationError(f"database is at version {version}, but this code knows {newest}")
    for number, path in available_migrations():
        if number <= version:
            continue
        script = path.read_text()
        if script.startswith(_KEYS_OFF):
            _run_with_keys_off(conn, script=script, number=number, name=path.name)
        else:
            # executescript() commits any pending transaction, so the BEGIN/COMMIT
            # has to live inside the script itself rather than around it.
            conn.executescript(f"BEGIN;\n{script}\nPRAGMA user_version = {number};\nCOMMIT;")
        version = number
    return version


def _run_with_keys_off(conn: sqlite3.Connection, *, script: str, number: int, name: str) -> None:
    """The migration with foreign keys off, committed only if they all still hold."""
    conn.execute("PRAGMA foreign_keys = OFF")  # does nothing inside a transaction
    try:
        conn.executescript(f"BEGIN;\n{script}\nPRAGMA user_version = {number};")
        broken = conn.execute("PRAGMA foreign_key_check").fetchall()
        if broken:
            raise MigrationError(f"{name} leaves {len(broken)} broken references")
        conn.execute("COMMIT")
    finally:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        conn.execute("PRAGMA foreign_keys = ON")
