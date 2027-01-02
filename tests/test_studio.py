"""The studio: a track set's player, its drills and the editor, on one page."""

import re
from datetime import datetime

import pytest

from beemo.db import repository as repo
from beemo.domain import drills, loops, markers, media

pytestmark = pytest.mark.usefixtures("cache_home")

NOW = datetime(2026, 12, 27, 1, 0)
LATER = datetime(2026, 12, 27, 1, 5)


def section(page: str, start: str, end: str) -> str:
    """The text between two markers, which must both be there."""
    return page[page.index(start) :].split(end)[0]


@pytest.fixture
def lone(conn, le_freak, roots):
    """A second exercise's set of one file."""
    from pydub import AudioSegment

    path = roots / "le freak" / "alone.wav"
    AudioSegment.silent(duration=1000).export(path, format="wav")
    exercise = repo.create_exercise(
        conn, module_id=le_freak.module_id, name="alone", speed="75%", target_bpm=120
    )
    source = media.attach(conn, exercise_id=exercise.id, kind="file", path=str(path), now=NOW)
    assert source.group_id is not None
    return source


# The page


# @openspec studio#layout
def test_the_studio_has_the_player_render_lists_and_drills_in_order(client, stems, drill):
    page = client.get(f"/studio/{stems}").text

    parts = ['class="player set"', 'class="marker-tools"', 'class="tracks"']
    parts += ['id="drill-render"', 'class="studio-work"']
    parts += ["<legend>markers</legend>", "<legend>loops</legend>"]
    parts += ['<fieldset class="studio-drills">', 'id="studio-editor"']
    at = [page.index(part) for part in parts]
    assert at == sorted(at)
    # one grid of three columns: markers, loops, drills, with nothing between
    work = r'class="studio-work">\s*<fieldset class="studio-list">'
    work += r'.*</fieldset>\s*<fieldset class="studio-list">'
    work += r'.*</fieldset>\s*<fieldset class="studio-drills"'
    assert re.search(work, page, re.DOTALL)
    assert "<h1>le freak" in page
    assert section(page, 'class="tracks"', 'id="drill-render"').count('class="track"') == 2


# @openspec studio#controls-above-the-lanes
def test_the_players_controls_are_fieldsets_above_the_lanes(client, stems):
    page = client.get(f"/studio/{stems}").text
    controls = section(page, 'class="player-controls"', 'class="tracks"')

    transport = section(controls, 'class="transport"', "</fieldset>")
    assert "<legend>controls</legend>" in transport
    assert 'class="play"' in transport and 'class="loop"' in transport
    adjust = section(controls, 'class="adjust"', "</fieldset>")
    assert "<legend>adjust</legend>" in adjust
    for part in ['class="speed"', 'class="volume"', 'class="pitch"']:
        assert part in adjust
    assert 'class="marker-tools"' in controls
    timeline = section(page, 'class="timeline"', "</div>")
    assert timeline.index('class="clock"') < timeline.index('class="axis"')
    assert page.count('<fieldset class="side">') == 2
    assert '<legend class="track-name" title="bass">bass</legend>' in page
    assert "played as one" not in page


def test_only_the_studio_is_as_wide_as_the_window(client, stems):
    def body(page: str) -> str:
        return page[page.index("<body") : page.index(">", page.index("<body"))]

    assert 'class="wide"' in body(client.get(f"/studio/{stems}").text)
    assert 'class="wide"' not in body(client.get("/").text)


# @openspec studio#no-such-set
def test_the_studio_of_no_set_is_a_404(client, conn):
    assert client.get("/studio/404").status_code == 404


def test_a_drill_of_another_set_is_a_404(client, conn, stems, drill, lone):
    assert client.get(f"/studio/{lone.group_id}?drill={drill.id}").status_code == 404


# @openspec studio#old-addresses
def test_the_old_drills_pages_redirect_to_the_studio(client, stems, drill):
    listing = client.get(f"/groups/{stems}/drills", follow_redirects=False)
    one = client.get(f"/drills/{drill.id}", follow_redirects=False)

    assert (listing.status_code, listing.headers["location"]) == (
        303,
        f"/studio/{stems}",
    )
    assert (one.status_code, one.headers["location"]) == (
        303,
        f"/studio/{stems}?drill={drill.id}",
    )
    assert client.get("/groups/404/drills").status_code == 404
    assert client.get("/drills/404").status_code == 404


