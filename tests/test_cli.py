"""The click group, thin over the domain.

Every command is a few lines; this suite is
about what the player sees, not about the schedule, which is pinned in
`test_scheduling.py`.
"""

import sqlite3
from datetime import date, datetime, timedelta

import pytest
from click.testing import CliRunner
from pydub import AudioSegment
from pydub.generators import Sine

from music_tools import cli
from music_tools.cli import practice

# The clock every command in this suite runs against, pinned through `--now`.
# Nothing here reads the wall clock: a practice day runs to 4am, so a suite
# that asked `date.today()` what day it was passed all afternoon and failed
# between midnight and 4am — which is exactly when nobody was watching CI.
NOW = datetime(2026, 7, 5, 22, 27)
TODAY = date(2026, 7, 5)


@pytest.fixture
def run(tmp_path):
    """Invoke the CLI against a database of its own."""
    runner = CliRunner()
    db_path = tmp_path / "practice.db"

    def invoke(*args: str):
        return runner.invoke(
            practice, ["--db", str(db_path), "--now", NOW.isoformat(), *args]
        )

    return invoke


YESTERDAY = TODAY - timedelta(days=1)
IN_A_MONTH = TODAY + timedelta(days=30)


@pytest.fixture
def stocked(run):
    """One module and three exercises, one of them a day overdue."""
    run("module", "add", "SONGS", "--log-group", "REPERTOIRE")
    run(
        "add",
        "SONGS",
        "le freak",
        "--speed",
        "66%",
        "--target-bpm",
        "133",
        "--due",
        YESTERDAY.isoformat(),
    )
    run("add", "SONGS", "espresso", "--speed", "fast", "--due", IN_A_MONTH.isoformat())
    run("add", "SONGS", "love me jeje", "--speed", "50%", "--target-bpm", "100")
    return run


# @openspec command-line#modules
def test_module_add_and_add(run):
    assert run("module", "add", "SLAP", "--log-group", "TECHNIQUE").exit_code == 0

    result = run("add", "SLAP", "Stomp!", "--speed", "80%", "--target-bpm", "133")

    assert result.exit_code == 0
    assert "Stomp!" in result.output


# @openspec practice-database#closed
@pytest.mark.parametrize(
    ("args", "exit_code"), [(["next"], 0), (["start", "no such tune"], 1)]
)
def test_a_command_closes_its_connection(stocked, monkeypatch, args, exit_code):
    """Whether it succeeds or refuses."""
    opened = []

    def open_db(*args):
        opened.append(cli_open_db(*args))
        return opened[-1]

    cli_open_db = cli.open_db
    monkeypatch.setattr(cli, "open_db", open_db)

    assert stocked(*args).exit_code == exit_code

    (conn,) = opened
    with pytest.raises(sqlite3.ProgrammingError, match="closed database"):
        conn.execute("SELECT 1")


# @openspec command-line#overdue-first
def test_next_orders_by_due_date_and_says_how_overdue(stocked, run):
    result = run("next")

    assert result.exit_code == 0
    heading, *lines = [line for line in result.output.splitlines() if line.strip()]
    assert heading.startswith("SONGS (REPERTOIRE)")
    assert "1 due of 3 rows" in heading
    assert "le freak" in lines[0]
    assert "1 day overdue" in lines[0]
    assert "espresso" in lines[1]
    assert "in 30 days" in lines[1]
    assert "love me jeje" in lines[2]  # undated rows come last


# @openspec command-line#one-module
def test_next_takes_a_module(stocked, run):
    run("module", "add", "SLAP", "--log-group", "TECHNIQUE")
    run("add", "SLAP", "Stomp!")

    result = run("next", "SLAP")

    assert "Stomp!" in result.output
    assert "le freak" not in result.output


def test_tempo_renders_in_both_dialects_and_falls_back_to_the_raw_text(stocked, run):
    result = run("next")

    assert "87.8 BPM (66%)" in result.output
    assert "fast" in result.output


