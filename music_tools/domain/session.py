"""Practising: starting an exercise, finishing it, and the day totals.

The log used to be a clock. `doneExercise_` in bass.gs closed one entry and opened the
next, so a session tiled end to end and `start` / "stop the clock" existed to keep the
tiling honest across a break. None of that is left:

- **start** opens an entry, immediately visible in the day log with the
  exercise's material on it.
- **done** closes that entry and moves the schedule on.
- **discard** takes a false start out again.

Two rules survive the change. **One entry runs at a time**: starting the next
closes the one before it at that instant — it was attributed when it was
started, so closing it is honest — and closing it says `done` for it, on the
normal interval: the sheet's chained log is back, because nothing else is ever
going to move that exercise's schedule. Only **discard** closes a line without
scheduling it. And
**time nobody attributed is not practice time**: the gaps between entries are
gaps, nothing re-tiles, and an entry left running from an earlier day is
discarded rather than closed at an invented moment.

The clock is always an argument. Nothing in this module calls
`datetime.now()`; `web/deps.py` is the only place that does.

Every write the player makes is one undo step (`domain/undo.py`).
"""

import random
import sqlite3
from datetime import date, datetime, timedelta

from music_tools.db import repository as repo
from music_tools.db.connection import transaction
from music_tools.domain import undo
from music_tools.domain.models import (
    DaySummary,
    DoneResult,
    Exercise,
    GroupTotal,
    PracticeDay,
    PracticeEntry,
    StartResult,
)
from music_tools.domain.scheduling import (
    Algorithm,
    next_due,
    practice_day_for,
)
from music_tools.domain.tempo import parse_tempo


class UnknownExercise(LookupError):
    """No exercise with that id."""


class UnknownEntry(LookupError):
    """No day-log entry with that id."""


class EntryRunning(RuntimeError):
    """The entry is the one being practised; `done` and `discard` move it."""


class EntryClosed(RuntimeError):
    """The entry is already finished, so there is nothing to close or drop."""


#: What a line is called when it was started with nothing said about it.
DEFAULT_DESCRIPTION = "Practice"


def start_day(
    conn: sqlite3.Connection, *, now: datetime, notes: str | None = None
) -> PracticeDay:
    """`New Day`: open the day `now` falls in. No entry, and no clock.

    Starting an exercise opens the day it falls in anyway, so this is only for
    a day that wants notes on it before anything is played.
    """
    with undo.step(conn, label="open the day", now=now):
        return _start_day(conn, now=now, notes=notes)


def end_day(conn: sqlite3.Connection, *, now: datetime) -> PracticeDay | None:
    """Done for the day: its log moves into the history, and today starts blank.

    Nothing is deleted or rewritten — the day is only stamped, and starting
    anything on it clears the stamp again. Something still running has to be
    finished or discarded first: ending the day would otherwise leave a line
    with no end in the history. A day with nothing logged has nothing to end,
    so it is `None` and no day is opened.
    """
    with undo.step(conn, label="END", now=now):
        day = repo.get_day(conn, practice_day_for(now))
        if day is None or not repo.entries_for_day(conn, day.id):
            return None
        if repo.running_entry(conn, day_id=day.id) is not None:
            raise EntryRunning(day.id)
        return repo.set_day_ended(conn, day.id, now)


def reopen_day(conn: sqlite3.Connection, *, now: datetime) -> PracticeDay | None:
    """Back to practising today: clear the end, and the log is today's again."""
    with undo.step(conn, label="reopen the day", now=now):
        day = repo.get_day(conn, practice_day_for(now))
        if day is None:
            return None
        return _reopened(conn, day)


def current_entry(conn: sqlite3.Connection, *, now: datetime) -> PracticeEntry | None:
    """What is being practised right now, if anything.

    An entry left running from an earlier day is not it: that is time nobody
    attributed, and the next start discards it.
    """
    return _running_for(conn, now=now)


