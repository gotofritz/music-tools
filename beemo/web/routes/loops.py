"""A track set's loops in the studio: made, merged and deleted.

Every write answers with the loops list (`_loops_list.html`), or, asked for
data, with the set's state. The list asks for
itself again whenever the markers change (`markers-changed`, from markers.js),
since a loop's name and times are its markers'.
"""

import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, Response

from beemo.db import repository as repo
from beemo.domain import loops
from beemo.web import views
from beemo.web.deps import Conn, Now, render, studio_data, wants_data

router = APIRouter()

#: What a form sends for the set's ends, which are not markers.
ENDS = {"START": None, "END": None}


@router.get("/studio/{group_id}/loops", response_class=HTMLResponse)
def loops_list(group_id: int, conn: Conn) -> HTMLResponse:
    """The list on its own, for when the markers have changed."""
    with _reporting():
        return _list(conn, group_id)


@router.post("/studio/{group_id}/loops")
def add_loop(
    *,
    request: Request,
    group_id: int,
    start: Annotated[str, Form()] = "",
    end: Annotated[str, Form()] = "",
    conn: Conn,
    now: Now,
) -> Response:
    """A loop between two markers, from the loop tool or a saved selection."""
    with _reporting():
        if repo.get_media_group(conn, group_id) is None:
            raise loops.UnknownLoopError(group_id)
        loops.create(conn, group_id=group_id, start=_end(start), end=_end(end), now=now)
        return _answer(request, conn, group_id)


@router.post("/studio/{group_id}/loops/span")
def add_span(
    request: Request,
    group_id: int,
    start_ms: Annotated[int, Form()],
    end_ms: Annotated[int, Form()],
    conn: Conn,
    now: Now,
) -> Response:
    """A selection saved as a loop.

    Its free ends become cues, so the markers list rides along out of band.
    """
    with _reporting():
        loops.create_from_span(conn, group_id=group_id, start_ms=start_ms, end_ms=end_ms, now=now)
    if wants_data(request):
        return studio_data(conn, group_id)
    return HTMLResponse(
        _html(conn, group_id)
        + render(
            "_markers_list.html",
            oob=True,
            **views.markers_list(conn, group_id=group_id),
        )
    )


@router.post("/studio/{group_id}/loops/run")
def add_loops(
    *,
    request: Request,
    group_id: int,
    id: Annotated[list[int], Form(default_factory=list)],  # noqa: A002 - the form field's name
    start: Annotated[bool, Form()] = False,
    end: Annotated[bool, Form()] = False,
    conn: Conn,
    now: Now,
) -> Response:
    """A loop for each adjacent pair of the markers selected in the markers list.

    START and END can be among them.
    """
    with _reporting():
        loops.create_run(conn, group_id=group_id, marker_ids=id, start=start, end=end, now=now)
        return _answer(request, conn, group_id)


@router.post("/studio/{group_id}/loops/merge")
def merge_loops(
    request: Request,
    group_id: int,
    id: Annotated[list[int], Form(default_factory=list)],  # noqa: A002 - the form field's name
    conn: Conn,
    now: Now,
) -> Response:
    """The selected loops made into one."""
    with _reporting():
        loops.merge(conn, group_id=group_id, loop_ids=id, now=now)
        return _answer(request, conn, group_id)


@router.post("/studio/{group_id}/loops/delete")
def delete_loops(
    request: Request,
    group_id: int,
    id: Annotated[list[int], Form(default_factory=list)],  # noqa: A002 - the form field's name
    conn: Conn,
    now: Now,
) -> Response:
    """The selected loops deleted, together."""
    with _reporting():
        loops.delete_many(conn, group_id=group_id, loop_ids=id, now=now)
        return _answer(request, conn, group_id)


def _end(given: str) -> int | None:
    """A marker's id, or START or END; anything else is no marker."""
    if given in ENDS:
        return ENDS[given]
    try:
        return int(given)
    except ValueError:
        raise loops.BadLoopError("a loop runs between two markers") from None


def _list(conn: sqlite3.Connection, group_id: int) -> HTMLResponse:
    return HTMLResponse(_html(conn, group_id))


def _answer(request: Request, conn: sqlite3.Connection, group_id: int) -> Response:
    """The set's state for the studio that asked for data; else the loops list."""
    if wants_data(request):
        if repo.get_media_group(conn, group_id) is None:
            raise loops.UnknownLoopError(group_id)
        return studio_data(conn, group_id)
    return _list(conn, group_id)


def _html(conn: sqlite3.Connection, group_id: int) -> str:
    if repo.get_media_group(conn, group_id) is None:
        raise loops.UnknownLoopError(group_id)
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
    except loops.BadLoopError as wrong:
        raise HTTPException(status_code=400, detail=str(wrong)) from None
    except loops.UnknownLoopError:
        raise HTTPException(status_code=404, detail="no such track set") from None
