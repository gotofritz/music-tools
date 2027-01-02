"""The app's name on disk: its settings and its data folder, and the old ones."""

from pathlib import Path

from beemo import paths


def test_setting_reads_the_new_name(home, monkeypatch):
    monkeypatch.setenv("BEEMO_DB", "/new.db")

    assert paths.setting("BEEMO_DB") == "/new.db"


def test_setting_falls_back_to_the_old_name(home, monkeypatch):
    monkeypatch.setenv("MUSIC_TOOLS_DB", "/old.db")

    assert paths.setting("BEEMO_DB") == "/old.db"


def test_setting_new_name_wins_over_the_old(home, monkeypatch):
    monkeypatch.setenv("BEEMO_DB", "/new.db")
    monkeypatch.setenv("MUSIC_TOOLS_DB", "/old.db")

    assert paths.setting("BEEMO_DB") == "/new.db"


def test_setting_empty_or_unset_is_none(home, monkeypatch):
    monkeypatch.setenv("BEEMO_DB", "")

    assert paths.setting("BEEMO_DB") is None


def test_data_dir_is_under_local_share(home):
    assert paths.data_dir() == home / ".local" / "share" / "beemo"


# @openspec practice-database#existing-install
def test_carry_over_moves_the_old_folder_and_links_it(home):
    old = home / ".local" / "share" / "music-tools"
    old.mkdir(parents=True)
    (old / "practice.db").write_bytes(b"history")

    assert paths.carry_over()

    new = paths.data_dir()
    assert (new / "practice.db").read_bytes() == b"history"
    assert old.is_symlink()
    assert old.resolve() == new.resolve()


# @openspec practice-database#stored-paths-still-found
def test_carry_over_keeps_a_stored_path_under_the_old_folder(home):
    old = home / ".local" / "share" / "music-tools"
    (old / "tunes").mkdir(parents=True)
    (old / "tunes" / "a.wav").write_bytes(b"RIFF")
    stored = str(old / "tunes" / "a.wav")

    paths.carry_over()

    assert Path(stored).read_bytes() == b"RIFF"
    assert Path(stored).resolve().is_relative_to(paths.data_dir().resolve())


# @openspec practice-database#both-folders
def test_carry_over_with_both_folders_touches_neither(home):
    old = home / ".local" / "share" / "music-tools"
    old.mkdir(parents=True)
    (old / "practice.db").write_bytes(b"old")
    paths.data_dir().mkdir()
    (paths.data_dir() / "practice.db").write_bytes(b"new")

    assert not paths.carry_over()

    assert not old.is_symlink()
    assert (old / "practice.db").read_bytes() == b"old"
    assert (paths.data_dir() / "practice.db").read_bytes() == b"new"


def test_carry_over_twice_does_nothing_the_second_time(home):
    (home / ".local" / "share" / "music-tools").mkdir(parents=True)
    paths.carry_over()

    assert not paths.carry_over()


# @openspec practice-database#fresh-install
def test_carry_over_on_a_fresh_install_moves_nothing(home):
    assert not paths.carry_over()

    assert not (home / ".local" / "share" / "music-tools").exists()
    assert not paths.data_dir().exists()
