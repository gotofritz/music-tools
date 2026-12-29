"""Loops in the studio: the list, and the writes behind it."""

import pytest

from music_tools.domain import loops, markers
from tests.conftest import DRILL_NOW as NOW

pytestmark = pytest.mark.usefixtures("cache_home")

HTMX = {"HX-Request": "true"}


def section(page: str, start: str, end: str) -> str:
    return page[page.index(start) :].split(end)[0]


@pytest.fixture
def bars(conn, stems):
    """Bars M1 to M6, half a second apart from 0.5 s: their ids, M1 first."""
    markers.add_many(
        conn, group_id=stems, taps=[("bar", 500 * at) for at in range(1, 7)], now=NOW
    )
    return [named.marker.id for named in markers.for_group(conn, group_id=stems)]


def names(conn, group_id) -> list[str]:
    return [one.name for one in loops.for_group(conn, group_id=group_id)]


def loops_list(page: str) -> str:
    return section(page, 'id="loops-list"', "</fieldset>")


# The list


# @openspec studio#loops-listed
def test_the_loops_list_shows_each_loop_with_its_times(client, conn, stems, bars):
    made = loops.create(conn, group_id=stems, start=bars[1], end=bars[4], now=NOW)

    listing = loops_list(client.get(f"/studio/{stems}").text)
    row = section(listing, f'data-id="{made.id}"', "</li>")

    assert "M2 – M5" in row
    assert "1.000" in row and "2.500" in row
    assert 'data-start-ms="1000"' in row and 'data-end-ms="2500"' in row
    assert 'class="merge-loops"' in listing and 'class="delete-loops"' in listing
    assert "<table" not in listing
    assert "/static/loops.js" in client.get(f"/studio/{stems}").text


# @openspec studio#no-loops-yet
# @openspec studio#placeholders
def test_each_empty_list_says_how_to_start_one(client, stems):
    page = client.get(f"/studio/{stems}").text

    assert "No loops yet" in loops_list(page)
    assert "coming" not in page
    assert "No markers yet" in section(page, 'id="markers-list"', "</fieldset>")
    assert "No drills for this one yet" in section(page, 'id="drill-menu"', "</ul>")


def test_the_list_follows_marker_writes(client, stems):
    listing = loops_list(client.get(f"/studio/{stems}").text)
    tag = section(listing, "", ">")

    assert f'hx-get="/studio/{stems}/loops"' in tag
    assert 'hx-trigger="markers-changed from:document"' in tag
    answer = client.get(f"/studio/{stems}/loops", headers=HTMX)
    assert answer.text.count('id="loops-list"') == 1


# Writes


# @openspec studio#looped-with-the-tool
# @openspec studio#saved
def test_a_loop_is_made_between_two_markers(client, conn, stems, bars):
    page = client.get(f"/studio/{stems}").text
    transport = section(page, 'class="transport"', "</fieldset>")
    assert 'class="save-loop"' in transport and "disabled" in transport
    assert f'data-loops-url="/studio/{stems}/loops"' in transport

    answer = client.post(
        f"/studio/{stems}/loops",
        data={"start": str(bars[1]), "end": str(bars[3])},
        headers=HTMX,
    )
    ends = client.post(
        f"/studio/{stems}/loops", data={"start": "START", "end": "END"}, headers=HTMX
    )

    assert answer.status_code == ends.status_code == 200
    assert "M2 – M4" in loops_list(answer.text)
    assert names(conn, stems) == ["START – END", "M2 – M4"]


def test_a_loop_with_an_end_off_the_markers_is_refused(client, conn, stems, bars):
    blank = client.post(
        f"/studio/{stems}/loops", data={"start": str(bars[1]), "end": ""}, headers=HTMX
    )
    nonsense = client.post(
        f"/studio/{stems}/loops", data={"start": "x", "end": "END"}, headers=HTMX
    )
    backwards = client.post(
        f"/studio/{stems}/loops",
        data={"start": str(bars[3]), "end": str(bars[1])},
        headers=HTMX,
    )

    assert (blank.status_code, nonsense.status_code, backwards.status_code) == (
        400,
        400,
        400,
    )
    assert "two markers" in blank.text
    assert names(conn, stems) == []
    assert client.post("/studio/404/loops", data={"start": "START"}).status_code == 404


