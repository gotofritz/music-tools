"""Stored drills: kept, checked as they are typed, and rendered.

A drill hangs off a media group, so its tracks are the group's members, its bars and
beats are the group's markers, read afresh each time, and its speed, unless the script
says one, is the exercise's. Score time is the tune's own.
"""

import sqlite3
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path

from music_tools.db import repository as repo
from music_tools.domain import media, undo
from music_tools.domain import render as renders
from music_tools.domain.drill_render import Member, render_timeline
from music_tools.domain.loopscript import ScriptError, Timeline, compile_script
from music_tools.domain.loopscript.score import NoBarsError, Score
from music_tools.domain.models import Drill, Exercise, MediaSource
from music_tools.domain.tempo import parse_tempo


class UnknownDrillError(LookupError):
    """No drill, or no group, with that id."""


class BadDrillError(ValueError):
    """A drill that cannot be made as asked: no name, or none picked to delete."""


class DrillProblemError(RuntimeError):
    """The world has moved under a stored drill: a file gone, markers unreadable."""


@dataclass(frozen=True)
class Located:
    """A script error, for the page: where, what, and both as one line."""

    line: int
    column: int
    message: str
    text: str


@dataclass(frozen=True)
class Pass:
    """One clip as the page draws it.

    How long, whether anything sounds, and whether it starts a pass or
    continues one a level lane split.
    """

    length: float
    silent: bool
    opens: bool = True


@dataclass
class Check:
    """Everything the editor shows under the script, from one compile."""

    error: Located | None = None
    problem: str | None = None  # the files, not the script
    warnings: list[str] = field(default_factory=list)
    duration: float = 0.0
    passes: list[Pass] = field(default_factory=list)
    tracks: list[str] = field(default_factory=list)
    names: tuple[str, ...] = ()  # ('M1–M16', 'B1–B64'): each kind the set has


@dataclass(frozen=True)
class _Context:
    exercise: Exercise
    members: list[MediaSource]
    paths: list[Path]
    score: Score


# Keeping them


def create(
    conn: sqlite3.Connection,
    *,
    group_id: int,
    name: str,
    now: datetime,
) -> Drill:
    """A new, empty drill on a group, reading the group's markers."""
    if repo.get_media_group(conn, group_id) is None:
        raise UnknownDrillError(group_id)
    called = _name(name)
    with undo.step(conn, label=f"add drill {called}", now=now):
        return repo.create_drill(conn, group_id=group_id, name=called, created_at=now)


def get(conn: sqlite3.Connection, drill_id: int) -> Drill:
    """The drill with this id, or `UnknownDrillError`."""
    drill = repo.get_drill(conn, drill_id)
    if drill is None:
        raise UnknownDrillError(drill_id)
    return drill


#: A note keeps this many changes, the newest last, under `MORE` if there were more.
NOTE_LINES = 5
MORE = "and more changes before these:"


def for_group(conn: sqlite3.Connection, *, group_id: int) -> list[Drill]:
    """A track set's drills, by name."""
    return repo.drills_for_group(conn, group_id=group_id)


def save(
    conn: sqlite3.Connection,
    *,
    drill_id: int,
    now: datetime,
    name: str | None = None,
    source: str | None = None,
) -> Drill:
    """Rename it, or change its script. A script is kept whether it compiles or not."""
    drill = get(conn, drill_id)
    fields: dict[str, object] = {}
    if name is not None and _name(name) != drill.name:
        fields["name"] = _name(name)
    if source is not None and source != drill.source:
        fields["source"] = source
        fields["note"] = None  # written since the markers changed
    if not fields:  # render saves first: an unchanged drill is not a step
        return drill
    fields["updated_at"] = now
    with undo.step(conn, label=f"save drill {drill.name}", now=now):
        return repo.update_drill(conn, drill_id, **fields)


def dismiss_note(conn: sqlite3.Connection, *, drill_id: int, now: datetime) -> Drill:
    """The player has checked the drill since its markers changed."""
    drill = get(conn, drill_id)
    if drill.note is None:
        return drill
    with undo.step(conn, label=f"dismiss the note on {drill.name}", now=now):
        return repo.update_drill(conn, drill_id, note=None)


def note_changes(
    conn: sqlite3.Connection, *, group_id: int, lines: list[str], now: datetime
) -> None:
    """Add a marker write's changes to every drill of the set, in the write's step."""
    with undo.step(conn, label="", now=now):
        _note(conn, group_id=group_id, lines=lines)


def _note(conn: sqlite3.Connection, *, group_id: int, lines: list[str]) -> None:
    for drill in repo.drills_for_group(conn, group_id=group_id):
        kept = (drill.note or "").splitlines()
        more = bool(kept) and kept[0] == MORE
        kept = [*kept[more:], *lines]
        if len(kept) > NOTE_LINES:
            more, kept = True, kept[-NOTE_LINES:]
        repo.update_drill(conn, drill.id, note="\n".join([MORE] * more + kept))


