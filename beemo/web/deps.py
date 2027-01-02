"""Per-request wiring: the connection, the clock, the rng, the templates.

The clock and the rng are dependencies rather than calls to `datetime.now()`
and the global `random`: a test pins them with `app.dependency_overrides` and
asserts exact dates. This module is the only place either is made.

The connection is opened per request and closed after it. SQLite in WAL mode
is happy with that, and it keeps the app free of any long-lived global state —
`create_app` takes a path, not a connection.
"""

import random
import re
import sqlite3
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any, NamedTuple
from urllib.parse import urlsplit

from fastapi import Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from jinja2 import Environment, FileSystemLoader, select_autoescape

from beemo.db.connection import open_db
from beemo.domain.marker_names import time_text
from beemo.domain.media import MAX_OFFSET_MS, media_roots
from beemo.domain.models import DaySummary, Exercise, PracticeEntry
from beemo.domain.session import (
    entry_duration,
    format_due,
    format_duration,
    format_when,
)
from beemo.domain.tempo import format_tempo, parse_tempo
from beemo.web import views

TEMPLATES = Path(__file__).parent / "templates"
STATIC = Path(__file__).parent / "static"


def get_conn(request: Request) -> Iterator[sqlite3.Connection]:
    """One connection per request, closed when it finishes."""
    conn = open_db(request.app.state.db_path, check_same_thread=False)
    try:
        yield conn
    finally:
        conn.close()


def get_now() -> datetime:
    """The clock. Overridden in tests; the only caller of `datetime.now()`."""
    return datetime.now()  # noqa: DTZ005 - a practice day is the player's local one


def get_rng() -> random.Random:
    """The rng the scheduler jitters with. Overridden in tests."""
    return random.Random()


#: What a route asks for by its type: a parameter `conn: Conn` is all it takes.
Conn = Annotated[sqlite3.Connection, Depends(get_conn)]
Now = Annotated[datetime, Depends(get_now)]
Rng = Annotated[random.Random, Depends(get_rng)]


def tempo_text(exercise: Exercise) -> str:
    """`88 BPM (66%)` when the row has a target, the raw text when it does not."""
    return format_tempo(parse_tempo(exercise.speed or "", target_bpm=exercise.target_bpm))


def exercise_ratio(exercise: Exercise | None) -> float | None:
    """What the speed slider starts at: the row's ratio, or `None` without one."""
    if exercise is None:
        return None
    return parse_tempo(exercise.speed or "", target_bpm=exercise.target_bpm).ratio


def duration_text(entry: PracticeEntry, now: datetime | None) -> str:
    """How long an entry has lasted; a running one counts up to `now`."""
    return format_duration(entry_duration(entry, now=now))


def elapsed_text(entry: PracticeEntry, now: datetime | None) -> str:
    """The running card's clock: 12:00, or 1:02:05 past the hour."""
    hours, rest = divmod(entry_duration(entry, now=now), 3600)
    minutes, seconds = divmod(rest, 60)
    return f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes:02}:{seconds:02}"


def file_name(path: str | None) -> str:
    """What to call a track when nobody labelled it: the file's own name."""
    return Path(path).name if path else ""


class GroupCell(NamedTuple):
    """One log group on a day's heading: its time, bar and palette slot."""

    name: str
    seconds: int
    percent: float
    colour: int


def group_cells(summary: DaySummary, order: list[str], scale: int = 0) -> list[GroupCell]:
    """Every log group as a cell of the day, whether or not it has time.

    `order` is the groups the live modules define, in tab order, and gives each
    its palette slot, so a group keeps its colour from day to day. A group the
    day itself used that no live module has any more (an archived module's, a
    renamed one) follows them. The bar is the group's share of the day's total.
    """
    seconds = {total.log_group: total.seconds for total in summary.groups}
    names = order + [name for name in seconds if name not in order]
    return [
        GroupCell(
            name=name,
            seconds=seconds.get(name, 0),
            percent=100 * seconds.get(name, 0) / scale if scale else 0,
            colour=index,
        )
        for index, name in enumerate(names)
    ]


#: What a file system refuses in a name: made hyphens in a download's.
_REFUSED = re.compile(r'[/\\:*?"<>|\x00-\x1f\x7f]')


def download_name(name: str) -> str:
    """The drill's name as a wav's file name, safe for any file system."""
    safe = _REFUSED.sub("-", name).strip(" .-")
    return f"{safe or 'drill'}.wav"


def _environment() -> Environment:
    env = Environment(
        loader=FileSystemLoader(TEMPLATES),
        autoescape=select_autoescape(("html",)),
        trim_blocks=True,
        lstrip_blocks=True,
        # Read once, with the code that answers them. Jinja's default is to
        # re-read a changed file, which sounds harmless and is not: a running
        # server that has pulled a new checkout picks up the new markup while
        # still running the old routes, and a fragment swapped into a target
        # the old route knows nothing about takes the page apart. Restarting
        # is what a change costs, exactly as it does for the Python.
        auto_reload=False,
    )
    helpers: dict[str, Any] = {
        "format_due": format_due,
        "format_duration": format_duration,
        "format_when": format_when,
        "tempo_text": tempo_text,
        "exercise_ratio": exercise_ratio,
        "duration_text": duration_text,
        "elapsed_text": elapsed_text,
        "file_name": file_name,
        "download_name": download_name,
        "group_cells": group_cells,
        "media_roots": media_roots,
        "max_offset_ms": MAX_OFFSET_MS,
        "time_text": time_text,
    }
    env.globals.update(helpers)
    return env


#: One environment for the process: templates are read-only files.
env = _environment()


def render(template: str, /, **context: object) -> str:
    """A fragment, or a whole page — the difference is only which template."""
    return env.get_template(template).render(**context)


def is_htmx(request: Request) -> bool:
    """Whether HTMX sent this, as opposed to a plain browser form."""
    return request.headers.get("HX-Request") == "true"


def wants_data(request: Request) -> bool:
    """Whether the studio asked for data (`Accept: application/json`), not HTML."""
    return "application/json" in request.headers.get("accept", "")


def studio_data(conn: sqlite3.Connection, group_id: int) -> JSONResponse:
    """A studio write's answer when asked for data: the set's whole state."""
    return JSONResponse(views.studio_state(conn, group_id=group_id).model_dump())


def fragment_or_redirect(request: Request, html: str) -> Response:
    """Answer HTMX with markup, and a JavaScript-less form with a redirect.

    Every action is a real `<form>` with a real `action`, so a broken or
    disabled `htmx.min.js` degrades to a page reload rather than a dead page.
    """
    if is_htmx(request):
        return HTMLResponse(html)
    return RedirectResponse(_back(request), status_code=303)


def _back(request: Request) -> str:
    """Where a non-HTMX form came from, as long as it came from us."""
    referer = request.headers.get("referer")
    if not referer:
        return "/"
    parts = urlsplit(referer)
    if parts.netloc and parts.netloc != request.url.netloc:
        return "/"
    return parts.path + (f"?{parts.query}" if parts.query else "") or "/"
