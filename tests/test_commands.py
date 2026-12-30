"""Command scripts: the console's lines, read for shape, not meaning."""

import re

import pytest

from music_tools.domain.loopscript import ScriptError
from music_tools.domain.loopscript.commands import (
    DeleteDrill,
    DeleteLoop,
    DeleteMarkers,
    MakeLoop,
    MoveTo,
    Nudge,
    Rename,
    WriteDrill,
    parse_commands,
)
from music_tools.domain.loopscript.parse import Address, Range
from music_tools.domain.loopscript.tokens import tokenize


def one(source: str):
    commands = parse_commands(source)
    assert len(commands) == 1
    return commands[0]


def test_tokens_plus_and_minus_equals_are_punctuation():
    kinds = [(t.kind, t.text) for t in tokenize("M3 += 2s\nM3 -= 120ms")][:7]
    assert kinds[1] == ("PUNCT", "+=")
    assert kinds[5] == ("PUNCT", "-=")


def test_tokens_a_triple_quoted_string_may_span_lines():
    tokens = tokenize('drill "v" = """[M1:M4] * 2\n[M5]"""\nM3 += 1s')
    triple = next(t for t in tokens if t.kind == "TRIPLE")
    assert triple.text == '"""[M1:M4] * 2\n[M5]"""'
    after = next(t for t in tokens if t.text == "+=")
    assert after.line == 3


def test_tokens_an_unclosed_triple_quote_is_an_error():
    with pytest.raises(ScriptError, match='"""') as error:
        tokenize('drill "v" = """[M1]\n')
    assert error.value.line == 1


def test_commands_nudge_by_seconds_and_milliseconds():
    later = one("M3 += 2.933s")
    earlier = one("M3 -= 120ms")

    assert isinstance(later, Nudge) and later.by_ms == 2933
    assert isinstance(later.target, Address) and later.target.name == "M3"
    assert isinstance(earlier, Nudge) and earlier.by_ms == -120


def test_commands_a_range_is_nudged_as_a_whole():
    command = one("[M5..M9] += 40ms")

    assert isinstance(command, Nudge) and isinstance(command.target, Range)
    assert command.target.to_start and command.by_ms == 40


def test_commands_move_to_a_time():
    command = one("M3 = 62.5s")

    assert isinstance(command, MoveTo) and command.at_ms == 62500


def test_commands_name_and_unname():
    named = one('name M3 "chorus"')
    unnamed = one('name "big hit" ""')

    assert isinstance(named, Rename) and named.text == "chorus"
    assert isinstance(unnamed, Rename) and unnamed.target.name == "big hit"
    assert unnamed.text == ""


def test_commands_delete_a_marker_a_range_a_loop_and_a_drill():
    marker, span, loop, drill = parse_commands(
        'del M3\ndel [B9:B12]\ndel loop [M5:M9]\ndel drill "verse"'
    )

    assert isinstance(marker, DeleteMarkers) and isinstance(marker.target, Address)
    assert isinstance(span, DeleteMarkers) and isinstance(span.target, Range)
    assert isinstance(loop, DeleteLoop) and loop.range.text == "[M5:M9]"
    assert isinstance(drill, DeleteDrill) and drill.name == "verse"


def test_commands_make_a_loop():
    command = one("loop [START:M3]")

    assert isinstance(command, MakeLoop) and command.range.text == "[START:M3]"


def test_commands_write_a_drill_from_a_triple_quoted_script():
    command = one('drill "verse" = """[M1:M4] * 2\n[M5]\n"""')

    assert isinstance(command, WriteDrill)
    assert command.name == "verse"
    assert command.source == "[M1:M4] * 2\n[M5]\n"


def test_commands_write_a_drill_from_a_plain_string():
    command = one('drill "verse" = "[M1:M4]"')

    assert isinstance(command, WriteDrill) and command.source == "[M1:M4]"


def test_commands_blank_lines_and_comments_are_nothing():
    assert parse_commands("# nothing\n\n") == []


def test_commands_each_knows_its_line():
    commands = parse_commands("M1 += 1s\n\nM2 -= 1s")
    assert [command.where.line for command in commands] == [1, 3]


@pytest.mark.parametrize(
    ("source", "message", "column"),
    [
        ("M3 += 2", "a time in s or ms", 7),
        ("M3 += 2%", "a time in s or ms", 7),
        ("M3", "expected '+=', '-=' or '='", 3),
        ("[M1:M3] = 2s", "a range can only be moved by", 9),
        ("name M3", "expected the name in quotes", 8),
        ('drill verse = ""', "expected the drill's name in quotes", 7),
        ('drill "v" [M1]', "expected '='", 11),
        ("loop M3", "expected '['", 6),
        ("del", "expected a marker, a range, 'loop' or 'drill'", 4),
        ("M3 += 1s 2s", "unexpected '2s'", 10),
        ("  M3 += 1s", "a command is not indented", 3),
    ],
)
def test_commands_errors_say_where_and_what(source, message, column):
    with pytest.raises(ScriptError, match=re.escape(message)) as error:
        parse_commands(source)
    assert (error.value.line, error.value.column) == (1, column)
