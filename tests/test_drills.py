"""Stored drills, and the pages that edit and render them.

A drill reads its bars and beats from its set's markers, each time it is used.
"""

from datetime import datetime

import pytest
from pydub import AudioSegment

from music_tools.db import repository as repo
from music_tools.domain import drills, markers, undo
from music_tools.domain.loopscript import ScriptError
from music_tools.web.deps import download_name

NOW = datetime(2026, 12, 27, 1, 0)
LATER = datetime(2026, 12, 27, 1, 5)


pytestmark = pytest.mark.usefixtures("cache_home")


# The domain


# @openspec drills#new-drill
def test_a_drill_belongs_to_a_group_and_starts_empty(conn, stems, drill):
    assert (drill.group_id, drill.name, drill.source) == (stems, "verse", "")
    assert [found.id for found in drills.for_group(conn, group_id=stems)] == [drill.id]


# @openspec drills#no-name
def test_a_drill_needs_a_name(conn, stems):
    with pytest.raises(drills.BadDrill, match="name"):
        drills.create(conn, group_id=stems, name="  ", now=NOW)


# @openspec drills#new-drill-name-only
def test_a_drill_is_made_with_a_name_alone(conn, stems, bar_markers):
    bar_markers(stems, 0.0, 2.0)

    drill = drills.create(conn, group_id=stems, name="v", now=NOW)

    assert drills.check(conn, drill_id=drill.id, source="[M2]").duration == 2.0


def test_an_unknown_group_has_no_drills(conn):
    with pytest.raises(drills.UnknownDrill):
        drills.create(conn, group_id=404, name="v", now=NOW)


# @openspec drills#broken-script
def test_a_script_is_saved_even_when_it_does_not_compile(conn, drill):
    saved = drills.save(conn, drill_id=drill.id, source="[M19]", now=LATER)

    assert saved.source == "[M19]"
    assert saved.updated_at == LATER


def test_renaming_keeps_the_script(conn, drill):
    drills.save(conn, drill_id=drill.id, source="[M1]", now=LATER)

    renamed = drills.save(conn, drill_id=drill.id, name="chorus", now=LATER)

    assert (renamed.name, renamed.source) == ("chorus", "[M1]")


# @openspec drills#valid
def test_a_check_compiles_against_the_markers_and_the_tracks(conn, drill):
    result = drills.check(conn, drill_id=drill.id, source="[M1:M2] * 2 drums=0")

    assert result.error is None
    assert result.duration == pytest.approx(4.0)
    assert result.tracks == ["bass", "drums"]  # a label, or the file's stem
    assert [(p.length, p.silent) for p in result.passes] == [(2.0, False)] * 2


def test_a_check_reports_the_scripts_error(conn, drill):
    result = drills.check(conn, drill_id=drill.id, source="[M19]")

    assert result.error is not None
    assert (result.error.line, result.error.column) == (1, 2)
    assert "M19" in result.error.message


# @openspec drills#pass-with-levels-in-it
def test_a_pass_split_by_a_lane_is_still_one_pass(conn, drill):
    result = drills.check(
        conn, drill_id=drill.id, source="[M1:M2]\n    bass each bar: [B3:B4]=0"
    )

    assert [p.opens for p in result.passes] == [True, False, False, False]


# @openspec drills#pass-with-levels-in-it
def test_the_editor_counts_passes_not_pieces(client, conn, drill):
    drills.save(
        conn,
        drill_id=drill.id,
        source="[M1:M2] * 2\n    drums: [M2]=0",
        now=LATER,
    )

    assert "2 passes" in client.get(f"/drills/{drill.id}").text


# @openspec drills#valid
def test_a_silent_pass_is_marked_silent(conn, drill):
    result = drills.check(conn, drill_id=drill.id, source="[M1] silent")

    assert [p.silent for p in result.passes] == [True]


# @openspec drills#what-can-be-named
def test_a_check_describes_the_score_for_the_page(conn, drill):
    result = drills.check(conn, drill_id=drill.id, source="")

    assert "M1–M4" in result.names
    assert all(not name.startswith(("S", "P", "O")) for name in result.names)