# The player


# @openspec playback#track-set
def test_a_track_set_is_one_player_with_a_lane_per_track(client, conn, stems):
    page = client.get(f"/studio/{stems}").text
    player = section(page, 'class="player set"', 'id="drill-render"')
    tracks = repo.media_sources_in_group(conn, group_id=stems)

    assert page.count('class="player set"') == 1
    assert 'data-set="1"' in player
    assert player.count('class="wave"') == 2
    assert player.count('class="axis"') == 1  # one time axis for every lane
    assert player.count('class="play"') == 1  # one transport
    assert player.count('class="volume"') == 1  # the master; each track a gain
    assert player.count('class="gain"') == 2
    for track in tracks:
        assert f'data-audio-url="/media/{track.id}/audio"' in player
        assert f'data-peaks-url="/media/{track.id}/peaks"' in player
        assert f'data-describe-url="/media/{track.id}"' in player
    assert "/static/transport.js" in page
    assert "/static/mixer.js" in page


# @openspec playback#one-file
def test_a_lone_file_is_a_set_of_one_with_no_strip(client, lone):
    page = client.get(f"/studio/{lone.group_id}").text

    assert 'class="player"' in page
    assert 'data-set="0"' in page
    assert page.count('class="track"') == 1
    assert 'class="side"' not in page
    assert 'class="shift"' not in page
    assert f'data-peaks-url="/media/{lone.id}/peaks"' in page


# @openspec playback#no-javascript
def test_without_javascript_a_set_is_still_its_stacked_players(client, stems):
    page = client.get(f"/studio/{stems}").text

    assert page.count("<audio controls") == 2


# @openspec playback#saved-mix
def test_each_lane_carries_its_strip_at_the_saved_mix(client, conn, stems):
    drums = repo.media_sources_in_group(conn, group_id=stems)[1]
    media.describe(conn, source_id=drums.id, gain=0.5, muted=True, now=NOW)

    page = client.get(f"/studio/{stems}").text
    lane = section(page, f'data-id="{drums.id}"', 'class="wave"')

    assert 'data-gain="0.5"' in lane
    assert 'data-muted="1"' in lane
    assert "checked" in lane.split('class="solo"')[0]  # the mute box
    assert 'value="0.5" aria-label="gain"' in lane


# @openspec playback#saved-mix
def test_the_strip_saves_without_redrawing_the_player(client, conn, stems):
    bass = repo.media_sources_in_group(conn, group_id=stems)[0]

    response = client.patch(
        f"/media/{bass.id}",
        data={"gain": "0.25", "offset_ms": "0"},
        headers={"HX-Request": "true"},
    )

    assert response.status_code == 200
    saved = repo.get_media_source(conn, bass.id)
    assert saved is not None and saved.gain == 0.25
    assert 'class="player' not in response.text  # the audio plays on


# @openspec playback#shift
def test_each_lane_carries_its_shift_in_the_strip(client, conn, stems):
    drums = repo.media_sources_in_group(conn, group_id=stems)[1]
    media.describe(conn, source_id=drums.id, offset_ms=-12, now=NOW)

    page = client.get(f"/studio/{stems}").text
    lane = section(page, f'data-id="{drums.id}"', 'class="wave"')

    assert 'data-offset-ms="-12"' in lane
    assert 'value="-12" aria-label="shift in ms"' in lane


# @openspec playback#starts-at-the-ratio
def test_the_slider_starts_at_the_exercises_ratio(client, lone):
    page = client.get(f"/studio/{lone.group_id}").text
    slider = section(page, 'class="speed"', "</label>")

    assert 'data-ratio="0.75"' in page
    assert f'data-speed-url="/exercises/{lone.exercise_id}/speed"' in page
    assert "disabled" not in slider


# @openspec playback#moved
def test_moving_the_slider_saves_the_speed_as_an_undo_step(client, conn, lone):
    answer = client.post(f"/exercises/{lone.exercise_id}/speed", data={"ratio": "0.8"})

    assert answer.json()["text"] == "96 BPM (80%)"
    exercise = repo.get_exercise(conn, lone.exercise_id)
    assert exercise is not None and exercise.speed == "80%"
    assert client.post("/undo", follow_redirects=False).status_code in (303, 200)
    exercise = repo.get_exercise(conn, lone.exercise_id)
    assert exercise is not None and exercise.speed == "75%"


