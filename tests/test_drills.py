"""Stored drills, and the pages that edit and render them.

A drill reads its markers from a Transcribe! `.txt` beside the audio, named on it.
"""

from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from pydub import AudioSegment
from pydub.generators import Sine

from music_tools.db import repository as repo
from music_tools.db.connection import open_db
from music_tools.db.migrate import migrate
from music_tools.domain import drills, media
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
def drill(conn, stems, marker_file):
    return drills.create(
        conn, group_id=stems, name="verse", marker_path=str(marker_file), now=NOW
    )


# The domain


# @openspec drills#new-drill
def test_a_drill_belongs_to_a_group_and_starts_empty(conn, stems, drill, marker_file):
    assert (drill.group_id, drill.name, drill.source) == (stems, "verse", "")
    assert drill.marker_path == str(marker_file)
    assert [found.id for found in drills.for_group(conn, group_id=stems)] == [drill.id]


# @openspec drills#no-name
def test_a_drill_needs_a_name(conn, stems, marker_file):
    with pytest.raises(drills.BadDrill, match="name"):
        drills.create(
            conn, group_id=stems, name="  ", marker_path=str(marker_file), now=NOW
        )


# @openspec drills#file-refused
def test_the_marker_file_is_held_to_the_roots(conn, stems, tmp_path):
    outside = tmp_path / "elsewhere.txt"
    outside.write_text(markers(0.0))

    with pytest.raises(drills.BadDrill):
        drills.create(conn, group_id=stems, name="v", marker_path=str(outside), now=NOW)


# @openspec drills#file-refused
def test_the_marker_file_must_be_there(conn, stems, roots):
    gone = roots / "le freak" / "gone.txt"

    with pytest.raises(drills.BadDrill, match="not there"):
        drills.create(conn, group_id=stems, name="v", marker_path=str(gone), now=NOW)


def test_an_unknown_group_has_no_drills(conn, marker_file):
    with pytest.raises(drills.UnknownDrill):
        drills.create(
            conn, group_id=404, name="v", marker_path=str(marker_file), now=NOW
        )


# @openspec drills#broken-script
def test_a_script_is_saved_even_when_it_does_not_compile(conn, drill):
    saved = drills.save(conn, drill_id=drill.id, source="[BAR19]", now=LATER)

    assert saved.source == "[BAR19]"
    assert saved.updated_at == LATER


def test_renaming_keeps_the_script(conn, drill):
    drills.save(conn, drill_id=drill.id, source="[BAR1]", now=LATER)

    renamed = drills.save(conn, drill_id=drill.id, name="chorus", now=LATER)

    assert (renamed.name, renamed.source) == ("chorus", "[BAR1]")


# @openspec drills#valid
def test_a_check_compiles_against_the_markers_and_the_tracks(conn, drill):
    result = drills.check(conn, drill_id=drill.id, source="[BAR1:BAR2] * 2 drums=0")

    assert result.error is None
    assert result.duration == pytest.approx(4.0)
    assert result.tracks == ["bass", "drums"]  # a label, or the file's stem
    assert [(p.length, p.silent) for p in result.passes] == [(2.0, False)] * 2


def test_a_check_reports_the_scripts_error(conn, drill):
    result = drills.check(conn, drill_id=drill.id, source="[BAR19]")

    assert result.error is not None
    assert (result.error.line, result.error.column) == (1, 2)
    assert "BAR19" in result.error.message


# @openspec drills#pass-with-levels-in-it
def test_a_pass_split_by_a_lane_is_still_one_pass(conn, drill):
    result = drills.check(
        conn, drill_id=drill.id, source="[BAR1:BAR2]\n    bass each bar: [B3:B4]=0"
    )

    assert [p.opens for p in result.passes] == [True, False, False, False]


# @openspec drills#pass-with-levels-in-it
def test_the_editor_counts_passes_not_pieces(client, conn, drill):
    drills.save(
        conn,
        drill_id=drill.id,
        source="[BAR1:BAR2] * 2\n    drums: [BAR2]=0",
        now=LATER,
    )

    assert "2 passes" in client.get(f"/drills/{drill.id}").text


