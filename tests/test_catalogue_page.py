"""The catalogue page: modules, a module's exercises, and the card of one.

Three columns, the choice in the address. A click is an `hx-get` of the
columns to its right, so the routes answer HTMX with those columns only, and a
plain request with the whole page.
"""

import re
from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient

from beemo.db import repository as repo
from beemo.db.connection import open_db
from beemo.db.migrate import migrate
from beemo.domain import catalogue, media, session
from beemo.domain.scheduling import Algorithm
from beemo.web.app import create_app
from beemo.web.deps import get_now, get_rng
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


def ids(html: str) -> list[str]:
    return re.findall(r'(?<![\w-])id="([^"]+)"', html)


def unique_ids(html: str) -> bool:
    found = ids(html)
    twice = {each for each in found if found.count(each) > 1}
    assert not twice, twice
    return True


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
        practiced_count=8,
        last_practiced=date(2026, 6, 28),
        next_due=date(2026, 7, 1),
    )


@pytest.fixture
def espresso(conn, songs):
    return repo.create_exercise(
        conn,
        module_id=songs.id,
        name="espresso",
        speed="80%",
        practiced_count=2,
        next_due=date(2026, 7, 20),
    )


def stored(conn, exercise_id: int):
    exercise = repo.get_exercise(conn, exercise_id)
    assert exercise is not None
    return exercise


def names_in(html: str, column: str) -> list[str]:
    """The names listed in one column, top to bottom."""
    start = html.index(f'id="{column}"')
    end = html.find("</section>", start)
    return re.findall(r'class="item-name">([^<]+)<', html[start:end])


# --- the columns -------------------------------------------------------------


# @openspec catalogue#three-columns#module-chosen
def test_catalogue_module_chosen_fills_the_second_column(client, slap, songs, le_freak, espresso):
    answer = client.get(
        f"/catalogue?module={songs.id}", headers=hx(**{"HX-Target": "exercises-column"})
    )

    assert answer.status_code == 200
    assert "<html" not in answer.text
    assert names_in(answer.text, "exercises-column") == ["le freak", "espresso"]
    assert 'id="card-column"' in answer.text
    assert 'hx-swap-oob="true"' in answer.text
    assert 'id="modules-column"' not in answer.text
    assert unique_ids(answer.text)


# @openspec catalogue#three-columns#exercise-chosen
def test_catalogue_exercise_chosen_fills_the_card(client, songs, le_freak):
    answer = client.get(
        f"/catalogue?module={songs.id}&exercise={le_freak.id}",
        headers=hx(**{"HX-Target": "card-column"}),
    )

    assert answer.status_code == 200
    assert 'id="card-column"' in answer.text
    assert 'value="le freak"' in answer.text
    assert 'id="exercises-column"' not in answer.text


# @openspec catalogue#three-columns#opened-from-the-address
def test_catalogue_opened_from_the_address_shows_all_three(client, slap, songs, le_freak):
    page = client.get(f"/catalogue?module={songs.id}&exercise={le_freak.id}").text

    assert "<html" in page
    assert names_in(page, "modules-column") == ["SLAP", "SONGS"]
    assert names_in(page, "exercises-column") == ["le freak"]
    assert 'value="le freak"' in page
    assert unique_ids(page)


def test_catalogue_with_nothing_chosen_lists_the_modules_only(client, slap, songs):
    page = client.get("/catalogue").text

    assert names_in(page, "modules-column") == ["SLAP", "SONGS"]
    assert names_in(page, "exercises-column") == []


# @openspec catalogue#three-columns#unknown-choice
@pytest.mark.parametrize("query", ["module=999", "module={songs}&exercise=999"])
def test_catalogue_unknown_choice_is_not_found(client, songs, slap, query):
    answer = client.get("/catalogue?" + query.format(songs=songs.id))

    assert answer.status_code == 404


def test_catalogue_an_exercise_of_another_module_is_not_found(client, slap, songs, le_freak):
    answer = client.get(f"/catalogue?module={slap.id}&exercise={le_freak.id}")

    assert answer.status_code == 404


def test_catalogue_nav_links_today_and_the_catalogue_only(client, songs):
    page = client.get("/").text

    assert 'href="/catalogue"' in page
    assert "/modules/" not in page


# --- the exercises column ----------------------------------------------------


