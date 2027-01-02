# Design: detect bars

## Context

The spike for #69 ran beat-this-rs, the Rust port of the Beat This! model, against four
tunes (results are in the
[spike plan](https://claude.ai/artifact/MdxdyRNnuMWZgu1JPdoREn)). Its downbeats landed within
50 ms of 54 to 61% of the player's bars, in 4 to 8 s per tune. It always came 23 to 46 ms
after the markers. Listening to both, the player judged beat-this right and the markers off.
The mix did as well as the drums stem or better in every set.

The grid lays markers with `laid = 1`, and that flag is how laying again and clearing know
what the app placed. The grid was never useful on real tunes, so this change removes it and
keeps the flag for detection. The app already shells out to ffmpeg, and the render cache keys
files by content.

## Goals / Non-Goals

**Goals:**

- One press lays bars over a picked stretch, and the player corrects them with the tools that
  already exist.
- Markers placed by hand are never moved or removed.
- There is no new Python dependency, and nothing is fetched at runtime.

**Non-Goals:**

- Correcting the lag between beat-this and the markers. The player's ear sided with beat-this.
- Detecting the meter, tempo changes or sections.
- Detecting part of a tune, or a `detect` command in the console.
- A progress bar. The button's busy state is enough for 4 to 8 s.

## Decisions

### beat-this is installed beside the app, like ffmpeg

`make beat-this` clones beat-this-rs at a pinned revision into
`~/.local/share/music-tools/beat-this`, runs `cargo build --release` and its
`download-models.sh` (about 83 MB, checksums verified), and prints what it installed.
`MUSIC_TOOLS_BEAT_THIS` points somewhere else. The app calls
`<dir>/target/release/beat-this <wav> --model <dir>/models/beat_this.onnx --mel-model
<dir>/models/mel_spectrogram.onnx`, as the spike did. It reads both JSON shapes (1.0 gives
lists, 1.1 gives an object per beat) and pins the revision so the shape doesn't move under it.

Alternatives: a prebuilt binary in the repository, which means a binary per platform in git
and a model too large for it; or the Python Beat This!, which needs about 1 GB of PyTorch.
The Rust build needs `rustup` once, the same kind of step as `brew install ffmpeg`.

### The audio is the set as heard

Detection mixes the tracks that are not muted, at their offsets and gains, into the render
cache. It does this as a drill of one clip over the whole tune, so the drill renderer, which
already mixes a set that way, does the work. A set of a
recording and its stems is then detected the way it sounds. To detect from one track, the
player mutes the others, which is what they would do to listen to it.

Alternative: always use the first track, or the one labelled mix. That's a rule the player
can't see, and a set of stems alone has no such track.

### The answer is cached by content

The detector's JSON is cached beside the mix, keyed by the mix's key plus the model file's
size and modification time. Detecting again with other boxes ticked, or after undoing, costs
nothing. The cache stays disposable: the database never refers to it.

### Detected markers are laid markers

There's no new column and no migration. Detected markers are created with `laid = 1`, as the
grid's were, so markers an old grid left are cleared and replaced the same way.
`markers.detect()` replaces `lay_grid()` and keeps its step: clear the untouched laid
markers, then place each point by the moment rule, all inside
`undo.step("detect N bars")` and `noting(...)`. A marker the player edits turns `laid` off,
as every edit already does, so a corrected bar survives the next detection.

Which points to lay is a pure function, in `domain/marker_grid.py` in place of the grid's
`lay()`: the
downbeats as bars; if asked, the other beats as beats and off beats halfway between them; and
a phrase every N bars from the first. It also drops a bar within 150 ms of a hand-placed bar,
phrase or section. The 150 ms covers most of beat-this's misses against the markers
(a median of 23 to 46 ms, worst about 190 ms), and at 200 bpm it's still only half a beat. It keeps a corrected bar
from getting a detected twin beside it.

### Detection runs on the whole tune, and lays between the picks

The detector always runs on the whole mix, and its answer is cached. The two picked markers
only filter which points are laid, and which untouched laid markers are removed first. So
picking another stretch costs nothing, and the beat tracking has the whole tune for context.
Cutting the audio to the stretch first would break the cache and give the model less to work
with at the edges.

### Clear markers

`markers.clear(manual=…, automatic=…)` replaces `clear_grid()`, in one `undo.step`.
Automatic means `laid = 1`, and manual means the rest, which is what the flag already
records. The studio view tells the toolbar whether the set has any of each, so the boxes grey
out without JavaScript state of their own. Automatic starts ticked and manual doesn't,
because clearing hand work is the costlier mistake, even with undo.

### The request waits

`POST /studio/{group}/markers/detect` runs the detection in the request, in 4 to 8 s
uncached, and answers with the markers list. The button uses `hx-disabled-elt` and an
indicator. A background job would need polling and state, which is more than this wait is
worth on one local machine.

### Errors are plain exceptions

`beat_detection` raises `DetectorMissing` (the folder or a file isn't there) and
`DetectionFailed` (a non-zero exit or unreadable JSON, with the detector's last line of
stderr). Routes turn them into 503 and 400, with the message in the problem slot. Whether the
detector is there is checked on each studio render, so the button greys out without a restart.

### Tests use a fake detector

Tests point `MUSIC_TOOLS_BEAT_THIS` at a temporary folder holding a small script that prints
fixed JSON, or exits 1. The real binary is never needed in CI. The mixdown is tested with the
existing sine-tone fixtures and ffmpeg, as renders already are.

## Risks / Trade-offs

- [A second toolchain to install] → It is optional: the app works without it, and the
  button says how to install it.
- [beat-this-rs changes its output] → Pin the revision in `make beat-this`, and parse both
  known shapes.
- [54 to 61% of bars on the spike's numbers] → The player judged beat-this the better of the
  two, and everything it lays can be corrected, cleared or undone in one step.
- [A 4 to 8 s request] → This is a local app with one user. The button shows it is busy and
  can't be pressed twice.

## Migration Plan

No schema change. Markers an earlier grid laid stay in the database. Clear markers or the
next detection removes the untouched ones, and edited ones are hand-placed markers already.
Without `make beat-this`, the toolbar has clear markers and a greyed-out detect bars. The
grid goes either way.

## Licence

beat-this-rs is MIT, and so are the Beat This! code and its published weights
([CPJKU/beat_this](https://github.com/CPJKU/beat_this)). `make beat-this` may download the
weights and keep them locally.