def bars_of(conn, group_id):
    named = markers.for_group(conn, group_id=group_id)
    return [one.marker for one in named if one.marker.kind == "bar"]


# @openspec drills#markers-gone
# @openspec markers#no-bars
def test_a_set_with_no_bars_is_a_problem_not_a_crash(conn, stems, drill):
    markers.delete_many(
        conn,
        group_id=stems,
        marker_ids=[one.id for one in bars_of(conn, stems)],
        now=NOW,
    )

    result = drills.check(conn, drill_id=drill.id, source="[M1]")

    assert result.problem is not None
    assert "mark the bars in the studio" in result.problem


# @openspec drills#speed
def test_the_render_is_a_wav_at_the_exercises_speed(conn, drill):
    drills.save(conn, drill_id=drill.id, source="[M1:M2]", now=LATER)

    path = drills.render(conn, drill_id=drill.id)

    # Two seconds of score, at the row's 66%.
    assert len(AudioSegment.from_file(path)) == pytest.approx(2000 / 0.66, abs=30)


# @openspec drills#speed
def test_the_scripts_own_speed_wins(conn, drill):
    drills.save(conn, drill_id=drill.id, source="speed 100%\n[M1:M2]", now=LATER)

    path = drills.render(conn, drill_id=drill.id)

    assert len(AudioSegment.from_file(path)) == pytest.approx(2000, abs=5)


def test_rendering_a_script_that_does_not_compile_says_why(conn, drill):
    drills.save(conn, drill_id=drill.id, source="[M19]", now=LATER)

    with pytest.raises(ScriptError):
        drills.render(conn, drill_id=drill.id)


# @openspec drills#tune-with-an-intro
def test_bar_1_plays_from_its_marker(conn, stems, bar_markers):
    bar_markers(stems, 1.0, 2.0, 3.0)
    drill = drills.create(conn, group_id=stems, name="late", now=NOW)

    def length(source):
        return drills.check(conn, drill_id=drill.id, source=source).duration

    # The file is 4 s and bar 1 starts 1 s in: three bars, 3 s, and the intro.
    assert length("[M1:M3]") == pytest.approx(3.0)
    assert length("[START:M1]") == pytest.approx(2.0)


# @openspec drills#follows-the-markers
def test_a_moved_bar_moves_the_drill(conn, stems, drill):
    second = bars_of(conn, stems)[1]

    markers.move(conn, marker_id=second.id, at_ms=1400, now=NOW)

    result = drills.check(conn, drill_id=drill.id, source="[M1]")
    assert result.duration == pytest.approx(1.4)


# @openspec drills#set-removed
def test_a_drill_goes_with_its_group(conn, stems, drill):
    repo.delete_media_group(conn, stems)

    assert repo.get_drill(conn, drill.id) is None


# @openspec drills#deleted
def test_a_drill_can_be_deleted(conn, stems, drill):
    drills.delete(conn, now=NOW, drill_id=drill.id)

    assert drills.for_group(conn, group_id=stems) == []


# @openspec studio#drills-deleted-together
def test_delete_many_is_one_undo_step_named_for_what_went(conn, stems, drill):
    chorus = drills.create(conn, group_id=stems, name="chorus", now=NOW)

    drills.delete_many(conn, group_id=stems, drill_ids=[drill.id, chorus.id], now=NOW)

    assert drills.for_group(conn, group_id=stems) == []
    assert undo.undo(conn, now=NOW) == "delete 2 drills"
    assert [one.name for one in drills.for_group(conn, group_id=stems)] == [
        "chorus",
        "verse",
    ]


def test_delete_many_of_one_names_the_drill(conn, stems, drill):
    drills.delete_many(conn, group_id=stems, drill_ids=[drill.id], now=NOW)

    assert undo.undo(conn, now=NOW) == "delete drill verse"