# @openspec catalogue#due-first
def test_catalogue_exercises_are_due_first_without_the_archived(
    client, conn, songs, le_freak, espresso
):
    gone = repo.create_exercise(conn, module_id=songs.id, name="gone", next_due=date(2026, 6, 1))
    repo.update_exercise(conn, gone.id, archived_at=NOW)

    page = client.get(f"/catalogue?module={songs.id}").text

    assert names_in(page, "exercises-column") == ["le freak", "espresso"]
    assert re.search(
        r'class="item overdue"[^>]*>\s*<a[^>]*>\s*<span class="item-name">le freak',
        page,
    )


# @openspec catalogue#no-target
def test_catalogue_an_exercise_with_no_target_is_flagged(client, songs, le_freak, espresso):
    page = client.get(f"/catalogue?module={songs.id}").text
    column = page[page.index('id="exercises-column"') :]

    assert "80%" in column
    assert column.count("no target") == 1
    assert "87.8 BPM" in column  # le freak: 66% of 133


# --- adding from a column ----------------------------------------------------


# @openspec catalogue#module-added
def test_catalogue_a_module_added_is_last_in_the_column(client, slap, songs):
    answer = client.post(
        "/catalogue/modules",
        data={"name": "Theory", "log_group": "THEORY"},
        headers=hx(),
    )

    assert answer.status_code == 200
    assert names_in(answer.text, "modules-column") == ["SLAP", "SONGS", "Theory"]


def test_catalogue_adding_a_module_without_htmx_opens_it(client, conn):
    answer = client.post(
        "/catalogue/modules",
        data={"name": "Theory", "log_group": "THEORY"},
        follow_redirects=False,
    )

    module = repo.find_module(conn, "Theory")
    assert module is not None
    assert answer.headers["location"] == f"/catalogue?module={module.id}"


# @openspec catalogue#exercise-added
def test_catalogue_an_exercise_added_is_due_today_with_its_card_open(client, conn, songs, le_freak):
    answer = client.post(
        "/catalogue/exercises",
        data={"module_id": songs.id, "name": "september"},
        headers=hx(),
    )

    added = repo.find_exercises(conn, "september", module_id=songs.id)[0]
    assert added.next_due == TODAY
    assert "september" in names_in(answer.text, "exercises-column")
    assert 'value="september"' in answer.text
    assert answer.headers["HX-Push-Url"] == (f"/catalogue?module={songs.id}&exercise={added.id}")
    assert unique_ids(answer.text)


def test_catalogue_adding_an_exercise_without_htmx_opens_its_card(client, conn, songs):
    answer = client.post(
        "/catalogue/exercises",
        data={"module_id": songs.id, "name": "september"},
        follow_redirects=False,
    )

    assert answer.status_code == 303
    assert "&exercise=" in answer.headers["location"]


# @openspec catalogue#add-from-a-column#name-taken
@pytest.mark.parametrize(
    ("path", "data"),
    [
        ("/catalogue/modules", {"name": "songs", "log_group": "X"}),
        ("/catalogue/exercises", {"module_id": "{songs}", "name": "LE FREAK"}),
    ],
)
def test_catalogue_a_name_in_use_adds_nothing_and_says_why(
    client, conn, songs, le_freak, path, data
):
    data = {key: value.format(songs=songs.id) for key, value in data.items()}

    answer = client.post(path, data=data, headers=hx())

    assert answer.status_code == 409
    assert answer.headers["HX-Retarget"] == "#problem"
    assert "already" in answer.text
    assert len(repo.list_modules(conn)) == 1
    assert len(repo.exercises_due(conn, module_id=songs.id)) == 1


# --- the exercise card -------------------------------------------------------


def done(client, exercise, **fields):
    """Done on the card: the whole form, as the browser sends it."""
    form = {
        "name": exercise.name,
        "speed": exercise.speed or "",
        "target_bpm": str(exercise.target_bpm or ""),
        "style": exercise.style or "",
        "notes": exercise.notes or "",
        "next_due": exercise.next_due.isoformat() if exercise.next_due else "",
        "practiced_count": str(exercise.practiced_count),
        **fields,
    }
    return client.post(
        f"/exercises/{exercise.id}",
        data=form,
        headers=hx(**{"HX-Target": "card-column"}),
    )


