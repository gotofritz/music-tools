"""Drills in the page: a group's drills, the editor, and the rendered file.

Every action is a real form, so the editor works without JavaScript: save is a POST and
a redirect, and the rendered drill is a link. `drill_editor.js` adds the two things that
need it — checking the script as it is typed (`POST /drills/{id}/check`, JSON) and
rendering into a player on the page.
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
from music_tools.web.deps import get_conn, get_now, is_htmx, render

router = APIRouter()


@router.get("/groups/{group_id}/drills", response_class=HTMLResponse)
def group_drills(
    group_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    """A group's drills, and the form that starts a new one."""
    group = _group(conn, group_id)
    return HTMLResponse(
        render(
            "drills.html",
            group=group,
            exercise=repo.get_exercise(conn, group.exercise_id),
            drills=drills.for_group(conn, group_id=group_id),
            **views.chrome(conn, now=now),
        )
    )


@router.post("/groups/{group_id}/drills")
def create_drill(
    group_id: int,
    name: str = Form(""),
    marker_path: str = Form(""),
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """A new drill, then straight into its editor."""
    _group(conn, group_id)
    with _reporting():
        drill = drills.create(
            conn, group_id=group_id, name=name, marker_path=marker_path, now=now
        )
    return RedirectResponse(f"/drills/{drill.id}", status_code=303)


@router.get("/drills/{drill_id}", response_class=HTMLResponse)
def editor(
    drill_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    """The script, and what it compiles to as saved."""
    drill = _drill(conn, drill_id)
    group = _group(conn, drill.group_id)
    return HTMLResponse(
        render(
            "drill.html",
            script=drill,
            group=group,
            exercise=repo.get_exercise(conn, group.exercise_id),
            check=drills.check(conn, drill_id=drill_id, source=drill.source),
            **views.chrome(conn, now=now),
        )
    )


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
    _drill(conn, drill_id)
    with _reporting():
        drills.save(conn, drill_id=drill_id, name=name, source=source, now=now)
    if is_htmx(request):
        return Response(status_code=204)
    return RedirectResponse(f"/drills/{drill_id}", status_code=303)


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
    return FileResponse(path, media_type="audio/wav", filename=f"{drill.name}.wav")


@router.post("/drills/{drill_id}/delete")
def delete_drill(
    drill_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> RedirectResponse:
    drill = _drill(conn, drill_id)
    drills.delete(conn, drill_id=drill_id, now=now)
    return RedirectResponse(f"/groups/{drill.group_id}/drills", status_code=303)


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
