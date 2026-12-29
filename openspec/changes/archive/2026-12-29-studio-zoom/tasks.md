# Tasks

Tests first in each: a failing test, then the code. Each test names its scenario with
`# @openspec`.

## 1. Peaks of a part

- [x] 1.1 `waveform.peaks` with `start` and `end`, cached per part; tests for `playback#a-part`
- [x] 1.2 `GET /media/{id}/peaks?start=&end=`; tests for `playback#part-refused`

## 2. The view

- [x] 2.1 Zoom buttons and the overview strip in `_player.html`; tests for `studio#zoom-controls`, `studio#zoomed-axis`, `studio#overview-strip`
- [x] 2.2 `mixer.js`: the view, `x(t)`/`t(x)` everywhere, zoom by buttons, keys, wheel and pinch, pan, the overview, finer ticks
- [x] 2.3 Finer peaks for the visible part, and following the playhead (checked by hand)
- [x] 2.4 User guide ("Zooming" under the player)
- [x] 2.5 Check by hand: zoom by each control, pan, overview drag and click, place and drag a marker zoomed in, play past the edge, pan stops following, the waveform sharpens

## Workflow follow-up

- Archive the change in the same PR, with every scenario referenced, then mark the PR ready.