# @openspec command-line#finished
def test_done_prints_the_new_due_date_and_the_log_line(stocked, run):
    result = run("done", "le freak")

    assert result.exit_code == 0
    # first time practised: INTERVALS[1] is a day, and the jitter cannot move it
    assert (TODAY + timedelta(days=1)).isoformat() in result.output
    assert "le freak" in result.output
    assert "REPERTOIRE" in result.output


# @openspec command-line#finished
def test_done_takes_an_algorithm(stocked, run):
    result = run("done", "le freak", "--rotate")

    assert result.exit_code == 0
    # behind the latest due date in the module, give or take a couple of days
    rotated = {(IN_A_MONTH + timedelta(days=n)).isoformat() for n in (-1, 0, 1, 2)}
    assert any(day in result.output for day in rotated)


# @openspec command-line#misspelt
def test_done_on_an_unknown_exercise_lists_near_matches(stocked, run):
    result = run("done", "le freek")

    assert result.exit_code != 0
    assert "le freak" in result.output


# @openspec command-line#in-two-modules
def test_a_name_in_two_modules_has_to_be_disambiguated(stocked, run):
    run("module", "add", "SLAP", "--log-group", "TECHNIQUE")
    run("add", "SLAP", "le freak")

    result = run("done", "le freak")

    assert result.exit_code != 0
    assert "SONGS" in result.output
    assert "SLAP" in result.output

    assert run("done", "SONGS/le freak").exit_code == 0


# @openspec command-line#exercises
def test_speed_retunes_an_exercise(stocked, run):
    result = run("speed", "le freak", "85%")

    assert result.exit_code == 0
    assert "113 BPM (85%)" in result.output  # 85% of 133, to one decimal


# @openspec command-line#day-opened
def test_day_new_opens_todays_block(run):
    result = run("day", "new")

    assert result.exit_code == 0
    assert TODAY.isoformat() in result.output


# @openspec command-line#today
def test_log_defaults_to_today(stocked, run):
    run("done", "le freak")

    result = run("log")

    assert TODAY.isoformat() in result.output
    assert "le freak" in result.output


# @openspec command-line#nothing-there
def test_an_empty_database_says_so_rather_than_printing_nothing(run):
    assert "nothing" in run("next").output.lower()
    assert "nothing" in run("log").output.lower()


# @openspec practice-database#dumped
def test_db_dump_writes_a_backup_that_can_live_in_git(stocked, run, tmp_path):
    out = tmp_path / "backups" / "practice.sql"

    result = run("db", "dump", "--to", str(out))

    assert result.exit_code == 0
    dumped = out.read_text()
    assert "CREATE TABLE module" in dumped
    assert "le freak" in dumped


# @openspec command-line#started
def test_start_puts_an_exercise_in_the_log_and_leaves_it_running(stocked, run):
    result = run("start", "le freak")

    assert result.exit_code == 0
    assert "le freak started at 22:27" in result.output

    log = run("log")
    assert TODAY.isoformat() in log.output
    assert "(running)" in log.output


def test_start_needs_an_exercise_or_some_words(run):
    result = run("start")

    assert result.exit_code != 0
    assert "--ad-hoc" in result.output


# @openspec command-line#started
def test_start_takes_something_the_catalogue_does_not_know_about(run):
    result = run("start", "--ad-hoc", "warm-up", "--log-group", "TECHNIQUE")

    assert result.exit_code == 0
    assert "warm-up" in run("log").output


# @openspec command-line#next-one-started
def test_starting_the_next_one_closes_the_one_before_it(stocked, run):
    run("start", "le freak")

    result = run("start", "espresso")

    assert "closed le freak" in result.output
    log = run("log").output
    assert log.count("(running)") == 1


# @openspec command-line#next-one-started
def test_the_one_it_closed_is_scheduled_the_normal_way(stocked, run):
    run("start", "le freak")

    run("start", "espresso")

    # x1 and a date in the future: nothing else would ever move that row
    line = next(
        line for line in run("next", "SONGS").output.splitlines() if "le freak" in line
    )
    assert "x1" in line
    assert TODAY.isoformat() not in line


