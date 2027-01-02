# Tasks

## 1. Tokens, fonts and the speed tests

- [x] 1.1 Vendor Chakra Petch and JetBrains Mono as woff2 with their OFL licences in `static/vendor/fonts/`, and Lit 3.3.3 (`lit-core.min.js` and licence) in `static/vendor/lit/`; verify the files and licences are there and the sha256 of Lit is recorded in its folder's README
- [x] 1.2 Tests first (`@openspec design-language#...`): every page loads `tokens.css`; each text and ground pair passes 4.5:1; fonts are served with their licences; no page refers to another host. Then write `static/beemo/tokens.css` from the design board; verify the tests pass
- [x] 1.3 Add `pytest-playwright` as a dev dependency and a `make e2e` target (own target, below the includes, with `## ` help), with a fixture that serves the app over a generated set of four four-minute tracks and 500 markers; verify `make e2e` runs one smoke test, and CI's browser job runs it
- [x] 1.4 Write the *Smooth playback* tests (`@openspec studio#smooth-playback#...`) against `?ui=lit` and mark them expected to fail on the old player; verify they print layout, script and frame numbers and fail for the old player for the reason expected

## 2. The header, today and the catalogue

- [x] 2.1 Tests first for *The header* scenarios; then restyle `base.html` and the header on the tokens; verify the tests pass and the undo buttons still work by hand
- [x] 2.2 Test first for *No stray colours* (only `tokens.css` writes a colour in full); then rewrite `app.css` on the tokens for today and the catalogue to the mockups, at desktop and phone width; verify `make test` passes and check both pages by eye at 1440 and 390 px wide
- [x] 2.3 Tests first for the *Readout* scenario of the running card; then add the readout (server-drawn elapsed time, speed, BPM) and a few lines of `app.js` that count the time on; verify the test passes and the time counts by hand
- [x] 2.4 Tests first for *Counts and path*; then add the counts to the column headings and the path above them, redrawn out of band with the columns; verify the tests pass
- [x] 2.5 `docs/user-guide.md`: new screenshots and wording for today and the catalogue; verify every screenshot in the guide is current

## 3. The studio's data

- [x] 3.1 Tests first for *Answered in data* (`@openspec studio#answered-in-data`): `GET /studio/{group}/state` answers the set's markers with their names, its loops with names and times, and its drills; then write it through `views`; verify the tests pass
- [x] 3.2 Tests first: every studio write (markers add, patch, nudge, delete, clear; loops make, merge, delete; drills make, rename, save, delete; console run) answers the same state with `Accept: application/json`, and its HTML as before without it, and stays one undo step; then add it; verify the tests and `test_undo.py` pass
- [x] 3.3 `static/beemo/state.js`: the shared state, its events (including `passed` when the playhead crosses a marker), writes sent one at a time, changes applied first and put back on a refusal; verify with browser tests for *Changes shown before the answer* and *Undo in the studio*

## 4. The studio's player

- [x] 4.1 `<beemo-player>` from the spike: waves, axis, markers, selection, playhead, overview, seek, drag to loop, marker drag, zoom and pan, behind `?ui=lit`; verify the *Smooth playback* tests pass and the existing studio tests still pass with and without `?ui=lit`
- [x] 4.2 Transport, adjust (speed slider bound to the exercise, pitch, volume), zoom and the readout (tests first for the studio's *Readout* scenario); verify speed and pitch re-render and swap at the same place by hand, and the budget tests still pass
- [ ] 4.3 The studio's keymap (design.md decision 3a), then marker tools, keys and taps with the tapping delay, and Esc; verify the *Studio keys* scenarios (including *Space after a click on a toggle* and *Space in a text box*), *Markers tools*, *Taps* and *Shown at once* with browser tests
- [ ] 4.4 The mixer strip (mute, solo, gain, shift, saved on the track); verify the *Mixer strip* scenarios with browser tests and the budget tests

## 5. The lists, the drills box and the console

- [ ] 5.1 `<beemo-markers>`: a windowed list with selection, rename and retime in place, kind pulldown, nudge, delete, START and END, and the kind toggles (tests first for *Toolbar tools*); verify every *Markers list* and *Markers toolbar tools* scenario with browser tests, and the *A long markers list* budget test
- [ ] 5.2 `<beemo-loops>`: select, merge, delete, double-click to loop the player; verify the loops scenarios with browser tests, including *Loop made* and *Change refused*
- [ ] 5.3 `<beemo-drills>`: the pulldown (new, select, rename on double-click, delete), the script editor with its check as it is typed, save, the render slot; verify the drills box and editor scenarios with browser tests
- [ ] 5.4 `<beemo-console>`: run, one undo step, the state redrawn without a reload, the error in the problem slot with the text kept; verify the console scenarios with browser tests

## 6. The switch

- [ ] 6.1 Make the Lit studio the default; delete `?ui=lit`, `mixer.js`, `markers.js`, `loops.js`, `drills.js`, `drill_editor.js`, the studio's HTML answers and its fragment templates; verify `make test`, `make e2e` and `make scenarios` pass
- [ ] 6.2 `AGENTS.md` Architecture: the static tree; "No Node and no build step: Lit, vendored, for the studio"; the drawing rule of design.md decision 2; the studio's state and JSON answers, with "fragments, not JSON" and "HTMX first" kept for today and the catalogue; that the JavaScript has browser tests. `docs/user-guide.md`: the studio section and screenshots, and the README's studio screenshot (`docs/screenshot.png`). Verify by reading both against the code

## 7. Integration

- [ ] 7.1 `make qa` and `make e2e` pass; by hand, on a real set, play, zoom, pan, tap markers, drag one, make and merge loops, edit a drill and run the console for a few minutes, and compare the budget numbers printed by `?perf=1` with CI's

## Workflow follow-up

- Archive the change in the last implementation PR, then mark it ready for review.
- The spike PR #147 is closed once group 4 lands.
