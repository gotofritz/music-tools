"""Today's card: the finder, the running card under it, and switching.

The finder narrows the live exercises by part of a name, by module, or both,
and lists nothing until asked. Picking starts an exercise; picking another
while one runs asks how the running one ends.
"""

import re
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from music_tools.db import repository as repo
from music_tools.db.connection import open_db
from music_tools.db.migrate import migrate
from music_tools.domain import media, session
from music_tools.web import deps
from music_tools.web.app import create_app
from music_tools.web.deps import get_now, get_rng
from tests.conftest import SteadyRandom

NOW = datetime(2026, 7, 5, 22, 47)
TODAY = date(2026, 7, 5)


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


@pytest.fixture
def client(db_path):
    app = create_app(db_path)
    app.dependency_overrides[get_now] = lambda: NOW
    app.dependency_overrides[get_rng] = lambda: SteadyRandom()
    return TestClient(app)


def hx(**headers: str) -> dict[str, str]:
    return {"HX-Request": "true", **headers}


@pytest.fixture
def slap(conn):
    return repo.create_module(conn, name="SLAP", log_group="TECHNIQUE")


@pytest.fixture
def songs(conn):
    return repo.create_module(conn, name="SONGS", log_group="REPERTOIRE")


@pytest.fixture
def le_freak(conn, songs):
    return repo.create_exercise(
        conn,
        module_id=songs.id,
        name="le freak",
        speed="66%",
        target_bpm=133.0,
        next_due=date(2026, 7, 1),
    )


@pytest.fixture
def freaky(conn, slap):
    return repo.create_exercise(
        conn, module_id=slap.id, name="Freaky thumbs", next_due=date(2026, 6, 1)
    )


@pytest.fixture
def espresso(conn, songs):
    return repo.create_exercise(
        conn, module_id=songs.id, name="espresso", next_due=date(2026, 7, 20)
    )


def found(html: str) -> list[str]:
    """The names the finder lists, top to bottom."""
    start = html.index('id="finder-list"')
    end = html.index("</ul>", start)
    return re.findall(r'class="pick"[^>]*>([^<]+)<', html[start:end])


def running(conn):
    return session.current_entry(conn, now=NOW)


def live(conn):
    """The running line, which the test has just started."""
    entry = running(conn)
    assert entry is not None
    return entry


def picked(client, exercise):
    return client.post(f"/exercises/{exercise.id}/start", headers=hx())


# --- the finder ----------------------------------------------------------------


def test_finder_is_on_today_with_a_box_and_a_menu_of_live_modules(
    client, conn, slap, songs
):
    gone = repo.create_module(conn, name="GONE", log_group="X")
    repo.update_module(conn, gone.id, archived_at=NOW)

    page = client.get("/").text
    finder = page[
        page.index('id="finder"') : page.index("</form>", page.index('id="finder"'))
    ]

    assert 'name="q"' in finder
    assert f'<option value="{slap.id}">SLAP</option>' in finder
    assert f'<option value="{songs.id}">SONGS</option>' in finder
    assert "GONE" not in finder
    assert ">START<" not in page


# @openspec today-page#empty-until-asked
@pytest.mark.parametrize("query", ["", "?q=fr", "?q=%20%20"])
def test_finder_lists_nothing_until_asked(client, le_freak, freaky, query):
    answer = client.get("/picker" + query, headers=hx())

    assert found(answer.text) == []


# @openspec today-page#typed
def test_finder_three_letters_search_every_module(client, le_freak, freaky, espresso):
    answer = client.get("/picker?q=FRE", headers=hx())

    assert found(answer.text) == ["Freaky thumbs", "le freak"]


# @openspec today-page#finder#module-chosen
def test_finder_a_module_lists_its_live_exercises_due_first(
    client, conn, songs, le_freak, espresso, freaky
):
    gone = repo.create_exercise(conn, module_id=songs.id, name="gone")
    repo.update_exercise(conn, gone.id, archived_at=NOW)

    answer = client.get(f"/picker?module={songs.id}", headers=hx())

    assert found(answer.text) == ["le freak", "espresso"]