# @openspec playback#no-target
def test_with_no_target_the_slider_sits_at_one_and_is_disabled(client, conn, lone):
    conn.execute("UPDATE exercise SET target_bpm = NULL WHERE id = ?", (lone.exercise_id,))
    conn.commit()

    page = client.get(f"/studio/{lone.group_id}").text
    slider = section(page, 'class="speed"', "</label>")
    refused = client.post(f"/exercises/{lone.exercise_id}/speed", data={"ratio": "0.8"})

    assert 'data-ratio="1"' in page
    assert "disabled" in slider
    assert "target" in slider  # says why
    assert refused.status_code == 400


# @openspec studio#keys-declared
def test_the_player_declares_its_keys(client, stems):
    page = client.get(f"/studio/{stems}").text

    assert 'aria-keyshortcuts="Space Enter"' in section(page, 'class="player set"', ">")


# Drills


def drills_box(page: str) -> str:
    return section(page, '<fieldset class="studio-drills">', "</fieldset>")


def menu(page: str) -> str:
    return section(page, 'id="drill-menu"', "</ul>")


# @openspec studio#one-box
def test_the_drills_box_is_the_pulldown_delete_and_editor(client, conn, stems, drill):
    page = client.get(f"/studio/{stems}?drill={drill.id}").text
    box = drills_box(page)

    assert "<legend>drills</legend>" in box
    toggle = section(box, 'class="drill-toggle"', "</button>")
    assert 'aria-expanded="false"' in toggle and ">verse" in toggle
    assert box.index('class="drill-toggle"') < box.index('class="delete-drills"')
    assert box.index('class="delete-drills"') < box.index('id="studio-editor"')
    assert 'role="listbox" aria-multiselectable="true"' in box
    assert "<textarea" in section(box, 'id="studio-editor"', "</section>")
    assert page.count(">verse</a>") == 1  # no other drills list
    assert "drill-heading" not in page
    assert "/static/drills.js" in page


def test_each_drill_is_an_option_linking_to_it(client, conn, stems, drill):
    chorus = drills.create(conn, group_id=stems, name="chorus", now=NOW)
    options = menu(client.get(f"/studio/{stems}?drill={drill.id}").text)

    assert f'href="/studio/{stems}?drill={drill.id}">verse</a>' in options
    assert options.count('role="option"') == 2
    verse = section(options, f'data-id="{drill.id}"', "</li>")
    assert 'aria-selected="true"' in verse
    assert 'aria-selected="false"' in section(options, f'data-id="{chorus.id}"', "</li>")


# @openspec studio#new-drill-in-the-pulldown
def test_the_new_drill_box_is_the_first_entry(client, conn, stems, drill):
    options = menu(client.get(f"/studio/{stems}").text)
    new = section(options, f'action="/groups/{stems}/drills"', "</form>")

    assert options.index(f'action="/groups/{stems}/drills"') < options.index('role="option"')
    assert 'name="name"' in new and "required" in new


# @openspec studio#new-drill-in-the-pulldown
# @openspec drills#new-drill
def test_a_new_drill_opens_in_the_studio(client, conn, stems):
    response = client.post(
        f"/groups/{stems}/drills",
        data={"name": "verse"},
        follow_redirects=False,
    )

    created = drills.for_group(conn, group_id=stems)
    assert response.status_code == 303
    assert response.headers["location"] == f"/studio/{stems}?drill={created[0].id}"


# @openspec studio#none-selected
def test_with_no_drill_selected_there_is_no_editor(client, stems, drill):
    page = client.get(f"/studio/{stems}").text
    box = drills_box(page)

    assert ">no drill" in section(box, 'class="drill-toggle"', "</button>")
    assert "<textarea" not in box
    assert 'aria-selected="true"' not in box


