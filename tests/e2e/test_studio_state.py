"""The studio's one state (`static/beemo/state.js`), driven in Chromium.

Each test loads the module into a studio page and holds the server's answer
back, so what the state shows before the answer can be seen apart from what
it shows after.
"""

import pytest
from playwright.sync_api import Page, Route

LOAD = """async (group) => {
  const { StudioState } = await import('/static/beemo/state.js');
  window.__state = new StudioState(group);
  window.__problems = [];
  window.__state.addEventListener('problem', (e) => window.__problems.push(e.detail.message));
  await window.__state.load();
  return window.__state.markers.length;
}"""

LOOPS = "() => window.__state.loops.map(l => ({name: l.name, start_ms: l.start_ms, end_ms: l.end_ms, pending: !!l.pending}))"


@pytest.fixture
def state(page: Page, base_url: str, studio_set: int) -> Page:
    page.goto(f"{base_url}/studio/{studio_set}")
    assert page.evaluate(LOAD, studio_set) == 500
    return page


def hold(page: Page, pattern: str) -> list[Route]:
    """Keep the answers to `pattern` back until the test lets them go."""
    held: list[Route] = []
    page.route(pattern, held.append)
    return held


def released(page: Page, held: list[Route], **fulfil) -> None:
    page.wait_for_function("() => true")  # let the request reach the handler
    while not held:
        page.wait_for_timeout(20)
    route = held.pop()
    if fulfil:
        route.fulfill(**fulfil)
    else:
        route.continue_()


# scenario (tag as @openspec on archive): studio#loop-made
def test_state_shows_a_loop_before_the_answer_and_settles_it_after(state: Page):
    before = state.evaluate(LOOPS)
    held = hold(state, "**/loops")

    shown = state.evaluate("""() => {
      const [a, b] = window.__state.markers.filter(m => m.kind === 'section');
      window.__made = window.__state.makeLoop(a.id, b.id);
      return [a.at_ms, b.at_ms];
    }""")

    pending = state.evaluate(LOOPS)
    assert len(pending) == len(before) + 1
    new = next(loop for loop in pending if loop["pending"])
    assert (new["start_ms"], new["end_ms"]) == tuple(shown)

    released(state, held)
    state.wait_for_function("() => window.__state.loops.every(l => !l.pending)")
    settled = state.evaluate(LOOPS)
    assert len(settled) == len(before) + 1
    assert any(loop["name"] == "S1 \u2013 S2" for loop in settled)  # an en dash
    state.evaluate("() => window.__state.undo()")


# scenario (tag as @openspec on archive): studio#change-refused
def test_state_puts_a_refused_merge_back_and_says_why(state: Page):
    state.evaluate("""async () => {
      const [a, b, c] = window.__state.markers.filter(m => m.kind === 'section');
      await window.__state.makeLoop(a.id, b.id);
      await window.__state.makeLoop(b.id, c.id);
    }""")
    before = state.evaluate(LOOPS)
    held = hold(state, "**/loops/merge")

    state.evaluate(
        "() => { window.__state.mergeLoops(window.__state.loops.slice(-2).map(l => l.id)); }"
    )
    assert len(state.evaluate(LOOPS)) == len(before) - 1

    released(state, held, status=400, json={"detail": "those loops do not touch"})
    state.wait_for_function("() => window.__problems.length > 0")
    assert state.evaluate(LOOPS) == before
    assert state.evaluate("() => window.__problems") == ["those loops do not touch"]
    state.evaluate("async () => { await window.__state.undo(); await window.__state.undo(); }")


# scenario (tag as @openspec on archive): undo#undo-in-the-studio
def test_state_undo_fetches_the_state_again_without_a_reload(state: Page):
    before = state.evaluate(LOOPS)
    state.evaluate("""async () => {
      window.__still_here = true;
      const [a, b] = window.__state.markers.filter(m => m.kind === 'section');
      await window.__state.makeLoop(a.id, b.id);
    }""")
    assert len(state.evaluate(LOOPS)) == len(before) + 1

    state.evaluate("() => window.__state.undo()")

    assert state.evaluate(LOOPS) == before
    assert state.evaluate("() => window.__still_here") is True


def test_state_writes_go_out_one_at_a_time_in_order(state: Page):
    held = hold(state, "**/markers/nudge")
    state.evaluate("""() => {
      const m = window.__state.markers[10];
      window.__m = m.id; window.__at = m.at_ms;
      window.__state.nudgeMarkers([m.id], 10);
      window.__state.nudgeMarkers([m.id], 5);
    }""")
    assert state.evaluate("() => window.__state.markerById(window.__m).at_ms - window.__at") == 15
    released(state, held)
    released(state, held)
    state.wait_for_function("() => window.__state.idle")
    assert state.evaluate("() => window.__state.markerById(window.__m).at_ms - window.__at") == 15
    state.evaluate("async () => { await window.__state.undo(); await window.__state.undo(); }")


def test_state_tells_the_player_which_marker_it_passed(state: Page):
    passed = state.evaluate("""() => {
      const seen = [];
      window.__state.addEventListener('passed', (e) => seen.push([e.detail.before?.name, e.detail.after?.name]));
      const m = window.__state.markers;
      for (const at of [m[0].at_ms + 1, m[0].at_ms + 2, m[1].at_ms + 1]) window.__state.cross(at);
      return seen;
    }""")
    assert passed == [["S1", "B2"], ["B2", "B3"]]


def test_state_a_marker_the_server_refuses_twice_stays_as_failed_with_why(state: Page):
    tries = []

    def refuse(route: Route) -> None:
        tries.append(route.request.url)
        route.fulfill(status=400, json={"detail": "that moment is taken"})

    state.route("**/markers", refuse)
    state.evaluate("() => window.__state.addMarkers([{kind: 'cue', atMs: 1234}])")
    state.wait_for_function("() => window.__state.idle")

    assert len(tries) == 2
    failed = state.evaluate(
        "() => window.__state.markers.filter((m) => m.failed).map((m) => [m.at_ms, m.reason])"
    )
    assert failed == [[1234, "that moment is taken"]]
    state.unroute("**/markers")