# @openspec today-page#both
def test_finder_text_and_module_narrow_together(
    client, slap, le_freak, freaky, espresso
):
    answer = client.get(f"/picker?q=fre&module={slap.id}", headers=hx())

    assert found(answer.text) == ["Freaky thumbs"]


def test_finder_without_htmx_is_today_with_the_list_filled_in(client, le_freak):
    answer = client.get("/picker?q=freak", follow_redirects=False)

    assert answer.status_code == 303
    page = client.get(answer.headers["location"]).text
    assert found(page) == ["le freak"]
    assert 'value="freak"' in page


def test_finder_with_an_unknown_module_lists_nothing(client, le_freak):
    answer = client.get("/picker?module=404", headers=hx())

    assert found(answer.text) == []


# @openspec today-page#picked
def test_finder_a_pick_with_nothing_running_starts_it(client, conn, songs, le_freak):
    page = client.get(f"/?module={songs.id}").text
    assert f'hx-post="/exercises/{le_freak.id}/start"' in page

    answer = picked(client, le_freak)

    entry = running(conn)
    assert entry is not None
    assert (entry.exercise_id, entry.started_at) == (le_freak.id, NOW)
    assert 'id="finder"' in answer.text
    assert "stop-box" in answer.text


def test_today_card_is_at_reading_width():
    css = (Path(deps.__file__).parent / "static" / "app.css").read_text()

    assert "#now-playing)" not in css


def test_start_and_the_module_buttons_are_gone(client, songs):
    assert client.post("/entries", headers=hx()).status_code in (404, 405)
    assert client.get("/picker/songs", headers=hx()).status_code == 404
    assert "picker-module" not in client.get("/").text


# --- the running card ---------------------------------------------------------


@pytest.fixture
def roots(tmp_path, monkeypatch):
    root = tmp_path / "TUNES"
    root.mkdir()
    monkeypatch.setenv("MUSIC_TOOLS_MEDIA_ROOTS", str(root))
    return root


@pytest.fixture
def loop_wav(roots):
    from pydub import AudioSegment

    path = roots / "loop.wav"
    AudioSegment.silent(duration=1000).export(path, format="wav")
    return path


def test_running_card_is_under_the_finder_and_plays_nothing(
    client, conn, le_freak, loop_wav
):
    media.attach(
        conn,
        exercise_id=le_freak.id,
        kind="file",
        path=str(loop_wav),
        label="loop",
        now=NOW,
    )
    picked(client, le_freak)

    page = client.get("/").text
    card = page[page.index('id="now-playing"') :]

    assert card.index('id="finder"') < card.index('id="now-exercise"')
    assert ">loop<" in card
    assert "<audio" not in page
    assert "player" not in card
    assert "transport.js" not in page
    assert "mixer.js" not in page


# @openspec today-page#media-edited
def test_running_card_media_list_redraws_without_players(
    client, conn, le_freak, loop_wav
):
    picked(client, le_freak)

    answer = client.post(
        f"/exercises/{le_freak.id}/media",
        data={"value": str(loop_wav)},
        headers=hx(**{"HX-Target": "now-media-list"}),
    )

    assert 'id="now-media-list"' in answer.text
    assert "player" not in answer.text
    assert "hx-swap-oob" not in answer.text


# --- switching ---------------------------------------------------------------


def test_switch_rows_open_the_dialog_while_running(
    client, conn, songs, le_freak, espresso
):
    picked(client, le_freak)
    entry = live(conn)

    page = client.get(f"/?module={songs.id}").text

    assert f'data-switch="{espresso.id}"' in page
    assert f'href="/entries/{entry.id}/switch?exercise_id={espresso.id}"' in page
    dialog = page[
        page.index('id="switch-dialog"') : page.index(
            "</dialog>", page.index('id="switch-dialog"')
        )
    ]
    assert f'hx-post="/entries/{entry.id}/switch"' in dialog
    for algorithm in ("normal", "short", "long", "rotate", "hold"):
        assert f'name="algorithm" value="{algorithm}"' in dialog
    assert 'name="discard"' in dialog
    assert ">cancel<" in dialog


