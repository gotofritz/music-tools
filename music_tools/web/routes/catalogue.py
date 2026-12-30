"""The catalogue page: modules, a module's exercises, and the card of one.

The choice is in the address (`?module=&exercise=`, `&edit=1` for the module
card, `&archived=1` to show what is archived), so a reload or a link opens the
same columns. A click is an `hx-get` of the columns to its right; `HX-Target`
says which, and a plain request gets the whole page.

A write answers with the column it changed, and the columns it affects out of
band. Archiving, restoring and deleting change what every column holds, so
those reload the page at the address that still makes sense.
"""

import math
import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from datetime import date, datetime
from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from music_tools.domain import catalogue
from music_tools.domain.session import practice_day_for
from music_tools.web import views
from music_tools.web.deps import (
    fragment_or_redirect,
    get_conn,
    get_now,
    is_htmx,
    render,
)

router = APIRouter()

#: What the exercise card (and the running card) may change. Anything else in
#: the form is ignored.
EDITABLE = (
    "name",
    "speed",
    "target_bpm",
    "style",
    "notes",
    "next_due",
    "practiced_count",
)

#: The element id (as HTMX sends it in `HX-Target`) of the running card's cells.
NOW_EXERCISE = "now-exercise"
EXERCISES_COLUMN = "exercises-column"
CARD_COLUMN = "card-column"


