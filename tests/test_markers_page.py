"""Markers in the studio: the tools, the list, and the writes behind them."""

import re

import pytest

from music_tools.db import repository as repo
from music_tools.domain import markers
from tests.conftest import DRILL_NOW as NOW

pytestmark = pytest.mark.usefixtures("cache_home")

HTMX = {"HX-Request": "true"}


def section(page: str, start: str, end: str) -> str:
    return page[page.index(start) :].split(end)[0]


def add(conn, group, kind, at_ms):
    return markers.add(conn, group_id=group, kind=kind, at_ms=at_ms, now=NOW)


def listed(conn, group) -> list[tuple[str, str, int]]:
    return [
        (named.name, named.marker.kind, named.marker.at_ms)
        for named in markers.for_group(conn, group_id=group)
    ]


def row(page: str, marker_id: int) -> str:
    listing = page[page.index('id="markers-list"') :]
    return section(listing, f'data-id="{marker_id}"', "</tr>")


# The page


# @openspec studio#tools
def test_the_tools_are_offered_with_their_keys(client, stems):
    page = client.get(f"/studio/{stems}").text
    tools = section(page, 'class="marker-tools"', "</fieldset>")

    for tool, key, tip in [
        ("playhead", "Escape", "playhead (ESC)"),
        ("section", "s", "section (S)"),
        ("phrase", "p", "phrase (P)"),
        ("bar", "m", "bar (M)"),
        ("beat", "b", "beat (B)"),
        ("offbeat", "o", "off beat (O)"),
        ("cue", "c", "cue (C)"),
        ("loop", "l", "loop (L)"),
    ]:
        button = section(tools, f'data-tool="{tool}"', "</button>")
        assert f'aria-keyshortcuts="{key}"' in button
        assert f'title="{tip}"' in button
        shown = button[button.index(">") + 1 :].strip()
        assert shown.startswith("<svg") if tool == "playhead" else shown == key.upper()
    assert tools.count('aria-pressed="true"') == 1
    assert 'aria-pressed="true"' in section(tools, 'data-tool="playhead"', ">")
    assert 'name="tap_delay"' in tools


# @openspec studio#keys-declared
def test_the_studio_declares_its_keys(client, stems):
    page = client.get(f"/studio/{stems}").text

    assert 'aria-keyshortcuts="Space Enter"' in page
    assert 'aria-keyshortcuts="m"' in page
    assert 'aria-keyshortcuts="c"' in page


# @openspec studio#listed
def test_the_list_shows_each_marker_by_name_and_time(client, conn, stems):
    bar = add(conn, stems, "bar", 62350)

    page = client.get(f"/studio/{stems}").text
    line = row(page, bar.id)

    assert 'value="M1"' in line
    time = section(line, 'name="time"', ">")
    assert 'type="number"' in section(line, "<input", 'name="time"')
    assert 'value="62.350"' in time
    assert 'step="0.01"' in time
    assert f'hx-patch="/markers/{bar.id}"' in line


# @openspec studio#jump-to-a-marker
def test_a_row_carries_its_time_for_the_playhead(client, conn, stems):
    bar = add(conn, stems, "bar", 2500)

    line = row(client.get(f"/studio/{stems}").text, bar.id)

    assert 'data-at-ms="2500"' in line
    assert 'title="double-click to move the playhead here"' in line


def test_an_empty_list_says_how_to_start(client, stems):
    page = client.get(f"/studio/{stems}").text

    assert "No markers yet" in section(page, 'id="markers-list"', "</fieldset>")


# @openspec studio#drawn
def test_each_marker_is_on_the_page_for_the_canvas(client, conn, stems):
    bar = add(conn, stems, "bar", 1000)
    markers.rename(conn, marker_id=bar.id, name="intro", now=NOW)

    line = row(client.get(f"/studio/{stems}").text, bar.id)

    assert 'data-at-ms="1000"' in line
    assert 'data-kind="bar"' in line
    assert 'data-name="intro"' in line