# @openspec today-page#switched-with-a-stop
def test_switching_with_a_stop_finishes_and_starts(client, conn, le_freak, espresso):
    picked(client, le_freak)
    first = live(conn)
    later = NOW + timedelta(minutes=5)
    client.app.dependency_overrides[get_now] = lambda: later

    answer = client.post(
        f"/entries/{first.id}/switch",
        data={"exercise_id": espresso.id, "algorithm": "long"},
        headers=hx(),
    )

    assert answer.status_code == 200
    closed = repo.get_entry(conn, first.id)
    assert closed is not None and closed.ended_at == later
    now_running = session.current_entry(conn, now=later)
    assert now_running is not None and now_running.exercise_id == espresso.id
    assert 'id="now-exercise"' in answer.text


# @openspec today-page#switched-with-discard
def test_switching_with_discard_drops_the_line(client, conn, le_freak, espresso):
    picked(client, le_freak)
    first = live(conn)

    client.post(
        f"/entries/{first.id}/switch",
        data={"exercise_id": espresso.id, "discard": "1"},
        headers=hx(),
    )

    entries = repo.entries_for_day(conn, first.day_id)
    assert [entry.exercise_id for entry in entries] == [espresso.id]


# @openspec today-page#switch-cancelled
def test_switch_cancel_is_a_button_that_posts_nothing(client, conn, le_freak, espresso):
    picked(client, le_freak)

    page = client.get("/").text
    dialog = page[page.index('id="switch-dialog"') :]
    cancel = re.search(
        r'<button type="button"[^>]*data-closes[^>]*>cancel</button>', dialog
    )

    assert cancel is not None
    assert live(conn).exercise_id == le_freak.id


def test_switch_without_htmx_is_a_page_with_the_same_form(
    client, conn, le_freak, espresso
):
    picked(client, le_freak)
    entry = live(conn)

    page = client.get(f"/entries/{entry.id}/switch?exercise_id={espresso.id}").text

    assert f'action="/entries/{entry.id}/switch"' in page
    assert f'name="exercise_id" value="{espresso.id}"' in page
    assert "espresso" in page


@pytest.mark.parametrize(
    ("entry", "data", "status"),
    [
        (404, {"exercise_id": "1"}, 404),
        (None, {"exercise_id": "404"}, 404),
        (None, {"exercise_id": "{espresso}", "algorithm": "sideways"}, 400),
    ],
)
def test_switch_refusals(client, conn, le_freak, espresso, entry, data, status):
    picked(client, le_freak)
    entry_id = entry or live(conn).id
    data = {key: value.format(espresso=espresso.id) for key, value in data.items()}

    answer = client.post(f"/entries/{entry_id}/switch", data=data, headers=hx())

    assert answer.status_code == status
    assert live(conn).exercise_id == le_freak.id


def test_switch_from_a_closed_line_is_a_conflict(client, conn, le_freak, espresso):
    picked(client, le_freak)
    entry = live(conn)
    client.post(f"/entries/{entry.id}/done", headers=hx())

    answer = client.post(
        f"/entries/{entry.id}/switch", data={"exercise_id": espresso.id}, headers=hx()
    )

    assert answer.status_code == 409


# @openspec today-page#cleared
def test_finder_is_cleared_by_a_start_and_by_a_switch(
    client, conn, songs, le_freak, espresso
):
    finder = {"q": "fre", "module": str(songs.id)}

    started = client.post(f"/exercises/{le_freak.id}/start", data=finder, headers=hx())
    switched = client.post(
        f"/entries/{live(conn).id}/switch",
        data={**finder, "exercise_id": espresso.id, "algorithm": "normal"},
        headers=hx(),
    )

    for answer in (started, switched):
        assert 'id="finder-q" name="q" value=""' in answer.text
        assert (
            " selected"
            not in answer.text[answer.text.index('id="finder-module"') :].split(
                "</select>"
            )[0]
        )
        assert found(answer.text) == []