# @openspec studio#nothing-to-delete
def test_with_nothing_selected_delete_is_disabled(client, stems, drill):
    picked = drills_box(client.get(f"/studio/{stems}?drill={drill.id}").text)
    none = drills_box(client.get(f"/studio/{stems}").text)

    form = section(none, 'class="delete-drills"', "</form>")
    assert f'action="/groups/{stems}/drills/delete"' in form
    assert "disabled" in form and 'name="id"' not in form
    chosen = section(picked, 'class="delete-drills"', "</form>")
    assert "disabled" not in chosen
    assert f'name="id" value="{drill.id}"' in chosen


# @openspec studio#one-selected
def test_one_drill_selected_redraws_the_editor_alone(client, conn, stems, drill):
    drills.save(conn, drill_id=drill.id, source="[M1] * 2", now=LATER)

    fragment = client.get(
        f"/studio/{stems}?drill={drill.id}",
        headers={"HX-Request": "true", "HX-Target": "studio-editor"},
    ).text

    assert "<html" not in fragment
    assert fragment.count('id="studio-editor"') == 1
    assert "[M1] * 2</textarea>" in fragment
    assert 'id="drill-menu"' not in fragment  # the pulldown keeps its state
    # the render slot follows the drill, out of band
    oob = '<section id="drill-render" class="drill-render" hx-swap-oob="true">'
    assert oob in fragment
    assert f'href="/drills/{drill.id}/audio"' in fragment


# @openspec studio#several-selected
def test_several_or_no_drills_selected_take_the_editor_away(client, stems, drill):
    fragment = client.get(
        f"/studio/{stems}",
        headers={"HX-Request": "true", "HX-Target": "studio-editor"},
    ).text

    assert fragment.count('id="studio-editor"') == 1
    assert "<textarea" not in fragment
    assert "The rendered drill plays here" in fragment


def test_the_whole_studio_with_a_drill_open(client, conn, stems, drill):
    page = client.get(f"/studio/{stems}?drill={drill.id}").text

    assert page.count('id="studio-editor"') == 1
    assert page.count('id="drill-render"') == 1
    assert 'data-check-url="/drills/' in page
    assert f'href="/drills/{drill.id}/audio"' in page
    assert "/static/drill_editor.js" in page


# @openspec studio#drill-renamed
def test_a_drill_is_renamed_in_the_pulldown(client, conn, stems, drill):
    chorus = drills.create(conn, group_id=stems, name="chorus", now=NOW)
    options = menu(client.get(f"/studio/{stems}?drill={drill.id}").text)
    box = section(options, f'hx-post="/drills/{chorus.id}/name"', ">")

    assert 'hx-target="#drill-list"' in box and 'hx-include="#drill-open"' in box

    answer = client.post(
        f"/drills/{chorus.id}/name",
        data={"name": "bridge", "open": str(drill.id)},
        headers={"HX-Request": "true", "HX-Target": "drill-list"},
    )

    assert answer.status_code == 200
    assert answer.text.count('id="drill-list"') == 1
    assert "hx-swap-oob" not in section(answer.text, 'id="drill-list"', ">")
    assert ">bridge</a>" in menu(answer.text)
    # the open drill stays open, its render link included
    assert "render verse" in answer.text
    assert 'id="studio-editor"' not in answer.text  # the script is left alone
    assert drills.get(conn, chorus.id).name == "bridge"


def test_a_rename_with_nothing_open_keeps_nothing_open(client, conn, stems, drill):
    answer = client.post(
        f"/drills/{drill.id}/name",
        data={"name": "chorus", "open": ""},
        headers={"HX-Request": "true"},
    )

    assert ">no drill" in answer.text
    assert "The rendered drill plays here" in answer.text


def test_a_rename_naming_no_open_drill_is_a_404(client, conn, stems, drill):
    answer = client.post(
        f"/drills/{drill.id}/name",
        data={"name": "chorus", "open": "x"},
        headers={"HX-Request": "true"},
    )

    assert answer.status_code == 404


def test_a_rename_without_htmx_goes_back_to_the_studio(client, conn, stems, drill):
    answer = client.post(
        f"/drills/{drill.id}/name", data={"name": "chorus"}, follow_redirects=False
    )

    assert answer.status_code == 303
    assert answer.headers["location"] == f"/studio/{stems}?drill={drill.id}"


