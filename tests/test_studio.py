"""The studio: a track set's player, its drills and the editor, on one page."""

from datetime import datetime

import pytest

from music_tools.db import repository as repo
from music_tools.domain import drills, media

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
    source = media.attach(
        conn, exercise_id=exercise.id, kind="file", path=str(path), now=NOW
    )
    assert source.group_id is not None
    return source


# The page


# @openspec studio#layout
def test_the_studio_has_the_player_render_lists_and_editor_in_order(
    client, stems, drill
):
    page = client.get(f"/studio/{stems}").text

    parts = ['class="player set"', 'class="marker-tools"', 'class="tracks"']
    parts += ['id="drill-render"']
    parts += ['class="studio-lists"']
    parts += ["<summary>drills</summary>", "<legend>markers</legend>"]
    parts += ["<legend>loops</legend>", 'id="studio-editor"']
    at = [page.index(part) for part in parts]
    assert at == sorted(at)
    lists = section(page, 'class="studio-lists"', 'id="studio-editor"')
    assert 'class="studio-pair"' in lists  # markers and loops, side by side
    assert "<h1>le freak" in page
    assert (
        section(page, 'class="tracks"', 'id="drill-render"').count('class="track"') == 2
    )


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


# @openspec studio#drills-hidden
def test_the_drills_list_is_a_toggle_folded_on_load(client, stems, drill):
    page = client.get(f"/studio/{stems}").text
    lists = section(page, 'class="studio-lists"', 'id="studio-editor"')

    assert '<details class="studio-drills">' in lists
    assert lists.index("verse") > lists.index("<summary>drills</summary>")
    assert lists.index("verse") < lists.index('class="studio-pair"')


# @openspec studio#placeholders
def test_the_loops_list_is_a_placeholder(client, stems):
    page = client.get(f"/studio/{stems}").text
    lists = section(page, 'class="studio-lists"', 'id="studio-editor"')

    assert "<legend>loops</legend>" in lists
    assert lists.count("coming") == 1
    assert 'id="markers-list"' in lists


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
    conn.execute(
        "UPDATE exercise SET target_bpm = NULL WHERE id = ?", (lone.exercise_id,)
    )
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


def test_the_drills_list_links_each_drill_and_offers_a_new_one(client, stems, drill):
    page = client.get(f"/studio/{stems}").text
    lists = section(page, 'class="studio-lists"', 'id="studio-editor"')

    assert f'href="/studio/{stems}?drill={drill.id}"' in lists
    assert ">verse</a>" in lists
    assert f'action="/groups/{stems}/drills"' in lists
    assert 'name="name"' in section(
        lists, f'action="/groups/{stems}/drills"', "</form>"
    )
    assert 'name="marker_path"' not in lists


# @openspec studio#none-open
def test_with_no_drill_open_the_editor_says_what_to_do(client, stems, drill):
    page = client.get(f"/studio/{stems}").text
    editor = section(page, 'id="studio-editor"', "</section>")

    assert "Pick a drill or make one" in editor
    assert "<textarea" not in editor


# @openspec studio#opened-in-place
def test_a_drill_opens_in_the_editor_in_place(client, conn, stems, drill):
    drills.save(conn, drill_id=drill.id, source="[BAR1] * 2", now=LATER)
    page = client.get(f"/studio/{stems}").text
    link = section(page, f'href="/studio/{stems}?drill={drill.id}"', ">")

    fragment = client.get(
        f"/studio/{stems}?drill={drill.id}",
        headers={"HX-Request": "true", "HX-Target": "studio-editor"},
    ).text

    assert 'hx-target="#studio-editor"' in link
    assert 'hx-push-url="true"' in link
    assert "<html" not in fragment
    assert fragment.count('id="studio-editor"') == 1
    assert "[BAR1] * 2</textarea>" in fragment
    # the render slot follows the drill, out of band
    oob = '<section id="drill-render" class="drill-render" hx-swap-oob="true">'
    assert oob in fragment
    assert f'href="/drills/{drill.id}/audio"' in fragment


def test_the_whole_studio_with_a_drill_open(client, conn, stems, drill):
    page = client.get(f"/studio/{stems}?drill={drill.id}").text

    assert page.count('id="studio-editor"') == 1
    assert page.count('id="drill-render"') == 1
    assert 'data-check-url="/drills/' in page
    assert f'href="/drills/{drill.id}/audio"' in page
    assert "/static/drill_editor.js" in page


# @openspec studio#new-drill-in-the-studio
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


# @openspec studio#renamed-from-the-heading
def test_the_drill_is_renamed_from_its_heading(client, conn, stems, drill):
    page = client.get(f"/studio/{stems}?drill={drill.id}").text
    editor = section(page, 'id="studio-editor"', "</section>")
    heading = section(editor, '<h2 id="drill-heading"', "</h2>")

    assert 'class="cell-text"' in heading  # text until it is clicked
    assert f'hx-post="/drills/{drill.id}/name"' in heading
    assert editor.count('name="name"') == 1  # no second box for the name

    answer = client.post(
        f"/drills/{drill.id}/name",
        data={"name": "chorus"},
        headers={"HX-Request": "true", "HX-Target": "drill-heading"},
    )

    assert answer.status_code == 200
    assert answer.text.count('id="drill-heading"') == 1
    assert "chorus" in section(answer.text, 'id="drill-heading"', "</h2>")
    assert 'id="drill-list" hx-swap-oob="true"' in answer.text
    assert ">chorus</a>" in section(answer.text, 'id="drill-list"', "</ul>")
    assert 'id="drill-render" class="drill-render" hx-swap-oob="true"' in answer.text
    assert "render chorus" in answer.text
    assert 'id="studio-editor"' not in answer.text  # the script is left alone
    assert drills.get(conn, drill.id).name == "chorus"


def test_a_rename_without_htmx_goes_back_to_the_studio(client, conn, stems, drill):
    answer = client.post(
        f"/drills/{drill.id}/name", data={"name": "chorus"}, follow_redirects=False
    )

    assert answer.status_code == 303
    assert answer.headers["location"] == f"/studio/{stems}?drill={drill.id}"


def test_a_blank_name_from_the_heading_is_refused(client, conn, stems, drill):
    answer = client.post(
        f"/drills/{drill.id}/name", data={"name": " "}, headers={"HX-Request": "true"}
    )

    assert answer.status_code == 400
    assert drills.get(conn, drill.id).name == "verse"


# Zoom


# @openspec studio#zoom-controls
def test_the_timeline_offers_zoom_buttons_with_their_keys(client, stems):
    page = client.get(f"/studio/{stems}").text
    controls = section(page, 'class="player-controls"', 'class="tracks"')
    timeline = section(controls, 'class="zoom"', "</fieldset>")

    assert "<legend>timeline</legend>" in timeline
    for kind, keys in [("out", "-"), ("in", "+ ="), ("fit", "0")]:
        button = section(timeline, f'class="zoom-{kind}"', "</button>")
        assert f'aria-keyshortcuts="{keys}"' in button
        assert "title=" in button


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
