"""The studio console: a command script run once against a set, as one step."""

from datetime import datetime

import pytest

from music_tools.domain import console, drills, loops, markers, undo
from music_tools.domain.loopscript import ScriptError

NOW = datetime(2026, 12, 30, 2, 0)

pytestmark = pytest.mark.usefixtures("cache_home")


@pytest.fixture
def bars(conn, stems):
    """Bars M1 to M8 every half second from 0.5 s, with a beat between each."""
    taps = []
    for at in range(1, 9):
        taps += [("bar", 500 * at), ("beat", 500 * at + 250)]
    markers.add_many(conn, group_id=stems, taps=taps, now=NOW)
    return stems


def at(conn, group_id, name) -> int:
    for one in markers.for_group(conn, group_id=group_id):
        if name.casefold() in (alias.casefold() for alias in one.aliases):
            return one.marker.at_ms
    raise AssertionError(f"no {name}")


def shown(conn, group_id) -> list[str]:
    return [one.name for one in markers.for_group(conn, group_id=group_id)]


def run(conn, group_id, source):
    return console.run(conn, group_id=group_id, source=source, now=NOW)


# Markers


# @openspec command-scripts#nudged
def test_console_nudges_a_marker_by_an_offset(conn, bars):
    run(conn, bars, "M3 -= 120ms\nM4 += 0.1s")

    assert at(conn, bars, "M3") == 1380
    assert at(conn, bars, "M4") == 2100


# @openspec command-scripts#moved-to-a-time
def test_console_moves_a_marker_to_a_time(conn, bars):
    run(conn, bars, "M8 = 3.9s")

    assert at(conn, bars, "M8") == 3900


# @openspec command-scripts#range-nudged
def test_console_nudges_every_marker_a_range_holds(conn, bars):
    run(conn, bars, "[M5..M7] += 40ms")

    assert [at(conn, bars, name) for name in ("M5", "B10", "M6", "B12", "M7")] == [
        2540,
        2790,
        3040,
        3290,
        3500,
    ]


def test_console_a_colon_range_runs_to_the_end_of_its_last_bar(conn, bars):
    run(conn, bars, "del [M2:M3]")

    assert len(shown(conn, bars)) == 12
    assert shown(conn, bars)[:4] == ["M1", "B2", "M2", "B4"]
    assert at(conn, bars, "M2") == 2000


def test_console_a_bars_beat_is_named_with_a_dot(conn, bars):
    run(conn, bars, "M2.B2 += 10ms")

    assert at(conn, bars, "B4") == 1260


# @openspec command-scripts#named
def test_console_names_a_marker_and_takes_the_name_away(conn, bars):
    run(conn, bars, 'name M3 "chorus"')
    assert "chorus" in shown(conn, bars)

    run(conn, bars, 'name chorus ""')
    assert "chorus" not in shown(conn, bars)


# @openspec command-scripts#deleted
def test_console_deletes_a_marker(conn, bars):
    before = at(conn, bars, "M4")

    run(conn, bars, "del M3")

    assert at(conn, bars, "M3") == before
    assert len(shown(conn, bars)) == 15


# @openspec command-scripts#onto-another-marker
def test_console_refuses_a_move_onto_another_marker(conn, bars):
    with pytest.raises(ScriptError, match=r"in the way|already there") as error:
        run(conn, bars, "M1 += 10ms\nM3 = 2.0s")

    assert error.value.line == 2
    assert at(conn, bars, "M1") == 500  # the first line went too


# Loops and drills


# @openspec command-scripts#loop-made
def test_console_makes_a_loop(conn, bars):
    run(conn, bars, "loop [M5:M8]\nloop [START:M2]")

    assert [one.name for one in loops.for_group(conn, group_id=bars)] == [
        "START – M2",
        "M5 – M8",
    ]


# @openspec command-scripts#loop-deleted
def test_console_deletes_a_loop(conn, bars):
    run(conn, bars, "loop [M5:M8]\nloop [M1:M2]")

    run(conn, bars, "del loop [M5:M8]")

    assert [one.name for one in loops.for_group(conn, group_id=bars)] == ["M1 – M2"]


