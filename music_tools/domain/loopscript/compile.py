"""A `Script` against a score and a set's tracks: the `Timeline` it stands for.

Addresses are resolved here, with the new language's own rule: a range runs
from the start of its first unit to the *end* of its last, so `[M2:M6]`
includes bar 6; `[M2..M6]` stops where bar 6 starts. A name is any the markers
list gives a marker (`P2`, `M3`, `B9`, a custom name). `START`, `END` and off
beats are points.

A passage with level lanes under it is split into contiguous clips wherever a
lane's level changes; only the first of them `opens_pass`. Loop variables
(`repeat n in 1..4`) are substituted into `{…}` in a name as it is resolved,
so a range named with `let` takes the value where it is played.
"""

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass

from music_tools.domain.loopscript.errors import ScriptError
from music_tools.domain.loopscript.parse import (
    Address,
    Count,
    Lane,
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
    Variable,
    Where,
    parse,
)
from music_tools.domain.loopscript.score import Score
from music_tools.domain.loopscript.timeline import Clip, Timeline
from music_tools.domain.tempo import parse_tempo

#: A script plays at most this many of a set's tracks.
MAX_SCRIPT_TRACKS = 4

#: The speeds the render cache can make, as for the player's slider.
SLOWEST, FASTEST = 0.5, 1.0
MAX_PITCH = 12

_OLD_BAR = re.compile(r"^bar(\d+)(?:\.b(\d+))?$", re.IGNORECASE)
_BAR_BEAT = re.compile(r"^(.+)\.b(\d+)$", re.IGNORECASE)
_COUNTED = re.compile(r"^([spmbo])(\d+)$", re.IGNORECASE)
_KIND_WORDS = {
    "S": ("section", "sections"),
    "P": ("phrase", "phrases"),
    "M": ("bar", "bars"),
    "B": ("beat", "beats"),
    "O": ("off beat", "off beats"),
}
_PLACE = re.compile(r"^t(\d+)$", re.IGNORECASE)
_RELATIVE_BEAT = re.compile(r"^b(\d+)$", re.IGNORECASE)
_BRACES = re.compile(r"\{([^}]*)\}")
_EXPRESSION = re.compile(r"\s*(\d+|[A-Za-z_]\w*|[-+*()])")

