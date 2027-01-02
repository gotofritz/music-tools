"""The database as SQL text, so the history can live in a git repository.

`sqlite3 .dump` without needing the `sqlite3` binary, and with the same stable
line ordering, so a backup diffs row by row. `make db-dump` runs `main`.
"""

import sqlite3
import sys
from pathlib import Path

from beemo import paths
from beemo.db.connection import default_db_path, open_db
from beemo.db.migrate import migrate

DEFAULT_TO = Path("backups/practice.sql")


def dump(conn: sqlite3.Connection, path: Path) -> None:
    """Write every table and row to `path`, making its folder if needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for line in conn.iterdump():
            handle.write(line + "\n")


def main(argv: list[str]) -> None:
    """Dump the database in `BEEMO_DB`, or the default one, to `argv[0]`."""
    path = Path(argv[0]) if argv else DEFAULT_TO
    paths.carry_over()
    conn = open_db(default_db_path())
    try:
        migrate(conn)
        dump(conn, path)
    finally:
        conn.close()
    print(f"dumped to {path}")


if __name__ == "__main__":  # pragma: no cover - `make db-dump`
    main(sys.argv[1:])