def start_exercise(
    conn: sqlite3.Connection, *, exercise_id: int, now: datetime, rng: random.Random
) -> StartResult:
    """Playing this now: open an entry for it, and show it in the day log.

    The line is snapshotted here rather than when it closes, because this is
    when it becomes visible: what it says is what the exercise was called when
    you sat down to it, whatever happens to the row afterwards. This exercise's
    own schedule is not touched — `finish_entry` is what moves that — but the
    entry this start closes is scheduled as though `done` had been said for it,
    on the normal interval, which is why the rng is wanted here.

    Starting the exercise that is already running is nothing at all: the line
    keeps the time it really began at. The click is as likely to mean "this is
    the one" as it is to mean "again from here", and restarting would lose the
    minutes played.

    The START button's line — unattached, and still called `Practice` — is a
    placeholder for the tune not yet chosen, so starting one claims it: it
    becomes this exercise's, keeps the time START was pressed, and runs on. A
    line given a name of its own (`start --ad-hoc warm-up`) is closed instead.
    """
    with undo.step(conn, label="start", now=now) as current:
        exercise = repo.get_exercise(conn, exercise_id)
        if exercise is None:
            raise UnknownExercise(exercise_id)
        current.label = f"start {exercise.name}"
        running = _running_for(conn, now=now)
        if running is not None and running.exercise_id == exercise_id:
            return StartResult(entry=running, closed=None)
        if (
            running is not None
            and running.exercise_id is None
            and running.description == DEFAULT_DESCRIPTION
        ):
            return StartResult(entry=_claim(conn, running, exercise), closed=None)
        day = _start_day(conn, now=now)
        closed = _close_running(conn, day_id=day.id, now=now, rng=rng)
        return StartResult(
            entry=_open(conn, exercise, day_id=day.id, now=now), closed=closed
        )


def switch_exercise(
    conn: sqlite3.Connection,
    *,
    entry_id: int,
    exercise_id: int,
    algorithm: Algorithm | None,
    now: datetime,
    rng: random.Random,
) -> PracticeEntry:
    """On to another exercise, saying how the running line ends.

    `algorithm` finishes it and moves its schedule, as `finish_entry` does;
    `None` discards it, as `discard_entry` does. Then the next one starts now.
    It is one transaction, so a refusal leaves the running line as it was.
    """
    with undo.step(conn, label="switch", now=now) as current:
        entry = repo.get_entry(conn, entry_id)
        if entry is None:
            raise UnknownEntry(entry_id)
        if entry.ended_at is not None:
            raise EntryClosed(entry_id)
        exercise = repo.get_exercise(conn, exercise_id)
        if exercise is None:
            raise UnknownExercise(exercise_id)
        current.label = f"switch to {exercise.name}"
        if algorithm is None:
            repo.delete_entry(conn, entry.id)
        else:
            _finish(conn, entry, algorithm=algorithm, now=now, rng=rng)
        day = _start_day(conn, now=now)
        return _open(conn, exercise, day_id=day.id, now=now)


def _open(
    conn: sqlite3.Connection, exercise: Exercise, *, day_id: int, now: datetime
) -> PracticeEntry:
    """A new line for an exercise, snapshotted as it reads now."""
    module = repo.get_module(conn, exercise.module_id)
    tempo = parse_tempo(exercise.speed or "", target_bpm=exercise.target_bpm)
    return repo.create_entry(
        conn,
        day_id=day_id,
        started_at=now,
        exercise_id=exercise.id,
        description=exercise.name,
        speed=exercise.speed,
        bpm=tempo.bpm,
        log_group=module.log_group if module else None,
        notes=exercise.notes,
    )


def start_ad_hoc(
    conn: sqlite3.Connection,
    *,
    description: str,
    now: datetime,
    rng: random.Random,
    log_group: str | None = None,
    speed: str | None = None,
    notes: str | None = None,
) -> StartResult:
    """Start something the catalogue does not know about: a warm-up, a jam.

    `start_exercise` with a description typed in instead of an exercise to
    snapshot, so there is nothing to schedule when it finishes. The entry it
    closes is scheduled, though, exactly as `start_exercise` schedules it.
    """
    with undo.step(conn, label=f"start {description}", now=now):
        day = _start_day(conn, now=now)
        closed = _close_running(conn, day_id=day.id, now=now, rng=rng)
        entry = repo.create_entry(
            conn,
            day_id=day.id,
            started_at=now,
            description=description,
            log_group=log_group,
            speed=speed,
            notes=notes,
        )
        return StartResult(entry=entry, closed=closed)


