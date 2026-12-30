"""The studio console: a command script run once against a track set.

Every command is an existing write of `markers`, `loops` or `drills`, each
its own step; the run wraps them in one outer `undo.step`, so they nest and
undo as one, and an error anywhere rolls the lot back. Names are looked up
again before each line, so a line sees what the lines before it renumbered.
"""

import sqlite3
from datetime import datetime

from music_tools.db import repository as repo
from music_tools.domain import drills, loops, markers, undo
from music_tools.domain.loopscript.commands import (
    Command,
    DeleteDrill,
    DeleteLoop,
    DeleteMarkers,
    MakeLoop,
    MoveTo,
    Nudge,
    Rename,
    Target,
    WriteDrill,
    parse_commands,
)
from music_tools.domain.loopscript.errors import ScriptError
from music_tools.domain.loopscript.parse import Address, Range, Where
from music_tools.domain.marker_names import Named, rank
from music_tools.domain.models import Marker

#: What a domain write refuses with, turned into an error on the line.
_REFUSALS = (
    markers.BadMarker,
    markers.UnknownMarker,
    loops.BadLoop,
    loops.UnknownLoop,
    drills.BadDrill,
    drills.UnknownDrill,
)


class UnknownSet(LookupError):
    """No track set with that id."""


def run(conn: sqlite3.Connection, *, group_id: int, source: str, now: datetime) -> int:
    """Run `source` against the set, all of it or none; returns how many commands.

    Raises `ScriptError`, with the line, for a script out of shape or a line
    that cannot be done.
    """
    if repo.get_media_group(conn, group_id) is None:
        raise UnknownSet(group_id)
    commands = parse_commands(source)
    if not commands:
        return 0
    lines = source.splitlines()
    label = (
        f"run {lines[commands[0].where.line - 1].strip()}"
        if len(commands) == 1
        else f"run {len(commands)} commands"
    )
    with undo.step(conn, label=label, now=now):
        for command in commands:
            try:
                _Line(conn, group_id=group_id, now=now).apply(command)
            except _REFUSALS as refused:
                raise _error(str(refused), command.where) from None
    return len(commands)


