## Why

The studio now makes and edits a track set's markers, but a drill still reads its bars and
beats from a Transcribe! export named when the drill is made. Two sets of markers for one tune
disagree sooner or later, and Transcribe! was only ever scaffolding. Drills should read the
markers the studio shows, and the marker-file reading should go.

## What Changes

- **The score a script names is built from the set's markers**: every section, phrase and bar
  opens a bar, numbered from 1 in time order, and every beat is a beat of the bar it falls in.
  Times are the tune's own: no first-marker shift. A marker's custom name names its bar or
  beat. Off beats are not read yet (change 9 names them).
- **The score runs to the end of the tune.** Anything before the first bar is not a bar, but
  `START` still names 0, so `[START:M1]` plays an intro.
- **New drill** takes only a name: the marker-file box goes from the form.
- A set with no bar markers yet: the editor says so and points to the marker tools.
- **BREAKING** for the marker files, not for drills: the drills' `marker_path` column goes in a
  migration, but the drills and their scripts stay. A script naming `BAR3` still means the third
  bar; one naming a cue (a Transcribe! text block) shows an error until it is edited.
- **Removed**: `parse_markers` and `loop.py` with it (the `Score` moves into
  `domain/loopscript/`), cues, the pickup bar 0, the "usual length" rule, the closing-barline
  rule, the first-marker shift, and the click exceptions `drills.py` translated. The
  "old drills" parity test, which replayed the retired `loop` command over a Transcribe! file,
  goes too.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `markers`: from "read a Transcribe! export" to "the score built from a set's markers".
- `drills`: a drill reads its set's markers; no marker file on the form; no bars is a problem.
- `loop-scripts`: no cues in ranges; the old-drills requirement goes.

## Impact

- `music_tools/loop.py` deleted; `Score`, `Bar`, `Beat` move to `domain/loopscript/score.py`,
  built from `Marker` rows.
- `domain/drills.py`: `_context` reads `markers.for_group`; `create` loses `marker_path`.
- Migration `011_drill_marker_path.sql`: drop `drill.marker_path`.
- `web/routes/drills.py`, `studio.html` (the new-drill form), `_studio_editor.html` (the
  markers line becomes the bar range).
- Tests: `test_score.py`, `test_loopscript.py`, `test_drill_render.py` and the fixtures build
  scores from marker rows; `test_cli_parity.py` and `fixtures/*.txt` go.
- User guide: drills read the studio's markers; Part 2's "Marking up the snippet" is rewritten
  for the studio.
- AGENTS.md: the architecture lines on `loop.py` and click.
- Differs from the plan in one thing: the plan said to delete the stored drills. Their scripts
  are text that mostly still works, so this keeps them and drops only the marker path.
