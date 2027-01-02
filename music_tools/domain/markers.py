"""A track set's markers: added, moved, renamed and deleted, each one undo step.

Two markers are never within `MOMENT_MS` of each other. A marker added on the
moment of one that ranks the same or higher changes nothing; on a lower one it
raises that marker to its own kind, keeping its id, time and custom name.
Either way the caller gets the marker that is there. Names are worked out in
`marker_names`, never stored.
"""

import re
import sqlite3
from collections.abc import Callable, Generator
from contextlib import contextmanager
from datetime import datetime

from music_tools.db import repository as repo
from music_tools.domain import beat_detection, drills, marker_grid, media, undo
from music_tools.domain import render as renders
from music_tools.domain.marker_names import KINDS, Named, changes, names, rank
from music_tools.domain.models import Marker

#: How close two moments may be and still be one, in milliseconds.
MOMENT_MS = 50

#: The ends of a set: names, not markers.
RESERVED = ("START", "END")

#: A name a counter could give.
COUNTED = re.compile(r"^[SPMBO]\d+$", re.IGNORECASE)


class BadMarkerError(ValueError):
    """A marker that cannot be made, moved or named as asked."""


class UnknownMarkerError(LookupError):
    """No such marker, or no such track set."""


def for_group(conn: sqlite3.Connection, *, group_id: int) -> list[Named]:
    """The set's markers in time order, each with its names."""
    return names(repo.markers_for_group(conn, group_id=group_id))


def add(conn: sqlite3.Connection, *, group_id: int, kind: str, at_ms: int, now: datetime) -> Marker:
    """A marker at `at_ms`, or the one already on that moment, raised if lower."""
    _check_tap(conn, group_id=group_id, kind=kind, at_ms=at_ms)
    there = _on_moment(conn, group_id=group_id, at_ms=at_ms)
    if there is not None and rank(there.kind) >= rank(kind):
        return there  # no step, so nothing to redo is lost
    with (
        undo.step(conn, label="", now=now) as step,
        noting(conn, group_id=group_id, now=now),
    ):
        marker, step.label = _add(conn, group_id=group_id, kind=kind, at_ms=at_ms)
        return marker


def add_many(
    conn: sqlite3.Connection,
    *,
    group_id: int,
    taps: list[tuple[str, int]],
    now: datetime,
) -> list[Marker]:
    """A batch of `(kind, at_ms)`, in order, each by the moment rule: one step."""
    if len(taps) == 1:
        kind, at_ms = taps[0]
        return [add(conn, group_id=group_id, kind=kind, at_ms=at_ms, now=now)]
    for kind, at_ms in taps:
        _check_tap(conn, group_id=group_id, kind=kind, at_ms=at_ms)
    with (
        undo.step(conn, label=f"tap {len(taps)} markers", now=now),
        noting(conn, group_id=group_id, now=now),
    ):
        return [_add(conn, group_id=group_id, kind=kind, at_ms=at_ms)[0] for kind, at_ms in taps]


def nudge(
    conn: sqlite3.Connection,
    *,
    group_id: int,
    marker_ids: list[int],
    by_ms: int,
    now: datetime,
) -> list[Marker]:
    """Move markers by the same amount, all of them or, if one cannot, none."""
    moving = _of_group(conn, group_id=group_id, marker_ids=marker_ids)
    ids = {marker.id for marker in moving}
    still = [m for m in repo.markers_for_group(conn, group_id=group_id) if m.id not in ids]
    for marker in moving:
        _check_time(marker.at_ms + by_ms)
        there = next((m for m in still if abs(m.at_ms - marker.at_ms - by_ms) <= MOMENT_MS), None)
        if there is not None:
            raise BadMarkerError(f"{_shown(conn, there)} is in the way")
    label = f"nudge {_several(conn, moving)}"
    with (
        undo.step(conn, label=label, now=now),
        noting(conn, group_id=group_id, now=now),
    ):
        return [
            repo.update_marker(conn, marker.id, at_ms=marker.at_ms + by_ms, laid=False)
            for marker in moving
        ]