def test_console_a_loop_needs_two_ends(conn, bars):
    with pytest.raises(ScriptError, match="two ends"):
        run(conn, bars, "loop [M5]")


def test_console_deleting_a_loop_that_is_not_there_says_so(conn, bars):
    with pytest.raises(ScriptError, match=r"no loop \[M5:M8\]"):
        run(conn, bars, "del loop [M5:M8]")


# @openspec command-scripts#drill-written
def test_console_writes_a_new_drill(conn, bars):
    run(conn, bars, 'drill "verse" = """[M1:M4] * 2\n[M5]"""')

    (verse,) = drills.for_group(conn, group_id=bars)
    assert (verse.name, verse.source) == ("verse", "[M1:M4] * 2\n[M5]")


# @openspec command-scripts#drill-replaced
def test_console_replaces_a_drills_script(conn, bars):
    drills.create(conn, group_id=bars, name="Verse", now=NOW)

    run(conn, bars, 'drill "verse" = "[M2]"')

    (verse,) = drills.for_group(conn, group_id=bars)
    assert (verse.name, verse.source) == ("Verse", "[M2]")


def test_console_deletes_a_drill(conn, bars):
    drills.create(conn, group_id=bars, name="verse", now=NOW)

    run(conn, bars, 'del drill "verse"')

    assert drills.for_group(conn, group_id=bars) == []
    with pytest.raises(ScriptError, match="no drill called verse"):
        run(conn, bars, 'del drill "verse"')


# One step


# @openspec command-scripts#later-lines-see-earlier-ones
def test_console_each_line_sees_what_the_lines_before_it_did(conn, bars):
    first, second = at(conn, bars, "M3"), at(conn, bars, "M4")

    run(conn, bars, "del M3\ndel M3")

    remaining = [one.marker.at_ms for one in markers.for_group(conn, group_id=bars)]
    assert first not in remaining and second not in remaining


# @openspec command-scripts#undone-at-once
def test_console_a_run_is_undone_in_one_step(conn, bars):
    before = shown(conn, bars), [at(conn, bars, "M1")]

    run(conn, bars, 'M1 += 10ms\nM2 += 10ms\nname M3 "x"\ndel M4\nloop [M5:M6]')
    label = undo.undo(conn, now=NOW)

    assert label == "run 5 commands"
    assert (shown(conn, bars), [at(conn, bars, "M1")]) == before
    assert loops.for_group(conn, group_id=bars) == []


# @openspec command-scripts#error-rolls-back
def test_console_an_error_changes_nothing_and_says_where(conn, bars):
    before = shown(conn, bars), at(conn, bars, "M1")

    with pytest.raises(ScriptError, match="no marker called M99") as error:
        run(conn, bars, "M1 += 10ms\ndel M2\nM99 += 1s")

    assert (error.value.line, error.value.column) == (3, 1)
    assert (shown(conn, bars), at(conn, bars, "M1")) == before
    assert not undo.undo(conn, now=NOW).startswith("run")  # the fixture's taps


def test_console_a_syntax_error_changes_nothing(conn, bars):
    with pytest.raises(ScriptError, match="a time in s or ms"):
        run(conn, bars, "M1 += 10ms\nM2 += 3")

    assert at(conn, bars, "M1") == 500


def test_console_one_command_is_labelled_as_itself(conn, bars):
    run(conn, bars, "M1 += 10ms")

    assert undo.undo(conn, now=NOW) == "run M1 += 10ms"


def test_console_start_and_end_are_not_markers(conn, bars):
    with pytest.raises(ScriptError, match="START is the start of the tune"):
        run(conn, bars, "START += 1s")


def test_console_an_empty_range_says_so(conn, bars):
    with pytest.raises(ScriptError, match=r"no markers in \[M8..M8\]"):
        run(conn, bars, "[M8..M8] += 1s")


def test_console_an_empty_script_is_nothing(conn, bars):
    assert run(conn, bars, "# nothing") == 0
    assert not undo.undo(conn, now=NOW).startswith("run")  # the fixture's taps


def test_console_on_a_set_that_is_not_there(conn):
    with pytest.raises(console.UnknownSetError):
        run(conn, 999, "M1 += 1s")