# @openspec catalogue#saved-on-done
def test_catalogue_done_saves_the_whole_card(client, conn, songs, le_freak):
    answer = done(
        client,
        le_freak,
        name="Le Freak",
        style="disco",
        notes="watch the ghost notes",
        practiced_count="9",
    )

    saved = stored(conn, le_freak.id)
    assert (saved.name, saved.style, saved.notes, saved.practiced_count) == (
        "Le Freak",
        "disco",
        "watch the ghost notes",
        9,
    )
    assert 'id="card-column"' in answer.text
    assert names_in(answer.text, "exercises-column") == ["Le Freak"]
    assert unique_ids(answer.text)


# @openspec catalogue#card-cancelled
def test_catalogue_cancel_draws_the_card_from_what_is_stored(client, songs, le_freak):
    page = client.get(
        f"/catalogue?module={songs.id}&exercise={le_freak.id}",
        headers=hx(**{"HX-Target": "card-column"}),
    ).text

    cancel = re.search(r'<a href="([^"]+)"\s+hx-get="\1"\s+hx-target="#card-column"', page)
    assert cancel is not None
    assert f"exercise={le_freak.id}" in cancel.group(1)
    assert 'value="le freak"' in page


# @openspec catalogue#speed-changed
def test_catalogue_a_speed_is_stored_as_typed_and_shown_resolved(client, conn, songs, le_freak):
    answer = done(client, le_freak, speed="72%")

    assert stored(conn, le_freak.id).speed == "72%"
    assert "95.8 BPM" in answer.text[answer.text.index('id="card-tempo"') :]


# @openspec catalogue#while-typing
def test_catalogue_a_half_typed_speed_previews_as_a_question_mark(client, le_freak):
    answer = client.get(f"/exercises/{le_freak.id}/tempo", params={"speed": "8"})
    half = client.get(f"/exercises/{le_freak.id}/tempo", params={"speed": "+"})

    assert answer.status_code == 200
    assert ">?<" in half.text


# @openspec catalogue#bad-value
@pytest.mark.parametrize(
    ("field", "value"),
    [("target_bpm", "fast"), ("next_due", "tomorrow"), ("practiced_count", "-1")],
)
def test_catalogue_a_bad_value_stores_nothing_on_the_card(
    client, conn, songs, le_freak, field, value
):
    answer = done(client, le_freak, **{"name": "renamed", field: value})

    assert answer.status_code == 400
    assert answer.headers["HX-Retarget"] == "#problem"
    assert repo.get_exercise(conn, le_freak.id) == le_freak


# @openspec catalogue#exercise-card#name-taken
def test_catalogue_a_name_in_use_is_refused_on_the_card(client, conn, songs, le_freak, espresso):
    answer = done(client, le_freak, name="Espresso", style="disco")

    assert answer.status_code == 409
    assert repo.get_exercise(conn, le_freak.id) == le_freak


# @openspec catalogue#order-follows
def test_catalogue_a_new_due_date_reorders_the_list(client, songs, le_freak, espresso):
    answer = done(client, le_freak, next_due="2026-08-01")

    assert names_in(answer.text, "exercises-column") == ["espresso", "le freak"]


def test_catalogue_done_without_htmx_goes_back_to_the_card(client, songs, le_freak):
    answer = client.post(
        f"/exercises/{le_freak.id}",
        data={"style": "funk"},
        headers={
            "referer": f"http://testserver/catalogue?module={songs.id}&exercise={le_freak.id}"
        },
        follow_redirects=False,
    )

    assert answer.headers["location"] == (f"/catalogue?module={songs.id}&exercise={le_freak.id}")


# --- the module card ---------------------------------------------------------


# @openspec catalogue#module-card#edited
def test_catalogue_done_on_the_module_card_brings_the_list_back(
    client, conn, slap, songs, le_freak
):
    answer = client.post(
        f"/catalogue/modules/{songs.id}",
        data={"name": "REPERTOIRE", "log_group": "SONGS", "position": "0"},
        headers=hx(),
    )

    assert answer.status_code == 200
    assert names_in(answer.text, "exercises-column") == ["le freak"]
    assert names_in(answer.text, "modules-column") == ["REPERTOIRE", "SLAP"]
    module = repo.get_module(conn, songs.id)
    assert module is not None
    assert module.slug == "repertoire"
    assert unique_ids(answer.text)


def test_catalogue_the_pencil_opens_the_module_card_in_the_second_column(client, songs, le_freak):
    answer = client.get(
        f"/catalogue?module={songs.id}&edit=1",
        headers=hx(**{"HX-Target": "exercises-column"}),
    )

    column = answer.text[: answer.text.index('id="card-column"')]
    assert 'name="log_group"' in column
    assert ">done<" in column
    assert ">cancel<" in column
    assert "le freak" not in column