def delete_many(
    conn: sqlite3.Connection, *, group_id: int, marker_ids: list[int], now: datetime
) -> None:
    """Delete several of a set's markers, as one undo step."""
    gone = _of_group(conn, group_id=group_id, marker_ids=marker_ids)
    label = f"delete {_several(conn, gone)}"
    with (
        undo.step(conn, label=label, now=now),
        noting(conn, group_id=group_id, now=now),
    ):
        for marker in gone:
            repo.delete_marker(conn, marker.id)


#: A detected bar this close to a bar placed by hand is not laid: the hand's wins.
NEAR_HAND_MS = 150


def detect(
    conn: sqlite3.Connection,
    *,
    group_id: int,
    marker_ids: list[int],
    start: bool,
    end: bool,
    with_beats: bool,
    offbeats: bool,
    phrase_every: int,
    now: datetime,
    find: Callable[..., beat_detection.Detection] = beat_detection.detect,
) -> list[Marker]:
    """Bars from the audio between two markers, START or END among them: one step.

    The laid markers between them that nobody touched go first. Each point then
    follows the moment rule, so a marker placed by hand stays as it is, or is
    raised in place; and no bar is laid within `NEAR_HAND_MS` of a hand's bar.
    `find` is what detects, `beat_detection.detect` unless a test says otherwise.
    """
    picked = (
        [m.at_ms for m in _of_group(conn, group_id=group_id, marker_ids=marker_ids)]
        if marker_ids
        else []
    )
    if start:
        picked.append(0)
    if end:
        length = tune_ms(conn, group_id=group_id)
        if length is None:
            raise BadMarkerError("this set has no track to detect bars in")
        picked.append(length)
    if len(picked) != 2:
        raise BadMarkerError("pick two markers, START and END among them, to detect between")
    low, high = sorted(picked)
    found = find(conn, group_id=group_id)
    points = marker_grid.detected(
        beats_ms=found.beats_ms,
        downbeats_ms=found.downbeats_ms,
        from_ms=low,
        to_ms=high,
        beats=with_beats,
        offbeats=offbeats and with_beats,
        phrase_every=phrase_every,
    )
    hands = [
        m.at_ms
        for m in repo.markers_for_group(conn, group_id=group_id)
        if not m.laid and rank(m.kind) >= rank("bar")
    ]
    points = [
        (kind, at_ms)
        for kind, at_ms in points
        if rank(kind) < rank("bar") or all(abs(at_ms - hand) > NEAR_HAND_MS for hand in hands)
    ]
    counted = sum(rank(kind) >= rank("bar") for kind, _ in points)
    if not counted:
        raise BadMarkerError("no bars were found between those two markers")
    with (
        undo.step(conn, label=f"detect {counted} bars", now=now),
        noting(conn, group_id=group_id, now=now),
    ):
        for marker in repo.markers_for_group(conn, group_id=group_id):
            if marker.laid and low <= marker.at_ms <= high:
                repo.delete_marker(conn, marker.id)
        laid = []
        for kind, at_ms in points:
            there = _on_moment(conn, group_id=group_id, at_ms=at_ms)
            if there is None:
                laid.append(
                    repo.create_marker(conn, group_id=group_id, kind=kind, at_ms=at_ms, laid=True)
                )
            elif not _fits(there, kind):
                repo.update_marker(conn, there.id, kind=kind, laid=False)
        return laid


def clear(
    conn: sqlite3.Connection, *, group_id: int, manual: bool, automatic: bool, now: datetime
) -> None:
    """The set's manual markers, its automatic ones (laid, untouched), or both: one step."""
    if not manual and not automatic:
        raise BadMarkerError("nothing to clear: tick manual, automatic or both")
    present = repo.markers_for_group(conn, group_id=group_id)
    for wanted, laid, word in ((manual, False, "manual"), (automatic, True, "automatic")):
        if wanted and not any(m.laid == laid for m in present):
            raise BadMarkerError(f"there are no {word} markers to clear")
    gone = [m for m in present if (automatic if m.laid else manual)]
    with (
        undo.step(conn, label=f"delete {len(gone)} markers", now=now),
        noting(conn, group_id=group_id, now=now),
    ):
        for marker in gone:
            repo.delete_marker(conn, marker.id)