# @openspec drills#valid
def test_a_silent_pass_is_marked_silent(conn, drill):
    result = drills.check(conn, drill_id=drill.id, source="[BAR1] silent")

    assert [p.silent for p in result.passes] == [True]


# @openspec drills#what-can-be-named
def test_a_check_describes_the_score_for_the_page(conn, drill):
    result = drills.check(conn, drill_id=drill.id, source="")

    assert result.bars == "BAR1–BAR4"
    assert result.cues == []


# @openspec drills#markers-gone
def test_a_missing_marker_file_is_a_problem_not_a_crash(conn, drill, marker_file):
    marker_file.unlink()

    result = drills.check(conn, drill_id=drill.id, source="[BAR1]")

    assert result.problem is not None
    assert "markers.txt" in result.problem


# @openspec drills#speed
def test_the_render_is_a_wav_at_the_exercises_speed(conn, drill):
    drills.save(conn, drill_id=drill.id, source="[BAR1:BAR2]", now=LATER)

    path = drills.render(conn, drill_id=drill.id)

    # Two seconds of score, at the row's 66%.
    assert len(AudioSegment.from_file(path)) == pytest.approx(2000 / 0.66, abs=30)


# @openspec drills#speed
def test_the_scripts_own_speed_wins(conn, drill):
    drills.save(conn, drill_id=drill.id, source="speed 100%\n[BAR1:BAR2]", now=LATER)

    path = drills.render(conn, drill_id=drill.id)

    assert len(AudioSegment.from_file(path)) == pytest.approx(2000, abs=5)


def test_rendering_a_script_that_does_not_compile_says_why(conn, drill):
    drills.save(conn, drill_id=drill.id, source="[BAR19]", now=LATER)

    with pytest.raises(ScriptError):
        drills.render(conn, drill_id=drill.id)


# @openspec drills#tune-with-an-intro
def test_score_time_starts_at_the_first_marker(conn, stems, roots):
    late = roots / "le freak" / "late.txt"
    late.write_text(markers(1.0, 2.0, 3.0))
    drill = drills.create(
        conn, group_id=stems, name="late", marker_path=str(late), now=NOW
    )

    result = drills.check(conn, drill_id=drill.id, source="[BAR1:BAR3]")

    # The file is 4 s and the score starts 1 s in: three bars, 3 s.
    assert result.duration == pytest.approx(3.0)


# @openspec drills#set-removed
def test_a_drill_goes_with_its_group(conn, stems, drill):
    repo.delete_media_group(conn, stems)

    assert repo.get_drill(conn, drill.id) is None


# @openspec drills#deleted
def test_a_drill_can_be_deleted(conn, stems, drill):
    drills.delete(conn, now=NOW, drill_id=drill.id)

    assert drills.for_group(conn, group_id=stems) == []


# The pages


# @openspec today-page#drills
def test_the_running_card_links_to_its_drills(client, conn, le_freak, stems):
    client.post(f"/exercises/{le_freak.id}/start", headers={"HX-Request": "true"})

    page = client.get("/").text

    assert f'href="/groups/{stems}/drills"' in page
    assert ">drills</a>" in page


def test_the_drills_page_lists_them_and_offers_a_new_one(client, drill, stems):
    page = client.get(f"/groups/{stems}/drills").text

    assert f'href="/drills/{drill.id}"' in page
    assert "verse" in page
    assert f'action="/groups/{stems}/drills"' in page
    assert 'name="marker_path"' in page
    assert "<h1>Drills" in page
    assert "New drill" in page
    assert "loop" not in page.lower()


def test_an_unknown_groups_drills_are_a_404(client, conn):
    assert client.get("/groups/404/drills").status_code == 404


# @openspec drills#new-drill
def test_creating_a_drill_opens_its_editor(client, conn, stems, marker_file):
    response = client.post(
        f"/groups/{stems}/drills",
        data={"name": "verse", "marker_path": str(marker_file)},
        follow_redirects=False,
    )

    assert response.status_code == 303
    created = drills.for_group(conn, group_id=stems)
    assert response.headers["location"] == f"/drills/{created[0].id}"


