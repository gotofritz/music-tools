"""The studio's player in Lit (`static/beemo/player.js`): its controls and readout."""

import re

import pytest
from playwright.sync_api import Page, expect


@pytest.fixture
def slow(page: Page, base_url: str, slow_set: int) -> Page:
    page.goto(f"{base_url}/studio/{slow_set}?ui=lit")
    page.wait_for_function("() => document.querySelector('beemo-studio').ready", timeout=60_000)
    return page


def readout(page: Page) -> str:
    return page.locator("beemo-player canvas.readout").get_attribute("aria-label") or ""


# scenario (tag as @openspec on archive): studio#readout
def test_player_readout_shows_position_length_bar_beat_and_tempo(slow: Page):
    slow.evaluate(
        "() => document.querySelector('beemo-player').seek(41.01)"
    )  # bar 21 at 40 s, beat 3 at 41 s

    shown = readout(slow)

    assert shown.startswith("position 0:41.01 of 0:50.00")
    assert "M21.B3" in shown
    assert "87.8 BPM" in shown


def test_player_controls_come_in_labelled_groups_before_the_lanes(slow: Page):
    groups = slow.locator("beemo-player [role=group]")
    assert groups.evaluate_all("(all) => all.map((g) => g.getAttribute('aria-label'))") == [
        "transport",
        "adjust",
        "zoom",
    ]
    assert slow.locator("beemo-player input.speed").input_value() == "0.66"


def test_player_speed_is_saved_on_the_exercise_and_rendered(slow: Page, slow_set: int):
    slow.evaluate("() => document.querySelector('beemo-player').seek(20)")
    with slow.expect_request(lambda r: "/speed" in r.url and r.method == "POST"):
        slow.locator("beemo-player input.speed").fill("0.7")
        slow.locator("beemo-player input.speed").dispatch_event("change")
    expect(slow.locator("beemo-player canvas.readout")).to_have_attribute(
        "aria-label", re.compile("93.1 BPM")
    )
    # swapped in at the same place in the tune
    assert slow.evaluate(
        "() => document.querySelector('beemo-player').position()"
    ) == pytest.approx(20, abs=0.05)
    with slow.expect_request(lambda r: "semitones=-2" in r.url):
        slow.locator("beemo-player select.pitch").select_option("-2")
    slow.locator("beemo-player input.speed").fill("0.66")
    slow.locator("beemo-player input.speed").dispatch_event("change")