Env = dict[str, int]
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
        clips = self.statements(self.script.body, {})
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

    def lane_tracks(self, lane: Lane) -> list[int]:
        if lane.track.lower() == "all":
            return list(self.playing)
        return [self.track(lane.track, lane.where)]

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

    def statements(self, body: list[Statement], env: Env) -> list[Clip]:
        clips: list[Clip] = []
        for statement in body:
            if isinstance(statement, Let):
                self.lets[statement.name.lower()] = statement.range
            elif isinstance(statement, Repeat) and isinstance(
                statement.count, Variable
            ):
                clips.extend(self.counting(statement, statement.count, env))
            elif isinstance(statement, Repeat):
                assert isinstance(statement.count, Count)
                once = self.statements(statement.body, env)
                times = self.times(
                    statement.count, once, what="this block", where=statement.where
                )
                clips.extend(once * times)
            else:
                clips.extend(self.passage(statement, env))
        return clips

    def counting(self, repeat: Repeat, variable: Variable, env: Env) -> list[Clip]:
        """`repeat n in a..b`: the body once for each value, `n` bound to it."""
        if variable.name in env:
            raise ScriptError(
                f"{variable.name} is already counting in the loop around this one",
                line=variable.where.line,
                column=variable.where.column,
            )
        first = self.bound(variable.first, variable.bounds[0], env)
        last = self.bound(variable.last, variable.bounds[1], env)
        step = 1 if last >= first else -1
        clips: list[Clip] = []
        for value in range(first, last + step, step):
            clips.extend(self.statements(repeat.body, {**env, variable.name: value}))
        return clips

    def bound(self, text: str, where: Where, env: Env) -> int:
        """A loop bound: a whole number, or `{…}` from the loops around it."""
        if not text.startswith("{"):
            return int(text)
        try:
            return _evaluate(text[1:-1], env)
        except _Unknown as unknown:
            message = f"no loop variable called {unknown} in {text}"
        except _Unreadable:
            message = (
                f"cannot read {text}: use whole numbers, loop variables,"
                " + - * and brackets"
            )
        raise ScriptError(message, line=where.line, column=where.column)

    def passage(self, passage: Passage, env: Env) -> list[Clip]:
        found = self.range(passage.target, env)
        levels = self.levels(passage)
        if found is None:
            once: list[Clip] = []
        elif passage.lanes:
            once = self.split(passage, found, levels, env)
        else:
            once = [Clip(found.start, found.end, levels)]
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

    # Level lanes

    def split(
        self,
        passage: Passage,
        span: _Span,
        base: tuple[float | None, ...],
        env: Env,
    ) -> list[Clip]:
        """A passage cut wherever a lane changes a level, each piece at its levels.

        Lanes apply in the order written, so a later one wins where two
        overlap; outside every lane a track keeps the passage's own level.
        """
        stretches: list[tuple[float, float, list[int], float]] = []
        for lane in passage.lanes:
            tracks = self.lane_tracks(lane)
            for segment in lane.segments:
                for start, end in self.lane_spans(
                    lane, segment.range, span, passage, env
                ):
                    stretches.append((start, end, tracks, segment.value))
        edges = sorted({span.start, span.end, *(t for s in stretches for t in s[:2])})
        clips: list[Clip] = []
        for start, end in zip(edges, edges[1:], strict=False):
            if end - start <= _EPSILON:
                continue
            levels = list(base)
            for first, last, tracks, value in stretches:
                if first <= start + _EPSILON and last >= end - _EPSILON:
                    for index in tracks:
                        levels[index] = value
            clips.append(Clip(start, end, tuple(levels), opens_pass=not clips))
        return clips

    def lane_spans(
        self,
        lane: Lane,
        found: Range,
        span: _Span,
        passage: Passage,
        env: Env,
    ) -> list[tuple[float, float]]:
        """Where one range of a lane applies, in score seconds, inside the passage."""
        if lane.each is None:
            resolved = self.range(found, env, warn=False)
            if resolved is None:
                return []
            if (
                resolved.start < span.start - _EPSILON
                or resolved.end > span.end + _EPSILON
            ):
                raise ScriptError(
                    f"{found.text} is outside this passage, {passage.target.text}",
                    line=found.where.line,
                    column=found.where.column,
                )
            return [(resolved.start, resolved.end)]
        spans: list[tuple[float, float]] = []
        for index, bar in enumerate(self.score.bars):
            if bar.end <= span.start + _EPSILON or bar.start >= span.end - _EPSILON:
                continue
            # Numbers first: [B5:B4] is empty on purpose, and is not an error
            # for naming a fifth beat.
            low = self.beat_number(found.start, env)
            high = low if found.end is None else self.beat_number(found.end, env)
            if low > high:
                continue
            first = self.beat_in(found.start, low, index)
            last = self.beat_in(found.end or found.start, high, index)
            start = max(first.start, span.start)
            end = min(last.end, span.end)
            if end - start > _EPSILON:
                spans.append((start, end))
        return spans

    def beat_number(self, address: Address, env: Env) -> int:
        """The 3 of `B3`, in a lane that runs in each bar."""
        match = _RELATIVE_BEAT.match(self.substitute(address, env))
        if not match:
            raise self.missing(
                address, "in each bar, a range is written in beats, like [B1:B2]"
            )
        return int(match.group(1))

    def beat_in(self, address: Address, number: int, index: int) -> _Span:
        """Beat `number` of bar `index`: the bar's own third beat for B3."""
        beats = self.score.bars[index].beats
        if not 1 <= number <= len(beats):
            raise self.missing(
                address,
                f"bar {index + self.score.numbered_from} has no beat {number};"
                f" it has B1–B{len(beats)}",
            )
        return _Span(beats[number - 1].start, beats[number - 1].end)

    # Loop variables

    def substitute(self, address: Address, env: Env) -> str:
        """The address's name with every `{…}` worked out against `env`."""

        def value(match: re.Match[str]) -> str:
            try:
                return str(_evaluate(match.group(1), env))
            except _Unknown as unknown:
                raise self.missing(
                    address, f"no loop variable called {unknown} in {address.name}"
                ) from None
            except _Unreadable:
                raise self.missing(
                    address,
                    f"cannot read {address.name}: use whole numbers, loop"
                    " variables, + - * and brackets",
                ) from None

        return _BRACES.sub(value, address.name)

    # Ranges and addresses

    def range(
        self, target: Range | RangeName, env: Env | None = None, *, warn: bool = True
    ) -> _Span | None:
        """A range's span in score seconds, or None when it plays nothing."""
        env = env or {}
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
        first = self.address(target.start, env)
        last = first if target.end is None else self.address(target.end, env)
        if target.end is None and isinstance(first, _Point):
            raise ScriptError(
                f"{target.start.written} is a point, not a span; give it an end,"
                f" like [{target.start.written}:END]",
                line=target.start.where.line,
                column=target.start.where.column,
            )
        start = first.start if isinstance(first, _Span) else first.at
        if isinstance(last, _Point):
            end = last.at
        else:
            end = last.start if target.to_start else last.end
        end = min(end, self.score.duration)
        if end - start <= _EPSILON:
            if not warn:
                return None
            warning = (
                f"line {target.where.line}: {target.text} ends before it starts,"
                " so it plays nothing"
            )
            if warning not in self.warnings:
                self.warnings.append(warning)
            return None
        return _Span(start, end)

    def address(self, address: Address, env: Env) -> _Span | _Point:
        """One name: a marker by any of its names, a bar's beat, START or END.

        Spans for sections, phrases, bars and beats; points for off beats and
        the two ends. A custom name wins over a counted one that clashes.
        """
        name = self.substitute(address, env)
        key = name.lower()
        if key == "start":
            return _Point(0.0)
        if key == "end":
            return _Point(self.score.duration)
        if (place := self.score.place(key)) is not None:
            return _Point(place.start) if place.point else _Span(place.start, place.end)
        if match := _OLD_BAR.match(key):
            better = f"M{match.group(1)}" + (
                f".B{match.group(2)}" if match.group(2) else ""
            )
            raise self.missing(
                address, f"{name} is not a name any more: write {better}"
            )
        if (
            (match := _BAR_BEAT.match(key))
            and (opens := self.score.place(match.group(1))) is not None
            and opens.bar is not None
        ):
            bar_name = name[: len(match.group(1))]
            number = int(match.group(2))
            beats = self.score.bars[opens.bar].beats
            if not 1 <= number <= len(beats):
                raise self.missing(
                    address,
                    f"{bar_name} has no beat {number}; it has B1–B{len(beats)}",
                )
            beat = beats[number - 1]
            return _Span(beat.start, beat.end)
        if match := _COUNTED.match(key):
            letter = match.group(1).upper()
            kind = _KIND_WORDS[letter]
            have = self.score.counts.get(letter, 0)
            if not have:
                raise self.missing(address, f"the set has no {kind[1]}")
            raise self.missing(
                address,
                f"no {kind[0]} called {letter}{match.group(2)};"
                f" the set has {letter}1–{letter}{have}",
            )
        raise self.missing(address, f"no bar, beat or name called {name}")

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


