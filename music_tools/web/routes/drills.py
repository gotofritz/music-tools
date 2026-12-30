"""A drill's writes, its check and its rendered file. The pages are the studio's.

Every action is a real form, so the editor works without JavaScript: save is a POST and
a redirect back to the studio, and the rendered drill is a link. `drill_editor.js`
adds the two things that need it: checking the script as it is typed
(`POST /drills/{id}/check`, JSON) and rendering into a player on the page.
"""

import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    RedirectResponse,
    Response,
)

from music_tools.db import repository as repo
from music_tools.domain import drills
from music_tools.domain import render as renders
from music_tools.domain.loopscript import ScriptError
from music_tools.domain.models import Drill, MediaGroup
from music_tools.web import views
from music_tools.web.deps import download_name, get_conn, get_now, is_htmx, render

router = APIRouter()


@router.get("/groups/{group_id}/drills")
def group_drills(
    group_id: int, conn: sqlite3.Connection = Depends(get_conn)
) -> RedirectResponse:
    """The old page of a set's drills: they are in its studio now."""
    _group(conn, group_id)
    return RedirectResponse(f"/studio/{group_id}", status_code=303)


@router.post("/groups/{group_id}/drills")
def create_drill(
    group_id: int,
    name: str = Form(""),
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """A new drill, then the studio with it open."""
    _group(conn, group_id)
    with _reporting():
        drill = drills.create(conn, group_id=group_id, name=name, now=now)
    return RedirectResponse(_studio(drill), status_code=303)


@router.post("/groups/{group_id}/drills/delete")
def delete_drills(
    group_id: int,
    id: list[int] = Form([]),  # noqa: A002 - the form field's name
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> RedirectResponse:
    """The drills picked in the studio's pulldown, then the studio with none open."""
    _group(conn, group_id)
    with _reporting():
        drills.delete_many(conn, group_id=group_id, drill_ids=id, now=now)
    return RedirectResponse(f"/studio/{group_id}", status_code=303)


@router.get("/drills/{drill_id}")
def editor(
    drill_id: int, conn: sqlite3.Connection = Depends(get_conn)
) -> RedirectResponse:
    """The old page of one drill: the studio, with it open."""
    return RedirectResponse(_studio(_drill(conn, drill_id)), status_code=303)


@router.post("/drills/{drill_id}")
def save_drill(
    request: Request,
    drill_id: int,
    name: str | None = Form(None),
    source: str | None = Form(None),
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """Keep the script, compiling or not. From script, nothing to redraw: 204."""
    drill = _drill(conn, drill_id)
    with _reporting():
        drills.save(conn, drill_id=drill_id, name=name, source=source, now=now)
    if is_htmx(request):
        return Response(status_code=204)
    return RedirectResponse(_studio(drill), status_code=303)


@router.post("/drills/{drill_id}/name")
def rename_drill(
    request: Request,
    drill_id: int,
    name: str = Form(""),
    open: str = Form(""),  # noqa: A002 - the form field's name
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """From the pulldown: the pulldown, and the open drill's render link oob.

    `open` is the drill in the editor, if any, which may not be the one renamed;
    the editor itself is left alone, as it may hold a script still being typed.
    """
    drill = _drill(conn, drill_id)
    with _reporting():
        drills.save(conn, drill_id=drill_id, name=name, now=now)
    if not is_htmx(request):
        return RedirectResponse(_studio(drill), status_code=303)
    try:
        context = views.studio_context(
            conn, group_id=drill.group_id, drill_id=int(open) if open else None
        )
    except ValueError, views.NotInStudio:
        raise HTTPException(status_code=404, detail="no such drill open") from None
    return HTMLResponse(
        render("_drill_list.html", **context)
        + render("_drill_render.html", oob=True, **context)
    )


@router.post("/drills/{drill_id}/note/dismiss")
def dismiss_note(
    request: Request,
    drill_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """The note goes; the pulldown comes back oob, without the drill's mark."""
    drill = _drill(conn, drill_id)
    drills.dismiss_note(conn, drill_id=drill_id, now=now)
    if not is_htmx(request):
        return RedirectResponse(_studio(drill), status_code=303)
    context = views.studio_context(conn, group_id=drill.group_id, drill_id=drill_id)
    return HTMLResponse(render("_drill_list.html", oob=True, **context))


@router.post("/drills/{drill_id}/check")
def check_drill(
    drill_id: int,
    source: str = Form(""),
    conn: sqlite3.Connection = Depends(get_conn),
) -> JSONResponse:
    """What `source` compiles to, for the editor to show as it is typed."""
    _drill(conn, drill_id)
    return JSONResponse(asdict(drills.check(conn, drill_id=drill_id, source=source)))


@router.get("/drills/{drill_id}/audio")
def drill_audio(
    drill_id: int, conn: sqlite3.Connection = Depends(get_conn)
) -> FileResponse:
    """The saved script, rendered: a cache hit after the first time.

    A script that does not compile is a 422 with its error; a file that has
    gone, or markers that will not read, a 409 naming it.
    """
    drill = _drill(conn, drill_id)
    try:
        path = drills.render(conn, drill_id=drill_id)
    except ScriptError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    except (drills.DrillProblem, renders.RenderError) as problem:
        raise HTTPException(status_code=409, detail=str(problem)) from None
    return FileResponse(
        path, media_type="audio/wav", filename=download_name(drill.name)
    )


@router.post("/drills/{drill_id}/delete")
def delete_drill(
    drill_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> RedirectResponse:
    drill = _drill(conn, drill_id)
    drills.delete(conn, drill_id=drill_id, now=now)
    return RedirectResponse(f"/studio/{drill.group_id}", status_code=303)


def _studio(drill: Drill) -> str:
    return f"/studio/{drill.group_id}?drill={drill.id}"


def _group(conn: sqlite3.Connection, group_id: int) -> MediaGroup:
    group = repo.get_media_group(conn, group_id)
    if group is None:
        raise HTTPException(status_code=404, detail="no track set with that id")
    return group


def _drill(conn: sqlite3.Connection, drill_id: int) -> Drill:
    drill = repo.get_drill(conn, drill_id)
    if drill is None:
        raise HTTPException(status_code=404, detail="no drill with that id")
    return drill


@contextmanager
def _reporting() -> Generator[None]:
    """A drill that cannot be made as asked is something to retype: 400."""
    try:
        yield
    except drills.BadDrill as wrong:
        raise HTTPException(status_code=400, detail=str(wrong)) from None
    except drills.UnknownDrill:
        raise HTTPException(status_code=404, detail="no such drill here") from None
