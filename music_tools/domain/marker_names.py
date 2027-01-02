"""What a track set's markers are called, worked out from the markers alone.

Pure: no I/O. Each kind has a counter that starts at 1 and never resets. In
time order, a marker raises its own counter and those of every kind below it
in section, phrase, bar, beat, so a phrase is also a bar and a beat: played
straight through, the counters are the score's bar numbers. Off beats count
on their own, and so do cues. A marker is shown by its custom name, or else by its letter and
counter, and answers to that and to every counted name below it.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from music_tools.domain.models import Marker

#: The kinds that nest, highest first, and their letters.
NESTED = ("section", "phrase", "bar", "beat")
#: The kinds that count alone: halfway between beats, and off the meter.
ALONE = ("offbeat", "cue")
LETTERS = {"section": "S", "phrase": "P", "bar": "M", "beat": "B", "offbeat": "O", "cue": "C"}
KINDS = (*NESTED, *ALONE)


def rank(kind: str) -> int:
    """Higher wins a moment: section 4 down to beat 1, and an off beat or a cue 0."""
    return len(NESTED) - NESTED.index(kind) if kind in NESTED else 0


def counter(kind: str) -> str:
    """The counter a kind shares: `nested` for the meter, else its own."""
    return "nested" if kind in NESTED else kind


@dataclass(frozen=True)
class Named:
    marker: Marker
    name: str  # what a list shows
    aliases: tuple[str, ...]  # everything it answers to, the shown name first


def names(markers: Iterable[Marker]) -> list[Named]:
    """Each marker with its names, in time order."""
    counters = dict.fromkeys(KINDS, 0)
    named = []
    for marker in sorted(markers, key=lambda one: (one.at_ms, one.id)):
        below = NESTED[NESTED.index(marker.kind) :] if marker.kind in NESTED else (marker.kind,)
        for kind in below:
            counters[kind] += 1
        counted = tuple(f"{LETTERS[kind]}{counters[kind]}" for kind in below)
        custom = (marker.name,) if marker.name else ()
        named.append(Named(marker, name=(custom + counted)[0], aliases=custom + counted))
    return named


_WORDS = {"offbeat": "off beat"}


def changes(before: list[Named], after: list[Named]) -> list[str]:
    """What a script could notice going from `before` to `after`, a line each.

    A marker deleted, added before others it renumbers, renamed or retyped is
    named; without any of those, every marker whose shown name moved is. An
    add after the last of its kind, or a move that keeps the order, is nothing.
    """
    old = {one.marker.id: one for one in before}
    new = {one.marker.id: one for one in after}
    moved = {id_ for id_, one in new.items() if id_ in old and old[id_].aliases != one.aliases}
    lines = [f"{one.name} was deleted" for one in before if one.marker.id not in new]
    for i, one in enumerate(after):
        id_ = one.marker.id
        if id_ not in old:
            lines.extend(_added(one, after[i + 1 :], moved=moved, old=old))
            continue
        was = old[id_]
        if was.marker.name != one.marker.name:
            lines.append(
                f"{was.name} is now called {one.marker.name}"
                if one.marker.name
                else f"{was.name} is now {one.name}"
            )
        elif was.marker.kind != one.marker.kind:
            kind = _WORDS.get(one.marker.kind, one.marker.kind)
            lines.append(f"{was.name} is now a {kind}")
    if lines:
        return list(dict.fromkeys(lines))
    return [f"{old[id_].name} is now {new[id_].name}" for id_ in _in_order(before, moved)]


def _added(one: Named, later: list[Named], *, moved: set[int], old: dict[int, Named]) -> list[str]:
    """`a new bar before M7`, naming the first marker it renumbered, if any."""
    renumbered = [other for other in later if other.marker.id in moved]
    if not renumbered:
        return []
    same = [
        other
        for other in renumbered
        if (rank(other.marker.kind) >= rank(one.marker.kind))
        and counter(other.marker.kind) == counter(one.marker.kind)
    ]
    first = (same or renumbered)[0]
    kind = _WORDS.get(one.marker.kind, one.marker.kind)
    return [f"a new {kind} before {old[first.marker.id].name}"]


def _in_order(named: list[Named], ids: set[int]) -> list[int]:
    return [one.marker.id for one in named if one.marker.id in ids]


def time_text(at_ms: int) -> str:
    """A marker's time as the list shows it, in seconds: `62.350`."""
    return f"{at_ms // 1000}.{at_ms % 1000:03d}"


TIME = re.compile(r"^(?:(\d+):)?(\d+(?:\.\d*)?)$")


def parse_time(text: str) -> int:
    """`1:05.5`, `1:05.500` or `65.5` as milliseconds. Raises ValueError otherwise."""
    found = TIME.match(text.strip())
    if found is None:
        raise ValueError(f"{text.strip() or 'nothing'} is not a time: write 1:05.5 or 65.5")
    minutes, seconds = found.groups()
    return round((int(minutes or 0) * 60 + float(seconds)) * 1000)
