# Proposal: redesign the app as beemo

Not accepted yet.

## Why

The app works, but it has no design of its own, and the studio lags while it plays. The spike in
PR #147 found the cause. The player redraws every lane, every marker and the axis on every
frame, and the 500-row markers list under it is repainted with them. Redrawing only what changed
kept the main thread 23% busy while playing, against 99%, with no dropped frames. The user has
approved mockups for today, the catalogue and the studio, in a dark instrument-panel look with a
handheld console's colours. So this change does the redesign and fixes the studio's speed
together, and keeps it fast.

## What Changes

- **One look for every page.** The beemo palette, spacing and type live in one stylesheet of CSS
  custom properties, and every page draws from it. The fonts are Chakra Petch for labels and
  JetBrains Mono for data, vendored with their OFL licences. The header names the app and shows
  which screen is open.
- **Today and the catalogue are restyled, and stay HTMX.** The running card gets a readout: the
  time since it started (counting while the page is open), the speed and the BPM. Each catalogue
  column's heading shows how many rows it holds, and a path above the columns shows the module
  and exercise chosen.
- **The studio's player becomes a web component built with Lit.** It covers the waves, markers,
  playhead, overview, controls and mixer strip. Lit is vendored as one file, with no build step
  and no Node. The markers list becomes a second component, so that a list of hundreds of markers
  costs nothing while it is out of view. Loops, the drills box, the editor and the console stay
  server-rendered HTMX, restyled.
- **The studio has a speed budget, checked in CI.** While it plays, the studio does no layout,
  and its own work stays under a fixed number of milliseconds a frame, including while zooming
  and panning. Browser tests (`make e2e`) measure this on a four-track, four-minute set with 500
  markers. They are also the studio's first JavaScript tests.
- The markers toolbar's kind filters become toggle buttons, one per kind and pressed at first,
  in place of checkboxes.
- The Architecture section's "No Node and no JavaScript framework" becomes "No Node and no build
  step: Lit, vendored, for the studio's components".
- Order of work: this change starts after the rename to beemo (PR #146) is merged. See
  design.md.

## Capabilities

### New Capabilities

- `design-language`: the one look every page shares. It covers the tokens, the vendored fonts,
  the contrast they must keep, and the header.

### Modified Capabilities

- `studio`: the player's readout and controls, the markers toolbar's kind toggles, and a new
  speed budget requirement.
- `today-page`: a readout on the running card of the elapsed time, speed and BPM.
- `catalogue`: row counts in the column headings, and the path of the choice above them.

## Impact

- `web/static/`: new `beemo/` (the tokens, the components) and `vendor/` (Lit, the fonts).
  `mixer.js` and `markers.js` are replaced one piece at a time and then deleted. `app.css` is
  rewritten on the tokens.
- `web/templates/`: every page's markup is restyled, and the studio mounts the components. The
  domain is unchanged. The one route change is that the markers routes also answer JSON, for the
  markers list component, when asked for it.
- Tests: a new `tests/e2e/` with pytest-playwright, run by `make e2e`, which the shared CI
  already runs when the Makefile has that target. `pytest-playwright` is added as a dev
  dependency.
- Docs: `docs/user-guide.md` gets the new screens, and `AGENTS.md` the Architecture changes.