# @openspec studio#not-yet-saved
@pytest.mark.parametrize("how_many", [0, 1])
def test_the_list_has_a_row_to_fill_in_before_a_save(client, conn, stems, how_many):
    if how_many:
        add(conn, stems, "bar", 0)

    page = client.get(f"/studio/{stems}").text
    box = section(page, 'id="markers-list"', "</fieldset>")
    blank = section(box, '<template id="marker-pending">', "</template>")

    assert "<tbody>" in box
    assert 'class="marker-row pending"' in blank
    assert "not saved yet" in blank


# Adding


# @openspec studio#placed
def test_a_click_places_the_tools_marker(client, conn, stems):
    response = client.post(
        f"/studio/{stems}/markers",
        data={"kind": "bar", "at_ms": "2500"},
        headers=HTMX,
    )

    assert response.status_code == 200
    assert listed(conn, stems) == [("M1", "bar", 2500)]
    assert response.text.count('id="markers-list"') == 1
    assert 'value="2.500"' in response.text
    assert "<html" not in response.text


# @openspec studio#a-batch
def test_a_batch_of_taps_is_one_undo_step(client, conn, stems):
    client.post(
        f"/studio/{stems}/markers",
        data={"kind": ["beat"] * 4, "at_ms": ["500", "1000", "1500", "2000"]},
        headers=HTMX,
    )

    assert [name for name, _, _ in listed(conn, stems)] == ["B1", "B2", "B3", "B4"]
    client.post("/undo", headers=HTMX)
    assert listed(conn, stems) == []


# @openspec studio#a-tap-on-a-marker
def test_a_tap_on_a_bar_leaves_it(client, conn, stems):
    add(conn, stems, "bar", 1000)

    client.post(f"/studio/{stems}/markers", data={"kind": "beat", "at_ms": "1020"}, headers=HTMX)

    assert listed(conn, stems) == [("M1", "bar", 1000)]


@pytest.mark.parametrize(
    "data",
    [
        {"kind": "bar", "at_ms": "-5"},
        {"kind": "downbeat", "at_ms": "5"},
        {"kind": ["bar", "beat"], "at_ms": "5"},
    ],
)
def test_a_bad_tap_is_refused(client, conn, stems, data):
    response = client.post(f"/studio/{stems}/markers", data=data, headers=HTMX)

    assert response.status_code == 400
    assert response.headers["HX-Retarget"] == "#problem"
    assert listed(conn, stems) == []


def test_markers_for_no_set_are_a_404(client, conn):
    response = client.post("/studio/404/markers", data={"kind": "bar", "at_ms": "0"})

    assert response.status_code == 404


# Editing in place


@pytest.fixture
def phrase(conn, stems):
    for at, kind in enumerate(["bar", "beat", "beat", "beat"]):
        add(conn, stems, kind, at * 500)
    return add(conn, stems, "phrase", 2000)


# @openspec studio#renamed-in-place
def test_a_name_box_renames_the_marker(client, conn, stems, phrase):
    response = client.patch(f"/markers/{phrase.id}", data={"name": "chorus"}, headers=HTMX)

    assert response.status_code == 200
    assert listed(conn, stems)[-1][0] == "chorus"
    assert 'value="chorus"' in row(response.text, phrase.id)
    assert "<html" not in response.text


def test_a_name_box_given_its_own_counted_name_clears_the_custom_one(client, conn, stems, phrase):
    markers.rename(conn, marker_id=phrase.id, name="chorus", now=NOW)

    client.patch(f"/markers/{phrase.id}", data={"name": "m2"}, headers=HTMX)

    assert listed(conn, stems)[-1][0] == "P1"


# @openspec studio#retimed-in-place
@pytest.mark.parametrize("time", ["1:05.5", "65.5", "1:05.500", " 65.500 "])
def test_a_time_box_moves_the_marker(client, conn, stems, phrase, time):
    client.patch(f"/markers/{phrase.id}", data={"time": time}, headers=HTMX)

    assert listed(conn, stems)[-1][2] == 65500


