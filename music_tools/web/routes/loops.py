"""Loop scripts in the page: a group's loops, the editor, and the rendered file.

docs/plans/11-loop-script.md, step 5. Every action is a real form, so the
editor works without JavaScript: save is a POST and a redirect, and the
rendered loop is a link. `loop_editor.js` adds the two things that need it —
checking the script as it is typed (`POST /loops/{id}/check`, JSON) and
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
from music_tools.domain import loops
from music_tools.domain import render as renders
from music_tools.domain.loopscript import ScriptError
from music_tools.domain.models import LoopScript, MediaGroup
from music_tools.web import views
from music_tools.web.deps import get_conn, get_now, is_htmx, render

router = APIRouter()


@router.get("/groups/{group_id}/loops", response_class=HTMLResponse)
def group_loops(
    group_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    """A group's loops, and the form that starts a new one."""
    group = _group(conn, group_id)
    return HTMLResponse(
        render(
            "loops.html",
            group=group,
            exercise=repo.get_exercise(conn, group.exercise_id),
            loops=loops.for_group(conn, group_id=group_id),
            **views.chrome(conn, now=now),
        )
    )


@router.post("/groups/{group_id}/loops")
def create_loop(
    group_id: int,
    name: str = Form(""),
    marker_path: str = Form(""),
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """A new loop, then straight into its editor."""
    _group(conn, group_id)
    with _reporting():
        loop = loops.create(
            conn, group_id=group_id, name=name, marker_path=marker_path, now=now
        )
    return RedirectResponse(f"/loops/{loop.id}", status_code=303)


@router.get("/loops/{loop_id}", response_class=HTMLResponse)
def editor(
    loop_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    """The script, and what it compiles to as saved."""
    loop = _loop(conn, loop_id)
    group = _group(conn, loop.group_id)
    return HTMLResponse(
        render(
            "loop.html",
            script=loop,
            group=group,
            exercise=repo.get_exercise(conn, group.exercise_id),
            check=loops.check(conn, loop_id=loop_id, source=loop.source),
            **views.chrome(conn, now=now),
        )
    )


@router.post("/loops/{loop_id}")
def save_loop(
    request: Request,
    loop_id: int,
    name: str | None = Form(None),
    source: str | None = Form(None),
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """Keep the script, compiling or not. From script, nothing to redraw: 204."""
    _loop(conn, loop_id)
    with _reporting():
        loops.save(conn, loop_id=loop_id, name=name, source=source, now=now)
    if is_htmx(request):
        return Response(status_code=204)
    return RedirectResponse(f"/loops/{loop_id}", status_code=303)


@router.post("/loops/{loop_id}/check")
def check_loop(
    loop_id: int,
    source: str = Form(""),
    conn: sqlite3.Connection = Depends(get_conn),
) -> JSONResponse:
    """What `source` compiles to, for the editor to show as it is typed."""
    _loop(conn, loop_id)
    return JSONResponse(asdict(loops.check(conn, loop_id=loop_id, source=source)))


@router.get("/loops/{loop_id}/audio")
def loop_audio(
    loop_id: int, conn: sqlite3.Connection = Depends(get_conn)
) -> FileResponse:
    """The saved script, rendered: a cache hit after the first time.

    A script that does not compile is a 422 with its error; a file that has
    gone, or markers that will not read, a 409 naming it.
    """
    loop = _loop(conn, loop_id)
    try:
        path = loops.render(conn, loop_id=loop_id)
    except ScriptError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    except (loops.LoopProblem, renders.RenderError) as problem:
        raise HTTPException(status_code=409, detail=str(problem)) from None
    return FileResponse(path, media_type="audio/wav", filename=f"{loop.name}.wav")


@router.post("/loops/{loop_id}/delete")
def delete_loop(
    loop_id: int, conn: sqlite3.Connection = Depends(get_conn)
) -> RedirectResponse:
    loop = _loop(conn, loop_id)
    loops.delete(conn, loop_id=loop_id)
    return RedirectResponse(f"/groups/{loop.group_id}/loops", status_code=303)


def _group(conn: sqlite3.Connection, group_id: int) -> MediaGroup:
    group = repo.get_media_group(conn, group_id)
    if group is None:
        raise HTTPException(status_code=404, detail="no track set with that id")
    return group


def _loop(conn: sqlite3.Connection, loop_id: int) -> LoopScript:
    loop = repo.get_loop_script(conn, loop_id)
    if loop is None:
        raise HTTPException(status_code=404, detail="no loop with that id")
    return loop


@contextmanager
def _reporting() -> Generator[None]:
    """A loop that cannot be made as asked is something to retype: 400."""
    try:
        yield
    except loops.BadLoop as wrong:
        raise HTTPException(status_code=400, detail=str(wrong)) from None
