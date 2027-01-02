"""Shared fixtures.

The practice-app fixtures: an in-memory database, and the seeded
`random.Random` that every scheduling call takes, because nothing in
`domain/` is allowed to reach for the module-level `random`.
"""

import json
import random
import sys
from datetime import date, datetime, time
from typing import override

import pytest
from fastapi.testclient import TestClient
from pydub import AudioSegment
from pydub.generators import Sine

from beemo.db import repository
from beemo.db.connection import open_db
from beemo.db.migrate import migrate
from beemo.domain import drills, markers, media
from beemo.web.app import create_app
from beemo.web.deps import get_now


@pytest.fixture
def memory_db():
    """A connection with the pragmas set, but no schema."""
    conn = open_db(":memory:")
    yield conn
    conn.close()


@pytest.fixture
def db(memory_db):
    """A migrated, empty practice database."""
    migrate(memory_db)
    return memory_db


@pytest.fixture
def rng():
    """The seeded rng every scheduling call takes; never the global one."""
    return random.Random(20260715)


class SteadyRandom(random.Random):
    """A `random.Random` with the randomness dialled out.

    The scheduler takes an rng rather than reaching for the module-level one,
    which is what makes an exact date assertable. Every draw returns the value
    it was built with.
    """

    def __init__(self, *, uniform_value: float = 0.0, randint_value: int = 0):
        super().__init__(0)
        self.uniform_value = uniform_value
        self.randint_value = randint_value

    @override
    def uniform(self, a: float, b: float) -> float:
        return self.uniform_value

    @override
    def randint(self, a: int, b: int) -> int:
        return self.randint_value


@pytest.fixture
def steady_rng():
    """No jitter at all: the interval comes out of the table unchanged."""
    return SteadyRandom()


@pytest.fixture
def jittery_rng():
    """Jitter pinned to its positive extreme, for the order-of-operations test."""
    return SteadyRandom(uniform_value=1.0, randint_value=2)


@pytest.fixture
def sample_day(db):
    """A day block copied out of the spreadsheet, as entries.

    The subtotals the spreadsheet's own formulas produced for it are 00:19,
    00:34 and 00:53, which is what the port reproduces. The sheet itself is
    gone; these four rows are the record of what it did.
    """
    day = repository.create_day(db, day=date(2026, 7, 5))
    block = [
        ("22:27", "22:34", "TECHNIQUE", "019 Tempo Builder"),
        ("22:34", "22:46", "TECHNIQUE", "Page 3 The Slap Bass Program"),
        ("22:46", "23:03", "REPERTOIRE", "le freak"),
        ("23:03", "23:20", "REPERTOIRE", "love me jeje"),
    ]
    for started, ended, log_group, description in block:
        entry = repository.create_entry(
            db,
            day_id=day.id,
            started_at=datetime.combine(day.day, time.fromisoformat(started)),
            description=description,
            log_group=log_group,
        )
        repository.close_entry(
            db,
            entry.id,
            ended_at=datetime.combine(day.day, time.fromisoformat(ended)),
            description=description,
            log_group=log_group,
        )
    return day


def journaled_rows(conn) -> dict[str, list[tuple]]:
    """Every row of every table the undo journal covers, to compare whole states."""
    from beemo.domain.undo import JOURNALED

    return {
        table: [tuple(row) for row in conn.execute(f"SELECT * FROM {table} ORDER BY id")]
        for table in JOURNALED
    }


# --- a tune with stems and a drill, for the drill and studio pages -----------------

DRILL_NOW = datetime(2026, 12, 27, 1, 0)


@pytest.fixture
def bar_markers(conn):
    """Mark bars on a set: a bar at each time given, in seconds, four beats in each."""

    def mark(group_id: int, *bars: float) -> None:
        taps = []
        for at in bars:
            taps.append(("bar", round(at * 1000)))
            taps.extend(("beat", round((at + beat * 0.25) * 1000)) for beat in (1, 2, 3))
        markers.add_many(conn, group_id=group_id, taps=taps, now=DRILL_NOW)

    return mark


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "practice.db"
    conn = open_db(path)
    migrate(conn)
    conn.close()
    return path


@pytest.fixture
def conn(db_path):
    conn = open_db(db_path)
    yield conn
    conn.close()


