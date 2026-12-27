"""Stored loop scripts: kept, checked as they are typed, and rendered.

Step 5 of docs/plans/11-loop-script.md. A loop hangs off a media group, so its
tracks are the group's members and its speed, unless the script says one, is
the exercise's. Until Phase 6 stores markers, a loop reads them from a
Transcribe! export named on the loop. Its timestamps are the file's own, so
score time 0.0 — the first marker — is `origin` seconds into every member.
"""

import sqlite3
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path

import click

from music_tools.db import repository as repo
from music_tools.domain import media
from music_tools.domain import render as renders
from music_tools.domain.loop_render import Member, render_timeline
from music_tools.domain.loopscript import ScriptError, Timeline, compile_script
from music_tools.domain.models import Exercise, LoopScript, MediaSource
from music_tools.domain.tempo import parse_tempo
from music_tools.loop import Score, parse_markers


class UnknownLoop(LookupError):
    """No loop, or no group, with that id."""


class BadLoop(ValueError):
    """A loop that cannot be made as asked: no name, or a marker file refused."""


class LoopProblem(RuntimeError):
    """The world has moved under a stored loop: a file gone, markers unreadable."""


@dataclass(frozen=True)
class Located:
    """A script error, for the page: where, what, and both as one line."""

    line: int
    column: int
    message: str
    text: str


@dataclass(frozen=True)
class Pass:
    """One clip as the page draws it: how long, whether anything sounds, and
    whether it starts a pass or continues one a level lane split."""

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
    bars: str | None = None  # 'BAR1–BAR16'
    cues: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class _Context:
    exercise: Exercise
    members: list[MediaSource]
    paths: list[Path]
    score: Score
    origin: float


# Keeping them


def create(
    conn: sqlite3.Connection,
    *,
    group_id: int,
    name: str,
    marker_path: str,
    now: datetime,
) -> LoopScript:
    """A new, empty loop on a group, reading markers from `marker_path`."""
    if repo.get_media_group(conn, group_id) is None:
        raise UnknownLoop(group_id)
    return repo.create_loop_script(
        conn,
        group_id=group_id,
        name=_name(name),
        marker_path=str(_marker_file(marker_path)),
        created_at=now,
    )


def get(conn: sqlite3.Connection, loop_id: int) -> LoopScript:
    loop = repo.get_loop_script(conn, loop_id)
    if loop is None:
        raise UnknownLoop(loop_id)
    return loop


def for_group(conn: sqlite3.Connection, *, group_id: int) -> list[LoopScript]:
    return repo.loop_scripts_for_group(conn, group_id=group_id)


def save(
    conn: sqlite3.Connection,
    *,
    loop_id: int,
    now: datetime,
    name: str | None = None,
    source: str | None = None,
) -> LoopScript:
    """Rename it, or change its script. A script is kept whether it compiles or not."""
    get(conn, loop_id)
    fields: dict[str, object] = {"updated_at": now}
    if name is not None:
        fields["name"] = _name(name)
    if source is not None:
        fields["source"] = source
    return repo.update_loop_script(conn, loop_id, **fields)


def delete(conn: sqlite3.Connection, *, loop_id: int) -> None:
    get(conn, loop_id)
    repo.delete_loop_script(conn, loop_id)


def _name(name: str) -> str:
    if not name.strip():
        raise BadLoop("a loop needs a name")
    return name.strip()


def _marker_file(path: str) -> Path:
    try:
        resolved = media.resolve_within_roots(path)
    except media.OutsideRoots as outside:
        raise BadLoop(str(outside)) from None
    if not resolved.is_file():
        raise BadLoop(f"{path} is not there")
    return resolved


# Using them


def check(conn: sqlite3.Connection, *, loop_id: int, source: str) -> Check:
    """Compile `source` against the loop's markers and tracks, for the editor.

    Never raises for the script or the files: whatever is wrong is the answer.
    """
    loop = get(conn, loop_id)
    tracks = [_track_name(member) for member in _members(conn, loop)]
    try:
        context = _context(conn, loop)
    except LoopProblem as problem:
        return Check(problem=str(problem), tracks=tracks)
    result = Check(
        tracks=tracks,
        bars=_bar_range(context.score),
        cues=[block.name for block in context.score.textblocks],
    )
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


