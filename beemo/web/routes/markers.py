"""A track set's markers in the studio: placed, tapped, edited, nudged, deleted.

Asked for data (`Accept: application/json`), every write answers with the
set's state, as `GET /studio/{id}/state` does. Otherwise it answers with the
markers list (`_markers_list.html`), which is also
what the canvas draws from: `mixer.js` reads the rows' data attributes after
each swap, so the lanes never show a marker the database does not have.
"""

import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, Response

from beemo.db import repository as repo
from beemo.domain import beat_detection, markers
from beemo.domain.marker_names import parse_time
from beemo.domain.render import RenderError
from beemo.web import views
from beemo.web.deps import Conn, Now, render, studio_data, wants_data

router = APIRouter()


@router.post("/studio/{group_id}/markers")
def add_markers(
    request: Request,
    group_id: int,
    kind: Annotated[list[str], Form()],
    at_ms: Annotated[list[int], Form()],
    conn: Conn,
    now: Now,
) -> Response:
    """One marker placed by a click, or a batch of taps, as one step."""
    _group(conn, group_id)
    if len(kind) != len(at_ms):
        raise HTTPException(status_code=400, detail="each marker needs a kind and a time")
    with _reporting():
        markers.add_many(conn, group_id=group_id, taps=list(zip(kind, at_ms, strict=True)), now=now)
    return _answer(request, conn, group_id)


@router.patch("/markers/{marker_id}")
def edit_marker(
    *,
    request: Request,
    marker_id: int,
    name: Annotated[str | None, Form()] = None,
    time: Annotated[str | None, Form()] = None,
    at_ms: Annotated[int | None, Form()] = None,
    conn: Conn,
    now: Now,
) -> Response:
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
    return _answer(request, conn, marker.group_id)


@router.post("/studio/{group_id}/markers/nudge")
def nudge_markers(
    request: Request,
    group_id: int,
    id: Annotated[list[int], Form()],  # noqa: A002 - the form field's name
    by_ms: Annotated[int, Form()],
    conn: Conn,
    now: Now,
) -> Response:
    """The selected markers moved by the same number of milliseconds."""
    _group(conn, group_id)
    with _reporting():
        markers.nudge(conn, group_id=group_id, marker_ids=id, by_ms=by_ms, now=now)
    return _answer(request, conn, group_id)


@router.post("/studio/{group_id}/markers/kind")
def retype_markers(
    request: Request,
    group_id: int,
    id: Annotated[list[int], Form()],  # noqa: A002 - the form field's name
    kind: Annotated[str, Form()],
    conn: Conn,
    now: Now,
) -> Response:
    """The kind pulldown of a row, or change type over the selection."""
    _group(conn, group_id)
    with _reporting():
        markers.retype(conn, group_id=group_id, marker_ids=id, kind=kind, now=now)
    return _answer(request, conn, group_id)


@router.post("/studio/{group_id}/markers/delete")
def delete_markers(
    request: Request,
    group_id: int,
    id: Annotated[list[int], Form()],  # noqa: A002 - the form field's name
    conn: Conn,
    now: Now,
) -> Response:
    """The selected markers deleted, together."""
    _group(conn, group_id)
    with _reporting():
        markers.delete_many(conn, group_id=group_id, marker_ids=id, now=now)
    return _answer(request, conn, group_id)


@router.post("/studio/{group_id}/markers/detect")
def detect_bars(
    *,
    request: Request,
    group_id: int,
    id: Annotated[list[int], Form(default_factory=list)],  # noqa: A002 - the form field's name
    start: Annotated[bool, Form()] = False,
    end: Annotated[bool, Form()] = False,
    with_beats: Annotated[bool, Form()] = False,
    offbeats: Annotated[bool, Form()] = False,
    phrases: Annotated[bool, Form()] = False,
    phrase_every: Annotated[int, Form()] = 4,
    conn: Conn,
    now: Now,
) -> Response:
    """Bars from the audio between the two markers picked, START or END among them.

    No detector is 503: the app is fine, the install is not. beat-this failing is 400.
    """
    _group(conn, group_id)
    with _reporting():
        try:
            markers.detect(
                conn,
                group_id=group_id,
                marker_ids=id,
                start=start,
                end=end,
                with_beats=with_beats,
                offbeats=offbeats,
                phrase_every=phrase_every if phrases else 0,
                now=now,
            )
        except beat_detection.DetectorMissingError as missing:
            raise HTTPException(status_code=503, detail=str(missing)) from None
        except (beat_detection.DetectionFailedError, RenderError) as failed:
            raise HTTPException(status_code=400, detail=str(failed)) from None
    return _answer(request, conn, group_id)


@router.post("/studio/{group_id}/markers/clear")
def clear_markers(
    *,
    request: Request,
    group_id: int,
    manual: Annotated[bool, Form()] = False,
    automatic: Annotated[bool, Form()] = False,
    conn: Conn,
    now: Now,
) -> Response:
    """The set's manual markers, its automatic ones, or both, taken away."""
    _group(conn, group_id)
    with _reporting():
        markers.clear(conn, group_id=group_id, manual=manual, automatic=automatic, now=now)
    return _answer(request, conn, group_id)


def _group(conn: sqlite3.Connection, group_id: int) -> None:
    if repo.get_media_group(conn, group_id) is None:
        raise HTTPException(status_code=404, detail="no track set with that id")


def _answer(request: Request, conn: sqlite3.Connection, group_id: int) -> Response:
    """The set's state for the studio that asked for data; else the markers list."""
    if wants_data(request):
        return studio_data(conn, group_id)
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