# @openspec catalogue#module-card#cancelled
def test_catalogue_cancel_on_the_module_card_brings_the_list_back_unsaved(
    client, conn, songs, le_freak
):
    card = client.get(f"/catalogue?module={songs.id}&edit=1").text
    cancel = re.search(r'<a href="([^"]+)"\s+hx-get="\1"\s+hx-target="#exercises-column"', card)
    assert cancel is not None

    answer = client.get(cancel.group(1), headers=hx(**{"HX-Target": "exercises-column"}))

    assert names_in(answer.text, "exercises-column") == ["le freak"]
    assert repo.get_module(conn, songs.id) == songs


# @openspec catalogue#module-card#name-taken
def test_catalogue_a_taken_name_on_the_module_card_saves_nothing(client, conn, slap, songs):
    answer = client.post(
        f"/catalogue/modules/{songs.id}",
        data={"name": "slap", "log_group": "OTHER", "position": "9"},
        headers=hx(),
    )

    assert answer.status_code == 409
    assert answer.headers["HX-Retarget"] == "#problem"
    assert repo.get_module(conn, songs.id) == songs


def test_catalogue_the_module_card_without_htmx_redirects_to_the_module(client, songs):
    answer = client.post(
        f"/catalogue/modules/{songs.id}",
        data={"name": "SONGS", "log_group": "X", "position": "1"},
        follow_redirects=False,
    )

    assert answer.headers["location"] == f"/catalogue?module={songs.id}"


# --- moving an exercise ------------------------------------------------------


@pytest.fixture
def roots(tmp_path, monkeypatch):
    root = tmp_path / "TUNES"
    root.mkdir()
    monkeypatch.setenv("BEEMO_MEDIA_ROOTS", str(root))
    return root


@pytest.fixture
def loop_wav(roots):
    from pydub import AudioSegment

    path = roots / "loop.wav"
    AudioSegment.silent(duration=1000).export(path, format="wav")
    return path


def test_catalogue_an_exercise_is_draggable_onto_a_module(client, slap, songs, le_freak):
    page = client.get(f"/catalogue?module={songs.id}").text

    assert f'draggable="true" data-exercise-id="{le_freak.id}"' in page
    assert f'data-module-id="{slap.id}"' in page


# @openspec catalogue#dragged
def test_catalogue_a_dropped_exercise_leaves_the_column_with_its_schedule(
    client, conn, slap, songs, le_freak, loop_wav
):
    media.attach(conn, exercise_id=le_freak.id, kind="file", path=str(loop_wav), now=NOW)

    answer = client.post(
        f"/catalogue/exercises/{le_freak.id}/move",
        data={"module_id": slap.id},
        headers=hx(),
    )

    assert answer.status_code == 200
    assert names_in(answer.text, "exercises-column") == []
    assert 'id="modules-column"' in answer.text
    assert unique_ids(answer.text)
    moved = stored(conn, le_freak.id)
    assert (moved.module_id, moved.next_due, moved.practiced_count) == (
        slap.id,
        le_freak.next_due,
        le_freak.practiced_count,
    )
    assert media.exercise_media(conn, exercise_id=le_freak.id)


# @openspec catalogue#chosen-on-the-card
def test_catalogue_the_card_offers_every_other_live_module(client, conn, slap, songs, le_freak):
    gone = repo.create_module(conn, name="GONE", log_group="X")
    repo.update_module(conn, gone.id, archived_at=NOW)

    card = client.get(f"/catalogue?module={songs.id}&exercise={le_freak.id}").text
    move = card[card.index(f'/catalogue/exercises/{le_freak.id}/move"') :]
    move = move[: move.index("</form>")]

    assert f'<option value="{slap.id}">SLAP</option>' in move
    assert f'value="{songs.id}"' not in move
    assert f'value="{gone.id}"' not in move


# @openspec catalogue#move-an-exercise#refused
def test_catalogue_a_move_onto_a_taken_name_moves_nothing(client, conn, slap, songs, le_freak):
    repo.create_exercise(conn, module_id=slap.id, name="le freak")

    answer = client.post(
        f"/catalogue/exercises/{le_freak.id}/move",
        data={"module_id": slap.id},
        headers=hx(),
    )

    assert answer.status_code == 409
    assert answer.headers["HX-Retarget"] == "#problem"
    assert stored(conn, le_freak.id).module_id == songs.id