def test_delete_many_refuses_nothing_and_drills_of_another_set(
    conn, stems, drill, le_freak, roots
):
    with pytest.raises(drills.BadDrill):
        drills.delete_many(conn, group_id=stems, drill_ids=[], now=NOW)
    with pytest.raises(drills.UnknownDrill):
        drills.delete_many(conn, group_id=stems + 1000, drill_ids=[drill.id], now=NOW)

    assert drills.for_group(conn, group_id=stems) == [drill]


# The pages


# @openspec today-page#drills
def test_the_running_card_links_to_its_studio(client, conn, le_freak, stems):
    client.post(f"/exercises/{le_freak.id}/start", headers={"HX-Request": "true"})

    page = client.get("/").text

    assert f'href="/studio/{stems}"' in page
    assert ">studio</a>" in page


# @openspec drills#new-drill-name-only
def test_a_new_drill_needs_only_a_name(client, conn, stems):
    response = client.post(
        f"/groups/{stems}/drills", data={"name": "verse"}, follow_redirects=False
    )

    assert response.status_code == 303
    assert [one.name for one in drills.for_group(conn, group_id=stems)] == ["verse"]


# @openspec drills#what-can-be-named
def test_the_editor_shows_the_script_and_what_it_can_name(client, conn, stems, drill):
    drills.save(conn, drill_id=drill.id, source="[M1] * 2", now=LATER)

    page = client.get(f"/studio/{stems}?drill={drill.id}").text

    assert "[M1] * 2</textarea>" in page
    assert "M1–M4" in page
    assert "bass" in page and "drums" in page
    assert 'data-check-url="/drills/' in page
    assert f'href="/drills/{drill.id}/audio"' in page


# @openspec drills#broken-script
def test_the_editor_shows_a_saved_scripts_error(client, conn, stems, drill):
    drills.save(conn, drill_id=drill.id, source="[M19]", now=LATER)

    page = client.get(f"/studio/{stems}?drill={drill.id}").text

    assert "line 1, column 2: no bar called M19" in page


def test_the_old_loop_pages_are_gone(client, drill, stems):
    assert client.get(f"/loops/{drill.id}").status_code == 404
    assert client.get(f"/groups/{stems}/loops").status_code == 404