def delete(conn: sqlite3.Connection, *, drill_id: int, now: datetime) -> None:
    """Delete the drill, as one undo step."""
    drill = get(conn, drill_id)
    with undo.step(conn, label=f"delete drill {drill.name}", now=now):
        repo.delete_drill(conn, drill_id)


def delete_many(
    conn: sqlite3.Connection, *, group_id: int, drill_ids: list[int], now: datetime
) -> None:
    """The drills picked in a set's studio, gone in one undo step."""
    if not drill_ids:
        raise BadDrillError("pick a drill to delete")
    going = [get(conn, drill_id) for drill_id in drill_ids]
    if any(drill.group_id != group_id for drill in going):
        raise UnknownDrillError(group_id)
    label = f"delete drill {going[0].name}" if len(going) == 1 else ""
    with undo.step(conn, label=label or f"delete {len(going)} drills", now=now):
        for drill in going:
            repo.delete_drill(conn, drill.id)


def _name(name: str) -> str:
    if not name.strip():
        raise BadDrillError("a drill needs a name")
    return name.strip()


# Using them


def check(conn: sqlite3.Connection, *, drill_id: int, source: str) -> Check:
    """Compile `source` against the drill's markers and tracks, for the editor.

    Never raises for the script or the files: whatever is wrong is the answer.
    """
    drill = get(conn, drill_id)
    tracks = [_track_name(member) for member in _members(conn, drill)]
    try:
        context = _context(conn, drill)
    except DrillProblemError as problem:
        return Check(problem=str(problem), tracks=tracks)
    result = Check(tracks=tracks, names=_names(context.score))
    try:
        timeline = _compile(source, context)
    except ScriptError as error:
        result.error = Located(error.line, error.column, error.message, str(error))
        return result
    result.warnings = timeline.warnings
    result.duration = timeline.duration
    result.passes = [
        Pass(
            clip.length,
            all(level == 0.0 for level in clip.levels),
            clip.opens_pass,
        )
        for clip in timeline.clips
    ]
    return result


def render(conn: sqlite3.Connection, *, drill_id: int, cache: Path | None = None) -> Path:
    """The saved script, rendered to a cached wav.

    Raises `ScriptError` for the script, `DrillProblemError` for missing files or
    a set with no bars, and `render.RenderError` when ffmpeg refuses.
    """
    drill = get(conn, drill_id)
    context = _context(conn, drill)
    timeline = _compile(drill.source, context)
    if timeline.speed is None:
        timeline = replace(timeline, speed=_exercise_speed(context.exercise))
    members = [
        Member(path, gain=member.gain, muted=member.muted, offset_ms=member.offset_ms)
        for member, path in zip(context.members, context.paths, strict=True)
    ]
    return render_timeline(
        timeline,
        members=members,
        cache=cache or renders.cache_dir(),
    )


def _compile(source: str, context: _Context) -> Timeline:
    return compile_script(
        source,
        score=context.score,
        tracks=[_track_name(member) for member in context.members],
        target_bpm=context.exercise.target_bpm,
    )


def _members(conn: sqlite3.Connection, drill: Drill) -> list[MediaSource]:
    return repo.media_sources_in_group(conn, group_id=drill.group_id)


def _context(conn: sqlite3.Connection, drill: Drill) -> _Context:
    """The drill's exercise, tracks and score, or `DrillProblemError` saying why not."""
    group = repo.get_media_group(conn, drill.group_id)
    exercise = repo.get_exercise(conn, group.exercise_id) if group else None
    members = _members(conn, drill)
    if exercise is None or not members:
        raise DrillProblemError("this drill's tracks have been removed")
    paths = [_present(member.path or "") for member in members]
    try:
        length = renders.duration_seconds(paths[0])
    except renders.RenderError as unreadable:
        raise DrillProblemError(str(unreadable)) from None
    try:
        score = Score.of(repo.markers_for_group(conn, group_id=drill.group_id), length)
    except NoBarsError as none:
        raise DrillProblemError(f"this set has {none}") from None
    return _Context(exercise, members, paths, score)


def _present(path: str) -> Path:
    try:
        resolved = media.resolve_within_roots(path)
    except media.OutsideRootsError as outside:
        raise DrillProblemError(str(outside)) from None
    if not resolved.is_file():
        raise DrillProblemError(f"{path} is not there")
    return resolved


def _track_name(member: MediaSource) -> str:
    """What a script calls a track: its label, or its file's stem.

    `drums`, which is what anyone would type, rather than `drums.wav`.
    """
    return member.label or Path(member.path or "").stem


def _names(score: Score) -> tuple[str, ...]:
    """The counted names a script can use, one run for each kind the set has."""
    return tuple(
        f"{letter}1–{letter}{count}" if count > 1 else f"{letter}1"
        for letter, count in score.counts.items()
        if count
    )


def _exercise_speed(exercise: Exercise) -> float:
    """The row's own speed as a render can make it; full speed when it has none."""
    ratio = parse_tempo(exercise.speed or "", exercise.target_bpm).ratio
    if ratio is None:
        return 1.0
    return min(renders.MAX_SPEED, max(renders.MIN_SPEED, round(ratio, 2)))
