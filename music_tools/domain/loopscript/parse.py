"""Tokens into a `Script`: what was written, checked for shape, not meaning.

Recursive descent, one function per construct, so every error can say
exactly where it is and what was expected. Nothing here needs a score:
whether M19 exists, or a track is called piano, is `compile`'s question.

    script    := header* statement*
    header    := 'speed' NUMBER | 'pitch' NUMBER | 'tracks' NAME (',' NAME)*
    statement := 'let' NAME '=' range
               | 'repeat' (count | NAME 'in' bound '..' bound) ':' block
               | (range | NAME) word* (NEWLINE INDENT lane+ DEDENT)?
    word      := '*' count | 'silent' | ('mute' | 'solo') NAME (',' NAME)*
               | NAME '=' level
    lane      := NAME ('each' 'bar')? ':' (range '=' level)+
    range     := '[' address ((':' | '..') address)? ']'
    address   := NAME | STRING     # a NAME may hold {…}: B{5-n}
    bound     := NUMBER | BRACE    # {5-w}: worked out from an outer loop
"""

from dataclasses import dataclass, field

from music_tools.domain.loopscript.errors import ScriptError
from music_tools.domain.loopscript.tokens import Token, tokenize

HEADERS = ("speed", "pitch", "tracks")

#: What a drill never does: these edit data, and only the console runs them.
CONSOLE_ONLY = "commands run in the console, not in a drill"
COMMAND_WORDS = ("del", "name", "drill")


@dataclass(frozen=True)
class Where:
    line: int
    column: int


@dataclass(frozen=True)
class Address:
    name: str  # as written, quotes removed
    written: str  # as written, quotes and all
    where: Where


@dataclass(frozen=True)
class Range:
    start: Address
    end: Address | None  # None: [x], the same as [x:x]
    where: Where
    to_start: bool = False  # [x..y]: up to where y starts

    @property
    def text(self) -> str:
        if self.end is None:
            return f"[{self.start.written}]"
        joint = ".." if self.to_start else ":"
        return f"[{self.start.written}{joint}{self.end.written}]"


@dataclass(frozen=True)
class RangeName:
    """A range named earlier with `let`."""

    name: str
    where: Where

    @property
    def text(self) -> str:
        return self.name


@dataclass(frozen=True)
class Count:
    """How many times: a number of passes, or as many as fill a time."""

    times: int | None
    seconds: float | None
    text: str  # as written: '8', '2m'
    where: Where


@dataclass(frozen=True)
class Level:
    track: str  # a track's name, 'tN', or 'all'
    value: float  # a fraction, 0.0 to 1.0
    where: Where


@dataclass(frozen=True)
class Silent:
    where: Where


@dataclass(frozen=True)
class Mute:
    tracks: list[tuple[str, Where]]
    where: Where


@dataclass(frozen=True)
class Solo:
    tracks: list[tuple[str, Where]]
    where: Where


Word = Level | Silent | Mute | Solo


@dataclass(frozen=True)
class Segment:
    """One range of a lane, and the level the track plays at over it."""

    range: Range
    value: float


@dataclass(frozen=True)
class Lane:
    """An indented line under a passage: one track's levels over parts of it.

    With `each` set to 'bar', its ranges are beats, relative to every bar of
    the passage; without, they are absolute and must lie inside it.
    """

    track: str
    each: str | None
    segments: list[Segment]
    where: Where


@dataclass(frozen=True)
class Passage:
    target: Range | RangeName
    words: list[Word]
    count: Count | None
    where: Where
    lanes: list[Lane] = field(default_factory=list)


@dataclass(frozen=True)
class Let:
    name: str
    range: Range
    where: Where


@dataclass(frozen=True)
class Variable:
    """`repeat n in 1..4`: the name, and the bounds it counts between.

    A bound is a whole number as written, or `{…}` arithmetic on the loops
    around it, worked out each time the loop starts.
    """

    name: str
    first: str
    last: str
    where: Where
    bounds: tuple[Where, Where]


@dataclass(frozen=True)
class Repeat:
    count: Count | Variable
    body: "list[Statement]"
    where: Where


Statement = Passage | Let | Repeat


@dataclass(frozen=True)
class Setting:
    """A header value: `speed 80%` or `pitch -2`, kept as its token."""

    token: Token

    @property
    def where(self) -> Where:
        return Where(self.token.line, self.token.column)


@dataclass
class Script:
    speed: Setting | None = None
    pitch: Setting | None = None
    tracks: list[tuple[str, Where]] | None = None
    body: list[Statement] = field(default_factory=list)


def parse(source: str) -> Script:
    """Read a script; raises ScriptError at the first thing out of shape."""
    return _Parser(tokenize(source)).script()