def test_catalogue_a_move_without_htmx_goes_back_to_the_module(client, slap, songs, le_freak):
    answer = client.post(
        f"/catalogue/exercises/{le_freak.id}/move",
        data={"module_id": slap.id},
        follow_redirects=False,
    )

    assert answer.headers["location"] == f"/catalogue?module={songs.id}"


# --- media on the card -------------------------------------------------------


# @openspec catalogue#media-on-the-card#listed
def test_catalogue_the_card_lists_media_without_playing_them(
    client, conn, songs, le_freak, loop_wav
):
    media.attach(
        conn,
        exercise_id=le_freak.id,
        kind="file",
        path=str(loop_wav),
        label="the loop",
        now=NOW,
    )

    card = client.get(
        f"/catalogue?module={songs.id}&exercise={le_freak.id}",
        headers=hx(**{"HX-Target": "card-column"}),
    ).text

    assert f'id="row-media-{le_freak.id}"' in card
    assert ">the loop<" in card
    assert "<audio" not in card
    assert "mixer" not in card


# @openspec catalogue#media-on-the-card#added
def test_catalogue_media_added_on_the_card_redraw_its_list(client, conn, songs, le_freak, loop_wav):
    answer = client.post(
        f"/exercises/{le_freak.id}/media",
        data={"value": str(loop_wav)},
        headers=hx(**{"HX-Target": f"row-media-{le_freak.id}"}),
    )

    assert answer.text.startswith('<div class="row-media"') or 'class="row-media"' in answer.text
    assert media.exercise_media(conn, exercise_id=le_freak.id)[0].sources[0].path == str(loop_wav)


# @openspec catalogue#media-on-the-card#removed
def test_catalogue_media_removed_on_the_card_leave_the_file(
    client, conn, songs, le_freak, loop_wav
):
    source = media.attach(conn, exercise_id=le_freak.id, kind="file", path=str(loop_wav), now=NOW)

    answer = client.post(
        f"/media/{source.id}/delete",
        headers=hx(**{"HX-Target": f"row-media-{le_freak.id}"}),
    )

    assert answer.status_code == 200
    assert media.exercise_media(conn, exercise_id=le_freak.id) == []
    assert loop_wav.exists()


# @openspec catalogue#studio
def test_catalogue_the_card_links_a_track_set_to_its_studio(
    client, conn, songs, le_freak, espresso, loop_wav
):
    source = media.attach(conn, exercise_id=le_freak.id, kind="file", path=str(loop_wav), now=NOW)

    card = client.get(f"/catalogue?module={songs.id}&exercise={le_freak.id}").text
    bare = client.get(f"/catalogue?module={songs.id}&exercise={espresso.id}").text

    assert f'class="studio" href="/studio/{source.group_id}"' in card
    assert 'class="studio"' not in bare  # le freak's ♪ in the column is not the card


# --- archive and restore -----------------------------------------------------


# @openspec catalogue#exercise-archived
def test_catalogue_an_archived_exercise_leaves_the_column_and_keeps_its_log(
    client, conn, songs, le_freak
):
    started = session.start_exercise(conn, exercise_id=le_freak.id, now=NOW, rng=SteadyRandom())
    session.finish_entry(
        conn,
        entry_id=started.entry.id,
        algorithm=Algorithm.NORMAL,
        now=NOW,
        rng=SteadyRandom(),
    )

    answer = client.post(f"/catalogue/exercises/{le_freak.id}/archive", headers=hx())

    assert answer.headers["HX-Redirect"] == f"/catalogue?module={songs.id}"
    assert stored(conn, le_freak.id).archived_at is not None
    assert repo.count_entries_for_exercise(conn, le_freak.id) == 1
    page = client.get(f"/catalogue?module={songs.id}").text
    assert names_in(page, "exercises-column") == []


def test_catalogue_archive_asks_first(client, songs, le_freak):
    card = client.get(f"/catalogue?module={songs.id}&exercise={le_freak.id}").text

    archive = card[card.index(f"/catalogue/exercises/{le_freak.id}/archive") :]
    assert "hx-confirm=" in archive[: archive.index("</form>")]


