"""What a track set's markers are called, worked out from the markers alone.

Pure: no I/O. Each kind has a counter that starts at 1 and never resets. In
time order, a marker raises its own counter and those of every kind below it
in section, phrase, bar, beat, so a phrase is also a bar and a beat: played
straight through, the counters are the score's bar numbers. Off beats count
on their own. A marker is shown by its custom name, or else by its letter and
counter, and answers to that and to every counted name below it.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from music_tools.domain.models import Marker

#: The kinds that nest, highest first, and their letters.
NESTED = ("section", "phrase", "bar", "beat")
LETTERS = {"section": "S", "phrase": "P", "bar": "M", "beat": "B", "offbeat": "O"}
KINDS = (*NESTED, "offbeat")


def rank(kind: str) -> int:
    """Higher wins a moment: section 4 down to beat 1, and an off beat 0."""
    return len(NESTED) - NESTED.index(kind) if kind in NESTED else 0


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
        below = (
            NESTED[NESTED.index(marker.kind) :]
            if marker.kind in NESTED
            else ("offbeat",)
        )
        for kind in below:
            counters[kind] += 1
        counted = tuple(f"{LETTERS[kind]}{counters[kind]}" for kind in below)
        custom = (marker.name,) if marker.name else ()
        named.append(
            Named(marker, name=(custom + counted)[0], aliases=custom + counted)
        )
    return named
