"""What a script compiles to: the one form everything downstream reads."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Clip:
    """One stretch of the score, played once, at a level per track.

    `start` and `end` are score seconds (the score's first marker is 0.0).
    A level of None means the mixer's own level and mute; a number is a
    fraction of the mixer's gain, 0.0 to 1.0, and is heard even if the strip
    has that track muted. Where the clip lands in the output is the sum of
    the clips before it.
    """

    start: float
    end: float
    levels: tuple[float | None, ...]
    #: False for a clip that continues a pass split by a level lane, so the
    #: page can count passes rather than pieces.
    opens_pass: bool = True

    @property
    def length(self) -> float:
        """How long the clip is, in the unit of its ends."""
        return self.end - self.start


@dataclass(frozen=True)
class Timeline:
    """A whole loop: its clips in playing order, and what applies to all."""

    clips: list[Clip]
    tracks: tuple[str, ...]  # every track of the set, in set order
    speed: float | None = None  # a ratio; None plays at the exercise's own
    pitch: int = 0  # semitones
    warnings: list[str] = field(default_factory=list)

    @property
    def duration(self) -> float:
        """The loop's length in score seconds, before any speed change."""
        return sum(clip.length for clip in self.clips)
