"""The studio: one track set's player, its drills and the script editor.

A drill opens in the editor in place: its link is a plain `<a>` with `hx-get`,
answered with the editor alone when HTMX aims it at `#studio-editor`, and the
render slot above the lists out of band. The writes stay in `routes/drills.py`.
"""

import sqlite3
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse

from music_tools.web import views
from music_tools.web.deps import get_conn, get_now, is_htmx, render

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
