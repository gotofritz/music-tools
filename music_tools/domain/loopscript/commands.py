"""Command scripts: the studio console's lines, read for shape, not meaning.

A drill script describes sound and never writes; a command script is run once
to edit a set's markers, loops and drills. They share the tokens and the
drill scripts' names and ranges, and nothing else. Whether M19 exists is the
console's question (`domain/console.py`), asked as each line runs.

    script  := (command NEWLINE)*
    command := target ('+=' | '-=') time
             | address '=' time
             | 'name' address STRING
             | 'del' ('loop' range | 'drill' STRING | target)
             | 'loop' range
             | 'drill' STRING '=' (TRIPLE | STRING)
    target  := range | address
    time    := NUMBER in s or ms
"""

from dataclasses import dataclass

from music_tools.domain.loopscript.errors import ScriptError
from music_tools.domain.loopscript.parse import Address, Range, Where, _Parser
from music_tools.domain.loopscript.tokens import Token, tokenize

Target = Address | Range


@dataclass(frozen=True)
class Nudge:
    target: Target
    by_ms: int
    where: Where


@dataclass(frozen=True)
class MoveTo:
    target: Address
    at_ms: int
    where: Where


@dataclass(frozen=True)
class Rename:
    target: Address
    text: str  # empty: back to its counted name
    where: Where


@dataclass(frozen=True)
class DeleteMarkers:
    target: Target
    where: Where


@dataclass(frozen=True)
class MakeLoop:
    range: Range
    where: Where


@dataclass(frozen=True)
class DeleteLoop:
    range: Range
    where: Where


@dataclass(frozen=True)
class WriteDrill:
    name: str
    source: str
    where: Where


@dataclass(frozen=True)
class DeleteDrill:
    name: str
    where: Where


Command = (
    Nudge | MoveTo | Rename | DeleteMarkers | MakeLoop | DeleteLoop | WriteDrill
) | DeleteDrill


def parse_commands(source: str) -> list[Command]:
    """Read a command script; raises ScriptError at the first thing out of shape."""
    return _Commands(tokenize(source)).commands()


class _Commands(_Parser):
    def commands(self) -> list[Command]:
        commands: list[Command] = []
        while not self.looking_at("EOF"):
            if self.looking_at("INDENT"):
                raise self.fail("a command is not indented")
            commands.append(self.command())
            self.end_of_line()
        return commands

    def command(self) -> Command:
        token = self.token
        where = Where(token.line, token.column)
        word = token.text.lower() if token.kind == "NAME" else ""
        if word == "name":
            self.take()
            target = self.address()
            return Rename(target, self.quoted("the name"), where)
        if word == "del":
            self.take()
            return self.delete(where)
        if word == "loop":
            self.take()
            return MakeLoop(self.range(), where)
        if word == "drill":
            self.take()
            name = self.quoted("the drill's name")
            self.expect("PUNCT", "=")
            return WriteDrill(name, self.script_text(), where)
        target: Target = (
            self.range() if self.looking_at("PUNCT", "[") else self.address()
        )
        if self.looking_at("PUNCT", "+=") or self.looking_at("PUNCT", "-="):
            sign = 1 if self.take().text == "+=" else -1
            return Nudge(target, sign * self.time(), where)
        if self.looking_at("PUNCT", "="):
            if isinstance(target, Range):
                raise self.fail("a range can only be moved by an offset: += or -=")
            self.take()
            return MoveTo(target, self.time(), where)
        raise self.fail("expected '+=', '-=' or '='")

    def delete(self, where: Where) -> Command:
        if self.looking_at("NAME", "loop"):
            self.take()
            return DeleteLoop(self.range(), where)
        if self.looking_at("NAME", "drill"):
            self.take()
            return DeleteDrill(self.quoted("the drill's name"), where)
        if self.looking_at("PUNCT", "["):
            return DeleteMarkers(self.range(), where)
        if self.token.kind in ("NAME", "STRING"):
            return DeleteMarkers(self.address(), where)
        raise self.fail("expected a marker, a range, 'loop' or 'drill'")

    def quoted(self, what: str) -> str:
        if not self.looking_at("STRING"):
            raise self.fail(f"expected {what} in quotes")
        return self.take().text[1:-1]

    def script_text(self) -> str:
        token: Token = self.token
        if token.kind == "TRIPLE":
            self.take()
            return token.text[3:-3]
        if token.kind == "STRING":
            self.take()
            return token.text[1:-1]
        raise self.fail('expected the script, in """ or "')

    def time(self) -> int:
        token = self.token
        if token.kind != "NUMBER" or token.unit not in ("s", "ms"):
            raise self.fail(f"expected a time in s or ms, not {token.text!r}")
        self.take()
        return round(token.value * 1000) if token.unit == "s" else round(token.value)


__all__ = [
    "Command",
    "DeleteDrill",
    "DeleteLoop",
    "DeleteMarkers",
    "MakeLoop",
    "MoveTo",
    "Nudge",
    "Rename",
    "ScriptError",
    "Target",
    "WriteDrill",
    "parse_commands",
]
