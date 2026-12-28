"""`make serve`: `python -m music_tools.web`, over the database in `MUSIC_TOOLS_DB`."""

import pytest

from music_tools.web import __main__ as web_main


@pytest.fixture
def uvicorn_run(monkeypatch):
    """Catch the app `serve` builds instead of binding a socket."""
    calls = []
    monkeypatch.setattr(
        "uvicorn.run", lambda app, **kwargs: calls.append((app, kwargs))
    )
    return calls


@pytest.fixture
def opened(monkeypatch):
    opened = []
    monkeypatch.setattr("webbrowser.open", opened.append)
    return opened


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "practice.db"
    monkeypatch.setenv("MUSIC_TOOLS_DB", str(path))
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