def test_finder_is_kept_after_a_stop(client, conn, songs, le_freak):
    picked(client, le_freak)

    answer = client.post(
        f"/entries/{live(conn).id}/done",
        data={"q": "", "module": str(songs.id)},
        headers=hx(),
    )

    assert found(answer.text) == ["le freak"]


# --- sound files in the finder -------------------------------------------------


@pytest.fixture
def le_freak_wav(conn, le_freak, roots):
    from pydub import AudioSegment

    path = roots / "loop.wav"
    AudioSegment.silent(duration=1000).export(path, format="wav")
    source = media.attach(
        conn, exercise_id=le_freak.id, kind="file", path=str(path), now=NOW
    )
    return source.group_id


def finder_row(html: str, name: str) -> str:
    start = html.index('id="finder-list"')
    at = html.index(f">{name}<", start)
    return html[html.rindex("<li", start, at) : html.index("</li>", at)]


# @openspec today-page#in-the-finder
def test_finder_an_exercise_with_a_sound_file_links_to_its_studio(
    client, le_freak, espresso, le_freak_wav
):
    page = client.get(f"/picker?module={le_freak.module_id}", headers=hx()).text

    assert f'class="studio-mark" href="/studio/{le_freak_wav}"' in finder_row(
        page, "le freak"
    )
    assert "studio-mark" not in finder_row(page, "espresso")
    assert found(page) == ["le freak", "espresso"]


# @openspec today-page#mark-is-only-a-link
def test_finder_the_mark_is_outside_the_start_and_the_switch(
    client, conn, le_freak, espresso, le_freak_wav
):
    idle = finder_row(
        client.get(f"/picker?module={le_freak.module_id}", headers=hx()).text,
        "le freak",
    )
    picked(client, espresso)
    busy = finder_row(
        client.get(f"/picker?module={le_freak.module_id}", headers=hx()).text,
        "le freak",
    )

    for row in (idle, busy):
        mark = row.index("studio-mark")
        tag = row[row.rindex("<a", 0, mark) : row.index(">", mark)]
        assert "hx-" not in tag and "data-switch" not in tag
        assert row[:mark].count("<form") == row[:mark].count("</form>")
    assert client.get(f"/studio/{le_freak_wav}").status_code == 200
    assert live(conn).exercise_id == espresso.id


# --- done: the start that was never pressed -------------------------------------


EARLIER = NOW - timedelta(minutes=30)
STOPPED = NOW - timedelta(minutes=20)


@pytest.fixture
def logged_earlier(client, conn, le_freak):
    """Le freak played from half an hour ago until ten minutes after; now idle."""
    client.app.dependency_overrides[get_now] = lambda: EARLIER
    picked(client, le_freak)
    entry = live_at(conn, EARLIER)
    client.app.dependency_overrides[get_now] = lambda: STOPPED
    client.post(f"/entries/{entry.id}/done", headers=hx())
    client.app.dependency_overrides[get_now] = lambda: NOW
    return entry


def live_at(conn, when):
    entry = session.current_entry(conn, now=when)
    assert entry is not None
    return entry


# @openspec today-page#done-with-a-stop
def test_done_writes_the_forgotten_line_from_the_last_one_to_now(
    client, conn, logged_earlier, espresso
):
    answer = client.post(
        "/exercises/done",
        data={"exercise_id": espresso.id, "algorithm": "short"},
        headers=hx(),
    )

    assert answer.status_code == 200
    assert 'id="day-log"' in answer.text
    lines = repo.entries_for_day(conn, logged_earlier.day_id)
    assert [line.exercise_id for line in lines] == [
        logged_earlier.exercise_id,
        espresso.id,
    ]
    forgotten = lines[-1]
    assert forgotten.started_at == STOPPED + timedelta(microseconds=1)
    assert forgotten.ended_at == NOW
    scheduled = repo.get_exercise(conn, espresso.id)
    assert scheduled is not None and scheduled.next_due != date(2026, 7, 20)
    assert running(conn) is None


