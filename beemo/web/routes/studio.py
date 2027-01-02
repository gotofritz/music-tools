"""The studio: one track set's player, its drills and the script editor.

A drill opens in the editor in place: its link is a plain `<a>` with `hx-get`,
answered with the editor alone when HTMX aims it at `#studio-editor`, and the
render slot above the lists out of band. The writes stay in `routes/drills.py`.
"""

from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from beemo.domain import console
from beemo.domain.loopscript import ScriptError
from beemo.web import views
from beemo.web.deps import (
    Conn,
    Now,
    fragment_or_redirect,
    is_htmx,
    render,
    studio_data,
    wants_data,
)

router = APIRouter()

#: The element id (as HTMX sends it in `HX-Target`) of the editor.
EDITOR = "studio-editor"


@router.get("/studio/{group_id}", response_class=HTMLResponse)
def studio(
    *,
    request: Request,
    group_id: int,
    drill: int | None = None,
    ui: str | None = None,
    conn: Conn,
    now: Now,
) -> HTMLResponse:
    """A track set's page, or only its drill editor when HTMX asks for that.

    `?ui=lit` is the studio in Lit (`static/beemo/`), until it replaces the old one.
    """
    try:
        context = views.studio_context(conn, group_id=group_id, drill_id=drill)
    except views.NotInStudioError as missing:
        raise HTTPException(status_code=404, detail=str(missing)) from None
    if is_htmx(request) and request.headers.get("HX-Target") == EDITOR:
        return HTMLResponse(render("_studio_editor.html", oob=True, **context))
    return HTMLResponse(
        render("studio.html", lit=ui == "lit", **context, **views.chrome(conn, now=now))
    )


@router.get("/studio/{group_id}/state")
def studio_state(*, group_id: int, conn: Conn) -> JSONResponse:
    """The set's markers, loops and drills, as data: what the studio draws from."""
    try:
        return JSONResponse(views.studio_state(conn, group_id=group_id).model_dump())
    except views.NotInStudioError as missing:
        raise HTTPException(status_code=404, detail=str(missing)) from None


@router.post("/studio/{group_id}/console")
def run_console(
    *,
    request: Request,
    group_id: int,
    script: Annotated[str, Form()] = "",
    conn: Conn,
    now: Now,
) -> Response:
    """Run a command script once.

    It can touch the markers, the loops and the drills at once, so the studio
    reloads, as it does after an undo; the script is not kept. An error leaves the box as it is and says where.
    """
    try:
        console.run(conn, group_id=group_id, source=script, now=now)
    except console.UnknownSetError:
        raise HTTPException(status_code=404, detail="no track set with that id") from None
    except ScriptError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    if wants_data(request):
        return studio_data(conn, group_id)
    response = fragment_or_redirect(request, "")
    if is_htmx(request):
        response.headers["HX-Refresh"] = "true"
    return response