# @openspec catalogue#module-archived
def test_catalogue_an_archived_module_takes_its_exercises_with_it(
    client, conn, slap, songs, le_freak
):
    answer = client.post(f"/catalogue/modules/{songs.id}/archive", headers=hx())

    assert answer.headers["HX-Redirect"] == "/catalogue"
    page = client.get("/catalogue").text
    assert names_in(page, "modules-column") == ["SLAP"]
    assert repo.exercises_due(conn) == []


# @openspec catalogue#shown-and-restored
def test_catalogue_the_filter_shows_the_archived_and_restore_brings_them_back(
    client, conn, songs, le_freak, espresso
):
    client.post(f"/catalogue/exercises/{le_freak.id}/archive")

    hidden = client.get(f"/catalogue?module={songs.id}").text
    shown = client.get(f"/catalogue?module={songs.id}&archived=1").text

    assert names_in(hidden, "exercises-column") == ["espresso"]
    assert names_in(shown, "exercises-column") == ["le freak", "espresso"]
    assert 'class="item archived"' in shown
    assert f"/catalogue/exercises/{le_freak.id}/restore" in shown

    client.post(f"/catalogue/exercises/{le_freak.id}/restore")

    back = stored(conn, le_freak.id)
    assert back.archived_at is None
    assert (back.next_due, back.practiced_count) == (le_freak.next_due, 8)


def test_catalogue_an_archived_module_is_shown_and_restored(client, conn, songs, le_freak):
    client.post(f"/catalogue/modules/{songs.id}/archive")

    shown = client.get("/catalogue?archived=1").text
    assert f"/catalogue/modules/{songs.id}/restore" in shown

    answer = client.post(f"/catalogue/modules/{songs.id}/restore", follow_redirects=False)

    assert answer.headers["location"] == f"/catalogue?module={songs.id}"
    assert [row.id for row in repo.exercises_due(conn)] == [le_freak.id]


# @openspec catalogue#restore-refused
def test_catalogue_restoring_over_a_live_name_changes_nothing(client, conn, songs, le_freak):
    client.post(f"/catalogue/exercises/{le_freak.id}/archive")
    repo.create_exercise(conn, module_id=songs.id, name="le freak")

    answer = client.post(f"/catalogue/exercises/{le_freak.id}/restore", headers=hx())

    assert answer.status_code == 409
    assert stored(conn, le_freak.id).archived_at is not None


# --- delete ------------------------------------------------------------------


# @openspec catalogue#exercise-deleted
def test_catalogue_a_deleted_exercise_takes_its_media_and_leaves_the_file(
    client, conn, songs, le_freak, loop_wav
):
    media.attach(conn, exercise_id=le_freak.id, kind="file", path=str(loop_wav), now=NOW)

    answer = client.post(f"/catalogue/exercises/{le_freak.id}/delete", headers=hx())

    assert answer.headers["HX-Redirect"] == f"/catalogue?module={songs.id}"
    assert repo.get_exercise(conn, le_freak.id) is None
    assert conn.execute("SELECT count(*) FROM media_source").fetchone()[0] == 0
    assert loop_wav.exists()


# @openspec catalogue#module-deleted
def test_catalogue_a_deleted_module_takes_its_exercises_after_naming_them(
    client, conn, songs, le_freak, espresso
):
    card = client.get(f"/catalogue?module={songs.id}&edit=1").text
    assert "and its 2 exercises?" in card

    answer = client.post(f"/catalogue/modules/{songs.id}/delete", data={"force": "1"}, headers=hx())

    assert answer.headers["HX-Redirect"] == "/catalogue"
    assert repo.get_module(conn, songs.id) is None
    assert repo.get_exercise(conn, le_freak.id) is None


# @openspec catalogue#in-the-log
@pytest.mark.parametrize("path", ["exercises/{exercise}", "modules/{module}"])
def test_catalogue_nothing_in_the_log_is_deleted(client, conn, songs, le_freak, path):
    session.start_exercise(conn, exercise_id=le_freak.id, now=NOW, rng=SteadyRandom())

    answer = client.post(
        "/catalogue/" + path.format(exercise=le_freak.id, module=songs.id) + "/delete",
        data={"force": "1"},
        headers=hx(),
    )

    assert answer.status_code == 409
    assert "day log" in answer.text
    assert repo.get_exercise(conn, le_freak.id) is not None


