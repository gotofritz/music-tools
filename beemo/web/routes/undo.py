"""The undo and redo buttons, and what they post to.

The buttons sit in every page's header, loaded after the page and redrawn
whenever a write succeeds (`HX-Trigger: undo-changed`, added in `app.py`).
Undoing reloads the page rather than redrawing parts of it: a step can touch
anything, and the page is the one thing that shows all of it.
"""

from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from beemo.domain import undo
from beemo.web.deps import Conn, Now, is_htmx, render, wants_data

router = APIRouter()


@router.get("/undo", response_class=HTMLResponse)
def buttons(
    conn: Conn,
    now: Now,
) -> str:
    """The undo and redo buttons, saying what each would do."""
    return render("_undo.html", newest=undo.newest(conn, now=now))


@router.post("/undo")
def undo_step(
    request: Request,
    conn: Conn,
    now: Now,
) -> Response:
    """Take back the newest step, and reload the page it was asked from."""
    try:
        undo.undo(conn, now=now)
    except undo.NothingToUndoError as nothing:
        raise HTTPException(status_code=409, detail=str(nothing)) from None
    return _reload(request)


@router.post("/redo")
def redo_step(
    request: Request,
    conn: Conn,
    now: Now,
) -> Response:
    """Do the step last taken back again, and reload the page."""
    try:
        undo.redo(conn, now=now)
    except undo.NothingToRedoError as nothing:
        raise HTTPException(status_code=409, detail=str(nothing)) from None
    return _reload(request)


def _reload(request: Request) -> Response:
    """The whole page again: HTMX refreshes it, a plain form goes back to it.

    The studio asks for data and fetches its state again itself, so the audio,
    the playhead and the view stay: it gets no content and no reload.
    """
    if wants_data(request):
        return Response(status_code=204)
    if is_htmx(request):
        return Response(headers={"HX-Refresh": "true"})
    back = urlsplit(request.headers.get("Referer", "/"))
    path = back.path or "/"
    return RedirectResponse(path + (f"?{back.query}" if back.query else ""), 303)