# Arithmetic in braces: whole numbers, loop variables, + - * and brackets.


class _Unknown(Exception):
    """A name in braces that no loop around it binds."""


class _Unreadable(Exception):
    """Braces holding something other than the arithmetic allowed."""


def _evaluate(text: str, env: Env) -> int:
    tokens: list[str] = []
    at = 0
    while at < len(text):
        if text[at:].strip() == "":
            break
        match = _EXPRESSION.match(text, at)
        if match is None:
            raise _Unreadable(text)
        tokens.append(match.group(1))
        at = match.end()
    position = 0

    def peek() -> str | None:
        return tokens[position] if position < len(tokens) else None

    def take() -> str:
        nonlocal position
        if position >= len(tokens):
            raise _Unreadable(text)
        position += 1
        return tokens[position - 1]

    def sum_() -> int:
        total = product()
        while peek() in ("+", "-"):
            total = total + product() if take() == "+" else total - product()
        return total

    def product() -> int:
        total = factor()
        while peek() == "*":
            take()
            total *= factor()
        return total

    def factor() -> int:
        token = take()
        if token == "-":
            return -factor()
        if token == "(":
            inside = sum_()
            if take() != ")":
                raise _Unreadable(text)
            return inside
        if token.isdigit():
            return int(token)
        if token[0].isalpha() or token[0] == "_":
            if token not in env:
                raise _Unknown(token)
            return env[token]
        raise _Unreadable(text)

    result = sum_()
    if position != len(tokens):
        raise _Unreadable(text)
    return result
