"""A track set's loops in the studio: made, merged and deleted.

Every write answers with the loops list (`_loops_list.html`). The list asks for
itself again whenever the markers change (`markers-changed`, from markers.js),
since a loop's name and times are its markers'.
"""

import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime

from fastapi import APIRouter, Depends, Form, HTTPException
from fastapi.responses import HTMLResponse

from music_tools.db import repository as repo
from music_tools.domain import loops
from music_tools.web import views
from music_tools.web.deps import get_conn, get_now, render

router = APIRouter()

#: What a form sends for the set's ends, which are not markers.
ENDS = {"START": None, "END": None}


@router.get("/studio/{group_id}/loops", response_class=HTMLResponse)
def loops_list(
    group_id: int, conn: sqlite3.Connection = Depends(get_conn)
) -> HTMLResponse:
    with _reporting():
        return _list(conn, group_id)


@router.post("/studio/{group_id}/loops", response_class=HTMLResponse)
def add_loop(
    group_id: int,
    start: str = Form(""),
    end: str = Form(""),
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    """A loop between two markers, from the loop tool or a saved selection."""
    with _reporting():
        if repo.get_media_group(conn, group_id) is None:
            raise loops.UnknownLoop(group_id)
        loops.create(conn, group_id=group_id, start=_end(start), end=_end(end), now=now)
        return _list(conn, group_id)


@router.post("/studio/{group_id}/loops/span", response_class=HTMLResponse)
def add_span(
    group_id: int,
    start_ms: int = Form(...),
    end_ms: int = Form(...),
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    """A selection saved as a loop: its free ends become off beats, so the
    markers list rides along out of band."""
    with _reporting():
        loops.create_from_span(
            conn, group_id=group_id, start_ms=start_ms, end_ms=end_ms, now=now
        )
    return HTMLResponse(
        _html(conn, group_id)
        + render(
            "_markers_list.html",
            oob=True,
            **views.markers_list(conn, group_id=group_id),
        )
    )


@router.post("/studio/{group_id}/loops/run", response_class=HTMLResponse)
def add_loops(
    group_id: int,
    id: list[int] = Form([]),  # noqa: A002 - the form field's name
    start: bool = Form(False),
    end: bool = Form(False),
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    """A loop for each adjacent pair of the markers selected in the markers list,
    START and END among them."""
    with _reporting():
        loops.create_run(
            conn, group_id=group_id, marker_ids=id, start=start, end=end, now=now
        )
        return _list(conn, group_id)


@router.post("/studio/{group_id}/loops/merge", response_class=HTMLResponse)
def merge_loops(
    group_id: int,
    id: list[int] = Form([]),  # noqa: A002 - the form field's name
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    with _reporting():
        loops.merge(conn, group_id=group_id, loop_ids=id, now=now)
        return _list(conn, group_id)


@router.post("/studio/{group_id}/loops/delete", response_class=HTMLResponse)
def delete_loops(
    group_id: int,
    id: list[int] = Form([]),  # noqa: A002 - the form field's name
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    with _reporting():
        loops.delete_many(conn, group_id=group_id, loop_ids=id, now=now)
        return _list(conn, group_id)


def _end(given: str) -> int | None:
    """A marker's id, or START or END; anything else is no marker."""
    if given in ENDS:
        return ENDS[given]
    try:
        return int(given)
    except ValueError:
        raise loops.BadLoop("a loop runs between two markers") from None


def _list(conn: sqlite3.Connection, group_id: int) -> HTMLResponse:
    return HTMLResponse(_html(conn, group_id))


def _html(conn: sqlite3.Connection, group_id: int) -> str:
    if repo.get_media_group(conn, group_id) is None:
        raise loops.UnknownLoop(group_id)
    return render(
        "_loops_list.html",
        group_id=group_id,
        loops=loops.for_group(conn, group_id=group_id),
    )


@contextmanager
def _reporting() -> Generator[None]:
    """A loop that cannot be made as asked: 400, with why; no such set: 404."""
    try:
        yield
    except loops.BadLoop as wrong:
        raise HTTPException(status_code=400, detail=str(wrong)) from None
    except loops.UnknownLoop:
        raise HTTPException(status_code=404, detail="no such track set") from None
