# Proposal: detect bars

## Why

Marking a tune's bars by hand or from a two-bar grid doesn't hold up on live playing. The
spike for #69 measured four real tunes: the two-bar grid caught only 5 to 10% of their bars,
and snapping it to detections did not help. beat-this found their downbeats in 4 to 8 s per
tune. Listening to both, the player preferred its bars to their own markers. So the studio
should place bars from the audio, and the player corrects what it gets wrong.

## What Changes

- **Detect bars** in the studio's markers toolbar. It runs beat-this on the set as the
  player hears it and lays a bar on each downbeat. It can also lay beats, off beats between
  them, and a phrase every N bars. It runs between two picked markers, START and END
  included, and lays markers only in that stretch, so an intro or a rubato ending can be left
  out.
- **BREAKING: the grid goes.** Laying a grid from two bars, its form in the toolbar, its
  route and its code are removed. It was never useful on real tunes, and detection replaces it.
- Detected markers are laid markers. Detecting again, or clearing, removes the ones nobody
  has touched, and that includes any an earlier grid left. A marker the player moves,
  renames or retypes becomes theirs and stays.
- Markers placed by hand win. A detected bar near a hand-placed bar is not laid. Otherwise
  the moment rule applies.
- Corrections use the tools that are already there: drag, nudge, retype, rename, delete,
  and undo, which takes back the whole detection in one step.
- **Clear grid** becomes **delete markers**, with a box for manual markers and one for
  automatic (laid and untouched). Each box is greyed out while the set has none of its kind.
  Automatic starts ticked. One undo brings back whatever was cleared.
- beat-this is a separate install, like ffmpeg. `make beat-this` builds the Rust port and
  downloads its model, once. Without it, detect bars is greyed out and says how to install
  it. The app still fetches nothing from the network when it runs.

## Capabilities

### New Capabilities

- `bar-detection`: finding a set's beats and downbeats in its audio with the detector the
  player installed, and how the app finds that detector.

### Modified Capabilities

- `track-markers`: detected bars are laid as markers. The grid requirements are removed,
  and detecting again and clearing take over from laying again.
- `studio`: detect bars and clear markers in the markers toolbar. The grid form is removed.

## Impact

- Domain: a new `domain/beat_detection.py` runs the binary and reads its answer.
  `markers.detect()` takes the place of `lay_grid()`, in one undo step. `marker_grid.py`
  keeps only the pure placement of detected points. The grid's `lay()` and its tests go.
- Render cache: the set's mix as heard, and the detector's answer for it, are cached by
  content. The database does not refer to them.
- Web: `POST /studio/{group}/markers/detect` replaces `.../markers/grid`, and
  `.../markers/grid/clear` becomes `.../markers/clear`, which takes `manual` and `automatic`.
  Both answer with the markers
  list. The grid form in `_markers_toolbar.html` and `markers.js` is replaced.
- Install: `make beat-this` and `MUSIC_TOOLS_BEAT_THIS`. It needs Rust (`rustup`). The
  install is a binary plus about 83 MB of model, under `~/.local/share/music-tools/`.
- Docs: `docs/user-guide.md` (install, and detecting bars). AGENTS.md's architecture gets
  the new module.
- Closes #69.
