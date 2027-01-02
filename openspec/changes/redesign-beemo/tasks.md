# Tasks

Start from the renamed tree once PR #146 is merged (design.md, decision 7). Group 1 may start
before that, and merges the renamed `main` before group 2.

## 1. Tokens, fonts and the speed tests

- [ ] 1.1 Vendor Chakra Petch and JetBrains Mono as woff2 with their OFL licences in `static/vendor/fonts/`, and Lit 3.3.3 (`lit-core.min.js` and licence) in `static/vendor/lit/`; verify the files and licences are there and the sha256 of Lit is recorded in its folder's README
- [ ] 1.2 Tests first (`@openspec design-language#...`): every page loads `tokens.css`; only `tokens.css` writes a colour in full; each text and ground pair passes 4.5:1; no page refers to another host. Then write `static/beemo/tokens.css` from the design board; verify the tests pass
- [ ] 1.3 Add `pytest-playwright` as a dev dependency and a `make e2e` target (own target, below the includes, with `## ` help), with a fixture that serves the app over a generated set of four four-minute tracks and 500 markers; verify `make e2e` runs one smoke test, and CI's browser job runs it
- [ ] 1.4 Write the *Smooth playback* tests (`@openspec studio#smooth-playback#...`) against `?ui=lit` and mark them expected to fail on the old player; verify they print layout, script and frame numbers and fail for the old player for the reason expected

## 2. The header, today and the catalogue

- [ ] 2.1 Tests first for *The header* scenarios; then restyle `base.html` and the header on the tokens; verify the tests pass and the undo buttons still work by hand
- [ ] 2.2 Rewrite `app.css` on the tokens for today and the catalogue to the mockups, at desktop and phone width; verify `make test` passes and check both pages by eye at 1440 and 390 px wide
- [ ] 2.3 Tests first for the *Readout* scenario of the running card; then add the readout (server-drawn elapsed time, speed, BPM) and a few lines of `app.js` that count the time on; verify the test passes and the time counts by hand
- [ ] 2.4 Tests first for *Counts and path*; then add the counts to the column headings and the path above them, redrawn out of band with the columns; verify the tests pass
- [ ] 2.5 `docs/user-guide.md`: new screenshots and wording for today and the catalogue; verify every screenshot in the guide is current

## 3. The studio's player

- [ ] 3.1 `static/beemo/state.js`: the shared studio state (transport, view, selection, markers) and its events, including `passed` when the playhead crosses a marker; bridge the existing document events; verify by a browser test that a `marker-seek` moves the playhead and a `markers-changed` redraws the markers
- [ ] 3.2 `<beemo-player>` from the spike: waves, axis, markers, selection, playhead, overview, seek, drag to loop, marker drag, zoom and pan, behind `?ui=lit`; verify the *Smooth playback* tests pass and the existing studio tests still pass with and without `?ui=lit`
- [ ] 3.3 Transport, adjust (speed slider bound to the exercise, pitch, volume), zoom and the readout (tests first for the studio's *Readout* scenario); verify speed and pitch re-render and swap at the same place by hand, and the budget tests still pass
- [ ] 3.4 Marker tools, keys and taps with the tapping delay, and Esc; verify the *Studio keys*, *Markers tools* and *Taps* scenarios with browser tests
- [ ] 3.5 The mixer strip (mute, solo, gain, shift, saved on the track); verify the *Mixer strip* scenarios with browser tests and the budget tests

## 4. The markers list

- [ ] 4.1 Tests first: the markers routes answer JSON with `Accept: application/json`, the same rows the list draws; then add it; verify the tests pass, and update the Architecture section's list of JSON exceptions
- [ ] 4.2 `<beemo-markers>`: a windowed list with selection, rename and retime in place, kind pulldown, nudge, delete, START and END, and the kind toggles (tests first for *Toolbar tools*); verify every *Markers list* and *Markers toolbar tools* scenario with browser tests, and the *A long markers list* budget test

## 5. The switch

- [ ] 5.1 Make the Lit studio the default, delete `?ui=lit`, `mixer.js` and `markers.js`; verify `make test`, `make e2e` and `make scenarios` pass
- [ ] 5.2 Restyle loops, the drills box, the editor and the console on the tokens, to the mockup; verify their existing tests pass and check by eye
- [ ] 5.3 `AGENTS.md` Architecture: the static tree, "No Node and no build step: Lit, vendored, for the studio's components", the drawing rule of design.md decision 2, and that the JavaScript now has browser tests; `docs/user-guide.md` studio section and screenshots; verify by reading both against the code

## 6. Integration

- [ ] 6.1 `make qa` and `make e2e` pass; by hand, on a real set, play, zoom, pan, tap markers and drag one for a minute, and compare the budget numbers printed by `?perf=1` with CI's

## Workflow follow-up

- Archive the change in the last implementation PR, then mark it ready for review.
- The spike PR #147 is closed once group 3 lands.