def test_saving_from_the_editor_goes_back_to_the_studio(client, conn, stems, drill):
    response = client.post(
        f"/drills/{drill.id}",
        data={"name": "verse 2", "source": "[M2]"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == f"/studio/{stems}?drill={drill.id}"
    saved = repo.get_drill(conn, drill.id)
    assert saved is not None
    assert (saved.name, saved.source) == ("verse 2", "[M2]")


def test_saving_from_script_is_a_204(client, conn, drill):
    response = client.post(
        f"/drills/{drill.id}", data={"source": "[M2]"}, headers={"HX-Request": "true"}
    )

    assert response.status_code == 204


# @openspec drills#valid
def test_the_check_answers_in_json(client, drill):
    good = client.post(f"/drills/{drill.id}/check", data={"source": "[M1] * 3"})
    bad = client.post(f"/drills/{drill.id}/check", data={"source": "[M1] bass=150"})

    assert good.json()["error"] is None
    assert good.json()["duration"] == pytest.approx(3.0)
    assert len(good.json()["passes"]) == 3
    assert bad.json()["error"] == {
        "line": 1,
        "column": 11,
        "message": "a level runs from 0 to 100, not 150",
        "text": "line 1, column 11: a level runs from 0 to 100, not 150",
    }


def test_the_audio_is_the_rendered_drill(client, conn, drill):
    drills.save(conn, drill_id=drill.id, source="speed 100%\n[M1]", now=LATER)

    response = client.get(f"/drills/{drill.id}/audio")

    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"


# @openspec drills#named-after-the-drill
def test_the_audio_downloads_under_the_drills_name(client, conn, drill):
    drills.save(conn, drill_id=drill.id, source="speed 100%\n[M1]", now=LATER)

    response = client.get(f"/drills/{drill.id}/audio")

    assert response.headers["content-disposition"] == 'attachment; filename="verse.wav"'


# @openspec drills#name-a-file-system-refuses
@pytest.mark.parametrize(
    ("name", "file"),
    [("A/B: slow", "A-B- slow.wav"), ('  "?"  ', "drill.wav"), ("x\ty", "x-y.wav")],
)
def test_a_name_a_file_system_refuses_is_made_safe(name, file):
    assert download_name(name) == file


# @openspec drills#no-second-render
def test_a_download_after_a_render_comes_from_the_cache(
    client, conn, drill, monkeypatch
):
    drills.save(conn, drill_id=drill.id, source="speed 100%\n[M1]", now=LATER)
    first = client.get(f"/drills/{drill.id}/audio")

    def no_mixing(*args, **kwargs):
        raise AssertionError("rendered again")

    monkeypatch.setattr("music_tools.domain.drill_render._track", no_mixing)
    again = client.get(f"/drills/{drill.id}/audio")

    assert again.status_code == 200
    assert again.content == first.content


# @openspec drills#cannot-be-rendered
def test_audio_for_a_script_that_does_not_compile_is_a_422(client, conn, drill):
    drills.save(conn, drill_id=drill.id, source="[M19]", now=LATER)

    response = client.get(f"/drills/{drill.id}/audio")

    assert response.status_code == 422
    assert "M19" in response.text


# @openspec drills#cannot-be-rendered
def test_audio_with_the_bars_gone_is_a_409(client, conn, stems, drill):
    drills.save(conn, drill_id=drill.id, source="[M1]", now=LATER)
    markers.delete_many(
        conn,
        group_id=stems,
        marker_ids=[one.id for one in bars_of(conn, stems)],
        now=NOW,
    )

    response = client.get(f"/drills/{drill.id}/audio")

    assert response.status_code == 409
    assert "mark the bars" in response.text


# @openspec studio#drills-deleted-together
def test_selected_drills_are_deleted_together_back_to_the_studio(
    client, conn, stems, drill
):
    chorus = drills.create(conn, group_id=stems, name="chorus", now=NOW)

    response = client.post(
        f"/groups/{stems}/drills/delete",
        data={"id": [drill.id, chorus.id]},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == f"/studio/{stems}"
    assert drills.for_group(conn, group_id=stems) == []
    client.post("/undo", headers={"HX-Request": "true"})
    assert len(drills.for_group(conn, group_id=stems)) == 2


def test_deleting_no_drill_or_one_of_another_set_is_refused(client, conn, stems, drill):
    nothing = client.post(f"/groups/{stems}/drills/delete", data={})
    elsewhere = client.post("/groups/404/drills/delete", data={"id": [drill.id]})

    assert (nothing.status_code, elsewhere.status_code) == (400, 404)
    assert drills.for_group(conn, group_id=stems) == [drill]


# @openspec drills#deleted
def test_deleting_goes_back_to_the_studio(client, conn, drill, stems):
    response = client.post(f"/drills/{drill.id}/delete", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == f"/studio/{stems}"
    assert repo.get_drill(conn, drill.id) is None


# The note when the markers change


def note_of(conn, drill_id) -> str | None:
    found = repo.get_drill(conn, drill_id)
    assert found is not None
    return found.note


# @openspec drills#renumbered
def test_a_bar_added_before_others_leaves_a_note_on_every_drill(conn, stems, drill):
    other = drills.create(conn, group_id=stems, name="chorus", now=NOW)

    markers.add(conn, group_id=stems, kind="bar", at_ms=1600, now=LATER)

    assert note_of(conn, drill.id) == note_of(conn, other.id) == "a new bar before M3"


# @openspec drills#harmless
def test_an_add_at_the_end_or_a_move_in_place_leaves_no_note(conn, stems, drill):
    markers.add(conn, group_id=stems, kind="bar", at_ms=3900, now=LATER)
    first = markers.for_group(conn, group_id=stems)[0].marker
    markers.move(conn, marker_id=first.id, at_ms=100, now=LATER)

    assert note_of(conn, drill.id) is None


# @openspec drills#undone-with-its-write
def test_undoing_the_write_takes_its_note_off(conn, stems, drill):
    markers.add(conn, group_id=stems, kind="bar", at_ms=1600, now=LATER)

    undo.undo(conn, now=LATER)

    assert note_of(conn, drill.id) is None


# @openspec drills#saved-or-dismissed
def test_saving_a_drill_clears_its_note(conn, stems, drill):
    markers.add(conn, group_id=stems, kind="bar", at_ms=1600, now=LATER)

    drills.save(conn, drill_id=drill.id, source="[M1]", now=LATER)

    assert note_of(conn, drill.id) is None


# @openspec drills#saved-or-dismissed
def test_a_dismissed_note_comes_back_with_undo(conn, stems, drill):
    markers.add(conn, group_id=stems, kind="bar", at_ms=1600, now=LATER)

    drills.dismiss_note(conn, drill_id=drill.id, now=LATER)
    assert note_of(conn, drill.id) is None
    assert undo.undo(conn, now=LATER) == "dismiss the note on verse"

    assert note_of(conn, drill.id) == "a new bar before M3"


# @openspec drills#many-changes
def test_the_note_keeps_the_last_five_changes(conn, stems, drill):
    for at_ms in (1100, 1350, 1600, 2100, 2350, 2600):
        markers.add(conn, group_id=stems, kind="bar", at_ms=at_ms, now=LATER)

    lines = (note_of(conn, drill.id) or "").splitlines()

    assert lines[0] == drills.MORE
    assert len(lines) == 6
    assert lines[-1].startswith("a new bar before")


# @openspec drills#renumbered
def test_the_note_shows_over_the_script_and_in_the_pulldown(client, conn, stems, drill):
    markers.add(conn, group_id=stems, kind="bar", at_ms=1600, now=LATER)

    page = client.get(f"/studio/{stems}?drill={drill.id}").text

    note = page[
        page.index('class="drill-note"') : page.index(
            "</form>", page.index('class="drill-note"')
        )
    ]
    assert "a new bar before M3" in note
    assert f'hx-post="/drills/{drill.id}/note/dismiss"' in note
    assert page.index('class="drill-note"') < page.index("<textarea")
    assert 'class="drill-noted"' in page


# @openspec drills#saved-or-dismissed
def test_dismissing_the_note_answers_with_the_pulldown(client, conn, stems, drill):
    markers.add(conn, group_id=stems, kind="bar", at_ms=1600, now=LATER)

    answer = client.post(
        f"/drills/{drill.id}/note/dismiss", headers={"HX-Request": "true"}
    )

    assert answer.status_code == 200
    assert 'id="drill-list"' in answer.text and 'hx-swap-oob="true"' in answer.text
    assert 'class="drill-noted"' not in answer.text
    assert note_of(conn, drill.id) is None


def test_dismissing_without_javascript_goes_back_to_the_studio(
    client, conn, stems, drill
):
    answer = client.post(f"/drills/{drill.id}/note/dismiss", follow_redirects=False)

    assert answer.status_code == 303
    assert answer.headers["location"] == f"/studio/{stems}?drill={drill.id}"
    assert client.post("/drills/999/note/dismiss").status_code == 404


# @openspec command-scripts#command-in-a-drill
@pytest.mark.parametrize(
    ("source", "column"),
    [("M3 += 1s", 4), ("[M1:M2]\nM3 -= 20ms", 4), ("del M3", 1), ('name M3 "x"', 1)],
)
def test_a_command_in_a_drill_script_is_an_error_that_changes_nothing(
    conn, drill, source, column
):
    before = markers.for_group(conn, group_id=drill.group_id)

    checked = drills.check(conn, drill_id=drill.id, source=source)

    assert checked.error is not None
    assert "commands run in the console" in checked.error.message
    assert checked.error.column == column
    assert markers.for_group(conn, group_id=drill.group_id) == before