class _Parser:
    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.at = 0

    # Looking and taking

    @property
    def token(self) -> Token:
        return self.tokens[self.at]

    def take(self) -> Token:
        token = self.tokens[self.at]
        self.at += 1
        return token

    def looking_at(self, kind: str, text: str | None = None) -> bool:
        token = self.token
        return token.kind == kind and (text is None or token.text.lower() == text)

    def expect(self, kind: str, text: str, after: str = "") -> Token:
        if not self.looking_at(kind, text):
            raise self.fail(f"expected {text!r}" + (f" after {after}" if after else ""))
        return self.take()

    def fail(self, message: str, token: Token | None = None) -> ScriptError:
        token = token or self.token
        return ScriptError(message, line=token.line, column=token.column)

    def end_of_line(self) -> None:
        if not self.looking_at("NEWLINE"):
            raise self.fail(f"unexpected {self.token.text!r}")
        self.take()

    # The grammar

    def script(self) -> Script:
        script = Script()
        while self.looking_at("NAME") and self.token.text.lower() in HEADERS:
            self.header(script)
        script.body = self.statements(top=True)
        if not self.looking_at("EOF"):
            raise self.fail(f"unexpected {self.token.text!r}")
        return script

    def header(self, script: Script) -> None:
        word = self.take().text.lower()
        if word == "tracks":
            script.tracks = self.names()
        else:
            if not self.looking_at("NUMBER"):
                raise self.fail(f"expected a number after {word}")
            setting = Setting(self.take())
            if word == "speed":
                script.speed = setting
            else:
                script.pitch = setting
        self.end_of_line()

    def names(self) -> list[tuple[str, Where]]:
        names = [self.name()]
        while self.looking_at("PUNCT", ","):
            self.take()
            names.append(self.name())
        return names

    def name(self) -> tuple[str, Where]:
        if not self.looking_at("NAME"):
            raise self.fail("expected a track's name")
        token = self.take()
        return token.text, Where(token.line, token.column)

    def statements(self, *, top: bool = False) -> list[Statement]:
        body: list[Statement] = []
        while not (self.looking_at("EOF") or self.looking_at("DEDENT")):
            body.append(self.statement(top=top))
        return body

    def statement(self, *, top: bool) -> Statement:
        token = self.token
        where = Where(token.line, token.column)
        if token.kind == "INDENT":
            raise self.fail("this line is indented, but nothing above it opens a block")
        word = token.text.lower() if token.kind == "NAME" else ""
        if word in HEADERS:
            raise self.fail(f"{word} belongs at the top, before the first passage")
        if word == "let":
            return self.let(where)
        if word == "repeat":
            return self.repeat(where)
        if word in COMMAND_WORDS and self.command_follows():
            raise self.fail(CONSOLE_ONLY)
        return self.passage(where)

    def command_follows(self) -> bool:
        """`del M3`, not a range named `del` with a level after it: `del bass=50`."""
        after, then = self.tokens[self.at + 1], self.tokens[self.at + 2]
        if after.kind == "STRING" or (after.kind, after.text) == ("PUNCT", "["):
            return True
        return after.kind == "NAME" and (then.kind, then.text) != ("PUNCT", "=")

    def let(self, where: Where) -> Let:
        self.take()
        if not self.looking_at("NAME"):
            raise self.fail("expected a name after let")
        name = self.take().text
        self.expect("PUNCT", "=", after=f"let {name}")
        found = self.range()
        self.end_of_line()
        return Let(name, found, where)

    def repeat(self, where: Where) -> Repeat:
        self.take()
        count: Count | Variable
        if self.looking_at("NAME"):
            count = self.variable()
            said = f"repeat {count.name} in {count.first}..{count.last}"
        else:
            count = self.count("repeat")
            said = f"repeat {count.text}"
        self.expect("PUNCT", ":", after=said)
        self.end_of_line()
        if not self.looking_at("INDENT"):
            raise self.fail(f"{said} needs an indented block under it")
        self.take()
        body = self.statements()
        self.take()  # the DEDENT that ended them
        return Repeat(count, body, where)

    def variable(self) -> Variable:
        token = self.take()
        self.expect("NAME", "in", after=f"repeat {token.text}")
        first, at_first = self.bound()
        self.expect("PUNCT", "..", after=f"repeat {token.text} in {first}")
        last, at_last = self.bound()
        return Variable(
            token.text,
            first,
            last,
            Where(token.line, token.column),
            (at_first, at_last),
        )

    def bound(self) -> tuple[str, Where]:
        token = self.token
        where = Where(token.line, token.column)
        if token.kind == "BRACE":
            self.take()
            return token.text, where
        if token.kind != "NUMBER" or token.unit or token.value != int(token.value):
            raise self.fail(f"a loop runs between whole numbers, not {token.text}")
        self.take()
        return str(int(token.value)), where

    def count(self, after: str) -> Count:
        token = self.token
        where = Where(token.line, token.column)
        if token.kind != "NUMBER" or token.unit not in ("", "m", "s"):
            raise self.fail(
                f"expected a count, like 8, or a time, like 2m, after {after}"
            )
        self.take()
        if token.unit == "":
            if token.value != int(token.value) or token.value < 1:
                raise self.fail(
                    f"a count is a whole number from 1, not {token.text}", token
                )
            return Count(int(token.value), None, token.text, where)
        seconds = token.value * (60 if token.unit == "m" else 1)
        if seconds <= 0:
            raise self.fail(
                f"a time to fill is more than nothing, not {token.text}", token
            )
        return Count(None, seconds, token.text, where)

    def passage(self, where: Where) -> Passage:
        target: Range | RangeName
        if self.looking_at("PUNCT", "["):
            target = self.range()
        elif self.looking_at("NAME"):
            token = self.take()
            target = RangeName(token.text, where)
        else:
            raise self.fail(f"unexpected {self.token.text!r}")
        words: list[Word] = []
        count: Count | None = None
        while not self.looking_at("NEWLINE"):
            token = self.token
            here = Where(token.line, token.column)
            if self.looking_at("PUNCT", "*"):
                if count is not None:
                    raise self.fail(
                        "a passage repeats once; this one already has a count"
                    )
                self.take()
                count = self.count("*")
                # A count's place for errors is its '*', which is what reads
                # as "the repeat" on the line.
                count = Count(count.times, count.seconds, count.text, here)
            elif self.looking_at("NAME", "silent"):
                self.take()
                words.append(Silent(here))
            elif self.looking_at("NAME", "mute") or self.looking_at("NAME", "solo"):
                kind = Mute if self.take().text.lower() == "mute" else Solo
                words.append(kind(self.names(), here))
            elif self.looking_at("NAME"):
                words.append(self.level())
            elif self.looking_at("PUNCT", "+=") or self.looking_at("PUNCT", "-="):
                raise self.fail(CONSOLE_ONLY)
            else:
                raise self.fail(f"unexpected {token.text!r}")
        self.take()
        lanes: list[Lane] = []
        if self.looking_at("INDENT"):
            self.take()
            while not self.looking_at("DEDENT"):
                lanes.append(self.lane())
            self.take()
        return Passage(target, words, count, where, lanes)

    def lane(self) -> Lane:
        token = self.token
        following = self.tokens[self.at + 1]
        opens = following.kind == "PUNCT" and following.text == ":"
        if token.kind == "NAME" and following.text == "=":
            value = self.tokens[self.at + 2]
            raise self.fail(
                f"{token.text}={value.text} is for the whole passage, so it goes on"
                " the passage's own line, after the range. An indented line sets"
                " one track over part of it, like: bass: [M2]=0"
            )
        if token.kind != "NAME" or not (opens or following.text.lower() == "each"):
            raise self.fail(
                "a line indented under a passage sets one track's levels,"
                " like: bass: [M2]=0"
            )
        self.take()
        each = None
        if self.looking_at("NAME", "each"):
            self.take()
            kind = self.token
            if not self.looking_at("NAME", "bar"):
                raise self.fail(
                    "each bar is the only one so far; phrases and beats need"
                    " markers the score does not have yet"
                )
            self.take()
            each = kind.text.lower()
        self.expect("PUNCT", ":", after=token.text)
        segments: list[Segment] = []
        while not self.looking_at("NEWLINE"):
            found = self.range()
            self.expect("PUNCT", "=", after=found.text)
            segments.append(Segment(found, self.level_value()))
        if not segments:
            raise self.fail("expected a range and its level, like [M2]=0")
        self.take()
        return Lane(token.text, each, segments, Where(token.line, token.column))

    def level(self) -> Level:
        name = self.take()
        self.expect("PUNCT", "=", after=name.text)
        return Level(name.text, self.level_value(), Where(name.line, name.column))

    def level_value(self) -> float:
        """A level as a fraction: 0–100 as a percentage, or decibels at or below 0."""
        token = self.token
        if token.kind != "NUMBER" or token.unit not in ("", "%", "dB"):
            raise self.fail("expected a level, like 100 or -6dB")
        self.take()
        if token.unit == "dB":
            if token.value > 0:
                raise self.fail(f"a level in dB is 0 or below, not {token.text}", token)
            return 10 ** (token.value / 20)
        if not 0 <= token.value <= 100:
            raise self.fail(f"a level runs from 0 to 100, not {token.text}", token)
        return token.value / 100

    def range(self) -> Range:
        opening = self.expect("PUNCT", "[")
        start = self.address()
        end = None
        to_start = self.looking_at("PUNCT", "..")
        if to_start or self.looking_at("PUNCT", ":"):
            self.take()
            end = self.address()
        if not self.looking_at("PUNCT", "]"):
            raise self.fail("expected ']'")
        self.take()
        return Range(start, end, Where(opening.line, opening.column), to_start)

    def address(self) -> Address:
        token = self.token
        if token.kind not in ("NAME", "STRING"):
            raise self.fail("expected a bar, beat or name")
        self.take()
        name = token.text.strip('"') if token.kind == "STRING" else token.text
        return Address(name, token.text, Where(token.line, token.column))