def render(
    conn: sqlite3.Connection, *, loop_id: int, cache: Path | None = None
) -> Path:
    """The saved script, rendered to a cached wav.

    Raises `ScriptError` for the script, `LoopProblem` for missing files or
    unreadable markers, and `render.RenderError` when ffmpeg refuses.
    """
    loop = get(conn, loop_id)
    context = _context(conn, loop)
    timeline = _compile(loop.source, context)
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
        origin=context.origin,
    )


def _compile(source: str, context: _Context) -> Timeline:
    return compile_script(
        source,
        score=context.score,
        tracks=[_track_name(member) for member in context.members],
        target_bpm=context.exercise.target_bpm,
    )


def _members(conn: sqlite3.Connection, loop: LoopScript) -> list[MediaSource]:
    return repo.media_sources_in_group(conn, group_id=loop.group_id)


def _context(conn: sqlite3.Connection, loop: LoopScript) -> _Context:
    """The loop's exercise, tracks and score, or `LoopProblem` naming what is gone."""
    group = repo.get_media_group(conn, loop.group_id)
    exercise = repo.get_exercise(conn, group.exercise_id) if group else None
    members = _members(conn, loop)
    if exercise is None or not members:
        raise LoopProblem("this loop's tracks have been removed")
    paths = [_present(member.path or "") for member in members]
    score, origin = score_for(_present(loop.marker_path), paths[0], whole=True)
    return _Context(exercise, members, paths, score, origin)


def score_for(markers: Path, audio: Path, *, whole: bool) -> tuple[Score, float]:
    """The score a marker export describes, and where its 0.0 falls in `audio`.

    `whole`: the markers' timestamps are the file's own, so score time 0.0 —
    the first marker — is that far into it. Otherwise `audio` is a snippet cut
    in Transcribe! starting at the first marker, as the old `loop` CLI took
    it, and score time is file time.
    """
    try:
        entries = parse_markers(markers)
        if not entries:
            raise LoopProblem(f"{markers} has no markers in it")
        origin = entries[0][0] if whole else 0.0
        length = renders.duration_seconds(audio)
        return Score.build(entries, length - origin), origin
    except click.ClickException as refused:
        raise LoopProblem(f"{markers.name}: {refused.message}") from None
    except renders.RenderError as unreadable:
        raise LoopProblem(str(unreadable)) from None


def render_files(
    source: str,
    *,
    audio: list[Path],
    markers: Path,
    whole: bool,
    cache: Path | None = None,
) -> tuple[Timeline, Path]:
    """A script over files named directly, no database: `practice loop`.

    Tracks are called by their files' stems, and a script with no `speed`
    plays at full speed — there is no exercise to take one from.
    """
    score, origin = score_for(markers, audio[0], whole=whole)
    timeline = compile_script(source, score=score, tracks=[path.stem for path in audio])
    path = render_timeline(
        timeline,
        members=[Member(path) for path in audio],
        cache=cache or renders.cache_dir(),
        origin=origin,
    )
    return timeline, path


def _present(path: str) -> Path:
    try:
        resolved = media.resolve_within_roots(path)
    except media.OutsideRoots as outside:
        raise LoopProblem(str(outside)) from None
    if not resolved.is_file():
        raise LoopProblem(f"{path} is not there")
    return resolved


def _track_name(member: MediaSource) -> str:
    """What a script calls a track: its label, or its file's stem.

    `drums`, which is what anyone would type, rather than `drums.wav`.
    """
    return member.label or Path(member.path or "").stem


def _bar_range(score: Score) -> str:
    first = score.numbered_from
    return f"BAR{first}–BAR{first + len(score.bars) - 1}"


def _exercise_speed(exercise: Exercise) -> float:
    """The row's own speed as a render can make it; full speed when it has none."""
    ratio = parse_tempo(exercise.speed or "", exercise.target_bpm).ratio
    if ratio is None:
        return 1.0
    return min(renders.MAX_SPEED, max(renders.MIN_SPEED, round(ratio, 2)))
