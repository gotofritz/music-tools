"""Stored loop scripts, and the pages that edit and render them.

A loop reads its markers from a Transcribe! `.txt` beside the audio, named on the loop.
"""

from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from pydub import AudioSegment
from pydub.generators import Sine

from music_tools.db import repository as repo
from music_tools.db.connection import open_db
from music_tools.db.migrate import migrate
from music_tools.domain import loops, media
from music_tools.domain.loopscript import ScriptError
from music_tools.web.app import create_app
from music_tools.web.deps import get_now

NOW = datetime(2026, 12, 27, 1, 0)
LATER = datetime(2026, 12, 27, 1, 5)


def markers(*bars: float) -> str:
    """A Transcribe! export: a bar marker at each time, four beats in each."""
    lines = []
    for at in bars:
        lines.append(f'0:00:{at:09.6f} Marker (measure): ""')
        lines.extend(
            f'0:00:{at + beat * 0.25:09.6f} Marker (beat): ""' for beat in (1, 2, 3)
        )
    return "\n".join(lines) + "\n"


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "practice.db"
    conn = open_db(path)
    migrate(conn)
    conn.close()
    return path


@pytest.fixture
def conn(db_path):
    conn = open_db(db_path)
    yield conn
    conn.close()


@pytest.fixture(autouse=True)
def cache_home(tmp_path, monkeypatch):
    """The render cache lives beside the database: keep it in tmp_path."""
    monkeypatch.setenv("MUSIC_TOOLS_DB", str(tmp_path / "practice.db"))


@pytest.fixture
def client(db_path):
    app = create_app(db_path)
    app.dependency_overrides[get_now] = lambda: NOW
    return TestClient(app)


@pytest.fixture
def roots(tmp_path, monkeypatch):
    root = tmp_path / "TUNES"
    (root / "le freak").mkdir(parents=True)
    monkeypatch.setenv("MUSIC_TOOLS_MEDIA_ROOTS", str(root))
    return root


@pytest.fixture
def le_freak(conn):
    songs = repo.create_module(conn, name="SONGS", log_group="REPERTOIRE")
    return repo.create_exercise(
        conn, module_id=songs.id, name="le freak", speed="66%", target_bpm=133.0
    )


@pytest.fixture
def stems(conn, le_freak, roots):
    """Bass and drums, four seconds each: a group of two."""
    folder = roots / "le freak"
    tone = Sine(220).to_audio_segment(duration=4000).apply_gain(-6)
    tone.export(folder / "bass.wav", format="wav")
    AudioSegment.silent(duration=4000).export(folder / "drums.wav", format="wav")
    bass = media.attach(
        conn,
        exercise_id=le_freak.id,
        kind="file",
        path=str(folder / "bass.wav"),
        label="bass",
        now=NOW,
    )
    media.attach(
        conn,
        exercise_id=le_freak.id,
        kind="file",
        path=str(folder / "drums.wav"),
        group_id=bass.group_id,
        now=NOW,
    )
    assert bass.group_id is not None
    return bass.group_id


@pytest.fixture
def marker_file(roots):
    path = roots / "le freak" / "markers.txt"
    path.write_text(markers(0.0, 1.0, 2.0, 3.0))  # four one-second bars
    return path


@pytest.fixture
def loop(conn, stems, marker_file):
    return loops.create(
        conn, group_id=stems, name="verse", marker_path=str(marker_file), now=NOW
    )


# The domain


# @openspec loops#new-loop
def test_a_loop_belongs_to_a_group_and_starts_empty(conn, stems, loop, marker_file):
    assert (loop.group_id, loop.name, loop.source) == (stems, "verse", "")
    assert loop.marker_path == str(marker_file)
    assert [found.id for found in loops.for_group(conn, group_id=stems)] == [loop.id]


# @openspec loops#no-name
def test_a_loop_needs_a_name(conn, stems, marker_file):
    with pytest.raises(loops.BadLoop, match="name"):
        loops.create(
            conn, group_id=stems, name="  ", marker_path=str(marker_file), now=NOW
        )


# @openspec loops#file-refused
def test_the_marker_file_is_held_to_the_roots(conn, stems, tmp_path):
    outside = tmp_path / "elsewhere.txt"
    outside.write_text(markers(0.0))

    with pytest.raises(loops.BadLoop):
        loops.create(conn, group_id=stems, name="v", marker_path=str(outside), now=NOW)


# @openspec loops#file-refused
def test_the_marker_file_must_be_there(conn, stems, roots):
    gone = roots / "le freak" / "gone.txt"

    with pytest.raises(loops.BadLoop, match="not there"):
        loops.create(conn, group_id=stems, name="v", marker_path=str(gone), now=NOW)


def test_an_unknown_group_has_no_loops(conn, marker_file):
    with pytest.raises(loops.UnknownLoop):
        loops.create(
            conn, group_id=404, name="v", marker_path=str(marker_file), now=NOW
        )


