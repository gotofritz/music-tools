"""The undo and redo buttons, and what they post to.

The buttons sit in every page's header, loaded after the page and redrawn
whenever a write succeeds (`HX-Trigger: undo-changed`, added in `app.py`).
Undoing reloads the page rather than redrawing parts of it: a step can touch
anything, and the page is the one thing that shows all of it.
"""

import sqlite3
from datetime import datetime
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from music_tools.domain import undo
from music_tools.web.deps import get_conn, get_now, is_htmx, render

router = APIRouter()


@router.get("/undo", response_class=HTMLResponse)
def buttons(
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> str:
    return render("_undo.html", newest=undo.newest(conn, now=now))


@router.post("/undo")
def undo_step(
    request: Request,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    try:
        undo.undo(conn, now=now)
    except undo.NothingToUndo as nothing:
        raise HTTPException(status_code=409, detail=str(nothing)) from None
    return _reload(request)


@router.post("/redo")
def redo_step(
    request: Request,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    try:
        undo.redo(conn, now=now)
    except undo.NothingToRedo as nothing:
        raise HTTPException(status_code=409, detail=str(nothing)) from None
    return _reload(request)


def _reload(request: Request) -> Response:
    """The whole page again: HTMX refreshes it, a plain form goes back to it."""
    if is_htmx(request):
        return Response(headers={"HX-Refresh": "true"})
    back = urlsplit(request.headers.get("Referer", "/"))
    path = back.path or "/"
    return RedirectResponse(path + (f"?{back.query}" if back.query else ""), 303)
