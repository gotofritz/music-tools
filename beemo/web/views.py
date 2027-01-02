"""What each page needs, gathered in one place.

The routes are meant to be a line or two over `domain/`; the reading a page
does — the nav, the clock, the day block, the queue — is here so that a route
and the fragment it re-renders after a write cannot disagree about it.
"""

import sqlite3
from datetime import date, datetime, timedelta
from typing import Any

from pydantic import BaseModel

from beemo.db import repository as repo
from beemo.domain import beat_detection, catalogue, drills, loops, markers, media
from beemo.domain.models import DaySummary, Exercise, Module, PracticeEntry
from beemo.domain.session import (
    current_entry,
    day_summary,
    last_close,
    practice_day_for,
    recent_days,
)

#: How many finished days a page of history holds. Small on purpose: the
#: button is there for the rare look backwards, not for scrolling a year.
PAGE_OF_DAYS = 20


def running_entry(conn: sqlite3.Connection, *, now: datetime) -> PracticeEntry | None:
    """What is being practised right now, if anything.

    An entry left running from an earlier day is not it: that is time nobody
    attributed, and the next start drops it rather than closing it at an
    invented moment.
    """
    return current_entry(conn, now=now)


def chrome(conn: sqlite3.Connection, *, now: datetime) -> dict[str, Any]:
    """What every page carries: the module nav, and what is being played.

    The material comes with it, because the card the running entry draws is
    what makes the exercise's media visible at the moment it is wanted.
    """
    running = running_entry(conn, now=now)
    exercise = (
        repo.get_exercise(conn, running.exercise_id)
        if running is not None and running.exercise_id is not None
        else None
    )
    return {
        "now": now,
        "today": practice_day_for(now),
        "modules": repo.list_modules(conn),
        "running": running,
        "running_exercise": exercise,
        "running_media": (
            media.exercise_media(conn, exercise_id=exercise.id) if exercise is not None else []
        ),
    }


def day_ended(conn: sqlite3.Connection, *, now: datetime) -> bool:
    """Whether the player has said they are done for today."""
    record = repo.get_day(conn, practice_day_for(now))
    return record is not None and record.ended_at is not None


def is_live_day(conn: sqlite3.Connection, *, day: date, now: datetime) -> bool:
    """Today's log as it is being practised: today, and not ended by hand."""
    return day == practice_day_for(now) and not day_ended(conn, now=now)


def today_context(
    conn: sqlite3.Connection,
    *,
    now: datetime,
    q: str = "",
    module_id: int | None = None,
) -> dict[str, Any]:
    """Today's block and totals, and the days behind it — the whole of `GET /`.

    A day that has been ended is no longer today's: it is the first of the days
    behind it, and today's log and totals start blank until something is
    started on it again.
    """
    today = practice_day_for(now)
    ended = day_ended(conn, now=now)
    summary = DaySummary(day=today) if ended else day_summary(conn, day=today, now=now)
    return {
        **chrome(conn, now=now),
        **finder_context(conn, now=now, q=q, module_id=module_id),
        "day": today,
        "summary": summary,
        "day_ended": ended,
        "day_has_entries": bool(summary.entries),
        "live": now,
        "modules_by_id": modules_by_id(conn),
        **history_context(conn, now=now, before=today + timedelta(days=1) if ended else today),
    }


def day_context(conn: sqlite3.Connection, *, now: datetime, day: date) -> dict[str, Any]:
    """One day on its own — today's log, or a finished block, shown open."""
    is_today = is_live_day(conn, day=day, now=now)
    return {
        **chrome(conn, now=now),
        "day": day,
        "open": True,
        "is_today": is_today,
        "live": now if is_today else None,
        "summary": day_summary(conn, day=day, now=now),
        "group_order": group_order(conn),
        "studios": repo.studio_groups(conn),
    }


def history_context(conn: sqlite3.Connection, *, now: datetime, before: date) -> dict[str, Any]:
    """One page of finished days, and the date the next page starts from.

    One row more than the page is read, and thrown away: it is the cheapest
    way to know whether there is anything left to ask for, which is all the
    "load more" button needs.
    """
    days = recent_days(conn, before=before, limit=PAGE_OF_DAYS + 1, now=now)
    shown = days[:PAGE_OF_DAYS]
    return {
        "group_order": group_order(conn),
        "studios": repo.studio_groups(conn),
        "bar_scale": max((total.seconds for day in shown for total in day.groups), default=0),
        "history": shown,
        "more_before": days[PAGE_OF_DAYS - 1].day if len(days) > PAGE_OF_DAYS else None,
    }


