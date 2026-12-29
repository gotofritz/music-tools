"""A track set's loops: spans between two of its markers, each write one undo step.

A loop keeps only its markers (None for the set's START or END). Its name and
its times are worked out from them each time, so it follows a marker that is
moved, renamed or renumbered, and the database deletes it with either marker.
"""

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from music_tools.db import repository as repo
from music_tools.domain import markers, undo
from music_tools.domain import render as renders
from music_tools.domain.marker_names import Named
from music_tools.domain.models import Loop


class BadLoop(ValueError):
    """A loop that cannot be made, merged or deleted as asked."""


class UnknownLoop(LookupError):
    """No such loop, or no such track set."""


@dataclass(frozen=True)
class Shown:
    """A loop as a list shows it: its markers' names, its span in time order."""

    loop: Loop
    name: str
    start_ms: int
    end_ms: int
    first: int | None  # the marker at start_ms: a crossed loop's end marker
    last: int | None


def for_group(conn: sqlite3.Connection, *, group_id: int) -> list[Shown]:
    """The set's loops, by their starts and then their ends."""
    found = repo.loops_for_group(conn, group_id=group_id)
    if not found:
        return []
    ends = _Ends(
        conn,
        group_id=group_id,
        needs_end=any(one.end_marker_id is None for one in found),
    )
    shown = [ends.show(one) for one in found]
    return sorted(shown, key=lambda one: (one.start_ms, one.end_ms, one.loop.id))


def create(
    conn: sqlite3.Connection,
    *,
    group_id: int,
    start: int | None,
    end: int | None,
    now: datetime,
) -> Loop:
    """A loop from marker `start` to marker `end`; None is START, or END."""
    ends = _Ends(conn, group_id=group_id, needs_end=False)
    ends.check(start, end)
    with undo.step(conn, label=f"add loop {ends.name(start, end)}", now=now):
        return _create(conn, group_id=group_id, start=start, end=end, now=now)


def create_from_span(
    conn: sqlite3.Connection,
    *,
    group_id: int,
    start_ms: int,
    end_ms: int,
    now: datetime,
) -> Loop:
    """A loop over any span: each end on the marker at its moment, or START or END
    at the set's ends, or else on an off beat made there. One step for it all."""
    if repo.get_media_group(conn, group_id) is None:
        raise UnknownLoop(group_id)
    if start_ms < 0:
        raise BadLoop("a loop starts at 0 or later")
    if end_ms - start_ms <= markers.MOMENT_MS:
        raise BadLoop("drag over a longer stretch to make a loop")
    length = _length_ms(conn, group_id=group_id, named={})
    with (
        undo.step(conn, label="", now=now) as step,
        markers.noting(conn, group_id=group_id, now=now),
    ):
        start = _end_at(conn, group_id=group_id, at_ms=start_ms, edge=0)
        end = _end_at(conn, group_id=group_id, at_ms=end_ms, edge=length)
        ends = _Ends(conn, group_id=group_id, needs_end=False)
        ends.check(start, end)
        step.label = f"add loop {ends.name(start, end)}"
        return _create(conn, group_id=group_id, start=start, end=end, now=now)


def _end_at(
    conn: sqlite3.Connection, *, group_id: int, at_ms: int, edge: int
) -> int | None:
    """The marker on the moment of `at_ms`, START or END at `edge`, or an off beat.

    Inside the caller's step: the off beat is part of the loop's.
    """
    there = markers.on_moment(conn, group_id=group_id, at_ms=at_ms)
    if there is not None:
        return there.id
    if abs(at_ms - edge) <= markers.MOMENT_MS:
        return None
    return repo.create_marker(conn, group_id=group_id, kind="offbeat", at_ms=at_ms).id


def create_run(
    conn: sqlite3.Connection,
    *,
    group_id: int,
    marker_ids: list[int],
    start: bool = False,
    end: bool = False,
    now: datetime,
) -> list[Loop]:
    """One loop for each adjacent pair of the markers, in time order, in one step;
    `start` and `end` put the set's START before them and its END after.

    Pairs with a loop already are skipped.
    """
    run: list[int | None] = [
        *([None] if start else []),
        *markers_in_order(conn, group_id=group_id, marker_ids=marker_ids),
        *([None] if end else []),
    ]
    if len(run) < 2:
        raise BadLoop("pick two markers or more to make loops between")
    ends = _Ends(conn, group_id=group_id, needs_end=False)
    pairs = [
        (first, second)
        for first, second in zip(run, run[1:], strict=False)
        if not ends.taken(first, second)
    ]
    if not pairs:
        raise BadLoop("those loops are there already")
    label = (
        f"add loop {ends.name(*pairs[0])}"
        if len(pairs) == 1
        else f"add {len(pairs)} loops"
    )
    with undo.step(conn, label=label, now=now):
        return [
            _create(conn, group_id=group_id, start=first, end=second, now=now)
            for first, second in pairs
        ]