class _Line:
    """One command, against the set's markers as they are now."""

    def __init__(self, conn: sqlite3.Connection, *, group_id: int, now: datetime):
        self.conn = conn
        self.group_id = group_id
        self.now = now
        self.named = markers.for_group(conn, group_id=group_id)

    def apply(self, command: Command) -> None:
        conn, group, now = self.conn, self.group_id, self.now
        match command:
            case Nudge(target=target, by_ms=by_ms):
                ids = self.ids(target)
                markers.nudge(
                    conn, group_id=group, marker_ids=ids, by_ms=by_ms, now=now
                )
            case MoveTo(target=target, at_ms=at_ms):
                marker = self.marker(target)
                markers.move(conn, marker_id=marker.id, at_ms=at_ms, now=now)
            case Rename(target=target, text=text):
                marker = self.marker(target)
                markers.rename(conn, marker_id=marker.id, name=text, now=now)
            case DeleteMarkers(target=target):
                ids = self.ids(target)
                markers.delete_many(conn, group_id=group, marker_ids=ids, now=now)
            case MakeLoop(range=span):
                start, end = self.loop_ends(span)
                loops.create(conn, group_id=group, start=start, end=end, now=now)
            case DeleteLoop(range=span):
                start, end = self.loop_ends(span)
                found = [
                    one.id
                    for one in repo.loops_for_group(conn, group_id=group)
                    if (one.start_marker_id, one.end_marker_id) == (start, end)
                ]
                if not found:
                    raise _error(f"there is no loop {span.text}", span.where)
                loops.delete_many(conn, group_id=group, loop_ids=found, now=now)
            case WriteDrill(name=name, source=text):
                drill = self.drill(name)
                if drill is None:
                    drill = drills.create(conn, group_id=group, name=name, now=now)
                drills.save(conn, drill_id=drill.id, source=text, now=now)
            case DeleteDrill(name=name, where=where):
                drill = self.drill(name)
                if drill is None:
                    raise _error(f"there is no drill called {name}", where)
                drills.delete(conn, drill_id=drill.id, now=now)

    # Names into markers

    def ids(self, target: Target) -> list[int]:
        if isinstance(target, Address):
            return [self.marker(target).id]
        start, end = self.span(target)
        inside = [
            one.marker.id for one in self.named if start <= one.marker.at_ms < end
        ]
        if not inside:
            raise _error(f"there are no markers in {target.text}", target.where)
        return inside

    def span(self, target: Range) -> tuple[float, float]:
        """From the start of its first end to the start or the end of its last."""
        start = self.end_or_marker(target.start, at_end=False)
        first = 0.0 if start is None else start.marker.at_ms
        if target.end is None:
            return first, self.ends_at(target.start)
        if target.to_start:
            last = self.end_or_marker(target.end, at_end=True)
            return first, float("inf") if last is None else last.marker.at_ms
        return first, self.ends_at(target.end)

    def ends_at(self, address: Address) -> float:
        """Where the marker's stretch ends: at the next one of its kind or higher."""
        one = self.end_or_marker(address, at_end=True)
        if one is None:
            return float("inf")
        later = [
            other.marker.at_ms
            for other in self.named
            if other.marker.at_ms > one.marker.at_ms
            and rank(other.marker.kind) >= rank(one.marker.kind)
        ]
        return min(later, default=float("inf"))

    def loop_ends(self, span: Range) -> tuple[int | None, int | None]:
        if span.end is None:
            raise _error(
                f"a loop needs two ends, as in [x:y], not {span.text}", span.where
            )
        start = self.end_or_marker(span.start, at_end=False)
        end = self.end_or_marker(span.end, at_end=True)
        return (
            None if start is None else start.marker.id,
            None if end is None else end.marker.id,
        )

    def end_or_marker(self, address: Address, *, at_end: bool) -> Named | None:
        """The marker named, or None for START (as a start) or END (as an end)."""
        word = address.name.upper()
        if (word == "START" and not at_end) or (word == "END" and at_end):
            return None
        return self.named_marker(address)

    def marker(self, address: Address) -> Marker:
        return self.named_marker(address).marker

    def named_marker(self, address: Address) -> Named:
        word = address.name.upper()
        if word in ("START", "END"):
            what = "start" if word == "START" else "end"
            raise _error(
                f"{word} is the {what} of the tune, not a marker", address.where
            )
        wanted = address.name.casefold()
        for one in self.named:
            if wanted in (alias.casefold() for alias in one.aliases):
                return one
        bar, dot, beat = address.name.rpartition(".")
        if dot and beat[:1].upper() == "B" and beat[1:].isdigit():
            return self.beat_of(
                Address(bar, bar, address.where), int(beat[1:]), address
            )
        raise _error(f"there is no marker called {address.name}", address.where)

    def beat_of(self, bar: Address, number: int, address: Address) -> Named:
        """`M7.B3`: the third beat of bar 7, the bar itself being its first."""
        first = self.named_marker(bar)
        end = self.ends_at(bar)
        beats = [
            one
            for one in self.named
            if first.marker.at_ms <= one.marker.at_ms < end
            and rank(one.marker.kind) >= rank("beat")
        ]
        if not 1 <= number <= len(beats):
            raise _error(f"{bar.name} has no beat {number}", address.where)
        return beats[number - 1]

    def drill(self, name: str) -> drills.Drill | None:
        wanted = name.strip().casefold()
        return next(
            (
                one
                for one in drills.for_group(self.conn, group_id=self.group_id)
                if one.name.casefold() == wanted
            ),
            None,
        )


def _error(message: str, where: Where) -> ScriptError:
    return ScriptError(message, line=where.line, column=where.column)