# @openspec studio#freeform-saved
def test_a_freeform_span_is_saved_with_off_beats_at_its_ends(client, conn, stems, bars):
    answer = client.post(
        f"/studio/{stems}/loops/span",
        data={"start_ms": "1200", "end_ms": "1730"},
        headers=HTMX,
    )

    assert answer.status_code == 200
    assert "O1 – O2" in answer.text
    assert names(conn, stems) == ["O1 – O2"]
    # the off beats are markers: the list comes along, out of band
    assert answer.text.count('id="loops-list"') == 1
    assert '<div id="markers-list" class="markers-list" data-group' in answer.text
    assert 'hx-swap-oob="true"' in section(answer.text, 'id="markers-list"', ">")
    refused = client.post(
        f"/studio/{stems}/loops/span",
        data={"start_ms": "1730", "end_ms": "1200"},
        headers=HTMX,
    )
    assert refused.status_code == 400
    page = client.get(f"/studio/{stems}").text
    transport = section(page, 'class="transport"', "</fieldset>")
    assert f'data-span-url="/studio/{stems}/loops/span"' in transport


# @openspec studio#created-from-the-markers-list
def test_loops_are_made_from_the_selected_markers(client, conn, stems, bars):
    page = client.get(f"/studio/{stems}").text
    tools = section(page, 'class="markers-toolbar"', "</form>")
    assert 'class="create-loops"' in tools
    assert 'class="create-loops"' not in section(
        page, 'id="markers-list"', "</fieldset>"
    )
    assert f'data-loops-url="/studio/{stems}/loops/run"' in tools

    answer = client.post(
        f"/studio/{stems}/loops/run", data={"id": bars[:3]}, headers=HTMX
    )

    assert answer.status_code == 200
    assert answer.text.lstrip().startswith('<div id="loops-list"')
    assert 'id="markers-list"' not in answer.text
    assert names(conn, stems) == ["M1 – M2", "M2 – M3"]


# @openspec studio#from-start-in-the-list
def test_start_and_end_are_picked_for_loops_like_markers(client, conn, stems, bars):
    page = client.get(f"/studio/{stems}").text
    assert 'class="marker-end" data-end="start"' in page
    assert 'class="marker-end" data-end="end"' in page

    answer = client.post(
        f"/studio/{stems}/loops/run",
        data={"id": [bars[1]], "start": "true"},
        headers=HTMX,
    )

    assert answer.status_code == 200
    assert names(conn, stems) == ["START – M2"]


# @openspec studio#merged-in-the-list
def test_selected_loops_are_merged(client, conn, stems, bars):
    one = loops.create(conn, group_id=stems, start=bars[0], end=bars[1], now=NOW)
    two = loops.create(conn, group_id=stems, start=bars[2], end=bars[3], now=NOW)

    answer = client.post(
        f"/studio/{stems}/loops/merge", data={"id": [one.id, two.id]}, headers=HTMX
    )

    assert answer.status_code == 200
    assert "M1 – M4" in answer.text and "M1 – M2" not in answer.text
    assert names(conn, stems) == ["M1 – M4"]


# @openspec studio#deleted-in-the-list
def test_selected_loops_are_deleted(client, conn, stems, bars):
    one = loops.create(conn, group_id=stems, start=bars[0], end=bars[1], now=NOW)
    two = loops.create(conn, group_id=stems, start=bars[2], end=bars[3], now=NOW)

    answer = client.post(
        f"/studio/{stems}/loops/delete", data={"id": [one.id, two.id]}, headers=HTMX
    )

    assert answer.status_code == 200
    assert "No loops yet" in answer.text
    assert names(conn, stems) == []
    client.post("/undo", headers=HTMX)
    assert len(names(conn, stems)) == 2


def test_loops_of_another_set_are_a_404(client, conn, stems, bars):
    one = loops.create(conn, group_id=stems, start=bars[0], end=bars[1], now=NOW)

    answer = client.post("/studio/404/loops/delete", data={"id": [one.id]})

    assert answer.status_code == 404
    assert client.post(f"/studio/{stems}/loops/merge", data={}).status_code == 400
