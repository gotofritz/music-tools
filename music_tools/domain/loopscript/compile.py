"""A `Script` against a score and a set's tracks: the `Timeline` it stands for.

Addresses are resolved here, with the new language's own rule: a range runs
from the start of its first unit to the *end* of its last, so `[BAR2:BAR6]`
includes bar 6. That is the opposite of the CLI's `[2-6]`, which is why it
is written with a colon. A cue (a text block) is a point, and names that
point at either end.
"""

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass

from music_tools.domain.loopscript.errors import ScriptError
from music_tools.domain.loopscript.parse import (
    Address,
    Count,
    Let,
    Level,
    Mute,
    Passage,
    Range,
    RangeName,
    Repeat,
    Script,
    Setting,
    Silent,
    Solo,
    Statement,
    Where,
    parse,
)
from music_tools.domain.loopscript.timeline import Clip, Timeline
from music_tools.domain.tempo import parse_tempo
from music_tools.loop import Bar, Score

#: A script plays at most this many of a set's tracks.
MAX_SCRIPT_TRACKS = 4

#: The speeds the render cache can make, as for the player's slider.
SLOWEST, FASTEST = 0.5, 1.0
MAX_PITCH = 12

_BAR = re.compile(r"^bar(\d+)$", re.IGNORECASE)
_BEAT = re.compile(r"^bar(\d+)\.b(\d+)$", re.IGNORECASE)
_PLACE = re.compile(r"^t(\d+)$", re.IGNORECASE)
_EPSILON = 1e-9


@dataclass(frozen=True)
class _Span:
    start: float
    end: float


@dataclass(frozen=True)
class _Point:
    at: float


def compile_script(
    source: str,
    *,
    score: Score,
    tracks: Sequence[str],
    target_bpm: float | None = None,
) -> Timeline:
    """Parse `source` and resolve it; raises ScriptError at the first problem.

    `tracks` are the set's track names in set order (a member's label, or its
    file name). `target_bpm` is the exercise's, for a speed written as a BPM.
    """
    script = parse(source)
    return _Compiler(script, score, tuple(tracks), target_bpm).timeline()