def finish_entry(
    conn: sqlite3.Connection,
    *,
    entry_id: int,
    algorithm: Algorithm,
    now: datetime,
    rng: random.Random,
    notes: str | None = None,
) -> DoneResult:
    """Done with it: close the entry, and move the schedule it belongs to.

    The snapshot the start took is left as it was; only the end — and a note,
    if one is given — is written now. An ad-hoc entry has no exercise, so
    there is nothing to schedule and the line is simply closed.
    """
    with undo.step(conn, label="done", now=now) as current:
        entry = repo.get_entry(conn, entry_id)
        if entry is None:
            raise UnknownEntry(entry_id)
        if entry.ended_at is not None:
            raise EntryClosed(entry_id)
        current.label = done_label(entry.description, algorithm)
        return _finish(conn, entry, algorithm=algorithm, now=now, rng=rng, notes=notes)


def _finish(
    conn: sqlite3.Connection,
    entry: PracticeEntry,
    *,
    algorithm: Algorithm,
    now: datetime,
    rng: random.Random,
    notes: str | None = None,
) -> DoneResult:
    """Close a running entry and move its schedule, inside a transaction.

    The body `finish_entry` and `_close_running` share: `done` said out loud,
    and `done` said by starting the next thing.
    """
    exercise = (
        repo.get_exercise(conn, entry.exercise_id)
        if entry.exercise_id is not None
        else None
    )
    closed = repo.close_entry(
        conn,
        entry.id,
        ended_at=now,
        **({"notes": notes} if notes is not None else {}),
    )
    if exercise is None:
        return DoneResult(exercise=None, closed=closed)

    tempo = parse_tempo(exercise.speed or "", target_bpm=exercise.target_bpm)
    count = exercise.practiced_count + 1
    # HOLD's scan skips the row being scheduled and ROTATE's does not; the
    # sheet's two scans disagree on exactly this.
    dues = repo.module_dues(
        conn,
        module_id=exercise.module_id,
        excluding=exercise.id if algorithm is Algorithm.HOLD else None,
    )
    due = next_due(
        algorithm=algorithm,
        count=count,
        last_practiced=now.date(),
        ratio=tempo.ratio,
        module_dues=dues,
        rng=rng,
        current_due=exercise.next_due,
    )
    updated = repo.update_exercise(
        conn,
        exercise.id,
        practiced_count=count,
        last_practiced=now.date(),
        next_due=due,
    )
    return DoneResult(exercise=updated, closed=closed)


def stop_exercise(
    conn: sqlite3.Connection,
    *,
    exercise_id: int,
    algorithm: Algorithm,
    now: datetime,
    rng: random.Random,
    notes: str | None = None,
) -> DoneResult | None:
    """`finish_entry` addressed to an exercise rather than to a line of the log.

    Every row carries a stop button, so a stop while something else is running
    is a click on the wrong row: nothing happens. The exception is a line that
    belongs to no exercise — the START button's — which the row stopped is
    claimed by: that is what was being practised. With **nothing** running it
    is the start that was never clicked — the player went on playing after
    stopping the last thing — so the line is written backwards from the stop:
    it opens a microsecond after the last line of the day closed, and closes
    now. The gap since the last line is what was practised, so attributing it
    is honest; inventing one before there is a line to follow on from is not,
    and a day with nothing logged in it yet writes nothing.
    """
    with undo.step(conn, label="done", now=now) as current:
        exercise = repo.get_exercise(conn, exercise_id)
        if exercise is not None:
            current.label = done_label(exercise.name, algorithm)
        return _stop(
            conn,
            exercise_id=exercise_id,
            algorithm=algorithm,
            now=now,
            rng=rng,
            notes=notes,
        )


def done_label(name: str | None, algorithm: Algorithm) -> str:
    """What the undo button says for a stop: `done le freak`, `done x (short)`."""
    suffix = "" if algorithm is Algorithm.NORMAL else f" ({algorithm})"
    return f"done {name or DEFAULT_DESCRIPTION}{suffix}"


