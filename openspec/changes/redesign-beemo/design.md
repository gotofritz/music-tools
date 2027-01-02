# Design

## Context

- The pages are Jinja2 templates with HTMX. All the studio's JavaScript is hand-written:
  `transport.js` (audio, no DOM), `mixer.js` (the player, 1,000 lines), `markers.js` (the list
  and every marker write), `loops.js`, `drills.js` and `drill_editor.js`. They talk through
  document events (`markers-changed`, `marker-seek`, `loop-play`) and `window.studioMarkers`.
- Why the studio lags (measured in PR #147, headless Chromium, 4 tracks, 532 markers). The
  player's `draw()` runs on every animation frame. It resizes every canvas, which reallocates it,
  reads `getComputedStyle`, and repaints every peak and every marker. The main thread sits at
  99%, spending 323 ms a second on script, and about one frame in ten is late. The markers list
  adds about 400 ms a second of pre-paint and paint, because every frame walks its 500 rows of
  inputs.
- The spike's `<beemo-studio-wave>` splits the drawing by how often each part changes, and draws
  the clock on a canvas. With `content-visibility` on the list rows, it ran at 23% busy with 12 ms
  a second of script, no layout and no late frames.
- The mockups are on the design canvas "beemo redesign: today, catalogue, studio": a design
  language board and the three screens.
- The rename to beemo (#146) has merged: the package is `beemo/` and the repository
  `gotofritz/beemo`. Paths here (`web/static/`, `web/templates/`) are under `beemo/`.

## Goals / Non-Goals

**Goals:**

- The mockups' look on all three pages, from one set of tokens.
- A studio that keeps up with the screen, with the budget in the studio spec checked in CI, so
  that later features can't slowly bring the lag back.
- Components that share the playhead, the markers and the loops, so a feature such as
  highlighting the marker being played can be added without a new way to pass data.
- No round trip before a change shows.

**Non-Goals:**

- No change to the domain or the database. The routes change only in what they answer
  (decision 3).
- No new studio features beyond the readout and the toggles in the specs. Highlighting the marker
  under the playhead is expected later, in its own ticket. This design only makes sure it is
  cheap.
- No light theme, and no phone layout for the studio. Today and the catalogue keep working at
  phone width.

## Decisions

### 1. The whole studio in Lit, HTMX everywhere else

Every part of the studio becomes a Lit component over one shared state: the player, the markers
and loops lists, the drills box, the script editor and the console. Today and the catalogue stay
HTMX, restyled.

The reason is the round trip. With HTMX, a change waits for the server before anything shows,
and one change sets off more requests. Adding a marker answers with the markers list's HTML.
Then the loops list asks for itself again, because loops take their names from markers, and
each list keeps its own copy of the markers, read from the other's DOM. Drawing from one state
in the browser lets a click show at once and every part agree, with one request behind it.

- *Alternative: only the player and the markers list in Lit, as first proposed.* These two parts
  change on a frame. The others change only on a click, so they cost nothing while playing. But
  they keep the round trip and the copies, which is what makes the studio feel slow to use, not
  only slow to play.
- *Alternative: plain custom elements.* The spike showed that the speed comes from the drawing
  split, not from Lit. But every list and control would need its own update code, and Lit is
  16 KB with no build.
- *Alternative: a compiled app (Tauri, Electron, a native toolkit).* The spike met the budget in
  the browser, so a compiled app would add packaging and a second codebase without fixing
  anything the browser can't.

Lit is vendored in `static/vendor/lit/` as `lit-core.min.js`, pinned, with its licence. The
components are ES modules with no build step and no Node.

### 2. Drawing split by how often things change

This is the rule for every part of the player, written into the Architecture section:

| Layer | Redrawn when | How |
|---|---|---|
| Waves (one canvas a lane) | view, size, peaks | at most once a frame |
| Axis, markers, selection (one canvas over the lanes) | markers, view, drag, selection | at most once a frame |
| Playhead, overview window | every frame while playing | a CSS transform only |
| Clock and readout | when the shown text changes | drawn on a canvas, not set as text |
| Controls, strip | on a click or a write | Lit render |

The position is never Lit reactive state, so nothing renders at 60 frames a second. Colours are
read once from the tokens when the component connects, never while drawing. Canvases are sized
only by a `ResizeObserver`.

### 3. One state, and writes that show at once

- One `StudioState` object (`static/beemo/state.js`) per studio holds the transport, the view,
  the selection, and the set's markers, loops and drills. It loads from
  `GET /studio/{group}/state` (JSON), and every component draws from it. Components get it from
  the page's `<beemo-studio>` root by a property set on mount.
- Changes go out as events on that object: `markers`, `loops`, `drills`, `view`, `selection`.
  The playhead does not go out on every frame. The player sends `passed` only when it crosses a
  marker, with the marker before it and the one after. So the list can highlight the row being
  played by changing a class on two rows a few times a second, at a fixed cost whatever the
  length of the list. Loops can do the same.
- **A write changes the state first and the server second.** The component applies the change
  (a marker at a time, a loop between two markers, a drill renamed), marks what the server still
  has to work out as pending, and sends the write. The answer is the set's state as JSON, which
  replaces the pending parts: counted names, loop names and times, a drill's check. On a refusal,
  the state goes back to the copy taken before the change, and the message goes to the problem
  slot. Counted names stay the server's (`marker_names`), so the rule that they are worked out
  in one place holds. The browser shows a placeholder for the few milliseconds until they
  arrive.
- Writes to one set go out one at a time, in order, so an answer never overwrites a later
  change. A change made while one is in flight is applied to the state at once, and sent when
  the first answers.
- **Undo and redo in the studio** fetch the state again, in place of the page reload they do
  today, so the audio, the playhead and the view stay.
- The routes: each studio write answers JSON when asked with `Accept: application/json`, and
  keeps its HTML answer until the switch (group 6), so the old studio keeps working meanwhile.
  At the switch the HTML answers and their fragment templates go. The domain is unchanged, and
  every write is the same undo step it is now.
- The document events (`markers-changed`, `marker-seek`, `loop-play`) and `window.studioMarkers`
  go with the old scripts.

### 3a. One keymap for the studio

Today each script listens for keys on its own, and a focused checkbox or button takes Space
before the player sees it, so Space sometimes ticks a box instead of playing. In the new studio,
`<beemo-studio>` owns one keymap. It listens on the document in the capture phase, so it sees
every key before any control does. It lets a key through only when focus is in a text box, a
textarea, the script editor or an open menu. Otherwise it handles the key and stops it, so a
focused toggle never sees Space or Enter. Components register their keys with the keymap (the
player its transport, tool and zoom keys, the lists their arrows and Delete) instead of
listening themselves. The keymap also declares each key in `aria-keyshortcuts`.

### 4. Lists that cost nothing out of view

The markers and loops lists render only the rows near their visible part (a windowed list, about
40 rows around the scroll position). Long lists on the HTMX pages (the log's earlier days) use
`content-visibility: auto` on their rows. The page's layout isolates the player from the lists
(`contain: content`), so a frame of the player never walks them.

### 5. The speed budget is a test

`make e2e` runs pytest-playwright against a served app over a generated set: four four-minute
tracks and 500 markers, with the lists open. The tests read the Chrome DevTools Protocol's
performance metrics (layout and script time) and the component's own frame times (`?perf=1`
exposes them). They fail when the studio spec's limits are passed. They run in the shared CI's
browser job. The limits are set well above what the spike measured (12 ms a second of script,
0.6 ms a frame), so that a slow CI runner does not make them flaky. A change that gets near
them shows up first as a drift in the printed numbers.

Each studio piece's PR must keep these tests green. The old player stays on the page until its
last piece is replaced, so the tests compare the same set throughout.

### 6. Tokens and type

`static/beemo/tokens.css` holds the palette from the design board, as `--bm-*` custom properties,
plus spacing, radii and the two font stacks. `app.css` is rewritten on them. The Lit components
read the same properties, which cross the shadow DOM. A test checks that only `tokens.css`
writes a colour out in full, and that each text and ground pair passes 4.5:1. The fonts are
woff2 files in `static/vendor/fonts/`, with their OFL licences, loaded by `@font-face` in
`tokens.css`.

### 7. Order of work

The rename (#146) has merged, so every piece starts from the renamed tree.

1. Tokens, fonts and the header, then today and the catalogue. These are small and low-risk, and
   they set the look before the studio work.
2. The studio's data: the state route and JSON answers from its writes, beside the HTML ones.
3. The studio, one piece a PR, each behind `?ui=lit` until the last one lands: the player
   (waves, markers, playhead, overview), then its controls, readout and mixer strip, then the
   markers and loops lists, then the drills box, the editor and the console.
4. The switch: `?ui=lit` becomes the studio, and the old scripts, HTML answers and fragments go.

## Risks / Trade-offs

- [Two players on the page while the studio moves over] → The old one stays the default until
  the new one covers everything the studio spec asks. `?ui=lit` switches, and both are tested on
  the same set.
- [A windowed markers list breaks the browser's find and the list's keyboard selection] →
  Selection lives in `StudioState`, not the DOM, so Shift-click and Cmd-click work on rows not
  drawn. Find is lost for hidden rows. The kind toggles and a name filter cover what find did.
- [Budget tests flaky on CI] → The limits are set well above measured values, the numbers are
  printed every run, and a failure re-runs once with a trace saved as an artifact.
- [Shadow DOM hides the page's CSS from the components] → The tokens are custom properties,
  which cross it. Each component keeps its own small stylesheet.
- [Without JavaScript the studio shows less] → Each `<beemo-track>` holds an `<audio controls>`,
  so the files still play, and the page says the rest needs JavaScript. Editing markers already
  needs it today. Today and the catalogue keep their plain-form fallbacks.
- [A change shown before the server agrees can be wrong for a moment] → Only what the server
  works out waits (names, times), and it's marked pending. A refusal puts the copy back. Writes
  go out in order, so answers can't arrive out of order.
- [More JavaScript to own] → The browser tests of `make e2e` cover each component's scenarios,
  which the studio's JavaScript has never had.

## Migration Plan

Nothing is stored differently, so there is nothing to migrate. Each PR can be reverted alone.
Until the last studio PR, `?ui=lit` is off by default, so a revert never strands the studio.