# @openspec studio#dragged
def test_a_drag_moves_the_marker_and_onto_another_is_refused(client, conn, stems, phrase):
    moved = client.patch(f"/markers/{phrase.id}", data={"at_ms": "3200"}, headers=HTMX)
    refused = client.patch(f"/markers/{phrase.id}", data={"at_ms": "20"}, headers=HTMX)

    assert moved.status_code == 200
    assert refused.status_code == 400
    assert "M1 is already there" in refused.text
    assert listed(conn, stems)[-1][2] == 3200


# @openspec studio#edit-refused
@pytest.mark.parametrize(
    "data",
    [{"name": "END"}, {"time": "0:00.010"}, {"time": "soon"}, {"time": ""}, {}],
)
def test_a_refused_edit_says_why_and_changes_nothing(client, conn, stems, phrase, data):
    before = listed(conn, stems)

    response = client.patch(f"/markers/{phrase.id}", data=data, headers=HTMX)

    assert response.status_code == 400
    assert response.text.strip()
    assert listed(conn, stems) == before


def test_editing_no_marker_is_a_404(client, conn):
    assert client.patch("/markers/404", data={"name": "x"}).status_code == 404


# Several at once


# @openspec studio#nudged
def test_selected_markers_are_nudged_together(client, conn, stems, phrase):
    first, second = markers.for_group(conn, group_id=stems)[:2]

    response = client.post(
        f"/studio/{stems}/markers/nudge",
        data={"id": [first.marker.id, second.marker.id], "by_ms": "10"},
        headers=HTMX,
    )

    assert response.status_code == 200
    assert [at for _, _, at in listed(conn, stems)][:2] == [10, 510]
    client.post("/undo", headers=HTMX)
    assert [at for _, _, at in listed(conn, stems)][:2] == [0, 500]


# @openspec studio#deleted-together
def test_selected_markers_are_deleted_together(client, conn, stems, phrase):
    three = [named.marker.id for named in markers.for_group(conn, group_id=stems)[1:4]]

    response = client.post(f"/studio/{stems}/markers/delete", data={"id": three}, headers=HTMX)

    assert response.status_code == 200
    assert [name for name, _, _ in listed(conn, stems)] == ["M1", "P1"]
    client.post("/undo", headers=HTMX)
    assert len(listed(conn, stems)) == 5


def test_a_nudge_onto_another_marker_is_refused(client, conn, stems, phrase):
    first = markers.for_group(conn, group_id=stems)[0].marker

    response = client.post(
        f"/studio/{stems}/markers/nudge",
        data={"id": [first.id], "by_ms": "480"},
        headers=HTMX,
    )

    assert response.status_code == 400
    still = repo.get_marker(conn, first.id)
    assert still is not None and still.at_ms == 0


def test_another_sets_markers_are_refused(client, conn, stems, phrase):
    response = client.post(f"/studio/{stems}/markers/delete", data={"id": ["999"]}, headers=HTMX)

    assert response.status_code == 400
    assert len(listed(conn, stems)) == 5


# Detecting and clearing


def toolbar(page: str) -> str:
    form = page[page.index('class="markers-toolbar"') :]
    return form[: form.index("</form>")]


# @openspec studio#detect-form
def test_the_detect_form_sits_in_the_toolbar_over_the_markers_list(client, conn, stems, detector):
    page = client.get(f"/studio/{stems}").text

    form = toolbar(page)
    assert page.index('class="markers-toolbar"') < page.index('id="markers-list"')
    assert f'data-detect-url="/studio/{stems}/markers/detect"' in form
    for box in (
        'name="with_beats" value="true">',
        'name="offbeats" value="true">',
        'name="phrases" value="true">',
        'name="phrase_every" value="4"',
    ):
        assert box in form
    assert 'class="detect-bars" disabled' in form
    assert 'name="bars"' not in form and "lay-grid" not in form


# @openspec studio#no-detector
def test_without_the_detector_detect_bars_names_make_beat_this(
    client, conn, stems, monkeypatch, tmp_path
):
    monkeypatch.setenv("MUSIC_TOOLS_BEAT_THIS", str(tmp_path / "nowhere"))

    form = toolbar(client.get(f"/studio/{stems}").text)

    button = section(form, 'class="detect-bars"', "</button>")
    assert "data-missing" in button and "make beat-this" in button