# @openspec catalogue#no-delete-on-the-card
def test_catalogue_a_card_in_the_log_offers_archive_but_no_delete(
    client, conn, songs, le_freak, espresso
):
    exercise_card = f"/catalogue?module={songs.id}&exercise={{}}"
    module_card = f"/catalogue?module={songs.id}&edit=1"
    exercise_delete = "/catalogue/exercises/{}/delete"
    module_delete = f"/catalogue/modules/{songs.id}/delete"

    assert exercise_delete.format(le_freak.id) in client.get(exercise_card.format(le_freak.id)).text
    assert module_delete in client.get(module_card).text

    session.start_exercise(conn, exercise_id=le_freak.id, now=NOW, rng=SteadyRandom())
    catalogue.archive_exercise(conn, le_freak.id, now=NOW)
    conn.commit()

    practised = client.get(exercise_card.format(le_freak.id) + "&archived=1").text
    assert exercise_delete.format(le_freak.id) not in practised
    assert f"/catalogue/exercises/{le_freak.id}/restore" in practised
    module = client.get(module_card).text
    assert module_delete not in module
    assert f"/catalogue/modules/{songs.id}/archive" in module
    never = client.get(exercise_card.format(espresso.id)).text
    assert exercise_delete.format(espresso.id) in never
    assert f"/catalogue/exercises/{espresso.id}/archive" in never


def test_catalogue_the_preview_fills_its_slot_rather_than_replacing_it(client, songs, le_freak):
    """The form swaps outerHTML, and `hx-swap` is inherited.

    Without its own, the first preview would replace the slot and the second
    find none.
    """
    card = client.get(f"/catalogue?module={songs.id}&exercise={le_freak.id}").text

    previews = re.findall(r'hx-target="#card-tempo"( hx-swap="innerHTML")?', card)
    assert previews == [' hx-swap="innerHTML"'] * 2


# --- sound files in the exercises column --------------------------------------


def mark(group_id: int | None) -> str:
    return f'class="studio-mark" href="/studio/{group_id}"'


def row_of(html: str, name: str) -> str:
    """One exercise's row in the second column."""
    column = html[html.index('id="exercises-column"') :]
    start = column.rindex("<li", 0, column.index(f'<span class="item-name">{name}<'))
    return column[start : column.index("</li>", start)]


# @openspec catalogue#with-a-sound-file
def test_catalogue_an_exercise_with_a_sound_file_links_to_its_studio(
    client, conn, songs, le_freak, loop_wav
):
    source = media.attach(conn, exercise_id=le_freak.id, kind="file", path=str(loop_wav), now=NOW)

    page = client.get(f"/catalogue?module={songs.id}").text

    assert mark(source.group_id) in row_of(page, "le freak")


# @openspec catalogue#without-a-sound-file
def test_catalogue_an_exercise_with_no_sound_file_has_no_mark(
    client, conn, songs, le_freak, espresso
):
    page = client.get(f"/catalogue?module={songs.id}").text

    assert "studio-mark" not in row_of(page, "le freak")
    assert "studio-mark" not in row_of(page, "espresso")


# @openspec catalogue#two-track-sets
def test_catalogue_with_two_sets_the_mark_and_the_card_open_the_same_studio(
    client, conn, songs, le_freak, loop_wav
):
    first = media.attach(conn, exercise_id=le_freak.id, kind="file", path=str(loop_wav), now=NOW)
    other = loop_wav.with_name("other.wav")
    other.write_bytes(loop_wav.read_bytes())
    media.attach(conn, exercise_id=le_freak.id, kind="file", path=str(other), now=NOW)

    page = client.get(f"/catalogue?module={songs.id}&exercise={le_freak.id}").text

    assert mark(first.group_id) in row_of(page, "le freak")
    assert f'class="studio" href="/studio/{first.group_id}"' in page


# --- search ----------------------------------------------------------------------


def results(html: str) -> list[str]:
    """The names the catalogue's search lists, top to bottom."""
    start = html.index('id="catalogue-search-list"')
    end = html.index("</ul>", start)
    return re.findall(r'class="result-name">([^<]+)<', html[start:end])


@pytest.fixture
def freaky(conn, slap):
    return repo.create_exercise(
        conn, module_id=slap.id, name="Freaky thumbs", next_due=date(2026, 6, 1)
    )


def test_catalogue_has_a_search_box_above_the_columns(client):
    page = client.get("/catalogue").text

    box = page.index('id="catalogue-q"')
    assert box < page.index('class="miller"')
    assert 'hx-get="/catalogue/search"' in page
    assert results(page) == []