def merge(
    conn: sqlite3.Connection, *, group_id: int, loop_ids: list[int], now: datetime
) -> Loop:
    """The loops replaced by one from the earliest start to the latest end."""
    picked = _of_group(conn, group_id=group_id, loop_ids=loop_ids)
    if len(picked) < 2:
        raise BadLoop("pick two loops or more to merge")
    ends = _Ends(conn, group_id=group_id, needs_end=True)
    spans = [ends.show(one) for one in picked]
    first = min(spans, key=lambda one: one.start_ms)
    last = max(spans, key=lambda one: one.end_ms)
    start, end = first.first, last.last
    with undo.step(conn, label=f"merge {len(picked)} loops", now=now):
        for one in picked:
            repo.delete_loop(conn, one.id)
        there = ends.taken(start, end)
        if there is not None:
            return there
        return _create(conn, group_id=group_id, start=start, end=end, now=now)


def delete_many(
    conn: sqlite3.Connection, *, group_id: int, loop_ids: list[int], now: datetime
) -> None:
    """The loops gone, in one step."""
    if not loop_ids:
        raise BadLoop("pick a loop to delete")
    picked = _of_group(conn, group_id=group_id, loop_ids=loop_ids)
    if len(picked) == 1:
        ends = _Ends(conn, group_id=group_id, needs_end=False)
        one = picked[0]
        label = f"delete loop {ends.name(one.start_marker_id, one.end_marker_id)}"
    else:
        label = f"delete {len(picked)} loops"
    with undo.step(conn, label=label, now=now):
        for one in picked:
            repo.delete_loop(conn, one.id)


def markers_in_order(
    conn: sqlite3.Connection, *, group_id: int, marker_ids: list[int]
) -> list[int]:
    """The ids, of this set's markers, in time order."""
    wanted = set(marker_ids)
    named = markers.for_group(conn, group_id=group_id)
    if not wanted <= {one.marker.id for one in named}:
        raise BadLoop("those are not all markers of this track set")
    return [one.marker.id for one in named if one.marker.id in wanted]


# The ends of loops


class _Ends:
    """A set's markers, read once, to name loops and work out their times."""

    def __init__(
        self, conn: sqlite3.Connection, *, group_id: int, needs_end: bool
    ) -> None:
        if repo.get_media_group(conn, group_id) is None:
            raise UnknownLoop(group_id)
        self.conn = conn
        self.group_id = group_id
        self.named: dict[int, Named] = {
            one.marker.id: one for one in markers.for_group(conn, group_id=group_id)
        }
        self.length = (
            _length_ms(conn, group_id=group_id, named=self.named) if needs_end else None
        )

    def at(self, marker_id: int | None, *, end: bool) -> int:
        if marker_id is None:
            if not end:
                return 0
            if self.length is None:
                self.length = _length_ms(
                    self.conn, group_id=self.group_id, named=self.named
                )
            return self.length
        return self.named[marker_id].marker.at_ms

    def name(self, start: int | None, end: int | None) -> str:
        first = "START" if start is None else self.named[start].name
        last = "END" if end is None else self.named[end].name
        return f"{first} – {last}"

    def check(self, start: int | None, end: int | None) -> None:
        for marker_id in (start, end):
            if marker_id is not None and marker_id not in self.named:
                raise BadLoop("a loop runs between two markers of this track set")
        if start is not None and start == end:
            raise BadLoop("a loop needs two different markers")
        if end is not None and self.at(start, end=False) >= self.at(end, end=True):
            raise BadLoop("a loop's end must come after its start")
        if self.taken(start, end) is not None:
            raise BadLoop(f"there is a loop {self.name(start, end)} already")

    def taken(self, start: int | None, end: int | None) -> Loop | None:
        return next(
            (
                one
                for one in repo.loops_for_group(self.conn, group_id=self.group_id)
                if (one.start_marker_id, one.end_marker_id) == (start, end)
            ),
            None,
        )

    def show(self, loop: Loop) -> Shown:
        start = self.at(loop.start_marker_id, end=False)
        end = self.at(loop.end_marker_id, end=True)
        ids = (loop.start_marker_id, loop.end_marker_id)
        crossed = end < start
        return Shown(
            loop=loop,
            name=self.name(*ids),
            start_ms=min(start, end),
            end_ms=max(start, end),
            first=ids[1] if crossed else ids[0],
            last=ids[0] if crossed else ids[1],
        )


def _length_ms(
    conn: sqlite3.Connection, *, group_id: int, named: dict[int, Named]
) -> int:
    """The set's length, which is where END is: the first track's, as drills read it.

    With no readable track, the last marker stands in, so a loop to END still
    runs forwards.
    """
    members = repo.media_sources_in_group(conn, group_id=group_id)
    try:
        return round(renders.duration_seconds(Path(members[0].path or "")) * 1000)
    except IndexError, renders.RenderError:
        return max((one.marker.at_ms for one in named.values()), default=0)


def _create(
    conn: sqlite3.Connection,
    *,
    group_id: int,
    start: int | None,
    end: int | None,
    now: datetime,
) -> Loop:
    return repo.create_loop(
        conn,
        group_id=group_id,
        start_marker_id=start,
        end_marker_id=end,
        created_at=now,
    )


def _of_group(
    conn: sqlite3.Connection, *, group_id: int, loop_ids: list[int]
) -> list[Loop]:
    if repo.get_media_group(conn, group_id) is None:
        raise UnknownLoop(group_id)
    found = [repo.get_loop(conn, loop_id) for loop_id in dict.fromkeys(loop_ids)]
    if any(one is None or one.group_id != group_id for one in found):
        raise UnknownLoop("those are not all loops of this track set")
    return [one for one in found if one is not None]