# @openspec studio#detected-from-the-list
def test_detect_bars_answers_with_the_markers_list(client, conn, stems, detector):
    response = client.post(
        f"/studio/{stems}/markers/detect",
        data={"start": "true", "end": "true"},
        headers=HTMX,
    )

    assert response.status_code == 200
    assert response.text.lstrip().startswith('<div id="markers-list"')
    assert response.text.count('data-laid="true"') == 2
    assert [at for _, _, at in listed(conn, stems)] == [1000, 3000]


def test_detect_bars_lays_beats_off_beats_and_phrases_when_ticked(client, conn, stems, detector):
    data = {"start": "true", "end": "true", "offbeats": "true", "phrase_every": "2"}

    client.post(f"/studio/{stems}/markers/detect", data=data, headers=HTMX)
    alone = {kind for _, kind, _ in listed(conn, stems)}
    client.post(
        f"/studio/{stems}/markers/detect",
        data=data | {"with_beats": "true", "phrases": "true"},
        headers=HTMX,
    )

    assert alone == {"bar"}
    kinds = [kind for _, kind, _ in listed(conn, stems)]
    assert kinds.count("phrase") == 1 and kinds.count("beat") == 4 and "offbeat" in kinds


def test_detect_bars_between_a_marker_and_end(client, conn, stems, detector):
    mark = add(conn, stems, "beat", 2000)

    client.post(
        f"/studio/{stems}/markers/detect",
        data={"id": [str(mark.id)], "end": "true"},
        headers=HTMX,
    )

    assert [at for _, _, at in listed(conn, stems)] == [2000, 3000]


# @openspec studio#refused
def test_detect_bars_refused_leaves_the_list_and_says_why(client, conn, stems, detector):
    add(conn, stems, "bar", 500)
    detector.fail()

    failed = client.post(
        f"/studio/{stems}/markers/detect", data={"start": "true", "end": "true"}, headers=HTMX
    )
    one = client.post(f"/studio/{stems}/markers/detect", data={"start": "true"}, headers=HTMX)

    assert failed.status_code == 400 and "cannot decode the file" in failed.text
    assert one.status_code == 400 and "two markers" in one.text
    assert listed(conn, stems) == [("M1", "bar", 500)]


def test_detect_bars_without_the_detector_is_503(client, conn, stems, monkeypatch, tmp_path):
    monkeypatch.setenv("MUSIC_TOOLS_BEAT_THIS", str(tmp_path / "nowhere"))

    response = client.post(
        f"/studio/{stems}/markers/detect", data={"start": "true", "end": "true"}, headers=HTMX
    )

    assert response.status_code == 503
    assert "make beat-this" in response.text


# @openspec studio#boxes-follow-the-set
def test_the_clear_boxes_follow_what_the_set_has(client, conn, stems):
    add(conn, stems, "bar", 500)

    page = client.get(f"/studio/{stems}").text
    form = toolbar(page)
    listing = section(page, 'id="markers-list"', "</table>")

    assert f'data-clear-url="/studio/{stems}/markers/clear"' in form
    assert 'name="manual" value="true">' in form
    assert 'name="automatic" value="true" checked>' in form
    assert 'class="clear-markers" disabled' in form
    assert "data-laid" not in listing  # so markers.js greys out the automatic box


# @openspec studio#cleared-from-the-list
def test_clear_markers_answers_with_the_markers_list(client, conn, stems, detector):
    add(conn, stems, "bar", 500)
    client.post(
        f"/studio/{stems}/markers/detect", data={"start": "true", "end": "true"}, headers=HTMX
    )

    response = client.post(
        f"/studio/{stems}/markers/clear", data={"automatic": "true"}, headers=HTMX
    )

    assert response.status_code == 200
    assert "data-laid" not in response.text
    assert listed(conn, stems) == [("M1", "bar", 500)]


