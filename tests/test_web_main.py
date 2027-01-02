"""`make serve`: `python -m beemo.web`, over the database in `BEEMO_DB`."""

import os
import time

import pytest

from beemo.domain import render
from beemo.web import __main__ as web_main


@pytest.fixture
def uvicorn_run(monkeypatch):
    """Catch the app `serve` builds instead of binding a socket."""
    calls = []
    monkeypatch.setattr("uvicorn.run", lambda app, **kwargs: calls.append((app, kwargs)))
    return calls


@pytest.fixture
def opened(monkeypatch):
    opened = []
    monkeypatch.setattr("webbrowser.open", opened.append)
    return opened


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "practice.db"
    monkeypatch.setenv("BEEMO_DB", str(path))
    monkeypatch.delenv("PORT", raising=False)
    monkeypatch.delenv("BROWSER", raising=False)
    return path


# @openspec browser-app#served
def test_main_serves_the_database_on_the_loopback(db, uvicorn_run, opened, capsys):
    web_main.main({"BROWSER": "no"})

    app, kwargs = uvicorn_run[0]
    assert app.state.db_path == db
    assert (kwargs["host"], kwargs["port"]) == ("127.0.0.1", 8567)
    assert opened == []
    out = capsys.readouterr().out
    assert str(db) in out
    assert "http://127.0.0.1:8567/" in out


# @openspec browser-app#served
def test_main_opens_a_browser_unless_told_not_to(db, uvicorn_run, opened):
    web_main.main({"PORT": "9001"})

    assert opened == ["http://127.0.0.1:9001/"]
    assert uvicorn_run[0][1]["port"] == 9001


# @openspec browser-app#requests-logged
def test_main_logs_every_request(db, uvicorn_run, opened):
    """At `warning` uvicorn drops the access log, so a save left no trace."""
    web_main.main({"BROWSER": "no"})

    assert uvicorn_run[0][1]["log_level"] == "info"


def _aged(path, *, size, age):
    """A cache file of `size` bytes, last used `age` seconds ago."""
    path.write_bytes(b"x" * size)
    os.utime(path, (time.time() - age, time.time() - age))
    return path


# @openspec playback#over-the-limit
def test_main_trims_the_cache_before_serving_oldest_first(db, uvicorn_run, opened, monkeypatch):
    cache = db.parent / "cache"
    cache.mkdir()
    oldest = _aged(cache / "oldest.wav", size=10, age=300)
    older = _aged(cache / "older.wav", size=10, age=200)
    newest = _aged(cache / "newest.wav", size=10, age=100)
    monkeypatch.setattr(render, "MAX_CACHE_BYTES", 15)

    web_main.main({"BROWSER": "no"})

    assert (oldest.exists(), older.exists(), newest.exists()) == (False, False, True)
    assert uvicorn_run


# @openspec playback#under-the-limit
def test_main_leaves_a_cache_under_the_limit_alone(db, uvicorn_run, opened):
    cache = db.parent / "cache"
    cache.mkdir()
    kept = _aged(cache / "kept.wav", size=10, age=100)

    web_main.main({"BROWSER": "no"})

    assert kept.exists()


def test_the_cache_limit_is_one_gigabyte():
    assert render.MAX_CACHE_BYTES == 1024**3


# @openspec practice-database#existing-install
def test_main_carries_the_old_data_folder_over_first(home, uvicorn_run, opened, capsys):
    old = home / ".local/share/music-tools"
    old.mkdir(parents=True)

    web_main.main({"BROWSER": "no"})

    new = home / ".local/share/beemo"
    assert old.is_symlink()
    assert uvicorn_run[0][0].state.db_path == new / "practice.db"
    assert str(new / "practice.db") in capsys.readouterr().out
