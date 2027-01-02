"""Browser tests (`make e2e`): the app served for real, driven by Playwright.

One app for the whole run, over a set made for it: four four-minute tracks and
500 markers, the size at which the studio used to lag. `make test` leaves these
out (they are marked `e2e`); CI's browser job runs them.

`BEEMO_E2E_CHROMIUM` points Playwright at a Chromium of the machine's own, when
the one `playwright install` would fetch is not the one there is.
"""

import os
import socket
import subprocess
import threading
import time
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest

from beemo.db import repository as repo
from beemo.db.connection import open_db
from beemo.db.migrate import migrate
from beemo.domain import markers, media
from beemo.web.app import create_app
from beemo.web.deps import get_now

NOW = datetime(2027, 1, 2, 12, 0)
LENGTH = 240  # seconds a track
BAR = 1.8  # seconds: 133 BPM in 4/4
TRACKS = {"bass": (80, 2.2), "drums": (200, 4.4), "keys": (440, 1.1), "vocals": (660, 0.55)}


def pytest_collection_modifyitems(items):
    here = Path(__file__).parent
    for item in items:
        if here in Path(item.fspath).parents:
            item.add_marker(pytest.mark.e2e)


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    args = {**browser_type_launch_args, "args": ["--autoplay-policy=no-user-gesture-required"]}
    if os.environ.get("BEEMO_E2E_CHROMIUM"):
        args["executable_path"] = os.environ["BEEMO_E2E_CHROMIUM"]
    return args


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {**browser_context_args, "viewport": {"width": 1600, "height": 1000}}


def tone(path: Path, *, freq: int, pulse: float, length: int = LENGTH) -> None:
    """`length` seconds of a sine pulsing `pulse` times a second: a wave with a shape."""
    subprocess.run(
        [
            "ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi",
            "-i", f"sine=f={freq}:d={length}:r=22050",
            "-af", f"tremolo=f={pulse}:d=0.95", "-ac", "1", str(path),
        ],
        check=True,
    )  # fmt: skip


@pytest.fixture(scope="session")
def home(tmp_path_factory) -> Iterator[Path]:
    """The database, the render cache and the tune, with the settings pointing there."""
    root = tmp_path_factory.mktemp("beemo")
    tunes = root / "TUNES"
    tunes.mkdir()
    saved = {k: os.environ.get(k) for k in ("BEEMO_DB", "BEEMO_MEDIA_ROOTS")}
    os.environ["BEEMO_DB"] = str(root / "practice.db")
    os.environ["BEEMO_MEDIA_ROOTS"] = str(tunes)
    yield root
    for key, value in saved.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


@pytest.fixture(scope="session")
def studio_set(home) -> int:
    """A set of four tracks with a section every 16 bars, bars and three beats in each."""
    tunes = home / "TUNES"
    for name, (freq, pulse) in TRACKS.items():
        tone(tunes / f"{name}.wav", freq=freq, pulse=pulse)
    conn = open_db(home / "practice.db")
    migrate(conn)
    songs = repo.create_module(conn, name="SONGS", log_group="REPERTOIRE")
    tune = repo.create_exercise(
        conn, module_id=songs.id, name="le freak", speed="100%", target_bpm=133.0
    )
    names = list(TRACKS)
    first = media.attach(
        conn, exercise_id=tune.id, kind="file", path=str(tunes / "bass.wav"), label="bass", now=NOW
    )
    for name in names[1:]:
        media.attach(
            conn,
            exercise_id=tune.id,
            kind="file",
            path=str(tunes / f"{name}.wav"),
            label=name,
            group_id=first.group_id,
            now=NOW,
        )
    assert first.group_id is not None
    taps: list[tuple[str, int]] = []
    for n in range(125):
        at = 0.2 + n * BAR
        taps.append(("section" if n % 16 == 0 else "bar", round(at * 1000)))
        taps.extend(("beat", round((at + k * BAR / 4) * 1000)) for k in (1, 2, 3))
    markers.add_many(conn, group_id=first.group_id, taps=taps, now=NOW)
    conn.close()
    return first.group_id


@pytest.fixture(scope="session")
def slow_set(home) -> int:
    """Two 50-second tracks of a tune practised at 66% of 133 BPM: 24 bars of four beats."""
    tunes = home / "TUNES"
    conn = open_db(home / "practice.db")
    migrate(conn)
    songs = repo.create_module(conn, name="SLOW", log_group="REPERTOIRE")
    tune = repo.create_exercise(
        conn, module_id=songs.id, name="good times", speed="66%", target_bpm=133.0
    )
    group = None
    for name, (freq, pulse) in list(TRACKS.items())[:2]:
        path = tunes / f"slow-{name}.wav"
        tone(path, freq=freq, pulse=pulse, length=50)
        source = media.attach(
            conn, exercise_id=tune.id, kind="file", path=str(path), label=name,
            group_id=group, now=NOW,
        )  # fmt: skip
        group = source.group_id
    assert group is not None
    taps: list[tuple[str, int]] = []
    for n in range(24):
        at = n * 2.0
        taps.append(("bar", round(at * 1000)))
        taps.extend(("beat", round((at + k * 0.5) * 1000)) for k in (1, 2, 3))
    markers.add_many(conn, group_id=group, taps=taps, now=NOW)
    conn.close()
    return group


@pytest.fixture(scope="session")
def base_url(home, studio_set, slow_set) -> Iterator[str]:
    """The app, served on a free port of 127.0.0.1 for the whole run."""
    import uvicorn

    app = create_app(home / "practice.db")
    app.dependency_overrides[get_now] = lambda: NOW
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)
