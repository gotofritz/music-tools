"""The studio: one track set's player, its drills and the script editor.

A drill opens in the editor in place: its link is a plain `<a>` with `hx-get`,
answered with the editor alone when HTMX aims it at `#studio-editor`, and the
render slot above the lists out of band. The writes stay in `routes/drills.py`.
"""

import sqlite3
from datetime import datetime

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, Response

from music_tools.domain import console
from music_tools.domain.loopscript import ScriptError
from music_tools.web import views
from music_tools.web.deps import (
    fragment_or_redirect,
    get_conn,
    get_now,
    is_htmx,
    render,
)

router = APIRouter()

#: The element id (as HTMX sends it in `HX-Target`) of the editor.
EDITOR = "studio-editor"


@router.get("/studio/{group_id}", response_class=HTMLResponse)
def studio(
    request: Request,
    group_id: int,
    drill: int | None = None,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    try:
        context = views.studio_context(conn, group_id=group_id, drill_id=drill)
    except views.NotInStudio as missing:
        raise HTTPException(status_code=404, detail=str(missing)) from None
    if is_htmx(request) and request.headers.get("HX-Target") == EDITOR:
        return HTMLResponse(render("_studio_editor.html", oob=True, **context))
    return HTMLResponse(render("studio.html", **context, **views.chrome(conn, now=now)))


@router.post("/studio/{group_id}/console")
def run_console(
    request: Request,
    group_id: int,
    script: str = Form(""),
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """Run a command script once. It can touch the markers, the loops and the
    drills at once, so the studio reloads, as it does after an undo; the
    script is not kept. An error leaves the box as it is and says where."""
    try:
        console.run(conn, group_id=group_id, source=script, now=now)
    except console.UnknownSet:
        raise HTTPException(
            status_code=404, detail="no track set with that id"
        ) from None
    except ScriptError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    response = fragment_or_redirect(request, "")
    if is_htmx(request):
        response.headers["HX-Refresh"] = "true"
    return response