@pytest.fixture
def cache_home(tmp_path, monkeypatch):
    """The render cache lives beside the database: keep it in tmp_path."""
    monkeypatch.setenv("BEEMO_DB", str(tmp_path / "practice.db"))


@pytest.fixture
def client(db_path):
    app = create_app(db_path)
    app.dependency_overrides[get_now] = lambda: DRILL_NOW
    return TestClient(app)


@pytest.fixture
def roots(tmp_path, monkeypatch):
    root = tmp_path / "TUNES"
    (root / "le freak").mkdir(parents=True)
    monkeypatch.setenv("BEEMO_MEDIA_ROOTS", str(root))
    return root


@pytest.fixture
def le_freak(conn):
    songs = repository.create_module(conn, name="SONGS", log_group="REPERTOIRE")
    return repository.create_exercise(
        conn, module_id=songs.id, name="le freak", speed="66%", target_bpm=133.0
    )


@pytest.fixture
def stems(conn, le_freak, roots):
    """Bass and drums, four seconds each: a group of two."""
    folder = roots / "le freak"
    tone = Sine(220).to_audio_segment(duration=4000).apply_gain(-6)
    tone.export(folder / "bass.wav", format="wav")
    AudioSegment.silent(duration=4000).export(folder / "drums.wav", format="wav")
    bass = media.attach(
        conn,
        exercise_id=le_freak.id,
        kind="file",
        path=str(folder / "bass.wav"),
        label="bass",
        now=DRILL_NOW,
    )
    media.attach(
        conn,
        exercise_id=le_freak.id,
        kind="file",
        path=str(folder / "drums.wav"),
        group_id=bass.group_id,
        now=DRILL_NOW,
    )
    assert bass.group_id is not None
    return bass.group_id


@pytest.fixture
def drill(conn, stems, bar_markers):
    """A drill on the stems, which are marked with four one-second bars."""
    bar_markers(stems, 0.0, 1.0, 2.0, 3.0)
    return drills.create(conn, group_id=stems, name="verse", now=DRILL_NOW)


class FakeDetector:
    """A beat-this stand-in in a folder of its own: it prints `answer`, as JSON.

    `runs` counts the times it was started, and `fail` makes it exit 1 with a
    message on stderr, as the real one does when it cannot read a file.
    """

    def __init__(self, home):
        self.home = home
        binary = home / "target" / "release" / "beat-this"
        binary.parent.mkdir(parents=True)
        (home / "models").mkdir()
        for model in ("beat_this.onnx", "mel_spectrogram.onnx"):
            (home / "models" / model).write_bytes(b"model")
        binary.write_text(
            f"#!{sys.executable}\n"
            "import pathlib, sys\n"
            "home = pathlib.Path(__file__).resolve().parents[2]\n"
            "with (home / 'runs').open('a') as runs: runs.write('x')\n"
            "if (home / 'fail').exists():\n"
            "    sys.stderr.write('error: cannot decode the file\\n'); sys.exit(1)\n"
            "print('Processing...')\n"
            "print((home / 'answer.json').read_text())\n"
        )
        binary.chmod(0o755)
        self.answer = {"beats": [0.5, 1.0, 1.5, 2.0, 2.5, 3.0], "downbeats": [1.0, 3.0]}

    @property
    def answer(self) -> dict:
        return json.loads((self.home / "answer.json").read_text())

    @answer.setter
    def answer(self, value: dict) -> None:
        (self.home / "answer.json").write_text(json.dumps(value))

    @property
    def runs(self) -> int:
        path = self.home / "runs"
        return len(path.read_text()) if path.exists() else 0

    def fail(self) -> None:
        (self.home / "fail").write_text("")


@pytest.fixture
def detector(tmp_path, monkeypatch):
    """beat-this installed, as far as the app can tell: a fake one."""
    home = tmp_path / "beat-this"
    home.mkdir()
    monkeypatch.setenv("BEEMO_BEAT_THIS", str(home))
    return FakeDetector(home)


@pytest.fixture
def home(tmp_path, monkeypatch):
    """A home folder of the test's own, with no settings in the environment."""
    monkeypatch.setenv("HOME", str(tmp_path))
    for name in ("DB", "MEDIA_ROOTS", "BEAT_THIS"):
        monkeypatch.delenv(f"BEEMO_{name}", raising=False)
        monkeypatch.delenv(f"MUSIC_TOOLS_{name}", raising=False)
    return tmp_path