def test_done_offers_the_five_stops_and_cancel_in_a_dialog(
    client, conn, logged_earlier, espresso
):
    page = client.get(f"/?module={espresso.module_id}").text

    assert f'data-done="{espresso.id}"' in finder_row(page, "espresso")
    assert f'href="/exercises/{espresso.id}/done"' in finder_row(page, "espresso")
    dialog = page[
        page.index('id="done-dialog"') : page.index(
            "</dialog>", page.index('id="done-dialog"')
        )
    ]
    assert 'hx-post="/exercises/done"' in dialog
    for algorithm in ("normal", "short", "long", "rotate", "hold"):
        assert f'name="algorithm" value="{algorithm}"' in dialog


# @openspec today-page#done-cancelled
def test_done_cancel_is_a_button_that_posts_nothing(
    client, conn, logged_earlier, espresso
):
    page = client.get("/").text
    dialog = page[page.index('id="done-dialog"') :]
    cancel = re.search(
        r'<button type="button"[^>]*data-closes[^>]*>cancel</button>', dialog
    )

    assert cancel is not None
    assert len(repo.entries_for_day(conn, logged_earlier.day_id)) == 1


def test_done_without_htmx_is_a_page_with_the_same_form(
    client, conn, logged_earlier, espresso
):
    page = client.get(f"/exercises/{espresso.id}/done")

    assert page.status_code == 200
    assert 'action="/exercises/done"' in page.text
    assert f'name="exercise_id" value="{espresso.id}"' in page.text
    assert 'name="algorithm" value="hold"' in page.text
    assert '<a href="/">cancel</a>' in page.text


def test_done_for_an_unknown_exercise_is_not_found(client, logged_earlier):
    assert client.get("/exercises/999/done").status_code == 404
    answer = client.post("/exercises/done", data={"exercise_id": 999}, headers=hx())
    assert answer.status_code == 404


def test_done_without_an_exercise_is_refused(client, logged_earlier):
    answer = client.post("/exercises/done", data={}, headers=hx())
    assert answer.status_code == 400


# @openspec today-page#nothing-logged-yet
def test_done_is_not_offered_with_nothing_logged_today(client, conn, espresso):
    page = client.get(f"/?module={espresso.module_id}").text

    assert "data-done" not in page
    assert 'id="done-dialog"' not in page


# @openspec today-page#something-running
def test_done_is_not_offered_while_something_runs(
    client, conn, logged_earlier, le_freak, espresso
):
    picked(client, le_freak)

    page = client.get(f"/?module={espresso.module_id}").text
    listed = client.get(f"/picker?module={espresso.module_id}", headers=hx()).text

    assert "data-done" not in page and "data-done" not in listed
    assert 'id="done-dialog"' not in page
    assert f'data-switch="{espresso.id}"' in page


def test_done_is_offered_in_the_finder_list_too(client, logged_earlier, espresso):
    listed = client.get(f"/picker?module={espresso.module_id}", headers=hx()).text

    assert f'data-done="{espresso.id}"' in listed


def test_done_is_offered_straight_after_a_stop(client, conn, le_freak, espresso):
    """The stop's own redraw has the same clock as the stop, and must offer it."""
    client.app.dependency_overrides[get_now] = lambda: EARLIER
    picked(client, le_freak)
    entry = live_at(conn, EARLIER)
    client.app.dependency_overrides[get_now] = lambda: STOPPED

    answer = client.post(
        f"/entries/{entry.id}/done",
        data={"module": str(espresso.module_id)},
        headers=hx(),
    )

    assert f'data-done="{espresso.id}"' in answer.text
    assert 'id="done-dialog"' in answer.text
