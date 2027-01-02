# Tasks

## 1. Installing the detector

- [x] 1.1 Check the Beat This! model licence. Record in design.md whether `make beat-this` may download and keep the weights
- [x] 1.2 Add `make beat-this`: clone beat-this-rs at a pinned revision into `~/.local/share/music-tools/beat-this` (or `MUSIC_TOOLS_BEAT_THIS`), build it, fetch the model. Verify `make help` lists it and a run leaves the binary and model in place
- [x] 1.3 Document the install in `docs/user-guide.md` under Installing it, with Rust as an optional step. Check that the commands run as written

## 2. Detection (`bar-detection`)

- [x] 2.1 Test first: `beat_detection.available()` and `DetectorMissing`, using a temporary folder through `MUSIC_TOOLS_BEAT_THIS`. Covers the Installed and Not installed scenarios
- [x] 2.2 Test first: run a fake detector script and parse both JSON shapes into beat and downbeat times in ms. Covers Beats and downbeats
- [x] 2.3 Test first: a failing or garbled detector raises `DetectionFailed` with its message. Covers Detector fails
- [x] 2.4 Mix the set as heard (`beat_detection.heard`, a one-clip timeline through the drill renderer): tracks at offset and gain, muted ones out, cached by content. Test it with the sine fixtures. Covers Muted track left out
- [x] 2.5 Cache the detector's answer beside the mix, with a test that the fake detector runs once, and again after a track is muted. Covers Again and Track changed

## 3. Laying detected markers (`track-markers`)

- [x] 3.1 Remove the grid: `marker_grid.lay()`, `markers.lay_grid()`, the grid route and their tests and `@openspec` references. Verify `make test` and `make scenarios` pass without them
- [x] 3.2 Test first: a pure function in `marker_grid.py` that turns beats and downbeats into laid points: bars, beats and off beats when asked, phrases every N from the first bar. Covers Bars laid, Between two markers and Beats and phrases asked for
- [x] 3.3 Test first: `markers.detect()` clears the untouched laid markers and lays by the moment rule, in one `undo.step`, inside `noting`. It drops bars within 150 ms of a hand-placed bar, phrase or section. Covers Hand bar nearby, Hand beat on a downbeat, Not two markers and Nothing found. Verify `test_undo.py` passes
- [x] 3.4 Test first: the Detecting again scenarios (Laid again, Corrected detection stays, Another stretch kept, Old grid replaced) and Retyped grid marker
- [x] 3.5 Test first: `markers.clear(manual, automatic)` in place of `clear_grid()`, in one undo step. Covers Automatic cleared, Both cleared and None of that kind

## 4. The studio (`studio`)

- [x] 4.1 Test first: `POST /studio/{group}/markers/detect` answers with the markers list, refuses with 400 or 503 and a problem message, and writes nothing on refusal. `POST .../markers/clear` replaces the grid's clear. Covers Detected from the list, Refused and Cleared from the list
- [x] 4.2 Replace the grid form in `_markers_toolbar.html` with detect bars and its beats, off beats and phrase boxes: greyed out until two markers are picked, and greyed out with a title naming `make beat-this` when the detector is missing. Add clear markers with its manual and automatic boxes, greyed out by what the set has. Covers Detect form, No detector and Boxes follow the set
- [x] 4.3 In `markers.js`, replace the grid's code: send the two picks and the boxes with detect, show it busy, take no second press, swap in the answer. Check it by hand in Chromium with the fake detector
- [x] 4.4 In `docs/user-guide.md`, replace the grid with detect bars and clear markers. In AGENTS.md's architecture, add `domain/beat_detection.py` and describe `marker_grid.py` again

## 5. Integration

- [x] 5.1 With the real beat-this installed, detect a stretch of a set with a recording and stems, then correct, detect again, clear automatic markers and undo, checking that corrected bars stay. Then run `make qa`

## Workflow follow-up

- Archive the change in the implementation PR, add the `@openspec` references, and mark the PR ready.
- Close #69 with the spike's numbers.