# @openspec loops#broken-script
def test_a_script_is_saved_even_when_it_does_not_compile(conn, loop):
    saved = loops.save(conn, loop_id=loop.id, source="[BAR19]", now=LATER)

    assert saved.source == "[BAR19]"
    assert saved.updated_at == LATER


def test_renaming_keeps_the_script(conn, loop):
    loops.save(conn, loop_id=loop.id, source="[BAR1]", now=LATER)

    renamed = loops.save(conn, loop_id=loop.id, name="chorus", now=LATER)

    assert (renamed.name, renamed.source) == ("chorus", "[BAR1]")


# @openspec loops#valid
def test_a_check_compiles_against_the_markers_and_the_tracks(conn, loop):
    result = loops.check(conn, loop_id=loop.id, source="[BAR1:BAR2] * 2 drums=0")

    assert result.error is None
    assert result.duration == pytest.approx(4.0)
    assert result.tracks == ["bass", "drums"]  # a label, or the file's stem
    assert [(p.length, p.silent) for p in result.passes] == [(2.0, False)] * 2


def test_a_check_reports_the_scripts_error(conn, loop):
    result = loops.check(conn, loop_id=loop.id, source="[BAR19]")

    assert result.error is not None
    assert (result.error.line, result.error.column) == (1, 2)
    assert "BAR19" in result.error.message


# @openspec loops#pass-with-levels-in-it
def test_a_pass_split_by_a_lane_is_still_one_pass(conn, loop):
    result = loops.check(
        conn, loop_id=loop.id, source="[BAR1:BAR2]\n    bass each bar: [B3:B4]=0"
    )

    assert [p.opens for p in result.passes] == [True, False, False, False]


# @openspec loops#pass-with-levels-in-it
def test_the_editor_counts_passes_not_pieces(client, conn, loop):
    loops.save(
        conn, loop_id=loop.id, source="[BAR1:BAR2] * 2\n    drums: [BAR2]=0", now=LATER
    )

    assert "2 passes" in client.get(f"/loops/{loop.id}").text


# @openspec loops#valid
def test_a_silent_pass_is_marked_silent(conn, loop):
    result = loops.check(conn, loop_id=loop.id, source="[BAR1] silent")

    assert [p.silent for p in result.passes] == [True]


# @openspec loops#what-can-be-named
def test_a_check_describes_the_score_for_the_page(conn, loop):
    result = loops.check(conn, loop_id=loop.id, source="")

    assert result.bars == "BAR1–BAR4"
    assert result.cues == []


# @openspec loops#markers-gone
def test_a_missing_marker_file_is_a_problem_not_a_crash(conn, loop, marker_file):
    marker_file.unlink()

    result = loops.check(conn, loop_id=loop.id, source="[BAR1]")

    assert result.problem is not None
    assert "markers.txt" in result.problem


# @openspec loops#speed
def test_the_render_is_a_wav_at_the_exercises_speed(conn, loop):
    loops.save(conn, loop_id=loop.id, source="[BAR1:BAR2]", now=LATER)

    path = loops.render(conn, loop_id=loop.id)

    # Two seconds of score, at the row's 66%.
    assert len(AudioSegment.from_file(path)) == pytest.approx(2000 / 0.66, abs=30)


# @openspec loops#speed
def test_the_scripts_own_speed_wins(conn, loop):
    loops.save(conn, loop_id=loop.id, source="speed 100%\n[BAR1:BAR2]", now=LATER)

    path = loops.render(conn, loop_id=loop.id)

    assert len(AudioSegment.from_file(path)) == pytest.approx(2000, abs=5)


def test_rendering_a_script_that_does_not_compile_says_why(conn, loop):
    loops.save(conn, loop_id=loop.id, source="[BAR19]", now=LATER)

    with pytest.raises(ScriptError):
        loops.render(conn, loop_id=loop.id)


# @openspec loops#tune-with-an-intro
def test_score_time_starts_at_the_first_marker(conn, stems, roots):
    late = roots / "le freak" / "late.txt"
    late.write_text(markers(1.0, 2.0, 3.0))
    loop = loops.create(
        conn, group_id=stems, name="late", marker_path=str(late), now=NOW
    )

    result = loops.check(conn, loop_id=loop.id, source="[BAR1:BAR3]")

    # The file is 4 s and the score starts 1 s in: three bars, 3 s.
    assert result.duration == pytest.approx(3.0)


# @openspec loops#set-removed
def test_a_loop_goes_with_its_group(conn, stems, loop):
    repo.delete_media_group(conn, stems)

    assert repo.get_loop_script(conn, loop.id) is None


# @openspec loops#deleted
def test_a_loop_can_be_deleted(conn, stems, loop):
    loops.delete(conn, loop_id=loop.id)

    assert loops.for_group(conn, group_id=stems) == []


# The pages


