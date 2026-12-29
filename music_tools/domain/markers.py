"""A track set's markers: added, moved, renamed and deleted, each one undo step.

Two markers are never within `MOMENT_MS` of each other. A marker added on the
moment of one that ranks the same or higher changes nothing; on a lower one it
raises that marker to its own kind, keeping its id, time and custom name.
Either way the caller gets the marker that is there. Names are worked out in
`marker_names`, never stored.
"""

import re
import sqlite3
from datetime import datetime

from music_tools.db import repository as repo
from music_tools.domain import undo
from music_tools.domain.marker_names import KINDS, Named, names, rank
from music_tools.domain.models import Marker

#: How close two moments may be and still be one, in milliseconds.
MOMENT_MS = 50

#: The ends of a set: names, not markers.
RESERVED = ("START", "END")

#: A name a counter could give.
COUNTED = re.compile(r"^[SPMBO]\d+$", re.IGNORECASE)


class BadMarker(ValueError):
    """A marker that cannot be made, moved or named as asked."""


class UnknownMarker(LookupError):
    """No such marker, or no such track set."""


def for_group(conn: sqlite3.Connection, *, group_id: int) -> list[Named]:
    """The set's markers in time order, each with its names."""
    return names(repo.markers_for_group(conn, group_id=group_id))


def add(
    conn: sqlite3.Connection, *, group_id: int, kind: str, at_ms: int, now: datetime
) -> Marker:
    """A marker at `at_ms`, or the one already on that moment, raised if lower."""
    if repo.get_media_group(conn, group_id) is None:
        raise UnknownMarker(f"no track set {group_id}")
    if kind not in KINDS:
        raise BadMarker(f"a marker is one of {', '.join(KINDS)}, not {kind!r}")
    _check_time(at_ms)
    there = _on_moment(conn, group_id=group_id, at_ms=at_ms)
    if there is not None and rank(there.kind) >= rank(kind):
        return there
    with undo.step(conn, label="", now=now) as step:
        if there is None:
            added = repo.create_marker(conn, group_id=group_id, kind=kind, at_ms=at_ms)
            step.label = f"add {_shown(conn, added)}"
            return added
        before = _shown(conn, there)
        raised = repo.update_marker(conn, there.id, kind=kind)
        step.label = f"raise {before} to {_shown(conn, raised)}"
        return raised


def move(
    conn: sqlite3.Connection, *, marker_id: int, at_ms: int, now: datetime
) -> Marker:
    """The marker at a new time, unless that is another marker's moment."""
    marker = _marker(conn, marker_id)
    _check_time(at_ms)
    there = _on_moment(conn, group_id=marker.group_id, at_ms=at_ms, but=marker.id)
    if there is not None:
        raise BadMarker(f"{_shown(conn, there)} is already there")
    with undo.step(conn, label="", now=now) as step:
        moved = repo.update_marker(conn, marker_id, at_ms=at_ms)
        step.label = f"move {_shown(conn, moved)}"
        return moved


def rename(
    conn: sqlite3.Connection, *, marker_id: int, name: str, now: datetime
) -> Marker:
    """Give the marker a custom name, or take it away with a blank one."""
    marker = _marker(conn, marker_id)
    called = name.strip() or None
    if called is not None:
        _check_name(conn, marker, called)
    before = _shown(conn, marker)
    with undo.step(conn, label="", now=now) as step:
        renamed = repo.update_marker(conn, marker_id, name=called)
        step.label = f"rename {before} to {_shown(conn, renamed)}"
        return renamed


def delete(conn: sqlite3.Connection, *, marker_id: int, now: datetime) -> None:
    marker = _marker(conn, marker_id)
    with undo.step(conn, label=f"delete {_shown(conn, marker)}", now=now):
        repo.delete_marker(conn, marker_id)


def _marker(conn: sqlite3.Connection, marker_id: int) -> Marker:
    marker = repo.get_marker(conn, marker_id)
    if marker is None:
        raise UnknownMarker(f"no marker {marker_id}")
    return marker


def _check_time(at_ms: int) -> None:
    if at_ms < 0:
        raise BadMarker("a marker cannot be before the start")


def _on_moment(
    conn: sqlite3.Connection, *, group_id: int, at_ms: int, but: int | None = None
) -> Marker | None:
    return next(
        (
            marker
            for marker in repo.markers_for_group(conn, group_id=group_id)
            if marker.id != but and abs(marker.at_ms - at_ms) <= MOMENT_MS
        ),
        None,
    )


def _shown(conn: sqlite3.Connection, marker: Marker) -> str:
    return next(
        named.name
        for named in for_group(conn, group_id=marker.group_id)
        if named.marker.id == marker.id
    )


def _check_name(conn: sqlite3.Connection, marker: Marker, name: str) -> None:
    if name.upper() in RESERVED:
        raise BadMarker(f"{name} is the {name.lower()} of the set, not a marker")
    if COUNTED.match(name):
        raise BadMarker(f"{name} looks like a counted name; pick another")
    for named in for_group(conn, group_id=marker.group_id):
        if named.marker.id != marker.id and name.casefold() in (
            alias.casefold() for alias in named.aliases
        ):
            raise BadMarker(f"{named.name} is already called {name}")
