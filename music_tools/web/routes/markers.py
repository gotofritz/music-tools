"""A track set's markers in the studio: placed, tapped, edited, nudged, deleted.

Every write answers with the markers list (`_markers_list.html`), which is also
what the canvas draws from: `mixer.js` reads the rows' data attributes after
each swap, so the lanes never show a marker the database does not have.
"""

import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from typing import Annotated

from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import HTMLResponse

from music_tools.db import repository as repo
from music_tools.domain import markers
from music_tools.domain.marker_names import parse_time
from music_tools.web import views
from music_tools.web.deps import Conn, Now, render

router = APIRouter()


@router.post("/studio/{group_id}/markers", response_class=HTMLResponse)
def add_markers(
    group_id: int,
    kind: Annotated[list[str], Form()],
    at_ms: Annotated[list[int], Form()],
    conn: Conn,
    now: Now,
) -> HTMLResponse:
    """One marker placed by a click, or a batch of taps, as one step."""
    _group(conn, group_id)
    if len(kind) != len(at_ms):
        raise HTTPException(status_code=400, detail="each marker needs a kind and a time")
    with _reporting():
        markers.add_many(conn, group_id=group_id, taps=list(zip(kind, at_ms, strict=True)), now=now)
    return _list(conn, group_id)


@router.patch("/markers/{marker_id}", response_class=HTMLResponse)
def edit_marker(
    *,
    marker_id: int,
    name: Annotated[str | None, Form()] = None,
    time: Annotated[str | None, Form()] = None,
    at_ms: Annotated[int | None, Form()] = None,
    conn: Conn,
    now: Now,
) -> HTMLResponse:
    """A box in the list (the name, or the time as typed), or a drag (`at_ms`)."""
    marker = repo.get_marker(conn, marker_id)
    if marker is None:
        raise HTTPException(status_code=404, detail="no marker with that id")
    with _reporting():
        if name is not None:
            markers.rename(conn, marker_id=marker_id, name=name, now=now)
        elif time is not None:
            markers.move(conn, marker_id=marker_id, at_ms=parse_time(time), now=now)
        elif at_ms is not None:
            markers.move(conn, marker_id=marker_id, at_ms=at_ms, now=now)
        else:
            raise ValueError("nothing to change: send a name or a time")
    return _list(conn, marker.group_id)


@router.post("/studio/{group_id}/markers/nudge", response_class=HTMLResponse)
def nudge_markers(
    group_id: int,
    id: Annotated[list[int], Form()],  # noqa: A002 - the form field's name
    by_ms: Annotated[int, Form()],
    conn: Conn,
    now: Now,
) -> HTMLResponse:
    """The selected markers moved by the same number of milliseconds."""
    _group(conn, group_id)
    with _reporting():
        markers.nudge(conn, group_id=group_id, marker_ids=id, by_ms=by_ms, now=now)
    return _list(conn, group_id)


@router.post("/studio/{group_id}/markers/kind", response_class=HTMLResponse)
def retype_markers(
    group_id: int,
    id: Annotated[list[int], Form()],  # noqa: A002 - the form field's name
    kind: Annotated[str, Form()],
    conn: Conn,
    now: Now,
) -> HTMLResponse:
    """The kind pulldown of a row, or change type over the selection."""
    _group(conn, group_id)
    with _reporting():
        markers.retype(conn, group_id=group_id, marker_ids=id, kind=kind, now=now)
    return _list(conn, group_id)


@router.post("/studio/{group_id}/markers/delete", response_class=HTMLResponse)
def delete_markers(
    group_id: int,
    id: Annotated[list[int], Form()],  # noqa: A002 - the form field's name
    conn: Conn,
    now: Now,
) -> HTMLResponse:
    """The selected markers deleted, together."""
    _group(conn, group_id)
    with _reporting():
        markers.delete_many(conn, group_id=group_id, marker_ids=id, now=now)
    return _list(conn, group_id)


@router.post("/studio/{group_id}/markers/grid", response_class=HTMLResponse)
def lay_grid(
    *,
    group_id: int,
    id: Annotated[list[int], Form(default_factory=list)],  # noqa: A002 - the form field's name
    beats: Annotated[int, Form()] = 4,
    bars: Annotated[int, Form()] = 1,
    phrase_every: Annotated[int, Form()] = 4,
    phrases: Annotated[bool, Form()] = False,
    with_beats: Annotated[bool, Form()] = False,
    offbeats: Annotated[bool, Form()] = False,
    conn: Conn,
    now: Now,
) -> HTMLResponse:
    """Bars, beats and phrases laid from the two bars selected."""
    _group(conn, group_id)
    with _reporting():
        markers.lay_grid(
            conn,
            group_id=group_id,
            marker_ids=id,
            bars=bars,
            beats=beats if with_beats else 1,  # one to a bar: the bar itself
            offbeats=offbeats and with_beats,
            phrase_every=phrase_every if phrases else 0,
            now=now,
        )
    return _list(conn, group_id)


@router.post("/studio/{group_id}/markers/grid/clear", response_class=HTMLResponse)
def clear_grid(
    group_id: int,
    conn: Conn,
    now: Now,
) -> HTMLResponse:
    """The markers a grid laid taken away again."""
    _group(conn, group_id)
    with _reporting():
        markers.clear_grid(conn, group_id=group_id, now=now)
    return _list(conn, group_id)


def _group(conn: sqlite3.Connection, group_id: int) -> None:
    if repo.get_media_group(conn, group_id) is None:
        raise HTTPException(status_code=404, detail="no track set with that id")


def _list(conn: sqlite3.Connection, group_id: int) -> HTMLResponse:
    return HTMLResponse(render("_markers_list.html", **views.markers_list(conn, group_id=group_id)))


@contextmanager
def _reporting() -> Generator[None]:
    """A marker that cannot be placed, moved or named as asked: 400, with why.

    `BadMarkerError` is a ValueError, and so is a time that will not parse; an
    unknown marker here is one of another set.
    """
    try:
        yield
    except (ValueError, markers.UnknownMarkerError) as wrong:
        raise HTTPException(status_code=400, detail=str(wrong)) from None
