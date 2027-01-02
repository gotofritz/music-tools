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
  them, and a phrase every N bars. It needs no picks.
- Detected markers are laid markers, like the grid's. Detecting again, laying a grid or
  clearing removes the ones nobody has touched. A marker the player moves, renames or
  retypes becomes theirs and stays.
- Markers placed by hand win. A detected bar near a hand-placed bar is not laid, and
  otherwise the grid's moment rule applies.
- Corrections use the tools that are already there: drag, nudge, retype, rename, delete,
  and undo, which takes back the whole detection in one step.
- **Clear grid** becomes **clear laid**, because it now clears detected markers too.
- beat-this is a separate install, like ffmpeg. `make beat-this` builds the Rust port and
  downloads its model, once. Without it, detect bars is greyed out and says how to install
  it. The app still fetches nothing from the network when it runs.

## Capabilities

### New Capabilities

- `bar-detection`: finding a set's beats and downbeats in its audio with the detector the
  player installed, and how the app finds that detector.

### Modified Capabilities

- `track-markers`: detected bars are laid as markers, beside the grid's. Laying again and
  clearing cover both.
- `studio`: a detect bars button in the markers toolbar, and clear grid renamed clear laid.

## Impact

- Domain: a new `domain/beat_detection.py` that runs the binary and reads its answer, and a
  `markers.detect()` beside `lay_grid()`, in one undo step.
- Render cache: the set's mix as heard, and the detector's answer for it, are cached by
  content. The database does not refer to them.
- Web: `POST /studio/{group}/markers/detect`, answering with the markers list. There are
  new controls in `_markers_toolbar.html` and `markers.js`.
- Install: `make beat-this` and `MUSIC_TOOLS_BEAT_THIS`. It needs Rust (`rustup`). The
  install is a binary plus about 83 MB of model, under `~/.local/share/music-tools/`.
- Docs: `docs/user-guide.md` (install, and detecting bars). AGENTS.md's architecture gets
  the new module.
- Closes #69.