# @openspec command-line#finished
def test_done_finishes_whatever_is_running(stocked, run):
    run("start", "le freak")

    result = run("done")

    assert result.exit_code == 0
    assert "le freak done" in result.output
    assert "(running)" not in run("log").output


# @openspec command-line#nothing-running
def test_done_with_nothing_running_says_so(run):
    result = run("done")

    assert result.exit_code != 0
    assert "nothing is running" in result.output


# @openspec command-line#another-one-is-running
def test_done_refuses_to_finish_a_different_exercise(stocked, run):
    run("start", "le freak")

    result = run("done", "espresso")

    assert result.exit_code != 0
    assert "le freak is running" in result.output


# @openspec command-line#discarded
def test_a_false_start_is_discarded(stocked, run):
    run("start", "le freak")

    result = run("discard")

    assert result.exit_code == 0
    assert "no time logged" in result.output
    # the line is gone rather than closed: nobody attributed that time
    assert "nothing logged" in run("log").output.lower()


# --- the module is the unit --------------------------------------------------


# @openspec command-line#modules
def test_module_list_shows_each_queue_on_its_own(stocked, run):
    run("module", "add", "SLAP", "--log-group", "TECHNIQUE")
    run("add", "SLAP", "Stomp!", "--due", YESTERDAY.isoformat())

    result = run("module", "list")

    assert result.exit_code == 0
    songs, slap = [line for line in result.output.splitlines() if line.strip()][-2:]
    assert "SONGS" in songs and "3 rows" in songs and "1 due" in songs
    assert "SLAP" in slap and "1 row" in slap


# @openspec command-line#overdue-first
def test_next_without_a_module_is_grouped_by_module(stocked, run):
    run("module", "add", "SLAP", "--log-group", "TECHNIQUE")
    run("add", "SLAP", "Stomp!", "--due", YESTERDAY.isoformat())

    result = run("next")

    assert result.output.index("SONGS") < result.output.index("le freak")
    assert result.output.index("SLAP") < result.output.index("Stomp!")
    # the module heading carries the queue, not each row
    assert "SONGS/le freak" not in result.output


# @openspec command-line#modules
def test_module_show_lists_the_whole_queue_due_or_not(stocked, run):
    result = run("module", "show", "SONGS")

    assert result.exit_code == 0
    assert "le freak" in result.output
    assert "love me jeje" in result.output  # undated, so never in `next --due`
    assert "REPERTOIRE" in result.output


# @openspec command-line#modules
def test_module_edit_retags_and_renames(stocked, run):
    assert run("module", "edit", "SONGS", "--log-group", "TUNES").exit_code == 0
    assert run("module", "rename", "SONGS", "REPERTOIRE").exit_code == 0

    listed = run("module", "list").output
    assert "REPERTOIRE" in listed
    assert "SONGS" not in listed


# @openspec command-line#modules
def test_module_archive_takes_the_whole_queue_out_and_restore_brings_it_back(
    stocked, run
):
    assert run("module", "archive", "SONGS").exit_code == 0
    assert "le freak" not in run("next").output

    assert run("module", "restore", "SONGS").exit_code == 0
    assert "le freak" in run("next").output


# @openspec command-line#refusal
def test_module_delete_refuses_while_it_has_rows(stocked, run):
    result = run("module", "delete", "SONGS")

    assert result.exit_code != 0
    assert "archive" in result.output
    assert run("module", "delete", "SONGS", "--force").exit_code == 0
    assert "SONGS" not in run("module", "list").output


# @openspec command-line#exercises
def test_a_row_can_be_edited_archived_and_deleted(stocked, run):
    assert (
        run("edit", "espresso", "--name", "Espresso", "--speed", "72%").exit_code == 0
    )
    assert "Espresso" in run("module", "show", "SONGS").output

    assert run("archive", "Espresso").exit_code == 0
    assert "Espresso" not in run("module", "show", "SONGS").output
    assert run("restore", "Espresso").exit_code == 0

    assert run("delete", "Espresso").exit_code == 0
    assert "Espresso" not in run("module", "show", "SONGS").output