def test_a_blank_name_in_the_pulldown_is_refused(client, conn, stems, drill):
    answer = client.post(
        f"/drills/{drill.id}/name", data={"name": " "}, headers={"HX-Request": "true"}
    )

    assert answer.status_code == 400
    assert drills.get(conn, drill.id).name == "verse"


# Zoom


# @openspec studio#zoom-controls
# @openspec studio#zoom-keys-declared
def test_the_timeline_offers_zoom_buttons_with_their_keys(client, stems):
    page = client.get(f"/studio/{stems}").text
    controls = section(page, 'class="player-controls"', 'class="tracks"')
    timeline = section(controls, 'class="zoom"', "</fieldset>")

    assert "<legend>timeline</legend>" in timeline
    for kind, keys in [
        ("out", "- Meta+ArrowLeft"),
        ("in", "+ = Meta+ArrowRight"),
        ("fit", "0"),
    ]:
        button = section(timeline, f'class="zoom-{kind}"', "</button>")
        assert f'aria-keyshortcuts="{keys}"' in button
        assert "title=" in button


# @openspec studio#fit-to-the-selection
def test_fit_offers_the_selection_first(client, stems):
    page = client.get(f"/studio/{stems}").text
    fit = section(page, 'class="zoom-fit"', "</button>")

    assert 'title="the selection, or the whole tune (0)"' in fit


# @openspec studio#zoomed-axis
def test_the_axis_and_lanes_are_drawn_by_one_player(client, stems):
    page = client.get(f"/studio/{stems}").text
    player = section(page, 'class="player set"', 'id="drill-render"')

    assert player.count('class="axis"') == 1
    assert player.count('class="wave"') == 2


# @openspec studio#overview-strip
def test_the_overview_strip_is_over_the_axis(client, stems):
    page = client.get(f"/studio/{stems}").text
    timeline = section(page, 'class="timeline"', 'class="track"')

    assert timeline.index('class="overview"') < timeline.index('class="axis"')


# @openspec studio#download-link
def test_the_render_area_has_a_hidden_download_link(client, conn, stems, drill):
    page = client.get(f"/studio/{stems}?drill={drill.id}").text
    area = section(page, 'id="drill-render"', "</section>")

    link = section(area, 'class="download"', "</a>")
    assert f'href="/drills/{drill.id}/audio"' in link
    assert 'download="verse.wav"' in link
    assert "hidden" in link


# The console


# @openspec command-scripts#run
def test_the_console_runs_a_script_and_reloads_the_studio(client, conn, stems, drill):
    page = client.get(f"/studio/{stems}").text
    box = section(page, 'id="console"', "</form>")
    assert f'hx-post="/studio/{stems}/console"' in box
    assert 'name="script"' in box

    answer = client.post(
        f"/studio/{stems}/console",
        data={"script": "M3 += 100ms"},
        headers={"HX-Request": "true"},
    )

    assert answer.status_code == 200
    assert answer.headers["HX-Refresh"] == "true"
    moved = [one for one in markers.for_group(conn, group_id=stems) if one.name == "M3"]
    assert moved[0].marker.at_ms == 2100


# @openspec command-scripts#not-saved
def test_the_console_keeps_nothing_of_the_script(client, conn, stems, drill):
    client.post(
        f"/studio/{stems}/console",
        data={"script": 'drill "chorus" = "[M1]"'},
        headers={"HX-Request": "true"},
    )

    page = client.get(f"/studio/{stems}").text

    box = section(page, 'id="console"', "</form>")
    assert re.search(r"<textarea[^>]*>\s*</textarea>", box)
    sources = [one.source for one in drills.for_group(conn, group_id=stems)]
    assert sorted(sources) == ["", "[M1]"]
    assert 'drill "chorus"' not in "".join(sources)


def test_the_console_reports_an_error_in_the_problem_slot(client, conn, stems, drill):
    answer = client.post(
        f"/studio/{stems}/console",
        data={"script": "M1 += 10ms\nM99 += 1s"},
        headers={"HX-Request": "true"},
    )

    assert answer.status_code == 422
    assert answer.headers["HX-Retarget"] == "#problem"
    assert "line 2, column 1: there is no marker called M99" in answer.text