class _Compiler:
    def __init__(
        self,
        script: Script,
        score: Score,
        tracks: tuple[str, ...],
        target_bpm: float | None,
    ) -> None:
        self.script = script
        self.score = score
        self.tracks = tracks
        self.target_bpm = target_bpm
        self.lets: dict[str, Range] = {}
        self.warnings: list[str] = []
        self.playing = self.chosen()

    def timeline(self) -> Timeline:
        clips = self.statements(self.script.body)
        return Timeline(
            clips=clips,
            tracks=self.tracks,
            speed=self.speed(self.script.speed),
            pitch=self.pitch(self.script.pitch),
            warnings=self.warnings,
        )

    # Tracks

    def chosen(self) -> list[int]:
        """The indexes of the tracks this script plays: all, or the header's."""
        named = self.script.tracks
        if named is None:
            if len(self.tracks) > MAX_SCRIPT_TRACKS:
                first = self.script.body[0].where if self.script.body else Where(1, 1)
                example = ", ".join(self.tracks[:MAX_SCRIPT_TRACKS])
                raise ScriptError(
                    f"this set has {len(self.tracks)} tracks and a script uses"
                    f" {MAX_SCRIPT_TRACKS} at most; name them first, like:"
                    f" tracks {example}",
                    line=first.line,
                    column=first.column,
                )
            return list(range(len(self.tracks)))
        if len(named) > MAX_SCRIPT_TRACKS:
            where = named[MAX_SCRIPT_TRACKS][1]
            raise ScriptError(
                f"a script uses {MAX_SCRIPT_TRACKS} tracks at most",
                line=where.line,
                column=where.column,
            )
        everyone = list(range(len(self.tracks)))
        return [self.track(name, where, among=everyone) for name, where in named]

    def track(self, name: str, where: Where, *, among: list[int] | None = None) -> int:
        """A track's index, by its name or its place in the set (t1, t2…)."""
        among = self.playing if among is None else among
        for index in among:
            if self.tracks[index].lower() == name.lower():
                return index
        if (place := _PLACE.match(name)) and int(place.group(1)) - 1 in among:
            return int(place.group(1)) - 1
        names = ", ".join(self.tracks[index] for index in among)
        raise ScriptError(
            f"no track called {name}; this set has {names}",
            line=where.line,
            column=where.column,
        )

    def levels(self, passage: Passage) -> tuple[float | None, ...]:
        """Each track's level over one passage, the words applied in order."""
        levels: list[float | None] = [None] * len(self.tracks)
        for word in passage.words:
            if isinstance(word, Silent):
                for index in self.playing:
                    levels[index] = 0.0
            elif isinstance(word, Mute):
                for name, where in word.tracks:
                    levels[self.track(name, where)] = 0.0
            elif isinstance(word, Solo):
                soloed = {self.track(name, where) for name, where in word.tracks}
                for index in self.playing:
                    levels[index] = 1.0 if index in soloed else 0.0
            elif isinstance(word, Level):
                if word.track.lower() == "all":
                    for index in self.playing:
                        levels[index] = word.value
                else:
                    levels[self.track(word.track, word.where)] = word.value
        for index in range(len(self.tracks)):
            if index not in self.playing:
                levels[index] = 0.0
        return tuple(levels)

    # Statements

    def statements(self, body: list[Statement]) -> list[Clip]:
        clips: list[Clip] = []
        for statement in body:
            if isinstance(statement, Let):
                self.lets[statement.name.lower()] = statement.range
            elif isinstance(statement, Repeat):
                once = self.statements(statement.body)
                times = self.times(
                    statement.count, once, what="this block", where=statement.where
                )
                clips.extend(once * times)
            else:
                clips.extend(self.passage(statement))
        return clips

    def passage(self, passage: Passage) -> list[Clip]:
        found = self.range(passage.target)
        levels = self.levels(passage)
        once = [] if found is None else [Clip(found.start, found.end, levels)]
        if passage.count is None:
            return once
        times = self.times(
            passage.count, once, what=passage.target.text, where=passage.count.where
        )
        return once * times

    def times(self, count: Count, once: list[Clip], *, what: str, where: Where) -> int:
        """How many passes a count asks for: as given, or enough to fill a time."""
        if count.times is not None:
            return count.times
        assert count.seconds is not None  # a Count is one or the other
        length = sum(clip.length for clip in once)
        if length <= _EPSILON:
            raise ScriptError(
                f"{what} plays nothing, so it cannot fill {count.text}",
                line=count.where.line,
                column=count.where.column,
            )
        return max(1, math.ceil(count.seconds / length - _EPSILON))

    # Ranges and addresses

    def range(self, target: Range | RangeName) -> _Span | None:
        """A range's span in score seconds, or None when it plays nothing."""
        if isinstance(target, RangeName):
            named = self.lets.get(target.name.lower())
            if named is None:
                raise ScriptError(
                    f"{target.name} is not a range; name one with"
                    f" let {target.name} = [...]",
                    line=target.where.line,
                    column=target.where.column,
                )
            target = named
        first = self.address(target.start)
        last = first if target.end is None else self.address(target.end)
        if target.end is None and isinstance(first, _Point):
            raise ScriptError(
                f"{target.start.written} is a point, not a span; give it an end,"
                f" like [{target.start.written}:END]",
                line=target.start.where.line,
                column=target.start.where.column,
            )
        start = first.start if isinstance(first, _Span) else first.at
        end = last.end if isinstance(last, _Span) else last.at
        end = min(end, self.score.duration)
        if end - start <= _EPSILON:
            warning = (
                f"line {target.where.line}: {target.text} ends before it starts,"
                " so it plays nothing"
            )
            if warning not in self.warnings:
                self.warnings.append(warning)
            return None
        return _Span(start, end)

    def address(self, address: Address) -> _Span | _Point:
        """One name: a bar or beat is a span, a cue or START/END a point.

        A literal label is tried first, as the CLI does, so a bar someone
        called BAR2 is that bar whatever its number.
        """
        key = address.name.lower()
        if key == "start":
            return _Point(0.0)
        if key == "end":
            return _Point(self.score.duration)
        for bar in self.score.bars:
            if bar.name.lower() == key:
                return _Span(bar.start, bar.end)
        for beat in self.score.beats:
            if beat.label and beat.label.lower() == key:
                return _Span(beat.start, beat.end)
        for block in self.score.textblocks:
            if block.name.lower() == key:
                return _Point(block.start)
        if self.score.end_marker and self.score.end_marker.name.lower() == key:
            return _Point(self.score.end_marker.start)
        if match := _BAR.match(key):
            bar = self.bar(int(match.group(1)), address)
            return _Span(bar.start, bar.end)
        if match := _BEAT.match(key):
            number, beat_number = int(match.group(1)), int(match.group(2))
            beats = self.bar(number, address).beats
            if not 1 <= beat_number <= len(beats):
                raise self.missing(
                    address,
                    f"bar {number} has no beat {beat_number}; it has B1–B{len(beats)}",
                )
            beat = beats[beat_number - 1]
            return _Span(beat.start, beat.end)
        raise self.missing(address, f"no bar, beat or cue called {address.name}")

    def bar(self, number: int, address: Address) -> Bar:
        first = self.score.numbered_from
        index = number - first
        if not 0 <= index < len(self.score.bars):
            last = first + len(self.score.bars) - 1
            raise self.missing(
                address,
                f"no bar called BAR{number}; the score has BAR{first}–BAR{last}",
            )
        return self.score.bars[index]

    def missing(self, address: Address, message: str) -> ScriptError:
        return ScriptError(
            message, line=address.where.line, column=address.where.column
        )

    # The header

    def speed(self, setting: Setting | None) -> float | None:
        if setting is None:
            return None
        token = setting.token
        where = setting.where
        if token.unit == "%":
            ratio = token.value / 100
        elif token.unit == "":
            if self.target_bpm is None:
                raise ScriptError(
                    f"speed {token.text} is a BPM, and this exercise has no target"
                    " BPM; write a percentage, like speed 80%",
                    line=where.line,
                    column=where.column,
                )
            ratio = parse_tempo(token.text, self.target_bpm).ratio or 0.0
        else:
            raise ScriptError(
                f"a speed is a percentage or a BPM, not {token.text}",
                line=where.line,
                column=where.column,
            )
        if not SLOWEST - _EPSILON <= ratio <= FASTEST + _EPSILON:
            raise ScriptError(
                f"a speed runs from {SLOWEST:.0%} to {FASTEST:.0%}, not {token.text}",
                line=where.line,
                column=where.column,
            )
        return round(ratio, 4)

    def pitch(self, setting: Setting | None) -> int:
        if setting is None:
            return 0
        token = setting.token
        if (
            token.unit
            or token.value != int(token.value)
            or abs(token.value) > MAX_PITCH
        ):
            raise ScriptError(
                f"a pitch runs from -{MAX_PITCH} to +{MAX_PITCH} semitones,"
                f" not {token.text}",
                line=setting.where.line,
                column=setting.where.column,
            )
        return int(token.value)
