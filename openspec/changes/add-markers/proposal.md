# Proposal: markers in the app

Not accepted yet. This was Phase 6 of the practice app plan and step 2 of the loop script
plan, moved here as they were decided. Issues: #26, #27, #28.

## Why

A tune has to be marked up in Transcribe! and exported before a loop can be written for
it, and correcting one bar line means exporting again. It is the last step that leaves the
app.

## What Changes

- The bars, beats and cues of a tune are marked in the page: tapped while it plays, dragged
  straight, named and deleted.
- Markers belong to the track set, so every stem shares them, and every loop on the set reads
  them. A loop no longer names a marker file of its own.
- A Transcribe! export is imported once, and the markers can be exported in the same format.
- Two bar markers and a meter are enough to lay a grid over the whole tune, to correct by hand.
- Two new kinds of marker, phrases and off beats, which loop scripts can name.

Not in this change: guessing beats from the sound. It starts with a spike (see the design) and
gets a change of its own if the spike works.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `markers`: markers are stored, edited, laid out as a grid, imported and exported.
- `loops`: a loop reads the markers of its track set.
- `loop-scripts`: phrases and off beats can be named.

## Impact

- Database: a migration for the markers, and one that imports the export each stored loop names.
- `music_tools/loop.py`: `Score.build` takes markers from the database as well as from a file.
- `domain/loops.py`, `web/routes/`, the player's JavaScript, and `docs/user-guide.md`.
- No new dependency.
