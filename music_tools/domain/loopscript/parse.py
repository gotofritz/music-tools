"""Tokens into a `Script`: what was written, checked for shape, not meaning.

Recursive descent, one function per construct, so every error can say
exactly where it is and what was expected. Nothing here needs a score:
whether BAR19 exists, or a track is called piano, is `compile`'s question.

    script    := header* statement*
    header    := 'speed' NUMBER | 'pitch' NUMBER | 'tracks' NAME (',' NAME)*
    statement := 'let' NAME '=' range
               | 'repeat' count ':' NEWLINE INDENT statement+ DEDENT
               | (range | NAME) word*
    word      := '*' count | 'silent' | ('mute' | 'solo') NAME (',' NAME)*
               | NAME '=' level
    range     := '[' address (':' address)? ']'
    address   := NAME | STRING
"""

from dataclasses import dataclass, field

from music_tools.domain.loopscript.errors import ScriptError
from music_tools.domain.loopscript.tokens import Token, tokenize

HEADERS = ("speed", "pitch", "tracks")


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

    @property
    def text(self) -> str:
        if self.end is None:
            return f"[{self.start.written}]"
        return f"[{self.start.written}:{self.end.written}]"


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
class Passage:
    target: Range | RangeName
    words: list[Word]
    count: Count | None
    where: Where


@dataclass(frozen=True)
class Let:
    name: str
    range: Range
    where: Where


@dataclass(frozen=True)
class Repeat:
    count: Count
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
        return self.passage(where)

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
        count = self.count("repeat")
        self.expect("PUNCT", ":", after=f"repeat {count.text}")
        self.end_of_line()
        if not self.looking_at("INDENT"):
            raise self.fail(f"repeat {count.text} needs an indented block under it")
        self.take()
        body = self.statements()
        self.take()  # the DEDENT that ended them
        return Repeat(count, body, where)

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
            else:
                raise self.fail(f"unexpected {token.text!r}")
        self.take()
        return Passage(target, words, count, where)

    def level(self) -> Level:
        name = self.take()
        self.expect("PUNCT", "=", after=name.text)
        token = self.token
        if token.kind != "NUMBER" or token.unit not in ("", "%", "dB"):
            raise self.fail("expected a level, like 100 or -6dB")
        self.take()
        if token.unit == "dB":
            if token.value > 0:
                raise self.fail(f"a level in dB is 0 or below, not {token.text}", token)
            value = 10 ** (token.value / 20)
        else:
            if not 0 <= token.value <= 100:
                raise self.fail(f"a level runs from 0 to 100, not {token.text}", token)
            value = token.value / 100
        return Level(name.text, value, Where(name.line, name.column))

    def range(self) -> Range:
        opening = self.expect("PUNCT", "[")
        start = self.address()
        end = None
        if self.looking_at("PUNCT", ":"):
            self.take()
            end = self.address()
        if not self.looking_at("PUNCT", "]"):
            raise self.fail("expected ']'")
        self.take()
        return Range(start, end, Where(opening.line, opening.column))

    def address(self) -> Address:
        token = self.token
        if token.kind not in ("NAME", "STRING"):
            raise self.fail("expected a bar, beat or cue")
        self.take()
        name = token.text.strip('"') if token.kind == "STRING" else token.text
        return Address(name, token.text, Where(token.line, token.column))