# @openspec command-line#move
def test_a_row_moves_to_another_module(stocked, run):
    run("module", "add", "SLAP", "--log-group", "TECHNIQUE")

    result = run("move", "espresso", "--to", "SLAP")

    assert result.exit_code == 0
    assert "espresso" in run("module", "show", "SLAP").output
    assert "espresso" not in run("module", "show", "SONGS").output


# @openspec command-line#move
def test_several_rows_move_in_one_go(stocked, run):
    run("module", "add", "SLAP", "--log-group", "TECHNIQUE")

    result = run("move", "espresso", "love me jeje", "--to", "SLAP")

    assert result.exit_code == 0
    shown = run("module", "show", "SLAP").output
    assert "espresso" in shown
    assert "love me jeje" in shown


# @openspec command-line#move
def test_a_moved_row_keeps_its_schedule(stocked, run):
    run("module", "add", "SLAP", "--log-group", "TECHNIQUE")
    run("done", "le freak")
    before = run("module", "show", "SONGS").output

    run("move", "le freak", "--to", "SLAP")

    assert "x1" in before
    assert "x1" in run("module", "show", "SLAP").output


def test_moving_to_a_module_that_is_not_there_is_a_message(stocked, run):
    result = run("move", "espresso", "--to", "SLAP")

    assert result.exit_code != 0
    assert "no module called SLAP" in result.output


def test_a_name_the_target_already_uses_is_a_message(stocked, run):
    run("module", "add", "SLAP", "--log-group", "TECHNIQUE")
    run("add", "SLAP", "espresso")

    result = run("move", "SONGS/espresso", "--to", "SLAP")

    assert result.exit_code != 0
    assert "already a row called espresso" in result.output
    assert "espresso" in run("module", "show", "SONGS").output


# @openspec command-line#refusal
def test_a_row_in_the_log_is_not_deleted(stocked, run):
    run("done", "le freak")

    result = run("delete", "le freak")

    assert result.exit_code != 0
    assert "archive" in result.output


# --- serve: the browser front end -------------------------------------------


@pytest.fixture
def uvicorn_run(monkeypatch):
    """Catch the app `serve` builds instead of binding a socket."""
    calls = []
    monkeypatch.setattr(
        "uvicorn.run",
        lambda app, **kwargs: calls.append((app, kwargs)),
    )
    return calls


# @openspec browser-app#served
def test_serve_runs_the_app_over_the_named_database(run, uvicorn_run, tmp_path):
    result = run("serve", "--no-browser")

    assert result.exit_code == 0, result.output
    app, kwargs = uvicorn_run[0]
    assert app.state.db_path == tmp_path / "practice.db"
    assert (kwargs["host"], kwargs["port"]) == ("127.0.0.1", 8567)


# @openspec browser-app#served
def test_serve_opens_a_browser_unless_told_not_to(run, uvicorn_run, monkeypatch):
    opened = []
    monkeypatch.setattr("webbrowser.open", opened.append)

    run("serve", "--no-browser")
    assert opened == []

    run("serve", "--port", "9001")
    assert opened == ["http://127.0.0.1:9001/"]


# @openspec browser-app#requests-logged
def test_serve_logs_every_request(run, uvicorn_run):
    """At `warning` uvicorn drops the access log, so a save left no trace."""
    run("serve", "--no-browser")

    _, kwargs = uvicorn_run[0]
    assert kwargs["log_level"] == "info"


# @openspec browser-app#served
def test_serve_says_which_database_it_writes_to(run, uvicorn_run, tmp_path):
    result = run("serve", "--no-browser")

    assert str(tmp_path / "practice.db") in result.output
    assert "http://127.0.0.1:8567/" in result.output


