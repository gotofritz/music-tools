"""What each page needs, gathered in one place.

The routes are meant to be a line or two over `domain/`; the reading a page
does — the nav, the clock, the day block, the queue — is here so that a route
and the fragment it re-renders after a write cannot disagree about it.
"""

import sqlite3
from datetime import date, datetime, timedelta
from typing import Any

from music_tools.db import repository as repo
from music_tools.domain import catalogue, media
from music_tools.domain.models import DaySummary, Exercise, Module, PracticeEntry
from music_tools.domain.session import (
    current_entry,
    day_summary,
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


def running_first(
    exercises: list[Exercise], *, conn: sqlite3.Connection, now: datetime
) -> list[Exercise]:
    """The exercise being practised at the top of its queue; the order is kept.

    The queue is ordered by due date, and starting a row does not move it, so
    the one being played would stay wherever it happened to be.
    """
    running = running_entry(conn, now=now)
    if running is None or running.exercise_id is None:
        return exercises
    active = [row for row in exercises if row.id == running.exercise_id]
    return active + [row for row in exercises if row.id != running.exercise_id]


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
            media.exercise_media(conn, exercise_id=exercise.id)
            if exercise is not None
            else []
        ),
    }


def day_ended(conn: sqlite3.Connection, *, now: datetime) -> bool:
    """Whether the player has said they are done for today."""
    record = repo.get_day(conn, practice_day_for(now))
    return record is not None and record.ended_at is not None


def is_live_day(conn: sqlite3.Connection, *, day: date, now: datetime) -> bool:
    """Today's log as it is being practised: today, and not ended by hand."""
    return day == practice_day_for(now) and not day_ended(conn, now=now)


def today_context(conn: sqlite3.Connection, *, now: datetime) -> dict[str, Any]:
    """Today's block and totals, and the days behind it — the whole of `GET /`.

    A day that has been ended is no longer today's: it is the first of the days
    behind it, and today's log and totals start blank until something is
    started on it again.
    """
    today = practice_day_for(now)
    ended = day_ended(conn, now=now)
    summary = DaySummary(day=today) if ended else day_summary(conn, day=today, now=now)
    page = chrome(conn, now=now)
    running = page["running"]
    if running is not None and running.exercise_id is None:
        # START's line: the picker sits under it until a row claims it.
        page |= picker_context(conn, now=now)
    return {
        **page,
        "day": today,
        "summary": summary,
        "day_ended": ended,
        "day_has_entries": bool(summary.entries),
        "live": now,
        "modules_by_id": modules_by_id(conn),
        **history_context(
            conn, now=now, before=today + timedelta(days=1) if ended else today
        ),
    }


def day_context(
    conn: sqlite3.Connection, *, now: datetime, day: date
) -> dict[str, Any]:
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
    }


def history_context(
    conn: sqlite3.Connection, *, now: datetime, before: date
) -> dict[str, Any]:
    """One page of finished days, and the date the next page starts from.

    One row more than the page is read, and thrown away: it is the cheapest
    way to know whether there is anything left to ask for, which is all the
    "load more" button needs.
    """
    days = recent_days(conn, before=before, limit=PAGE_OF_DAYS + 1, now=now)
    shown = days[:PAGE_OF_DAYS]
    return {
        "group_order": group_order(conn),
        "bar_scale": max(
            (total.seconds for day in shown for total in day.groups), default=0
        ),
        "history": shown,
        "more_before": days[PAGE_OF_DAYS - 1].day if len(days) > PAGE_OF_DAYS else None,
    }


def modules_by_id(conn: sqlite3.Connection) -> dict[int, Module]:
    """Enough to name the module a due row belongs to, without a join."""
    return {
        module.id: module for module in repo.list_modules(conn, include_archived=True)
    }


def picker_context(
    conn: sqlite3.Connection, *, now: datetime, active: Module | None = None
) -> dict[str, Any]:
    """The module buttons, and — for the open one — its live rows in queue order.

    Overdue first and then by due date is what `exercises_due` already says, so
    the list reads in the order the tab does.
    """
    return {
        "today": practice_day_for(now),
        "picker_modules": repo.list_modules(conn),
        "active": active,
        "picker_rows": (
            repo.exercises_due(conn, module_id=active.id) if active else []
        ),
    }


def row_media(
    conn: sqlite3.Connection, exercises: list[Exercise]
) -> dict[int, list[media.MediaCard]]:
    """Each row's attachments, for the list a module row carries in place of a
    separate media page."""
    return {
        exercise.id: media.exercise_media(conn, exercise_id=exercise.id)
        for exercise in exercises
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

    Raises `catalogue.NotFound` for an address naming something that is not
    there, or an exercise that is not in the module named with it.
    """
    today = practice_day_for(now)
    module = None
    exercises: list[Exercise] = []
    if module_id is not None:
        module = repo.get_module(conn, module_id)
        if module is None:
            raise catalogue.NotFound(f"module {module_id}")
        exercises = [
            row
            for row in repo.exercises_due(
                conn, module_id=module.id, include_archived=True
            )
            if archived or row.archived_at is None
        ]
    exercise = None
    if exercise_id is not None:
        exercise = repo.get_exercise(conn, exercise_id)
        if exercise is None or module is None or exercise.module_id != module.id:
            raise catalogue.NotFound(f"exercise {exercise_id} in that module")
    return {
        **chrome(conn, now=now),
        "summaries": catalogue.module_overview(
            conn, today=today, include_archived=archived
        ),
        "module": module,
        "module_size": len(
            repo.exercises_due(conn, module_id=module.id, include_archived=True)
        )
        if module
        else 0,
        "edit": edit and module is not None,
        "exercises": exercises,
        "exercise": exercise,
        **(card_context(conn, exercise) if exercise else {}),
        "archived": archived,
    }


def card_context(conn: sqlite3.Connection, exercise: Exercise) -> dict[str, Any]:
    """What an exercise's card shows beside its fields: media, studio, targets."""
    cards = media.exercise_media(conn, exercise_id=exercise.id)
    studio = next(
        (card.group for card in cards if card.kind == "file" and card.group), None
    )
    return {
        "cards": cards,
        "studio": studio,
        "targets": [
            module
            for module in repo.list_modules(conn)
            if module.id != exercise.module_id
        ],
    }