def test_the_console_without_javascript_goes_back_to_the_studio(client, stems, drill):
    answer = client.post(
        f"/studio/{stems}/console",
        data={"script": "M1 += 10ms"},
        headers={"referer": f"http://testserver/studio/{stems}"},
        follow_redirects=False,
    )

    assert answer.status_code == 303
    assert answer.headers["location"].endswith(f"/studio/{stems}")


def test_the_console_of_no_set_is_a_404(client):
    answer = client.post("/studio/999/console", data={"script": "M1 += 1s"})
    assert answer.status_code == 404


# The studio's state, as data


@pytest.fixture
def marked(conn, drill, stems):
    """The drill's set, with a custom name on its second bar and a loop over bars 2 and 3."""
    named = markers.for_group(conn, group_id=stems)
    bars = [one.marker for one in named if one.marker.kind == "bar"]
    markers.rename(conn, marker_id=bars[1].id, name="verse", now=NOW)
    loop = loops.create(conn, group_id=stems, start=bars[1].id, end=bars[3].id, now=NOW)
    return {"bars": bars, "loop": loop}


# scenario (tag as @openspec on archive): studio#answered-in-data
def test_studio_state_answers_markers_loops_and_drills_as_data(client, stems, drill, marked):
    answer = client.get(f"/studio/{stems}/state")

    assert answer.status_code == 200
    assert answer.headers["content-type"].startswith("application/json")
    state = answer.json()
    assert state["group"] == stems
    assert len(state["markers"]) == 16
    first, second = state["markers"][0], state["markers"][4]
    assert first == {
        "id": marked["bars"][0].id,
        "kind": "bar",
        "at_ms": 0,
        "name": "M1",
        "custom": None,
        "aliases": ["M1", "B1"],
        "laid": False,
    }
    assert (second["name"], second["custom"], second["at_ms"]) == ("verse", "verse", 1000)
    assert state["loops"] == [
        {
            "id": marked["loop"].id,
            "name": "verse \u2013 M4",  # an en dash
            "start_ms": 1000,
            "end_ms": 3000,
            "start_marker_id": marked["bars"][1].id,
            "end_marker_id": marked["bars"][3].id,
        }
    ]
    assert state["drills"] == [
        {"id": drill.id, "name": "verse", "source": "", "note": "M2 is now called verse"}
    ]
    assert state["end_ms"] == 4000


def test_studio_state_of_no_set_is_404(client):
    assert client.get("/studio/999/state").status_code == 404


JSON = {"Accept": "application/json"}


@pytest.fixture
def two_loops(conn, marked, stems):
    """A second loop, over bars 1 and 2, so there are two to merge."""
    bars = marked["bars"]
    second = loops.create(conn, group_id=stems, start=bars[0].id, end=bars[1].id, now=NOW)
    return [marked["loop"].id, second.id]


def studio_writes(group: int, bars: list[int], beat: int, loop_ids: list[int], drill: int):
    """Every write the studio makes: (method, path, form)."""
    return [
        ("post", f"/studio/{group}/markers", {"kind": "cue", "at_ms": 600}),
        ("patch", f"/markers/{bars[0]}", {"name": "intro"}),
        ("post", f"/studio/{group}/markers/nudge", {"id": [bars[2]], "by_ms": 10}),
        ("post", f"/studio/{group}/markers/kind", {"id": [bars[2]], "kind": "section"}),
        ("post", f"/studio/{group}/markers/delete", {"id": [beat]}),
        ("post", f"/studio/{group}/markers/clear", {"manual": "true"}),
        ("post", f"/studio/{group}/loops", {"start": bars[0], "end": bars[2]}),
        ("post", f"/studio/{group}/loops/span", {"start_ms": 1100, "end_ms": 1900}),
        ("post", f"/studio/{group}/loops/run", {"id": [bars[0], bars[1], bars[2]]}),
        ("post", f"/studio/{group}/loops/merge", {"id": loop_ids}),
        ("post", f"/studio/{group}/loops/delete", {"id": [loop_ids[0]]}),
        ("post", f"/groups/{group}/drills", {"name": "chorus"}),
        ("post", f"/drills/{drill}/name", {"name": "bridge"}),
        ("post", f"/drills/{drill}", {"source": "[M1..M2] * 2"}),
        ("post", f"/drills/{drill}/note/dismiss", {}),
        ("post", f"/drills/{drill}/delete", {}),
        ("post", f"/groups/{group}/drills/delete", {"id": [drill]}),
        ("post", f"/studio/{group}/console", {"script": "M2 += 10ms"}),
    ]


