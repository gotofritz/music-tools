"""The day: what is being played, the log, and the days behind it.

Every route here is a call into `domain/session.py` and a render. The two that
matter are `start` and `done`: each changes two or three things on screen at
once, which is the whole reason there is HTMX in this app rather than a page
reload per exercise.
"""

import random
import sqlite3
from datetime import date, datetime, time, timedelta
from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from music_tools.db import repository as repo
from music_tools.domain import session
from music_tools.domain.scheduling import END_OF_DAY_HOUR, Algorithm
from music_tools.domain.session import practice_day_for
from music_tools.web import views
from music_tools.web.deps import (
    fragment_or_redirect,
    get_conn,
    get_now,
    get_rng,
    is_htmx,
    render,
)

router = APIRouter()

#: What an amend may change. Anything else in the form is ignored.
AMENDABLE = ("started_at", "ended_at", "description", "speed", "log_group", "notes")


@router.get("/", response_class=HTMLResponse)
def today(
    q: str = "",
    module: str = "",
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    """Today: the finder, the running card, the log, and the days before."""
    context = views.today_context(conn, now=now, q=q, module_id=_module_id(module))
    return HTMLResponse(render("today.html", **context))


@router.get("/picker", response_class=HTMLResponse)
def finder(
    request: Request,
    q: str = "",
    module: str = "",
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """The finder's list for what is typed and chosen; today's page without HTMX."""
    if not is_htmx(request):
        return RedirectResponse(f"/?{urlencode({'q': q, 'module': module})}", 303)
    context = views.finder_context(conn, now=now, q=q, module_id=_module_id(module))
    running = views.running_entry(conn, now=now)
    today = practice_day_for(now)
    return HTMLResponse(
        render("_finder_list.html", **context, running=running, today=today)
    )


@router.get("/days", response_class=HTMLResponse)
def earlier_days(
    request: Request,
    before: date,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    """The next page of finished days, older than `before`.

    HTMX asks for the page on its own and swaps it in place of the button it
    came from; a browser with no JavaScript follows the same URL as a link and
    gets a page of history with a button of its own.
    """
    context = views.history_context(conn, now=now, before=before)
    if is_htmx(request):
        return HTMLResponse(render("_history_page.html", **context))
    return HTMLResponse(
        render("history.html", before=before, **views.chrome(conn, now=now), **context)
    )


@router.get("/days/{day}", response_class=HTMLResponse)
def one_day(
    request: Request,
    day: date,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    """One day, as a page of its own. Its lines are editable where they are."""
    return _day_view(request, conn, day=day, now=now)


@router.post("/day/end")
def end_the_day(
    request: Request,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """Done for the day: its log goes into Earlier and today starts blank.

    Nothing is deleted, and starting again brings the log back. With a line
    still running it is a 409: finish or discard that first. A day with nothing
    in it has nothing to end, and the page is simply redrawn.
    """
    try:
        session.end_day(conn, now=now)
    except session.EntryRunning:
        raise HTTPException(
            status_code=409, detail="finish or discard what is running first"
        ) from None
    return fragment_or_redirect(request, _redraw(conn, now=now, history=True))


@router.post("/exercises/{exercise_id}/start")
def start(
    request: Request,
    exercise_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
    rng: random.Random = Depends(get_rng),
) -> Response:
    """Playing this now: the log gets a line for it, with its material on it.

    Whatever was running is closed at this instant — one entry at a time — and
    scheduled the normal way, because the player has moved on and nothing else
    would move it. This exercise's own schedule waits for its stop. Starting
    the row that is already running is nothing at all; it keeps the time it
    began at.
    """
    was_ended = views.day_ended(conn, now=now)
    try:
        session.start_exercise(conn, exercise_id=exercise_id, now=now, rng=rng)
    except session.UnknownExercise:
        raise HTTPException(
            status_code=404, detail="no exercise with that id"
        ) from None
    return fragment_or_redirect(
        request,
        _redraw(conn, now=now, history=was_ended),  # a start clears the finder
    )


@router.post("/entries/{entry_id}/done")
async def done(
    request: Request,
    entry_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
    rng: random.Random = Depends(get_rng),
) -> Response:
    """Done with it: the line closes and the exercise's due date moves.

    One click changes the log and the totals: the log is the response, and the
    totals ride along out of band.
    """
    form = await _form(request)
    algorithm = _algorithm(request, form)
    try:
        session.finish_entry(
            conn, entry_id=entry_id, algorithm=algorithm, now=now, rng=rng
        )
    except session.UnknownEntry:
        raise HTTPException(status_code=404, detail="no entry with that id") from None
    except session.EntryClosed:
        raise HTTPException(
            status_code=409, detail="that entry is already finished"
        ) from None
    return fragment_or_redirect(request, _redraw(conn, now=now, **_finder(form)))


@router.get("/exercises/{exercise_id}/done", response_class=HTMLResponse)
def done_page(
    exercise_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    """How a forgotten start ends, as a page: the done dialog without JavaScript."""
    exercise = repo.get_exercise(conn, exercise_id)
    if exercise is None:
        raise HTTPException(status_code=404, detail="no exercise with that id")
    return HTMLResponse(
        render("done.html", done_with=exercise, **views.chrome(conn, now=now))
    )


@router.post("/exercises/done")
async def done_forgotten(
    request: Request,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
    rng: random.Random = Depends(get_rng),
) -> Response:
    """It was being played all along: the line START would have opened, closed now.

    It runs from just after today's last line closed, and the exercise is
    scheduled by the stop chosen. With nothing to follow on from it writes
    nothing (`session.stop_exercise`).
    """
    form = await _form(request)
    algorithm = _algorithm(request, form)
    try:
        exercise_id = int(form.get("exercise_id", ""))
    except ValueError:
        raise HTTPException(
            status_code=400, detail="done with which exercise?"
        ) from None
    try:
        session.stop_exercise(
            conn, exercise_id=exercise_id, algorithm=algorithm, now=now, rng=rng
        )
    except session.UnknownExercise:
        raise HTTPException(
            status_code=404, detail="no exercise with that id"
        ) from None
    return fragment_or_redirect(request, _redraw(conn, now=now, **_finder(form)))


@router.get("/entries/{entry_id}/switch", response_class=HTMLResponse)
def switch_page(
    entry_id: int,
    exercise_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> HTMLResponse:
    """How the running line ends, as a page: the switch dialog without JavaScript."""
    entry = repo.get_entry(conn, entry_id)
    exercise = repo.get_exercise(conn, exercise_id)
    if entry is None or exercise is None:
        raise HTTPException(status_code=404, detail="no such line or exercise")
    return HTMLResponse(
        render(
            "switch.html",
            entry=entry,
            switch_to=exercise,
            **views.chrome(conn, now=now),
        )
    )


@router.post("/entries/{entry_id}/switch")
async def switch(
    request: Request,
    entry_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
    rng: random.Random = Depends(get_rng),
) -> Response:
    """On to another exercise: the running line ends the way chosen, or goes.

    The stop pressed in the switch dialog sends its `algorithm`; discard sends
    `discard`. Both happen in one call, so a refusal leaves the line running.
    """
    form = await _form(request)
    algorithm = None if form.get("discard") else _algorithm(request, form)
    try:
        exercise_id = int(form.get("exercise_id", ""))
    except ValueError:
        raise HTTPException(status_code=400, detail="which exercise is next?") from None
    try:
        session.switch_exercise(
            conn,
            entry_id=entry_id,
            exercise_id=exercise_id,
            algorithm=algorithm,
            now=now,
            rng=rng,
        )
    except session.UnknownEntry:
        raise HTTPException(status_code=404, detail="no entry with that id") from None
    except session.UnknownExercise:
        raise HTTPException(
            status_code=404, detail="no exercise with that id"
        ) from None
    except session.EntryClosed:
        raise HTTPException(
            status_code=409, detail="that entry is already finished"
        ) from None
    return fragment_or_redirect(request, _redraw(conn, now=now))  # cleared, as a start


@router.post("/entries/{entry_id}/discard")
async def discard(
    request: Request,
    entry_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """A false start: the line goes, and no time is logged against it."""
    entry = repo.get_entry(conn, entry_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="no entry with that id")
    try:
        session.discard_entry(conn, entry_id=entry_id, now=now)
    except session.EntryClosed:
        raise HTTPException(
            status_code=409, detail="that entry is already finished"
        ) from None
    return fragment_or_redirect(
        request, _redraw(conn, now=now, **_finder(await _form(request)))
    )


@router.api_route("/entries/{entry_id}", methods=["PATCH", "POST"])
async def amend_entry(
    request: Request,
    entry_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """Correct a line of the log, and redraw the day it belongs to.

    Registered for POST as well as PATCH, like the exercise edit: HTML forms
    send neither PATCH nor anything else HTMX might prefer.

    A cell sends only itself, so a field that is not in the form is left
    alone, and one that is there but empty is cleared — which is why the form
    is read raw: a declared `Form` field cannot tell the two apart. A line
    cannot be left without a name, so an emptied description changes nothing.
    """
    form = await request.form()
    posted = {key: str(form[key]) for key in AMENDABLE if key in form}
    description = posted.get("description", "").strip() or None
    entry = repo.get_entry(conn, entry_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="no entry with that id")
    try:
        amended = session.amend_entry(
            conn,
            now=now,
            entry_id=entry_id,
            started_at=_at(posted.get("started_at"), entry.started_at),
            ended_at=_at(posted.get("ended_at"), entry.started_at),
            description=description,
            speed=posted.get("speed"),
            log_group=posted.get("log_group"),
            notes=posted.get("notes"),
        )
    except session.EntryRunning:
        raise HTTPException(
            status_code=409, detail="that entry is the running clock"
        ) from None
    except ValueError as unreadable:
        raise HTTPException(status_code=400, detail=str(unreadable)) from None

    day = practice_day_for(amended.started_at)
    return fragment_or_redirect(request, _amended_day(conn, day=day, now=now))


@router.api_route("/entries/{entry_id}", methods=["DELETE"])
@router.post("/entries/{entry_id}/delete")
def remove_entry(
    request: Request,
    entry_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
    now: datetime = Depends(get_now),
) -> Response:
    """Take a line out of the log, and redraw the day without it.

    HTMX sends the `DELETE`; the `/delete` path is the same handler for a
    plain form, which can only manage GET and POST.
    """
    entry = repo.get_entry(conn, entry_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="no entry with that id")
    try:
        session.delete_entry(conn, entry_id=entry_id, now=now)
    except session.EntryRunning:
        raise HTTPException(
            status_code=409, detail="that entry is the running clock"
        ) from None
    return fragment_or_redirect(
        request, _amended_day(conn, day=practice_day_for(entry.started_at), now=now)
    )


def _redraw(
    conn: sqlite3.Connection,
    *,
    now: datetime,
    history: bool = False,
    q: str = "",
    module_id: int | None = None,
) -> str:
    """The log, and whatever else the write changed, out of band — the same id
    twice in one response is a fight over the swap.

    `q` and `module_id` are the finder as it was when a stop or a discard was
    pressed (those forms include it), so the list stays put; a start or a
    switch leaves them out, and the finder comes back empty.

    `history` is for the writes that change which days are Earlier — ending the
    day, or starting on one that was ended — and adds that list out of band.
    Not every time: redrawing it would close the days the player has opened.
    """
    context = views.today_context(conn, now=now, q=q, module_id=module_id)
    html = render("_day_log.html", **context) + render(
        "_day_totals.html", oob=True, **context
    )
    if history:
        html += render("_history.html", oob=True, **context)
    return html


def _amended_day(conn: sqlite3.Connection, *, day: date, now: datetime) -> str:
    """The day a correction landed on, as it now reads."""
    if views.is_live_day(conn, day=day, now=now):
        return _log_fragments(conn, now=now)
    return render("_day_block.html", **views.day_context(conn, now=now, day=day))


def _day_view(
    request: Request,
    conn: sqlite3.Connection,
    *,
    day: date,
    now: datetime,
) -> HTMLResponse:
    """One day as a fragment for HTMX, and as a page for a plain browser."""
    if repo.get_day(conn, day) is None:
        raise HTTPException(status_code=404, detail=f"nothing logged on {day}")
    context = views.day_context(conn, now=now, day=day)
    if not is_htmx(request):
        return HTMLResponse(render("day.html", **context))
    fragment = "_day_log.html" if context["is_today"] else "_day_block.html"
    return HTMLResponse(render(fragment, **context))


def _at(written: str | None, anchor: datetime | None) -> datetime | None:
    """`22:46` in the practice day `anchor` falls in, which runs 4am to 4am.

    An entry keeps the day it happened on: only the time of day is editable.
    A time before 4am is past midnight, so it lands on the following date and
    any other on the day's own — whichever date the entry had before. Taking
    the old date instead would put an end moved back from 00:05 to 23:58 on
    the next evening, a day in the future.
    """
    if written is None or anchor is None:
        return None
    try:
        at = time.fromisoformat(written.strip())
    except ValueError:
        raise ValueError(f"cannot read the time {written!r}") from None
    day = practice_day_for(anchor)
    if at.hour < END_OF_DAY_HOUR:
        day += timedelta(days=1)
    return datetime.combine(day, at)


def _log_fragments(conn: sqlite3.Connection, *, now: datetime) -> str:
    """The log itself — card and all — with the totals riding behind it."""
    context = views.today_context(conn, now=now)
    return render("_day_log.html", **context) + render(
        "_day_totals.html", oob=True, **context
    )


def _module_id(written: str) -> int | None:
    """The finder's module menu: blank, or anything not an id, is every module."""
    return int(written) if written.isdigit() else None


def _finder(form: dict[str, str]) -> dict[str, Any]:
    """The finder's box and menu, as a form that included them posted them."""
    return {"q": form.get("q", ""), "module_id": _module_id(form.get("module", ""))}


async def _form(request: Request) -> dict[str, str]:
    """The posted form, if there is one — `done` takes a query string too."""
    content_type = request.headers.get("content-type", "")
    if not content_type.startswith(
        ("application/x-www-form-urlencoded", "multipart/form-data")
    ):
        return {}
    return {key: str(value) for key, value in (await request.form()).items()}


def _algorithm(request: Request, form: dict[str, str]) -> Algorithm:
    """`?algorithm=hold`, or the select in the row's form. Default NORMAL."""
    written = request.query_params.get("algorithm") or form.get("algorithm")
    if not written:
        return Algorithm.NORMAL
    try:
        return Algorithm(written)
    except ValueError:
        raise HTTPException(
            status_code=400, detail=f"unknown algorithm {written!r}"
        ) from None
