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
        "marker tools",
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


def player(page: Page, expression: str):
    return page.evaluate(
        f"() => {{ const p = document.querySelector('beemo-player'); return {expression}; }}"
    )


def state(page: Page, expression: str):
    return page.evaluate(
        f"() => {{ const s = document.querySelector('beemo-studio').state; return {expression}; }}"
    )


def click_at(page: Page, seconds: float) -> None:
    box = page.locator("#studio-lanes").bounding_box()
    assert box
    x = player(page, f"p.xOf({seconds})")
    page.mouse.click(box["x"] + x, box["y"] + box["height"] - 10)


# scenario (tag as @openspec on archive): studio#keys-declared
def test_player_declares_its_keys_and_each_tool_its_own(slow: Page):
    assert "Space" in (slow.locator("beemo-player").get_attribute("aria-keyshortcuts") or "")
    tools = slow.locator("beemo-player [role=group][aria-label='marker tools'] button")
    assert tools.evaluate_all("(all) => all.map((b) => b.getAttribute('aria-keyshortcuts'))") == [
        "Escape", "S", "P", "M", "B", "O", "C", "L",
    ]  # fmt: skip


# scenario (tag as @openspec on archive): studio#tools
def test_player_offers_eight_tools_the_playhead_picked_and_a_tapping_delay(slow: Page):
    tools = slow.locator("beemo-player [role=group][aria-label='marker tools'] button")
    assert tools.count() == 8
    assert tools.first.get_attribute("aria-pressed") == "true"
    assert tools.nth(3).get_attribute("title") == "bar (M)"
    assert slow.locator("beemo-player input.tap-delay").count() == 1


# scenario (tag as @openspec on archive): studio#space-after-a-click-on-a-toggle
def test_keymap_space_after_a_click_on_a_toggle_plays_and_leaves_the_toggle(slow: Page):
    toggle = slow.locator(
        "#markers-list ~ * input[type=checkbox], .markers-toolbar input[type=checkbox]"
    ).first
    toggle.click()
    clicked = toggle.is_checked()

    slow.keyboard.press("Space")

    slow.wait_for_function("() => document.querySelector('beemo-player').playing")
    assert toggle.is_checked() == clicked
    slow.keyboard.press("Space")


# scenario (tag as @openspec on archive): studio#space-in-a-text-box
def test_keymap_space_in_a_text_box_types_a_space_and_does_not_play(slow: Page):
    box = slow.locator(".studio-console textarea")
    box.click()

    slow.keyboard.type("M2 += 1")
    slow.keyboard.press("Space")

    assert box.input_value() == "M2 += 1 "
    assert player(slow, "p.playing") is False
    box.fill("")


def test_keymap_a_marker_key_picks_its_tool_when_stopped_and_esc_the_playhead(slow: Page):
    slow.keyboard.press("m")
    assert player(slow, "p.tool") == "bar"
    slow.keyboard.press("Escape")
    assert player(slow, "p.tool") == "playhead"


def test_player_a_click_with_the_bar_tool_places_a_bar_there(slow: Page):
    before = state(slow, "s.markers.length")
    slow.keyboard.press("m")

    click_at(slow, 2.25)

    assert state(slow, "s.markers.length") == before + 1
    slow.wait_for_function("() => document.querySelector('beemo-studio').state.idle")
    # a pixel is wider than a millisecond
    assert state(slow, "s.markers.some((m) => m.kind === 'bar' && Math.abs(m.at_ms - 2250) < 40)")
    state(slow, "s.undo()")


# scenario (tag as @openspec on archive): studio#a-batch
def test_player_taps_are_shown_at_once_and_sent_together(slow: Page):
    before = state(slow, "s.markers.length")
    sent = []
    slow.on("request", lambda r: sent.append(r.post_data) if r.url.endswith("/markers") else None)
    slow.keyboard.press("Space")
    slow.wait_for_timeout(300)
    for _ in range(4):
        slow.keyboard.press("o")
        assert state(slow, "s.markers.filter((m) => m.pending).length") >= 1
        slow.wait_for_timeout(120)
    slow.keyboard.press("Space")
    slow.wait_for_function("() => document.querySelector('beemo-studio').state.idle")

    assert len(sent) == 1 and sent[0].count("kind=offbeat") == 4
    assert state(slow, "s.markers.length") == before + 4
    state(slow, "s.undo()")
    assert state(slow, "s.markers.length") == before
