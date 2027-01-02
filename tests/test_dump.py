"""`make db-dump`: the database as SQL text, so the history can live in git."""

from datetime import datetime

from beemo.db import dump
from beemo.db.connection import open_db
from beemo.db.migrate import migrate
from beemo.domain import catalogue


# @openspec practice-database#dumped
def test_dump_writes_the_tables_and_the_rows(tmp_path):
    conn = open_db(tmp_path / "practice.db")
    migrate(conn)
    catalogue.add_module(
        conn, name="SONGS", log_group="REPERTOIRE", now=datetime(2026, 7, 5, 22, 0)
    )
    out = tmp_path / "backups" / "practice.sql"

    dump.dump(conn, out)
    conn.close()

    text = out.read_text()
    assert "CREATE TABLE module" in text
    assert "'SONGS'" in text


# @openspec practice-database#dumped
def test_main_dumps_the_database_in_beemo_db(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("BEEMO_DB", str(tmp_path / "practice.db"))
    out = tmp_path / "out.sql"

    dump.main([str(out)])

    assert "CREATE TABLE module" in out.read_text()
    assert f"dumped to {out}" in capsys.readouterr().out


def test_main_defaults_to_the_backups_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("BEEMO_DB", str(tmp_path / "practice.db"))
    monkeypatch.chdir(tmp_path)

    dump.main([])

    assert (tmp_path / "backups" / "practice.sql").exists()


def test_main_carries_the_old_data_folder_over_first(home, tmp_path):
    old = home / ".local/share/music-tools"
    old.mkdir(parents=True)

    dump.main([str(tmp_path / "out.sql")])

    assert old.is_symlink()
    assert (home / ".local/share/beemo/practice.db").exists()
