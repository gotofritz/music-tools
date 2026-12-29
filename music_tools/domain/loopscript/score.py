"""The score a script names: a track set's markers as bars of beats, in seconds.

Every section, phrase and bar opens a bar, and every beat joins the bar it
falls in; a bar's own marker is its first beat. Off beats are not read yet.
Times are the tune's own, so the first bar starts where it was marked, and
the last runs to the end of the audio. Bars are numbered from 1 in time order.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field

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


class Score:
    """The bars and beats of one tune, in playing order."""

    numbered_from = 1

    def __init__(self, bars: list[Bar], duration: float):
        self.bars = bars
        self.duration = duration
        self.beats = [beat for bar in bars for beat in bar.beats]

    @classmethod
    def of(cls, markers: Iterable[Marker], duration: float) -> "Score":
        """The score of a set's markers, over a tune `duration` seconds long."""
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
        return cls(bars, duration)

    def bar_slices(self) -> list[tuple[float, float]]:
        """Start and end of every bar."""
        return [(bar.start, bar.end) for bar in self.bars]

    def beat_slices(self) -> list[tuple[float, float]]:
        """Start and end of every beat, across all bars."""
        return [(beat.start, beat.end) for beat in self.beats]