def modules_by_id(conn: sqlite3.Connection) -> dict[int, Module]:
    """Enough to name the module a due row belongs to, without a join."""
    return {module.id: module for module in repo.list_modules(conn, include_archived=True)}


#: How much of a name the finder needs before it searches every module.
FINDER_MIN = 3


def matching_exercises(
    conn: sqlite3.Connection, *, q: str, module_id: int | None = None
) -> list[Exercise]:
    """The live exercises whose names contain `q`, case aside, due first.

    One rule for today's finder and the catalogue's search, so the two never
    disagree on what matches.
    """
    text = q.strip().casefold()
    return [
        exercise
        for exercise in repo.exercises_due(conn, module_id=module_id)
        if text in exercise.name.casefold()
    ]


def search_context(conn: sqlite3.Connection, *, q: str = "") -> dict[str, Any]:
    """The catalogue's search: its box, and what it found across every module.

    Nothing until the box has `FINDER_MIN` characters, as in the finder.
    """
    found = matching_exercises(conn, q=q) if len(q.strip()) >= FINDER_MIN else []
    return {"search_q": q, "search_found": found, "modules_by_id": modules_by_id(conn)}


def finder_context(
    conn: sqlite3.Connection,
    *,
    now: datetime,
    q: str = "",
    module_id: int | None = None,
) -> dict[str, Any]:
    """The finder: its box, its menu, and the live exercises they narrow to.

    Nothing is listed until the box has `FINDER_MIN` characters or a module is
    chosen: a list of every exercise is the catalogue's job, not today's.
    """
    asked = len(q.strip()) >= FINDER_MIN or module_id is not None
    found = matching_exercises(conn, q=q, module_id=module_id) if asked else []
    return {
        "finder_modules": repo.list_modules(conn),
        "finder_q": q,
        "finder_module": module_id,
        # With nothing running, a row can still be logged as already played:
        # the start that was never pressed (`session.stop_exercise`).
        "backfill": current_entry(conn, now=now) is None and last_close(conn, now=now) is not None,
        "found": found,
        "modules_by_id": modules_by_id(conn),
        "studios": repo.studio_groups(conn),
    }


def group_order(conn: sqlite3.Connection) -> list[str]:
    """The log groups of the live modules, once each, in tab order.

    What a day's heading lists a cell for, so a group with no time that day
    still has its place — and its colour — in every day's row.
    """
    seen: dict[str, None] = {}
    for module in repo.list_modules(conn):
        seen.setdefault(module.log_group)
    return list(seen)


def catalogue_context(
    conn: sqlite3.Connection,
    *,
    now: datetime,
    module_id: int | None = None,
    exercise_id: int | None = None,
    edit: bool = False,
    archived: bool = False,
) -> dict[str, Any]:
    """The three columns of the catalogue: modules, one module's exercises, a card.

    Raises `catalogue.NotFoundError` for an address naming something that is not
    there, or an exercise that is not in the module named with it.
    """
    today = practice_day_for(now)
    module = None
    exercises: list[Exercise] = []
    if module_id is not None:
        module = repo.get_module(conn, module_id)
        if module is None:
            raise catalogue.NotFoundError(f"module {module_id}")
        exercises = [
            row
            for row in repo.exercises_due(conn, module_id=module.id, include_archived=True)
            if archived or row.archived_at is None
        ]
    exercise = None
    if exercise_id is not None:
        exercise = repo.get_exercise(conn, exercise_id)
        if exercise is None or module is None or exercise.module_id != module.id:
            raise catalogue.NotFoundError(f"exercise {exercise_id} in that module")
    rows = repo.exercises_due(conn, module_id=module.id, include_archived=True) if module else []
    return {
        **chrome(conn, now=now),
        "summaries": catalogue.module_overview(conn, today=today, include_archived=archived),
        "module": module,
        "module_size": len(rows),
        "module_deletable": not any(_logged(conn, row) for row in rows),
        "edit": edit and module is not None,
        "exercises": exercises,
        "studios": repo.studio_groups(conn),
        "exercise": exercise,
        **(card_context(conn, exercise) if exercise else {}),
        "archived": archived,
    }


