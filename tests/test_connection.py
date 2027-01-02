"""Where the practice database is."""

from beemo.db import connection


def test_default_db_path_is_in_the_data_folder(home):
    assert connection.default_db_path() == home / ".local/share/beemo/practice.db"


# @openspec practice-database#old-setting
def test_default_db_path_reads_the_old_setting(home, monkeypatch):
    monkeypatch.setenv("MUSIC_TOOLS_DB", str(home / "old.db"))

    assert connection.default_db_path() == home / "old.db"


# @openspec practice-database#new-setting-wins
def test_default_db_path_new_setting_wins(home, monkeypatch):
    monkeypatch.setenv("MUSIC_TOOLS_DB", str(home / "old.db"))
    monkeypatch.setenv("BEEMO_DB", str(home / "new.db"))

    assert connection.default_db_path() == home / "new.db"