WRITE_NAMES = [
    "marker add", "marker edit", "nudge", "retype", "marker delete", "clear",
    "loop make", "loop span", "loop run", "loop merge", "loop delete",
    "drill make", "drill rename", "drill save", "note dismiss", "drill delete",
    "drills delete", "console",
]  # fmt: skip


@pytest.fixture
def writes(stems, drill, marked, two_loops, conn):
    bars = [bar.id for bar in marked["bars"]]
    beat = next(
        one.marker.id
        for one in markers.for_group(conn, group_id=stems)
        if one.marker.kind == "beat"
    )
    return studio_writes(stems, bars, beat, two_loops, drill.id)


def send(client, method: str, path: str, form: dict, **headers: str):
    return client.request(method, path, data=form, headers=headers, follow_redirects=False)


# scenario (tag as @openspec on archive): studio#answered-in-data
@pytest.mark.parametrize("which", range(len(WRITE_NAMES)), ids=WRITE_NAMES)
def test_studio_write_asked_for_data_answers_the_state_as_one_step(client, stems, writes, which):
    method, path, form = writes[which]
    before = client.get(f"/studio/{stems}/state").json()

    answer = send(client, method, path, form, **JSON)

    assert answer.status_code == 200, answer.text
    assert answer.headers["content-type"].startswith("application/json")
    assert answer.json() == client.get(f"/studio/{stems}/state").json() != before
    assert client.post("/undo", headers={"HX-Request": "true"}).status_code < 400
    assert client.get(f"/studio/{stems}/state").json() == before


@pytest.mark.parametrize("which", range(len(WRITE_NAMES)), ids=WRITE_NAMES)
def test_studio_write_not_asked_for_data_answers_as_before(client, writes, which):
    method, path, form = writes[which]

    answer = send(client, method, path, form, **{"HX-Request": "true"})

    assert not answer.headers.get("content-type", "").startswith("application/json")


def test_studio_write_refused_asked_for_data_says_why_in_data(client, stems, two_loops):
    answer = send(client, "post", f"/studio/{stems}/loops/merge", {"id": [two_loops[0]]}, **JSON)

    assert answer.status_code == 400
    assert answer.json()["detail"]


# scenario (tag as @openspec on archive): undo#undo-in-the-studio
def test_undo_asked_for_data_answers_no_content_and_no_reload(client, stems, marked):
    before = client.get(f"/studio/{stems}/state").json()
    send(client, "post", f"/studio/{stems}/loops/delete", {"id": [marked["loop"].id]}, **JSON)

    undone = client.post("/undo", headers=JSON, follow_redirects=False)
    assert (undone.status_code, undone.headers.get("HX-Refresh")) == (204, None)
    assert client.get(f"/studio/{stems}/state").json() == before

    redone = client.post("/redo", headers=JSON, follow_redirects=False)
    assert (redone.status_code, redone.headers.get("HX-Refresh")) == (204, None)
    assert client.get(f"/studio/{stems}/state").json() != before


# The studio in Lit, on request until the switch (group 6)


def test_studio_ui_lit_mounts_the_lit_studio_around_the_player(client, stems):
    page = client.get(f"/studio/{stems}?ui=lit").text

    assert f'<beemo-studio group="{stems}"' in page
    assert '<script type="module" src="/static/beemo/studio.js"></script>' in page
    assert 'class="player set"' not in page and "/static/mixer.js" not in page
    player = section(page, "<beemo-player", "</beemo-player>")
    assert player.count("<beemo-track ") == 2
    assert 'name="bass"' in player
    assert player.count("<audio controls") == 2  # what shows with the JavaScript off
    assert 'ratio="0.66"' in player and 'target-bpm="133"' in player
    assert 'speed-url="/exercises/' in player
    assert 'id="markers-list"' in page and 'id="loops-list"' in page


def test_studio_without_ui_lit_keeps_the_old_player(client, stems):
    page = client.get(f"/studio/{stems}").text

    assert "<beemo-studio" not in page and 'class="player set"' in page