def _fits(there: Marker, kind: str) -> bool:
    """Whether a laid point of `kind` leaves the marker on its moment as it is."""
    if there.kind == "cue" or (there.kind == "offbeat") != (kind == "offbeat"):
        return True  # a cue is the hand's, and a beat and an off beat never share
    return rank(there.kind) >= rank(kind)


def tune_ms(conn: sqlite3.Connection, *, group_id: int) -> int | None:
    """The set's length: its first track's, as drills read it; None without one."""
    members = repo.media_sources_in_group(conn, group_id=group_id)
    if not members:
        return None
    try:
        path = media.resolve_within_roots(members[0].path or "")
        return round(renders.duration_seconds(path) * 1000)
    except media.OutsideRootsError, renders.RenderError:
        return None


def _check_tap(conn: sqlite3.Connection, *, group_id: int, kind: str, at_ms: int) -> None:
    if repo.get_media_group(conn, group_id) is None:
        raise UnknownMarkerError(f"no track set {group_id}")
    if kind not in KINDS:
        raise BadMarkerError(f"a marker is one of {', '.join(KINDS)}, not {kind!r}")
    _check_time(at_ms)


def _add(conn: sqlite3.Connection, *, group_id: int, kind: str, at_ms: int) -> tuple[Marker, str]:
    """One marker by the moment rule, inside a step: the marker, and what it did."""
    there = _on_moment(conn, group_id=group_id, at_ms=at_ms)
    if there is not None and rank(there.kind) >= rank(kind):
        return there, ""
    if there is None:
        added = repo.create_marker(conn, group_id=group_id, kind=kind, at_ms=at_ms)
        return added, f"add {_shown(conn, added)}"
    before = _shown(conn, there)
    raised = repo.update_marker(conn, there.id, kind=kind, laid=False)
    return raised, f"raise {before} to {_shown(conn, raised)}"


def _of_group(conn: sqlite3.Connection, *, group_id: int, marker_ids: list[int]) -> list[Marker]:
    found = [repo.get_marker(conn, marker_id) for marker_id in dict.fromkeys(marker_ids)]
    if not found or any(m is None or m.group_id != group_id for m in found):
        raise UnknownMarkerError("those are not all markers of this track set")
    return [marker for marker in found if marker is not None]


def _several(conn: sqlite3.Connection, picked: list[Marker]) -> str:
    return _shown(conn, picked[0]) if len(picked) == 1 else f"{len(picked)} markers"


def move(conn: sqlite3.Connection, *, marker_id: int, at_ms: int, now: datetime) -> Marker:
    """The marker at a new time, unless that is another marker's moment."""
    marker = _marker(conn, marker_id)
    _check_time(at_ms)
    there = _on_moment(conn, group_id=marker.group_id, at_ms=at_ms, but=marker.id)
    if there is not None:
        raise BadMarkerError(f"{_shown(conn, there)} is already there")
    with (
        undo.step(conn, label="", now=now) as step,
        noting(conn, group_id=marker.group_id, now=now),
    ):
        moved = repo.update_marker(conn, marker_id, at_ms=at_ms, laid=False)
        step.label = f"move {_shown(conn, moved)}"
        return moved