# @openspec drills#file-refused
def test_a_refused_marker_file_is_a_message(client, stems, roots):
    response = client.post(
        f"/groups/{stems}/drills",
        data={"name": "verse", "marker_path": str(roots / "nope.txt")},
    )

    assert response.status_code == 400
    assert "not there" in response.text


# @openspec drills#what-can-be-named
def test_the_editor_shows_the_script_and_what_it_can_name(client, conn, drill):
    drills.save(conn, drill_id=drill.id, source="[BAR1] * 2", now=LATER)

    page = client.get(f"/drills/{drill.id}").text

    assert "[BAR1] * 2</textarea>" in page
    assert "BAR1–BAR4" in page
    assert "bass" in page and "drums" in page
    assert 'data-check-url="/drills/' in page
    assert f'href="/drills/{drill.id}/audio"' in page


# @openspec drills#broken-script
def test_the_editor_shows_a_saved_scripts_error(client, conn, drill):
    drills.save(conn, drill_id=drill.id, source="[BAR19]", now=LATER)

    page = client.get(f"/drills/{drill.id}").text

    assert "line 1, column 2: no bar called BAR19" in page


def test_an_unknown_drill_is_a_404(client, conn):
    assert client.get("/drills/404").status_code == 404


def test_the_old_loop_pages_are_gone(client, drill, stems):
    assert client.get(f"/loops/{drill.id}").status_code == 404
    assert client.get(f"/groups/{stems}/loops").status_code == 404


def test_saving_from_the_editor(client, conn, drill):
    response = client.post(
        f"/drills/{drill.id}",
        data={"name": "verse 2", "source": "[BAR2]"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    saved = repo.get_drill(conn, drill.id)
    assert saved is not None
    assert (saved.name, saved.source) == ("verse 2", "[BAR2]")


def test_saving_from_script_is_a_204(client, conn, drill):
    response = client.post(
        f"/drills/{drill.id}", data={"source": "[BAR2]"}, headers={"HX-Request": "true"}
    )

    assert response.status_code == 204


# @openspec drills#valid
def test_the_check_answers_in_json(client, drill):
    good = client.post(f"/drills/{drill.id}/check", data={"source": "[BAR1] * 3"})
    bad = client.post(f"/drills/{drill.id}/check", data={"source": "[BAR1] bass=150"})

    assert good.json()["error"] is None
    assert good.json()["duration"] == pytest.approx(3.0)
    assert len(good.json()["passes"]) == 3
    assert bad.json()["error"] == {
        "line": 1,
        "column": 13,
        "message": "a level runs from 0 to 100, not 150",
        "text": "line 1, column 13: a level runs from 0 to 100, not 150",
    }


def test_the_audio_is_the_rendered_drill(client, conn, drill):
    drills.save(conn, drill_id=drill.id, source="speed 100%\n[BAR1]", now=LATER)

    response = client.get(f"/drills/{drill.id}/audio")

    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"


# @openspec drills#cannot-be-rendered
def test_audio_for_a_script_that_does_not_compile_is_a_422(client, conn, drill):
    drills.save(conn, drill_id=drill.id, source="[BAR19]", now=LATER)

    response = client.get(f"/drills/{drill.id}/audio")

    assert response.status_code == 422
    assert "BAR19" in response.text


# @openspec drills#cannot-be-rendered
def test_audio_with_the_markers_gone_is_a_409(client, conn, drill, marker_file):
    drills.save(conn, drill_id=drill.id, source="[BAR1]", now=LATER)
    marker_file.unlink()

    response = client.get(f"/drills/{drill.id}/audio")

    assert response.status_code == 409
    assert "markers.txt" in response.text


# @openspec drills#deleted
def test_deleting_goes_back_to_the_groups_drills(client, conn, drill, stems):
    response = client.post(f"/drills/{drill.id}/delete", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == f"/groups/{stems}/drills"
    assert repo.get_drill(conn, drill.id) is None