def _stop(
    conn: sqlite3.Connection,
    *,
    exercise_id: int,
    algorithm: Algorithm,
    now: datetime,
    rng: random.Random,
    notes: str | None,
) -> DoneResult | None:
    """The body of `stop_exercise`, inside its step."""
    running = _running_for(conn, now=now)
    if running is not None:
        if running.exercise_id is None:
            return _claim_and_finish(
                conn,
                running,
                exercise_id=exercise_id,
                algorithm=algorithm,
                now=now,
                rng=rng,
                notes=notes,
            )
        if running.exercise_id != exercise_id:
            return None
        return finish_entry(
            conn,
            entry_id=running.id,
            algorithm=algorithm,
            now=now,
            rng=rng,
            notes=notes,
        )
    return _backfill(
        conn,
        exercise_id=exercise_id,
        algorithm=algorithm,
        now=now,
        rng=rng,
        notes=notes,
    )


def _claim_and_finish(
    conn: sqlite3.Connection,
    entry: PracticeEntry,
    *,
    exercise_id: int,
    algorithm: Algorithm,
    now: datetime,
    rng: random.Random,
    notes: str | None = None,
) -> DoneResult:
    """Give an unattached running line to the exercise, then close it as its own.

    The START button opens a line before anyone has said what is being played;
    stopping a row says it. The line keeps the time it began at and a name the
    player typed, and takes the rest — speed, tempo, group — from the exercise
    as `start_exercise` would have, so what is scheduled is what was logged.
    """
    with transaction(conn):
        exercise = repo.get_exercise(conn, exercise_id)
        if exercise is None:
            raise UnknownExercise(exercise_id)
        claimed = _claim(conn, entry, exercise)
        return _finish(
            conn, claimed, algorithm=algorithm, now=now, rng=rng, notes=notes
        )


def _claim(
    conn: sqlite3.Connection, entry: PracticeEntry, exercise: Exercise
) -> PracticeEntry:
    """An unattached line, made the exercise's: its start stays, the rest is
    snapshotted from the exercise as `start_exercise` would have. A name the
    player typed is kept; the placeholder `Practice` gives way to the row's."""
    module = repo.get_module(conn, exercise.module_id)
    tempo = parse_tempo(exercise.speed or "", target_bpm=exercise.target_bpm)
    return repo.update_entry(
        conn,
        entry.id,
        exercise_id=exercise.id,
        description=(
            exercise.name
            if entry.description == DEFAULT_DESCRIPTION
            else entry.description
        ),
        speed=exercise.speed,
        bpm=tempo.bpm,
        log_group=module.log_group if module else None,
    )


def _backfill(
    conn: sqlite3.Connection,
    *,
    exercise_id: int,
    algorithm: Algorithm,
    now: datetime,
    rng: random.Random,
    notes: str | None = None,
) -> DoneResult | None:
    """The start that was never clicked: a line from the last close to now.

    Snapshotted exactly as `start_exercise` snapshots it, then closed and
    scheduled through the same `_finish` a deliberate stop goes through. The
    day is never opened here and no earlier day is tidied: without a line to
    follow on from there is no stretch to attribute, so there is nothing to
    write.
    """
    with transaction(conn):
        exercise = repo.get_exercise(conn, exercise_id)
        if exercise is None:
            raise UnknownExercise(exercise_id)
        day = repo.get_day(conn, practice_day_for(now))
        last_end = last_close(conn, now=now)
        if day is None or last_end is None or last_end >= now:
            return None
        _reopened(conn, day)  # a line written to the day is practice again

        module = repo.get_module(conn, exercise.module_id)
        tempo = parse_tempo(exercise.speed or "", target_bpm=exercise.target_bpm)
        entry = repo.create_entry(
            conn,
            day_id=day.id,
            started_at=last_end + timedelta(microseconds=1),
            exercise_id=exercise.id,
            description=exercise.name,
            speed=exercise.speed,
            bpm=tempo.bpm,
            log_group=module.log_group if module else None,
            notes=exercise.notes,
        )
        return _finish(conn, entry, algorithm=algorithm, now=now, rng=rng, notes=notes)