def retype(
    conn: sqlite3.Connection,
    *,
    group_id: int,
    marker_ids: list[int],
    kind: str,
    now: datetime,
) -> list[Marker]:
    """Give the markers `kind`, lower or higher, in one step.

    It is not a tap, so the moment rule does not apply. Each keeps its time and
    custom name.
    """
    if kind not in KINDS:
        raise BadMarkerError(f"a marker is one of {', '.join(KINDS)}, not {kind!r}")
    picked = _of_group(conn, group_id=group_id, marker_ids=marker_ids)
    changing = [marker for marker in picked if marker.kind != kind]
    if not changing:
        return picked  # no step, so nothing to redo is lost
    word = "off beat" if kind == "offbeat" else kind
    label = (
        f"make {_shown(conn, changing[0])} {'an' if word[0] == 'o' else 'a'} {word}"
        if len(changing) == 1
        else f"make {len(changing)} markers {word}s"
    )
    with (
        undo.step(conn, label=label, now=now),
        noting(conn, group_id=group_id, now=now),
    ):
        for marker in changing:
            repo.update_marker(conn, marker.id, kind=kind, laid=False)
        return [_marker(conn, marker.id) for marker in picked]


def rename(conn: sqlite3.Connection, *, marker_id: int, name: str, now: datetime) -> Marker:
    """Give the marker a custom name, or take it away with a blank one."""
    marker = _marker(conn, marker_id)
    called = name.strip() or None
    if called is not None and called.casefold() in _counted(conn, marker):
        called = None  # its own counted name: back to being called by it
    if called is not None:
        _check_name(conn, marker, called)
    before = _shown(conn, marker)
    with (
        undo.step(conn, label="", now=now) as step,
        noting(conn, group_id=marker.group_id, now=now),
    ):
        renamed = repo.update_marker(conn, marker_id, name=called, laid=False)
        step.label = f"rename {before} to {_shown(conn, renamed)}"
        return renamed


def delete(conn: sqlite3.Connection, *, marker_id: int, now: datetime) -> None:
    """Delete the marker, as one undo step."""
    marker = _marker(conn, marker_id)
    label = f"delete {_shown(conn, marker)}"
    with (
        undo.step(conn, label=label, now=now),
        noting(conn, group_id=marker.group_id, now=now),
    ):
        repo.delete_marker(conn, marker_id)


@contextmanager
def noting(conn: sqlite3.Connection, *, group_id: int, now: datetime) -> Generator[None]:
    """Inside a step: tell the set's drills what the writes in here changed."""
    before = for_group(conn, group_id=group_id)
    yield
    lines = changes(before, for_group(conn, group_id=group_id))
    if lines:
        drills.note_changes(conn, group_id=group_id, lines=lines, now=now)


def _marker(conn: sqlite3.Connection, marker_id: int) -> Marker:
    marker = repo.get_marker(conn, marker_id)
    if marker is None:
        raise UnknownMarkerError(f"no marker {marker_id}")
    return marker


def _check_time(at_ms: int) -> None:
    if at_ms < 0:
        raise BadMarkerError("a marker cannot be before the start")


def on_moment(conn: sqlite3.Connection, *, group_id: int, at_ms: int) -> Marker | None:
    """The set's marker within `MOMENT_MS` of `at_ms`, if there is one."""
    return _on_moment(conn, group_id=group_id, at_ms=at_ms)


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


def _counted(conn: sqlite3.Connection, marker: Marker) -> set[str]:
    named = next(
        one for one in for_group(conn, group_id=marker.group_id) if one.marker.id == marker.id
    )
    return {alias.casefold() for alias in named.aliases if alias != marker.name}


def _shown(conn: sqlite3.Connection, marker: Marker) -> str:
    return next(
        named.name
        for named in for_group(conn, group_id=marker.group_id)
        if named.marker.id == marker.id
    )


def _check_name(conn: sqlite3.Connection, marker: Marker, name: str) -> None:
    if name.upper() in RESERVED:
        raise BadMarkerError(f"{name} is the {name.lower()} of the set, not a marker")
    if COUNTED.match(name):
        raise BadMarkerError(f"{name} looks like a counted name; pick another")
    for named in for_group(conn, group_id=marker.group_id):
        if named.marker.id != marker.id and name.casefold() in (
            alias.casefold() for alias in named.aliases
        ):
            raise BadMarkerError(f"{named.name} is already called {name}")