def test_help_answers_to_both_spellings(run):
    """`loop` already takes -h; the tracker should not be the odd one out."""
    short = run("-h")
    long = run("--help")

    assert short.exit_code == 0
    assert short.output == long.output


def test_subcommands_take_the_short_help_too(run):
    result = run("done", "-h")

    assert result.exit_code == 0
    assert "close the line" in result.output


# practice drill: a script file rendered from the terminal


def _snippet(folder, name: str, seconds: float = 4.0):
    path = folder / name
    tone = Sine(220).to_audio_segment(duration=int(seconds * 1000)).apply_gain(-6)
    tone.export(path, format="wav")
    return path


def _markers(folder, *bars: float):
    lines = []
    for at in bars:
        lines.append(f'0:00:{at:09.6f} Marker (measure): ""')
        lines.extend(f'0:00:{at + k * 0.25:09.6f} Marker (beat): ""' for k in (1, 2, 3))
    path = folder / "markers.txt"
    path.write_text("\n".join(lines) + "\n")
    return path


@pytest.fixture
def drill_files(tmp_path, monkeypatch):
    monkeypatch.setenv("MUSIC_TOOLS_DB", str(tmp_path / "practice.db"))
    bass = _snippet(tmp_path, "bass.wav")
    drums = _snippet(tmp_path, "drums.wav")
    # A snippet cut in Transcribe!: the markers are the original track's
    # times, and the snippet starts at the first of them.
    markers = _markers(tmp_path, 30.0, 31.0, 32.0, 33.0)
    script = tmp_path / "verse.loop"
    return tmp_path, script, bass, drums, markers


# @openspec drills#rendered
def test_drill_renders_a_script_file(run, drill_files):
    folder, script, bass, drums, markers = drill_files
    script.write_text("repeat 2:\n    [BAR1:BAR2]\n    [BAR1:BAR2] bass=0\n")

    result = run(
        "drill",
        str(script),
        "--audio",
        str(bass),
        "--audio",
        str(drums),
        "--markers",
        str(markers),
    )

    assert result.exit_code == 0, result.output
    out = folder / "verse.wav"
    assert len(AudioSegment.from_file(out)) == 8000
    assert "tracks: bass, drums" in result.output
    assert "4 passes, 0:08" in result.output
    assert str(out) in result.output


# @openspec drills#rendered
def test_drill_writes_where_it_is_told(run, drill_files):
    folder, script, bass, _, markers = drill_files
    script.write_text("[BAR1]")
    out = folder / "elsewhere" / "practice.wav"

    result = run(
        "drill",
        str(script),
        "--audio",
        str(bass),
        "--markers",
        str(markers),
        "-o",
        str(out),
    )

    assert result.exit_code == 0, result.output
    assert out.is_file()


# @openspec drills#script-error
def test_drill_reports_a_script_error_with_its_place(run, drill_files):
    _, script, bass, _, markers = drill_files
    script.write_text("[BAR1]\n[BAR9]\n")

    result = run("drill", str(script), "--audio", str(bass), "--markers", str(markers))

    assert result.exit_code != 0
    assert "verse.loop, line 2, column 2: no bar called BAR9" in result.output


# @openspec drills#whole-file
def test_drill_with_whole_files_reads_marker_times_as_the_files_own(run, drill_files):
    folder, script, bass, _, _ = drill_files
    markers = _markers(folder, 1.0, 2.0, 3.0)  # 1 s into a 4 s file
    script.write_text("[BAR1:END]")

    result = run(
        "drill",
        str(script),
        "--audio",
        str(bass),
        "--markers",
        str(markers),
        "--whole",
    )

    assert result.exit_code == 0, result.output
    assert len(AudioSegment.from_file(folder / "verse.wav")) == 3000


# @openspec drills#no-audio
def test_drill_needs_audio(run, drill_files):
    _, script, _, _, markers = drill_files
    script.write_text("[BAR1]")

    result = run("drill", str(script), "--markers", str(markers))

    assert result.exit_code != 0
    assert "--audio" in result.output