def test_clear_markers_with_nothing_of_that_kind_says_why(client, conn, stems):
    response = client.post(
        f"/studio/{stems}/markers/clear", data={"automatic": "true"}, headers=HTMX
    )

    assert response.status_code == 400
    assert "no automatic markers" in response.text


# @openspec studio#start-and-end-listed
def test_the_list_starts_with_start_and_ends_with_end(client, conn, stems):
    add(conn, stems, "bar", 500)

    page = client.get(f"/studio/{stems}").text
    listing = section(page, 'id="markers-list"', "</table>")

    rows = re.findall(r'<tr class="([^"]*)"[^>]*data-at-ms="(\d+)"', listing)
    assert rows[0] == ("marker-end", "0") and rows[-1] == ("marker-end", "4000")
    assert "START" in listing and "END" in listing
    assert listing.index("START") < listing.index('data-kind="bar"') < listing.index(">END<")

    answer = client.post(
        f"/studio/{stems}/markers", data={"kind": "beat", "at_ms": "900"}, headers=HTMX
    )
    assert answer.text.count('class="marker-end"') == 2


# Row tools, toolbar tools


# @openspec studio#row-tools
def test_each_row_starts_with_a_play_icon_and_shows_its_kind_in_a_pulldown(client, conn, stems):
    bar = add(conn, stems, "bar", 1000)

    page = client.get(f"/studio/{stems}").text
    found = row(page, bar.id)

    assert found.index('class="seek"') < found.index('name="name"')
    kind = section(found, "<select", "</select>")
    assert f'hx-post="/studio/{stems}/markers/kind"' in kind
    assert f'"id": {bar.id}' in kind
    for value in ("section", "phrase", "bar", "beat", "offbeat", "cue"):
        assert f'value="{value}"' in kind
    assert '<option value="bar" selected>' in kind


# @openspec studio#kind-changed-in-the-list
def test_the_kind_pulldown_changes_the_kind(client, conn, stems):
    bar = add(conn, stems, "bar", 1000)

    answer = client.post(
        f"/studio/{stems}/markers/kind",
        data={"id": [bar.id], "kind": "beat"},
        headers=HTMX,
    )

    assert answer.status_code == 200
    assert answer.text.lstrip().startswith('<div id="markers-list"')
    assert listed(conn, stems) == [("B1", "beat", 1000)]


def test_a_refused_kind_says_why(client, conn, stems):
    bar = add(conn, stems, "bar", 1000)

    answer = client.post(
        f"/studio/{stems}/markers/kind",
        data={"id": [bar.id], "kind": "chorus"},
        headers=HTMX,
    )

    assert answer.status_code == 400
    assert listed(conn, stems) == [("M1", "bar", 1000)]


# @openspec studio#toolbar-tools
def test_the_toolbar_has_change_type_delete_and_a_filter(client, conn, stems):
    add(conn, stems, "bar", 1000)

    page = client.get(f"/studio/{stems}").text
    tools = section(page, 'class="markers-toolbar"', "</form>")

    assert 'class="change-kind" hidden' in tools
    assert f'data-kind-url="/studio/{stems}/markers/kind"' in tools
    assert 'class="delete-markers" disabled' in tools
    for kind in ("section", "phrase", "bar", "beat", "offbeat", "cue"):
        assert f'name="show" value="{kind}" checked' in tools
        assert f'<option value="{kind}"' in tools


# @openspec studio#hiding-cues
def test_a_cue_row_is_marked_as_a_cue_so_its_box_hides_it(client, conn, stems):
    from pathlib import Path

    from music_tools.web import deps

    cue = add(conn, stems, "cue", 1000)
    off = add(conn, stems, "offbeat", 2000)

    page = client.get(f"/studio/{stems}").text

    assert f'class="marker-row marker-cue" data-id="{cue.id}"' in page
    assert f'class="marker-row marker-offbeat" data-id="{off.id}"' in page
    tools = section(page, 'class="markers-toolbar"', "</form>")
    assert 'name="show" value="cue" checked> cue' in tools
    css = (Path(deps.__file__).parent / "static" / "app.css").read_text()
    assert ".markers-list.hide-cue .marker-cue" in css