# @openspec catalogue#searched
def test_search_lists_matches_from_every_module_with_their_modules(
    client, le_freak, espresso, freaky
):
    answer = client.get("/catalogue/search?q=FREAK", headers=hx())

    assert answer.status_code == 200
    assert results(answer.text) == ["Freaky thumbs", "le freak"]  # due first
    assert "SLAP" in answer.text and "SONGS" in answer.text
    assert "espresso" not in answer.text


# @openspec catalogue#too-short
def test_search_lists_nothing_under_three_characters(client, le_freak, freaky):
    answer = client.get("/catalogue/search?q=fr", headers=hx())

    assert results(answer.text) == []


# @openspec catalogue#archived-left-out
def test_search_leaves_archived_exercises_out(client, conn, le_freak, freaky):
    catalogue.archive_exercise(conn, le_freak.id, now=NOW)

    answer = client.get("/catalogue/search?q=freak", headers=hx())

    assert results(answer.text) == ["Freaky thumbs"]


# @openspec catalogue#result-picked
def test_a_result_opens_its_module_and_card_and_leaves_the_box_empty(client, songs, le_freak):
    listed = client.get("/catalogue/search?q=freak", headers=hx()).text
    link = f"/catalogue?module={songs.id}&amp;exercise={le_freak.id}"
    assert f'href="{link}"' in listed

    page = client.get(f"/catalogue?module={songs.id}&exercise={le_freak.id}").text

    assert 'id="card-column"' in page and "le freak" in page
    assert re.search(r'id="catalogue-q"[^>]*value=""', page)
    assert results(page) == []


def test_search_without_htmx_is_the_page_with_the_list_filled(client, le_freak, freaky):
    answer = client.get("/catalogue/search?q=freak", follow_redirects=False)
    assert answer.status_code == 303
    assert answer.headers["location"] == "/catalogue?q=freak"

    page = client.get("/catalogue?q=freak").text

    assert results(page) == ["Freaky thumbs", "le freak"]
    assert re.search(r'id="catalogue-q"[^>]*value="freak"', page)
    assert unique_ids(page)


SEP = "\u203a"  # the path's separator, written out so it is not mistaken for ">"


def heading_count(html: str, column: str) -> str:
    section = re.search(rf'<section id="{column}".*?</h2>', html, flags=re.S)
    assert section is not None
    found = re.search(r"data-count>(\d+)<", section.group(0))
    assert found is not None
    return found.group(1)


def path_text(html: str) -> str:
    found = re.search(r'<nav id="catalogue-path"[^>]*>(.*?)</nav>', html, flags=re.S)
    assert found is not None
    return " ".join(re.sub(r"<[^>]+>", " ", found.group(1)).split())


@pytest.fixture
def six_songs(conn, songs, slap):
    made = [repo.create_exercise(conn, module_id=songs.id, name=f"song {n}") for n in range(1, 7)]
    gone = repo.create_exercise(conn, module_id=songs.id, name="old song")
    catalogue.archive_exercise(conn, gone.id, now=NOW)
    old = repo.create_module(conn, name="OLD", log_group="OLD")
    catalogue.archive_module(conn, old.id, now=NOW)
    return made


# scenario (tag as @openspec on archive): catalogue#counts-and-path
def test_catalogue_headings_count_live_rows_and_the_path_names_the_choice(client, songs, six_songs):
    chosen = six_songs[2]

    page = client.get(f"/catalogue?module={songs.id}&exercise={chosen.id}").text

    assert heading_count(page, "modules-column") == "2"
    assert heading_count(page, "exercises-column") == "6"
    assert path_text(page) == f"SONGS {SEP} song 3"


def test_catalogue_path_is_redrawn_out_of_band_with_the_columns(client, songs, six_songs):
    chosen = six_songs[4]

    card = client.get(
        f"/catalogue?module={songs.id}&exercise={chosen.id}",
        headers=hx(**{"HX-Target": "card-column"}),
    ).text
    columns = client.get(
        f"/catalogue?module={songs.id}", headers=hx(**{"HX-Target": "exercises-column"})
    ).text

    assert 'id="catalogue-path" hx-swap-oob="true"' in card
    assert path_text(card) == f"SONGS {SEP} song 5"
    assert path_text(columns) == "SONGS"
    assert unique_ids(card) and unique_ids(columns)


def test_catalogue_path_is_empty_with_nothing_chosen(client, songs):
    assert path_text(client.get("/catalogue").text) == ""