def last_close(conn: sqlite3.Connection, *, now: datetime) -> datetime | None:
    """When today's last line closed: where a forgotten start would begin.

    None when nothing has closed today, and then a stop with nothing running
    has no stretch to attribute and writes nothing.
    """
    day = repo.get_day(conn, practice_day_for(now))
    return None if day is None else _last_end(conn, day_id=day.id)


def _last_end(conn: sqlite3.Connection, *, day_id: int) -> datetime | None:
    """When the last line of the day closed, or None on an empty day."""
    ends = [
        entry.ended_at
        for entry in repo.entries_for_day(conn, day_id)
        if entry.ended_at is not None
    ]
    return max(ends) if ends else None


def discard_entry(conn: sqlite3.Connection, *, entry_id: int, now: datetime) -> None:
    """A false start: the entry goes, and no time is logged against it.

    The same rule as the entry left running from an earlier day — time nobody
    attributed is not practice time. A finished line is refused: correcting or
    removing one of those is `amend_entry` and `delete_entry`.
    """
    with undo.step(conn, label="discard", now=now) as current:
        entry = repo.get_entry(conn, entry_id)
        if entry is None:
            raise UnknownEntry(entry_id)
        if entry.ended_at is not None:
            raise EntryClosed(entry_id)
        current.label = f"discard {entry.description or DEFAULT_DESCRIPTION}"
        repo.delete_entry(conn, entry.id)


def entry_duration(entry: PracticeEntry, *, now: datetime | None = None) -> int:
    """How long an entry lasted, in seconds.

    An entry that starts at 23:50 and ends at 00:20 crossed midnight and lasted
    30 minutes, not minus 23 hours. A running entry counts up to `now`, and to
    nothing at all when `now` is not the day it belongs to.
    """
    ended = entry.ended_at if entry.ended_at is not None else now
    if ended is None:
        return 0
    if ended < entry.started_at:
        ended += timedelta(days=1)
    return int((ended - entry.started_at).total_seconds())


def day_summary(
    conn: sqlite3.Connection, *, day: date, now: datetime | None = None
) -> DaySummary:
    """A day block with its per-log-group subtotals and its total.

    Subtotals are grouped, not summed over a range of rows, so the groups need
    not be contiguous — which is what `compressRowsToRanges_` was working
    around. Time not yet attributed to a group (the entry running right now)
    counts towards the total but has no subtotal of its own.
    """
    record = repo.get_day(conn, day)
    if record is None:
        return DaySummary(day=day)

    live = now if now is not None and practice_day_for(now) == day else None
    entries = repo.entries_for_day(conn, record.id)

    seconds_by_group: dict[str, int] = {}
    total = 0
    for entry in entries:
        seconds = entry_duration(entry, now=live)
        total += seconds
        if entry.log_group:
            seconds_by_group[entry.log_group] = (
                seconds_by_group.get(entry.log_group, 0) + seconds
            )

    return DaySummary(
        day=day,
        entries=entries,
        groups=[
            GroupTotal(log_group=group, seconds=seconds)
            for group, seconds in seconds_by_group.items()
        ],
        total_seconds=total,
    )


def amend_entry(
    conn: sqlite3.Connection,
    *,
    entry_id: int,
    now: datetime,
    started_at: datetime | None = None,
    ended_at: datetime | None = None,
    description: str | None = None,
    speed: str | None = None,
    log_group: str | None = None,
    notes: str | None = None,
) -> PracticeEntry:
    """Correct a line of the log. Only what is passed is rewritten.

    The log is a record, and the app writes it as practice happens — but the
    record can be wrong: a line left running through supper, a name typed in
    a hurry. Correcting it is a deliberate act, and narrow by design. An entry
    keeps the day it happened on, nothing is deleted, and the entry being
    practised is refused: `finish_entry` and `discard_entry` are what move that
    one, and hand-editing it would put the two out of step.

    Times are passed whole, so an entry that crossed midnight keeps its dates.
    Nothing re-tiles: closing a gap in the middle of a session is the caller's
    business, and the day's total is the sum of its entries either way.
    """
    with undo.step(conn, label="edit log line", now=now) as current:
        entry = repo.get_entry(conn, entry_id)
        if entry is None:
            raise UnknownEntry(entry_id)
        if entry.ended_at is None:
            raise EntryRunning(entry_id)
        current.label = f"edit {entry.description or DEFAULT_DESCRIPTION}"
        fields = {
            "started_at": started_at,
            "ended_at": ended_at,
            "description": description,
            "speed": speed,
            "log_group": log_group,
            "notes": notes,
        }
        given = {name: value for name, value in fields.items() if value is not None}
        return repo.update_entry(conn, entry.id, **given) if given else entry