# @openspec today-page#loops
def test_the_running_card_links_to_its_loops(client, conn, le_freak, stems):
    client.post(f"/exercises/{le_freak.id}/start", headers={"HX-Request": "true"})

    page = client.get("/").text

    assert f'href="/groups/{stems}/loops"' in page


def test_the_loops_page_lists_them_and_offers_a_new_one(client, loop, stems):
    page = client.get(f"/groups/{stems}/loops").text

    assert f'href="/loops/{loop.id}"' in page
    assert "verse" in page
    assert f'action="/groups/{stems}/loops"' in page
    assert 'name="marker_path"' in page


def test_an_unknown_groups_loops_are_a_404(client, conn):
    assert client.get("/groups/404/loops").status_code == 404


# @openspec loops#new-loop
def test_creating_a_loop_opens_its_editor(client, conn, stems, marker_file):
    response = client.post(
        f"/groups/{stems}/loops",
        data={"name": "verse", "marker_path": str(marker_file)},
        follow_redirects=False,
    )

    assert response.status_code == 303
    created = loops.for_group(conn, group_id=stems)
    assert response.headers["location"] == f"/loops/{created[0].id}"


# @openspec loops#file-refused
def test_a_refused_marker_file_is_a_message(client, stems, roots):
    response = client.post(
        f"/groups/{stems}/loops",
        data={"name": "verse", "marker_path": str(roots / "nope.txt")},
    )

    assert response.status_code == 400
    assert "not there" in response.text


# @openspec loops#what-can-be-named
def test_the_editor_shows_the_script_and_what_it_can_name(client, conn, loop):
    loops.save(conn, loop_id=loop.id, source="[BAR1] * 2", now=LATER)

    page = client.get(f"/loops/{loop.id}").text

    assert "[BAR1] * 2</textarea>" in page
    assert "BAR1–BAR4" in page
    assert "bass" in page and "drums" in page
    assert 'data-check-url="/loops/' in page
    assert f'href="/loops/{loop.id}/audio"' in page


# @openspec loops#broken-script
def test_the_editor_shows_a_saved_scripts_error(client, conn, loop):
    loops.save(conn, loop_id=loop.id, source="[BAR19]", now=LATER)

    page = client.get(f"/loops/{loop.id}").text

    assert "line 1, column 2: no bar called BAR19" in page


def test_an_unknown_loop_is_a_404(client, conn):
    assert client.get("/loops/404").status_code == 404


def test_saving_from_the_editor(client, conn, loop):
    response = client.post(
        f"/loops/{loop.id}",
        data={"name": "verse 2", "source": "[BAR2]"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    saved = repo.get_loop_script(conn, loop.id)
    assert saved is not None
    assert (saved.name, saved.source) == ("verse 2", "[BAR2]")


def test_saving_from_script_is_a_204(client, conn, loop):
    response = client.post(
        f"/loops/{loop.id}", data={"source": "[BAR2]"}, headers={"HX-Request": "true"}
    )

    assert response.status_code == 204


# @openspec loops#valid
def test_the_check_answers_in_json(client, loop):
    good = client.post(f"/loops/{loop.id}/check", data={"source": "[BAR1] * 3"})
    bad = client.post(f"/loops/{loop.id}/check", data={"source": "[BAR1] bass=150"})

    assert good.json()["error"] is None
    assert good.json()["duration"] == pytest.approx(3.0)
    assert len(good.json()["passes"]) == 3
    assert bad.json()["error"] == {
        "line": 1,
        "column": 13,
        "message": "a level runs from 0 to 100, not 150",
        "text": "line 1, column 13: a level runs from 0 to 100, not 150",
    }


def test_the_audio_is_the_rendered_loop(client, conn, loop):
    loops.save(conn, loop_id=loop.id, source="speed 100%\n[BAR1]", now=LATER)

    response = client.get(f"/loops/{loop.id}/audio")

    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"


# @openspec loops#cannot-be-rendered
def test_audio_for_a_script_that_does_not_compile_is_a_422(client, conn, loop):
    loops.save(conn, loop_id=loop.id, source="[BAR19]", now=LATER)

    response = client.get(f"/loops/{loop.id}/audio")

    assert response.status_code == 422
    assert "BAR19" in response.text


# @openspec loops#cannot-be-rendered
def test_audio_with_the_markers_gone_is_a_409(client, conn, loop, marker_file):
    loops.save(conn, loop_id=loop.id, source="[BAR1]", now=LATER)
    marker_file.unlink()

    response = client.get(f"/loops/{loop.id}/audio")

    assert response.status_code == 409
    assert "markers.txt" in response.text


# @openspec loops#deleted
def test_deleting_goes_back_to_the_groups_loops(client, conn, loop, stems):
    response = client.post(f"/loops/{loop.id}/delete", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == f"/groups/{stems}/loops"
    assert repo.get_loop_script(conn, loop.id) is None
