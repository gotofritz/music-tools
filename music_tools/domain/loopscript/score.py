"""The score a script names: a track set's markers as bars of beats, in seconds.

Every section, phrase and bar opens a bar, and every beat joins the bar it
falls in; a bar's own marker is its first beat. Times are the tune's own, so
the first bar starts where it was marked, and the last runs to the end of the
audio. Bars are numbered from 1 in time order.

Every marker is also a `Place` under each of the names the markers list gives
it (`marker_names`): a marker of a nested kind runs to the next marker of its
kind or higher, and an off beat is a point.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field

from music_tools.domain import marker_names
from music_tools.domain.models import Marker

BAR_KINDS = {"section", "phrase", "bar"}


class NoBars(ValueError):
    """A set with no section, phrase or bar marker has no score."""


@dataclass
class Beat:
    """One beat, in seconds from the start of the tune."""

    label: str
    start: float
    end: float = 0.0


@dataclass
class Bar:
    """One bar: its number, or the custom name its marker has."""

    name: str
    start: float
    end: float = 0.0
    beats: list[Beat] = field(default_factory=list)


@dataclass(frozen=True)
class Place:
    """Where one name is, in seconds: a span, or a point when start is end."""

    start: float
    end: float
    point: bool = False
    bar: int | None = None  # the index of the bar it opens, if it opens one


class Score:
    """The bars and beats of one tune, in playing order, and every marker's names."""

    numbered_from = 1

    def __init__(
        self,
        bars: list[Bar],
        duration: float,
        places: dict[str, Place] | None = None,
        counts: dict[str, int] | None = None,
    ):
        self.bars = bars
        self.duration = duration
        self.beats = [beat for bar in bars for beat in bar.beats]
        self.places = places or {}
        self.counts = counts or {}

    def place(self, name: str) -> Place | None:
        """The marker called `name`, in any case, or None."""
        return self.places.get(name.lower())

    @classmethod
    def of(cls, markers: Iterable[Marker], duration: float) -> "Score":
        """The score of a set's markers, over a tune `duration` seconds long."""
        markers = list(markers)
        bars: list[Bar] = []
        for mark in sorted(markers, key=lambda one: one.at_ms):
            at = mark.at_ms / 1000
            if mark.kind in BAR_KINDS:
                name = mark.name or str(len(bars) + 1)
                bars.append(Bar(name=name, start=at, beats=[Beat(mark.name or "", at)]))
            elif mark.kind == "beat" and bars:
                bars[-1].beats.append(Beat(mark.name or "", at))
        if not bars:
            raise NoBars("no bars: mark the bars in the studio")
        for i, bar in enumerate(bars):
            bar.end = (
                bars[i + 1].start if i + 1 < len(bars) else max(duration, bar.start)
            )
            for j, beat in enumerate(bar.beats):
                beat.end = bar.beats[j + 1].start if j + 1 < len(bar.beats) else bar.end
        places, counts = _places(markers, duration, bars)
        return cls(bars, duration, places, counts)

    def bar_slices(self) -> list[tuple[float, float]]:
        """Start and end of every bar."""
        return [(bar.start, bar.end) for bar in self.bars]

    def beat_slices(self) -> list[tuple[float, float]]:
        """Start and end of every beat, across all bars."""
        return [(beat.start, beat.end) for beat in self.beats]


def _places(
    markers: list[Marker], duration: float, bars: list[Bar]
) -> tuple[dict[str, Place], dict[str, int]]:
    """Every name of every marker, and how many of each letter there are.

    Counted names go in first, so that a custom name that clashes with one wins.
    """
    named = marker_names.names(markers)
    opening = {bar.start: index for index, bar in enumerate(bars)}
    counted: dict[str, Place] = {}
    custom: dict[str, Place] = {}
    counts = dict.fromkeys(marker_names.LETTERS.values(), 0)
    kind_of = {letter: kind for kind, letter in marker_names.LETTERS.items()}
    for i, one in enumerate(named):
        mark = one.marker
        at = mark.at_ms / 1000
        bar = opening.get(at) if mark.kind in BAR_KINDS else None
        for alias in one.aliases:
            counted_name = alias != mark.name
            kind = kind_of[alias[0]] if counted_name else mark.kind
            place = _place(named, i, kind=kind, duration=duration, bar=bar)
            if counted_name:
                counted[alias.lower()] = place
                counts[alias[0]] = max(counts[alias[0]], int(alias[1:]))
            else:
                custom[alias.lower()] = place
    return counted | custom, counts


def _place(
    named: list[marker_names.Named],
    i: int,
    *,
    kind: str,
    duration: float,
    bar: int | None,
) -> Place:
    """Marker `i` read as a `kind`: to the next marker of that kind or higher."""
    at = named[i].marker.at_ms / 1000
    if kind not in marker_names.NESTED:
        return Place(at, at, point=True)
    rank = marker_names.rank(kind)
    later = (
        other.marker.at_ms / 1000
        for other in named[i + 1 :]
        if other.marker.kind in marker_names.NESTED
        and marker_names.rank(other.marker.kind) >= rank
    )
    return Place(at, next(later, max(duration, at)), bar=bar)