def card_context(conn: sqlite3.Connection, exercise: Exercise) -> dict[str, Any]:
    """What an exercise's card shows beside its fields: media, studio, targets."""
    cards = media.exercise_media(conn, exercise_id=exercise.id)
    group_id = repo.studio_groups(conn, exercise_id=exercise.id).get(exercise.id)
    studio = next(
        (card.group for card in cards if card.group and card.group.id == group_id),
        None,
    )
    return {
        "cards": cards,
        "studio": studio,
        "deletable": not _logged(conn, exercise),
        "targets": [
            module for module in repo.list_modules(conn) if module.id != exercise.module_id
        ],
    }


def _logged(conn: sqlite3.Connection, exercise: Exercise) -> bool:
    """The day log has a line for it, so delete would be refused: don't offer it."""
    return repo.count_entries_for_exercise(conn, exercise.id) > 0


class NotInStudioError(LookupError):
    """No such track set, or a drill that is not one of its own."""


def markers_list(conn: sqlite3.Connection, *, group_id: int) -> dict[str, Any]:
    """What `_markers_list.html` reads: the markers, and where END is."""
    return {
        "group_id": group_id,
        "markers": markers.for_group(conn, group_id=group_id),
        "end_ms": markers.tune_ms(conn, group_id=group_id),
    }


def studio_context(
    conn: sqlite3.Connection, *, group_id: int, drill_id: int | None = None
) -> dict[str, Any]:
    """A track set's studio: its exercise, its player card, its drills, the open one."""
    group = repo.get_media_group(conn, group_id)
    exercise = repo.get_exercise(conn, group.exercise_id) if group else None
    if group is None or exercise is None:
        raise NotInStudioError("no track set with that id")
    script = repo.get_drill(conn, drill_id) if drill_id is not None else None
    if drill_id is not None and (script is None or script.group_id != group_id):
        raise NotInStudioError("no drill with that id in this track set")
    card = next(
        card
        for card in media.exercise_media(conn, exercise_id=exercise.id)
        if card.group is not None and card.group.id == group_id
    )
    return {
        "group": group,
        "exercise": exercise,
        "card": card,
        "drills": drills.for_group(conn, group_id=group_id),
        **markers_list(conn, group_id=group_id),
        "loops": loops.for_group(conn, group_id=group_id),
        "detector": beat_detection.available(),
        "script": script,
        "check": (
            drills.check(conn, drill_id=script.id, source=script.source)
            if script is not None
            else None
        ),
    }


class MarkerState(BaseModel):
    """A marker as the studio draws it: its shown name and all it answers to."""

    id: int
    kind: str
    at_ms: int
    name: str
    custom: str | None
    aliases: list[str]
    laid: bool


class LoopState(BaseModel):
    """A loop, named and timed from its two markers; None is START or END."""

    id: int
    name: str
    start_ms: int
    end_ms: int
    start_marker_id: int | None
    end_marker_id: int | None


class DrillState(BaseModel):
    """A drill's text as typed, and the note on what changed under it."""

    id: int
    name: str
    source: str
    note: str | None


class StudioState(BaseModel):
    """Everything the studio draws from, in one answer."""

    group: int
    end_ms: int | None
    markers: list[MarkerState]
    loops: list[LoopState]
    drills: list[DrillState]


def studio_state(conn: sqlite3.Connection, *, group_id: int) -> StudioState:
    """A track set's markers, loops and drills, as data."""
    if repo.get_media_group(conn, group_id) is None:
        raise NotInStudioError("no track set with that id")
    return StudioState(
        group=group_id,
        end_ms=markers.tune_ms(conn, group_id=group_id),
        markers=[
            MarkerState(
                id=one.marker.id,
                kind=one.marker.kind,
                at_ms=one.marker.at_ms,
                name=one.name,
                custom=one.marker.name,
                aliases=list(one.aliases),
                laid=one.marker.laid,
            )
            for one in markers.for_group(conn, group_id=group_id)
        ],
        loops=[
            LoopState(
                id=shown.loop.id,
                name=shown.name,
                start_ms=shown.start_ms,
                end_ms=shown.end_ms,
                start_marker_id=shown.loop.start_marker_id,
                end_marker_id=shown.loop.end_marker_id,
            )
            for shown in loops.for_group(conn, group_id=group_id)
        ],
        drills=[
            DrillState(id=drill.id, name=drill.name, source=drill.source, note=drill.note)
            for drill in drills.for_group(conn, group_id=group_id)
        ],
    )
