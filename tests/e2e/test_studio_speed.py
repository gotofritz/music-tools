"""The studio's speed budget (studio spec, *Smooth playback*), measured in Chromium.

Layout and script time come from the DevTools protocol's performance metrics.
Frame times come from the page: an init script times every animation-frame
callback, so the player's own work a frame is measured the same way whatever
draws it, and the gaps between frames show the late ones.

The old player (`mixer.js`) is expected to fail: it is what the budget is for.
The numbers are printed either way, so a drift shows before a failure does.
"""

import pytest
from playwright.sync_api import Page

FRAME = 1000 / 60
LATE = 1.5 * FRAME  # a frame that missed its slot
PLAY_SECONDS = 5

TIMING = """
(() => {
  const raf = window.requestAnimationFrame.bind(window);
  window.__frames = { work: [], gaps: [], last: 0, on: false };
  window.requestAnimationFrame = (fn) => raf((t) => {
    const began = performance.now();
    try { fn(t); } finally { window.__frames.work.push(performance.now() - began); }
  });
  const tick = (t) => {
    const f = window.__frames;
    if (f.on && f.last) f.gaps.push(t - f.last);
    f.last = t;
    raf(tick);
  };
  raf(tick);
})();
"""

#: The page errors of each page, by id: a player that throws draws nothing, fast.
ERRORS: dict[int, list[str]] = {}

PLAYERS = [
    pytest.param("", id="old", marks=pytest.mark.xfail(strict=True, reason="the lag")),
    pytest.param("lit", id="lit"),
]


def open_studio(page: Page, base_url: str, studio_set: int, ui: str) -> None:
    """The studio, once it can play. A page error fails the measure that follows."""
    errors = ERRORS.setdefault(id(page), [])
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.add_init_script(TIMING)
    query = f"?ui={ui}" if ui else ""
    page.goto(f"{base_url}/studio/{studio_set}{query}")
    page.wait_for_function(
        """() => {
          const lit = document.querySelector('beemo-studio');
          if (lit) return lit.ready;
          const b = document.querySelector('.player button.play');
          return b && !b.disabled;
        }""",
        timeout=60_000,
    )
    page.wait_for_timeout(1000)


def play(page: Page) -> None:
    page.keyboard.press("Space")
    page.wait_for_timeout(500)


def metrics(cdp) -> dict[str, float]:
    return {m["name"]: m["value"] for m in cdp.send("Performance.getMetrics")["metrics"]}


def measure(page: Page, seconds: float, action=None) -> dict[str, float]:
    """Layouts, script time a second, the worst frame of work, and the late frames."""
    cdp = page.context.new_cdp_session(page)
    cdp.send("Performance.enable")
    page.evaluate(
        "() => { const f = window.__frames; f.work = []; f.gaps = []; f.last = 0; f.on = true; }"
    )
    before = metrics(cdp)
    if action:
        action()
    page.wait_for_timeout(int(seconds * 1000))
    after = metrics(cdp)
    frames = page.evaluate("() => { window.__frames.on = false; return window.__frames; }")
    gaps = frames["gaps"]
    result = {
        "layouts": after["LayoutCount"] - before["LayoutCount"],
        "script_ms_per_s": (after["ScriptDuration"] - before["ScriptDuration"]) * 1000 / seconds,
        "worst_frame_ms": max(frames["work"], default=0),
        "frames": len(gaps),
        "late": sum(1 for gap in gaps if gap > LATE),
    }
    # The numbers are the point: a drift shows here before a failure does.
    print({k: round(v, 2) for k, v in result.items()})  # noqa: T201
    assert not ERRORS.get(id(page)), ERRORS[id(page)]
    return result


def zoom_and_pan(page: Page) -> None:
    box = page.locator("#studio-lanes, .player .tracks").first.bounding_box()
    assert box
    page.mouse.move(box["x"] + box["width"] / 3, box["y"] + box["height"] / 2)
    for step in range(24):
        page.keyboard.down("Control")
        page.mouse.wheel(0, -100 if step < 16 else 100)
        page.keyboard.up("Control")
        page.wait_for_timeout(40)
    for _ in range(24):
        page.mouse.wheel(80, 0)
        page.wait_for_timeout(40)


# scenario (tag as @openspec on archive): studio#playing
@pytest.mark.parametrize("ui", PLAYERS)
def test_studio_speed_playing_stays_within_budget(page: Page, base_url, studio_set, ui):
    open_studio(page, base_url, studio_set, ui)
    play(page)

    got = measure(page, PLAY_SECONDS)

    assert got["layouts"] == 0
    assert got["script_ms_per_s"] < 20
    assert got["late"] <= got["frames"] / 100


# scenario (tag as @openspec on archive): studio#zooming-and-panning
@pytest.mark.parametrize("ui", PLAYERS)
def test_studio_speed_zooming_and_panning_stays_within_budget(page: Page, base_url, studio_set, ui):
    open_studio(page, base_url, studio_set, ui)
    play(page)

    got = measure(page, 1, action=lambda: zoom_and_pan(page))

    assert got["worst_frame_ms"] <= 8
    assert got["late"] <= got["frames"] / 50


# scenario (tag as @openspec on archive): studio#a-long-markers-list
@pytest.mark.parametrize("ui", PLAYERS)
def test_studio_speed_a_long_markers_list_costs_nothing_out_of_view(
    page: Page, base_url, studio_set, ui
):
    open_studio(page, base_url, studio_set, ui)
    page.evaluate(
        "() => { const box = document.querySelector('#markers-list'); box.scrollTop = box.scrollHeight / 2; }"
    )
    play(page)

    painted = page.evaluate(
        """() => {
          const box = document.querySelector('#markers-list');
          const view = box.getBoundingClientRect();
          const rows = [...box.querySelectorAll('.marker-row')];
          const out = rows.filter((r) => {
            const at = r.getBoundingClientRect();
            return at.bottom < view.top || at.top > view.bottom;
          });
          return out.filter((r) => getComputedStyle(r).contentVisibility !== 'auto').length;
        }"""
    )
    got = measure(page, PLAY_SECONDS)

    assert painted == 0
    assert got["layouts"] == 0
    assert got["script_ms_per_s"] < 20
    assert got["late"] <= got["frames"] / 100