@router.get("/catalogue/search", response_class=HTMLResponse)
def search(
    request: Request,
    q: str = "",
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """What the search box found; the catalogue with the list filled without HTMX."""
    if not is_htmx(request):
        return RedirectResponse(f"/catalogue?{urlencode({'q': q})}", 303)
    return HTMLResponse(
        render(
            "_catalogue_search_list.html",
            **views.search_context(conn, q=q),
            today=practice_day_for(now),
        )
    )


@router.get("/catalogue", response_class=HTMLResponse)
def catalogue_page(
    request: Request,
    module: int | None = None,
    exercise: int | None = None,
    edit: bool = False,
    archived: bool = False,
    q: str = "",
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    """The whole page, or — for HTMX — the columns right of the one clicked."""
    with _refusals():
        context = views.catalogue_context(
            conn,
            now=now,
            module_id=module,
            exercise_id=exercise,
            edit=edit,
            archived=archived,
        )
    target = request.headers.get("HX-Target") if is_htmx(request) else None
    if target == EXERCISES_COLUMN:
        return HTMLResponse(_exercises_and_card(context))
    if target == CARD_COLUMN:
        return HTMLResponse(render("_catalogue_card.html", **context))
    return HTMLResponse(
        render("catalogue.html", **context, **views.search_context(conn, q=q))
    )


@router.post("/catalogue/modules")
def add_module(
    request: Request,
    name: str = Form(...),
    log_group: str = Form(...),
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """A new module, last in the column."""
    with _refusals():
        module = catalogue.add_module(
            conn, name=name.strip(), log_group=log_group.strip(), now=now
        )
    if not is_htmx(request):
        return _see(f"/catalogue?module={module.id}")
    context = views.catalogue_context(conn, now=now)
    return HTMLResponse(render("_catalogue_modules.html", **context))


@router.post("/catalogue/modules/{module_id}")
def edit_module(
    request: Request,
    module_id: int,
    name: str = Form(...),
    log_group: str = Form(...),
    position: int = Form(...),
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """Done on the module card: save it whole, and bring the list back.

    A refusal is a 4xx, which lands in the page's problem slot, so the card is
    not swapped out and keeps what was typed.
    """
    with _refusals():
        catalogue.edit_module(
            conn,
            module_id,
            name=name.strip(),
            log_group=log_group.strip(),
            position=position,
            now=now,
        )
    url = f"/catalogue?module={module_id}"
    if not is_htmx(request):
        return _see(url)
    context = views.catalogue_context(conn, now=now, module_id=module_id)
    html = _exercises_and_card(context) + render(
        "_catalogue_modules.html", **context, oob=True
    )
    return HTMLResponse(html, headers={"HX-Push-Url": url})


@router.post("/catalogue/modules/{module_id}/archive")
def archive_module(
    request: Request,
    module_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    with _refusals():
        catalogue.archive_module(conn, module_id, now=now)
    return _reload(request, "/catalogue")


@router.post("/catalogue/modules/{module_id}/restore")
def restore_module(
    request: Request,
    module_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    with _refusals():
        catalogue.restore_module(conn, module_id, now=now)
    return _reload(request, f"/catalogue?module={module_id}")


@router.post("/catalogue/modules/{module_id}/delete")
def delete_module(
    request: Request,
    module_id: int,
    force: bool = Form(False),
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """Delete a module; `force` takes its exercises, unless the log has one."""
    with _refusals():
        catalogue.delete_module(conn, module_id, force=force, now=now)
    return _reload(request, "/catalogue")


@router.post("/catalogue/exercises")
def add_exercise(
    request: Request,
    module_id: int = Form(...),
    name: str = Form(...),
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """A new exercise in the chosen module, due today, with its card open.

    Everything that asks what is due reads a date, so an undated exercise is
    invisible to all of it; one typed in during a session is for that session.
    """
    with _refusals():
        exercise = catalogue.add_exercise(
            conn,
            module_id=module_id,
            name=name.strip(),
            next_due=practice_day_for(now),
            now=now,
        )
    url = f"/catalogue?module={module_id}&exercise={exercise.id}"
    if not is_htmx(request):
        return _see(url)
    context = views.catalogue_context(
        conn, now=now, module_id=module_id, exercise_id=exercise.id
    )
    return HTMLResponse(_exercises_and_card(context), headers={"HX-Push-Url": url})


@router.api_route("/exercises/{exercise_id}", methods=["PATCH", "POST"])
async def edit_exercise(
    request: Request,
    exercise_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """Done on the exercise card: save it whole, and redraw it and its list.

    Aimed at the running card (`HX-Target: now-exercise`) it hands back the
    card's cells instead, so the player beside them is not rebuilt.

    The form is read raw: a declared `Form` field cannot tell a box that was
    left empty from one that was not sent, and a box left empty is how a value
    is cleared. A field that is not in the form is left alone.
    """
    form = await request.form()
    fields = _fields(**{key: str(form[key]) for key in EDITABLE if key in form})
    with _refusals():
        exercise = catalogue.update_exercise(conn, exercise_id, now=now, **fields)
    if request.headers.get("HX-Target") == NOW_EXERCISE:
        return fragment_or_redirect(
            request, render("_now_exercise.html", exercise=exercise)
        )
    if not is_htmx(request):
        return fragment_or_redirect(request, "")  # back to the page it came from
    context = views.catalogue_context(
        conn,
        now=now,
        module_id=exercise.module_id,
        exercise_id=exercise.id,
        archived=exercise.archived_at is not None,
    )
    return HTMLResponse(_card_and_exercises(context))


@router.post("/catalogue/exercises/{exercise_id}/move")
def move_exercise(
    request: Request,
    exercise_id: int,
    module_id: int = Form(...),
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """Move an exercise to another module, dragged there or chosen on its card.

    It leaves the list it was in, so that list comes back without it, the card
    is closed, and the modules column is redrawn for its due counts.
    """
    with _refusals():
        before = catalogue.exercise(conn, exercise_id)
        catalogue.move_exercises(conn, [exercise_id], module_id=module_id, now=now)
    url = f"/catalogue?module={before.module_id}"
    if not is_htmx(request):
        return _see(url)
    context = views.catalogue_context(conn, now=now, module_id=before.module_id)
    html = _exercises_and_card(context) + render(
        "_catalogue_modules.html", **context, oob=True
    )
    return HTMLResponse(html, headers={"HX-Push-Url": url})


@router.post("/catalogue/exercises/{exercise_id}/archive")
def archive_exercise(
    request: Request,
    exercise_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    with _refusals():
        exercise = catalogue.archive_exercise(conn, exercise_id, now=now)
    return _reload(request, f"/catalogue?module={exercise.module_id}")


@router.post("/catalogue/exercises/{exercise_id}/restore")
def restore_exercise(
    request: Request,
    exercise_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    with _refusals():
        exercise = catalogue.restore_exercise(conn, exercise_id, now=now)
    return _reload(
        request, f"/catalogue?module={exercise.module_id}&exercise={exercise.id}"
    )


@router.post("/catalogue/exercises/{exercise_id}/delete")
def delete_exercise(
    request: Request,
    exercise_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """Delete an exercise and its media; its files stay where they are."""
    with _refusals():
        exercise = catalogue.exercise(conn, exercise_id)
        catalogue.delete_exercise(conn, exercise_id, now=now)
    return _reload(request, f"/catalogue?module={exercise.module_id}")


def _exercises_and_card(context: dict[str, Any]) -> str:
    """The second column, with the third out of band: a new list, a new card."""
    return render("_catalogue_exercises.html", **context) + render(
        "_catalogue_card.html", **context, oob=True
    )


def _card_and_exercises(context: dict[str, Any]) -> str:
    """The card, with its list out of band: a name or a due date moves it."""
    return render("_catalogue_card.html", **context) + render(
        "_catalogue_exercises.html", **context, oob=True
    )


def _see(url: str) -> Response:
    return RedirectResponse(url, status_code=303)


def _reload(request: Request, url: str) -> Response:
    """Open the page afresh at `url`: HTMX is told to, a plain form redirected."""
    if is_htmx(request):
        return Response(status_code=200, headers={"HX-Redirect": url})
    return _see(url)


@contextmanager
def _refusals() -> Generator[None]:
    """The catalogue's refusals, as the status codes the page shows."""
    try:
        yield
    except catalogue.NotFound as missing:
        raise HTTPException(
            status_code=404, detail=f"no such module or exercise ({missing})"
        ) from None
    except catalogue.InUse as clash:
        raise HTTPException(status_code=409, detail=str(clash)) from None


def _fields(**posted: str) -> dict[str, object]:
    """What the form sent, read as the column it goes in.

    An empty string is a field cleared. The numbers and the date are the
    player's typing, so anything that is not of its kind is a 400 with a
    sentence rather than a crash, and nothing on the card is stored.
    """
    fields: dict[str, object] = {}
    for key, value in posted.items():
        if key == "target_bpm":
            fields[key] = _bpm(value)
        elif key == "next_due":
            fields[key] = _due(value)
        elif key == "practiced_count":
            fields[key] = _count(value)
        else:
            fields[key] = value
    return fields


def _bpm(written: str) -> float | None:
    """A target tempo as typed: blank is none, and a non-number is a 400."""
    if not written.strip():
        return None
    try:
        bpm = float(written)
    except ValueError:
        bpm = math.nan
    if not math.isfinite(bpm) or bpm <= 0:
        raise HTTPException(
            status_code=400,
            detail=f"target BPM must be a positive number, not {written!r}",
        )
    return bpm


def _due(written: str) -> date | None:
    """A due date as typed: blank is none, and anything but a date is a 400."""
    if not written.strip():
        return None
    try:
        return date.fromisoformat(written.strip())
    except ValueError:
        raise HTTPException(
            status_code=400, detail=f"due must be a date, not {written!r}"
        ) from None


def _count(written: str) -> int:
    """A practice count as typed: a whole number of 0 or more, else a 400."""
    try:
        count = int(written.strip())
    except ValueError:
        count = -1
    if count < 0:
        raise HTTPException(
            status_code=400,
            detail=f"count must be a whole number of 0 or more, not {written!r}",
        )
    return count