def delete_entry(conn: sqlite3.Connection, *, entry_id: int, now: datetime) -> None:
    """Take a line out of the log altogether.

    For the block that should never have been written down — a session logged
    twice, or against the wrong thing entirely. Correcting the line is the
    usual move (`amend_entry`); this is for when there is nothing to correct.
    The entry being practised is refused for the same reason it cannot be
    amended: `discard_entry` is what drops that one.
    """
    with undo.step(conn, label="remove log line", now=now) as current:
        entry = repo.get_entry(conn, entry_id)
        if entry is None:
            raise UnknownEntry(entry_id)
        if entry.ended_at is None:
            raise EntryRunning(entry_id)
        current.label = f"remove {entry.description or DEFAULT_DESCRIPTION}"
        repo.delete_entry(conn, entry.id)


def recent_days(
    conn: sqlite3.Connection, *, before: date, limit: int, now: datetime | None = None
) -> list[DaySummary]:
    """A page of finished days, most recent first, each with its own totals.

    `before` is exclusive, so passing the last day of one page reads the next:
    that is the whole of the pagination, and it needs no offset and no count.
    """
    return [
        day_summary(conn, day=record.day, now=now)
        for record in repo.days_before(conn, before=before, limit=limit)
    ]


def format_duration(seconds: int) -> str:
    """`00:53`, the way the sheet's TIME column read."""
    minutes = seconds // 60
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def format_due(due: date | None) -> str:
    """The due date as the sheet showed it, or an em dash for undated rows."""
    return due.isoformat() if due else "—"


def format_when(due: date | None, today: date) -> str:
    """`3 days overdue`, `due today`, `in 30 days`."""
    if due is None:
        return "no due date"
    days = (due - today).days
    if days == 0:
        return "due today"
    if days < 0:
        return f"{-days} day{'s' if days != -1 else ''} overdue"
    return f"in {days} day{'s' if days != 1 else ''}"


def _start_day(
    conn: sqlite3.Connection, *, now: datetime, notes: str | None = None
) -> PracticeDay:
    """The body of `start_day`, for callers already inside a transaction."""
    today = practice_day_for(now)
    day = repo.get_day(conn, today) or repo.create_day(conn, day=today, notes=notes)
    day = _reopened(conn, day)
    for stale in repo.running_entries_before(conn, day_id=day.id):
        # The dangling FROM the sheet left behind: time that was never
        # attributed, and cannot be closed at an invented moment.
        repo.delete_entry(conn, stale.id)
    return day


def _reopened(conn: sqlite3.Connection, day: PracticeDay) -> PracticeDay:
    """The day, with any end cleared: whatever wrote to it is practising again."""
    if day.ended_at is None:
        return day
    return repo.set_day_ended(conn, day.id, None)


def _running_for(conn: sqlite3.Connection, *, now: datetime) -> PracticeEntry | None:
    """`current_entry`, for callers already holding a transaction open."""
    day = repo.get_day(conn, practice_day_for(now))
    return repo.running_entry(conn, day_id=day.id) if day else None


def _close_running(
    conn: sqlite3.Connection, *, day_id: int, now: datetime, rng: random.Random
) -> PracticeEntry | None:
    """One entry at a time: starting the next closes whatever was running.

    It was attributed when it was started, so closing it at this instant is
    honest, and it is scheduled here too, on the normal interval — the sheet
    chained its log the same way. Nothing else would ever move that exercise:
    the player has gone on to the next thing. A choice other than `normal` is
    what `finish_entry` is for, and a line that should not be scheduled at all
    is `discard_entry`.
    """
    running = repo.running_entry(conn, day_id=day_id)
    if running is None:
        return None
    return _finish(conn, running, algorithm=Algorithm.NORMAL, now=now, rng=rng).closed
