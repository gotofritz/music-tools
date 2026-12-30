"""Text into tokens, each knowing its line and column.

A script is line-based and indented like Python: every line ends in a
NEWLINE, and a change of indentation is an INDENT or a DEDENT. Comments run
from `#` to the end of the line. A NEWLINE's column is just past the line's
last token, which is where "expected ':'" wants to point.
"""

import re
from dataclasses import dataclass

from music_tools.domain.loopscript.errors import ScriptError

_PATTERNS = [
    # A console's drill script, which may run over several lines.
    ("TRIPLE", r'"""[\s\S]*?"""'),
    ("STRING", r'"[^"\n]*"'),
    ("NUMBER", r"[+-]?\d+(?:\.\d+)?(?:%|dB|ms|m|s)?(?![A-Za-z0-9_])"),
    # A name may carry `{…}` arithmetic on loop variables: `B{5-n}`.
    # A dot joins a bar to its beat (`M7.B3`); two dots are a range's `..`.
    ("NAME", r"[A-Za-z_](?:[A-Za-z0-9_]|\.(?!\.)|\{[^}\n]*\})*"),
    ("PUNCT", r"\.\.|\+=|-=|[\[\]:*=,]"),
    ("BRACE", r"\{[^}\n]*\}"),  # a loop bound worked out from an outer loop
    ("SPACE", r"[ \t]+"),
    ("COMMENT", r"#.*"),
]
_TOKEN = re.compile("|".join(f"(?P<{name}>{pattern})" for name, pattern in _PATTERNS))
_NUMBER = re.compile(r"([+-]?\d+(?:\.\d+)?)(%|dB|ms|m|s)?$")


@dataclass(frozen=True)
class Token:
    kind: str  # NAME STRING TRIPLE NUMBER PUNCT BRACE NEWLINE INDENT DEDENT EOF
    text: str
    line: int
    column: int
    value: float = 0.0  # NUMBER: the number without its unit
    unit: str = ""  # NUMBER: '%', 'dB', 'ms', 'm', 's' or ''

    @property
    def end(self) -> int:
        """The column just past this token."""
        return self.column + len(self.text)


def tokenize(source: str) -> list[Token]:
    """Every token of `source`, then one EOF; raises ScriptError on a stray."""
    tokens: list[Token] = []
    indents = [0]
    number = 0
    for number, text in _logical_lines(source):
        line = _line(text, number)
        if not line:
            continue
        width = line[0].column - 1
        if width > indents[-1]:
            indents.append(width)
            tokens.append(Token("INDENT", "", number, line[0].column))
        while width < indents[-1]:
            indents.pop()
            tokens.append(Token("DEDENT", "", number, line[0].column))
        if width != indents[-1]:
            raise ScriptError(
                "this line's indent matches no block above it",
                line=number,
                column=line[0].column,
            )
        tokens.extend(line)
        tokens.append(Token("NEWLINE", "", number, line[-1].end))
    tokens.extend(Token("DEDENT", "", number + 1, 1) for _ in indents[1:])
    tokens.append(Token("EOF", "", number + 1, 1))
    return tokens


def _logical_lines(source: str) -> list[tuple[int, str]]:
    """Each line with its number, a triple-quoted string's lines joined into one."""
    physical = source.splitlines()
    joined: list[tuple[int, str]] = []
    at = 0
    while at < len(physical):
        number, text = at + 1, physical[at]
        while text.count('"""') % 2:
            at += 1
            if at == len(physical):
                raise ScriptError(
                    'this """ is never closed',
                    line=number,
                    column=text.index('"""') + 1,
                )
            text += "\n" + physical[at]
        joined.append((number, text))
        at += 1
    return joined


def _line(text: str, number: int) -> list[Token]:
    """The tokens of one line, without its spaces and comment."""
    tokens: list[Token] = []
    at = 0
    while at < len(text):
        match = _TOKEN.match(text, at)
        if match is None:
            raise ScriptError(f"unexpected {text[at]!r}", line=number, column=at + 1)
        kind = match.lastgroup or ""
        word = match.group()
        if kind == "NUMBER":
            parts = _NUMBER.match(word)
            assert parts is not None  # the same digits _TOKEN just matched
            tokens.append(
                Token(
                    kind,
                    word,
                    number,
                    at + 1,
                    value=float(parts.group(1)),
                    unit=parts.group(2) or "",
                )
            )
        elif kind not in ("SPACE", "COMMENT"):
            tokens.append(Token(kind, word, number, at + 1))
        at = match.end()
    return tokens
