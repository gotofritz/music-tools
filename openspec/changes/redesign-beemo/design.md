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
- The rename (PR #146, not yet accepted) moves `music_tools/` to `beemo/` and renames the
  settings. It changes no markup beyond the tab titles.

## Goals / Non-Goals

**Goals:**

- The mockups' look on all three pages, from one set of tokens.
- A studio that keeps up with the screen, with the budget in the studio spec checked in CI, so
  that later features can't slowly bring the lag back.
- Components that share the playhead and the markers, so a feature such as highlighting the
  marker being played can be added without a new way to pass data.

**Non-Goals:**

- No change to routes, the domain or the database. The components call the endpoints that exist.
- No new studio features beyond the readout and the toggles in the specs. Highlighting the marker
  under the playhead is expected later, in its own ticket. This design only makes sure it is
  cheap.
- No light theme, and no phone layout for the studio. Today and the catalogue keep working at
  phone width.

## Decisions

### 1. Lit for the studio, HTMX everywhere else

The player and the markers list hold most of the studio's changing state (the playhead, the
view, the selection, a drag) and most of its JavaScript. They become Lit components. Loops, the
drills box, the editor and the console change only on a click. They stay server-rendered
fragments, restyled.

- *Alternative: plain custom elements.* The spike showed that the speed comes from the drawing
  split, not from Lit. But the controls, the strip and the list would each need their own update
  code, and Lit is 16 KB with no build.
- *Alternative: the whole studio in Lit, including loops and drills.* This would mean more to
  rewrite for no measured gain. Each of these can move later if it needs to.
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

### 3. How the components talk

- One `StudioState` object (`static/beemo/state.js`) per studio holds the things several parts
  read: the transport, the view, the selection, and the marker list parsed once. Components get
  it from the page's `<beemo-studio>` root by Lit context, or by a property set on mount.
- Changes go out as events on that object. Low-rate ones (`markers`, `view`, `selection`) go
  out on each change. The playhead does not go out on every frame. The player sends `passed`
  only when the playhead crosses a marker, with the marker before it and the one after. So the
  list can highlight the row being played by changing a class on two rows a few times a second.
  Its cost is fixed, whatever the length of the list.
- The HTMX side keeps talking through the document events that exist (`markers-changed`,
  `marker-seek`, `loop-play`). `StudioState` listens for them, so loops and drills need no
  change.
- Marker writes keep going through the existing routes, which answer with the list's HTML. The
  markers list component renders from data, so the markers routes also answer JSON when asked
  with `Accept: application/json`. This is the one route change, and it is tested. The
  Architecture section's "fragments, not JSON" gets a third exception: the markers list.

### 4. Lists that cost nothing out of view

The markers list renders only the rows near its visible part (a windowed list, about 40 rows
around the scroll position). Other long lists (loops, the log's earlier days) use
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

### 7. Order of work, and the rename

The rename (PR #146) moves every file under `music_tools/` to `beemo/`. This change rewrites much
of `web/static/` and `web/templates/`. Git follows renames through a merge, but new files
created under the old path on one branch do not move on the other. So:

1. Merge the rename first. This change's implementation starts from the renamed tree. If the
   rename is still waiting when this change is accepted, group 1 (tokens, fonts, tests) can start,
   because it only adds files under `web/static/`. It then merges the renamed `main` before
   group 2.
2. Tokens, fonts and the header, then today and the catalogue. These are small and low-risk, and
   they set the look before the studio work.
3. The studio, one piece a PR, each behind `?ui=lit` until the last one lands: the player
   (waves, markers, playhead, overview), then its controls and readout, then the mixer strip,
   then the markers list. Then `?ui=lit` becomes the default, and `mixer.js` and `markers.js`
   are deleted.
4. Loops, drills and the console restyled.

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
- [Without JavaScript the studio shows less] → As today: each `<beemo-track>` holds an `<audio
  controls>`, so the files still play. The lists' forms keep working.

## Migration Plan

Nothing is stored differently, so there is nothing to migrate. Each PR can be reverted alone.
Until the last studio PR, `?ui=lit` is off by default, so a revert never strands the studio.
