## Why

Drills name bars and beats, and today those come from a Transcribe! export named on each
drill. The plan is for the app to make its own markers: tapped and clicked on the studio's
canvas, kept with the track set, and named the way a score is. This change is the first step:
markers in the database and the domain, with the rules that keep them tidy and the names a
script and a list will use. No page yet, and nothing reads them yet.

## What Changes

- **Markers on a track set**: a time, a kind (section, phrase, bar, beat or off beat) and an
  optional custom name. They belong to the set, are shared by every track, and go with it.
- **Add, move, rename and delete**, each one undo step.
- **One marker per moment**: within 50 ms of another, a lower kind does nothing and a higher
  kind upgrades the one there in place. An off beat and anything else never share a moment.
- **Names, worked out, never stored**: each kind has a counter that starts at 1 and never
  resets, and a marker raises its own and every one below it. The list shows one name; a
  marker answers to all of its names (P2 is also M3 and B9). A custom name replaces the shown
  name and keeps the kind. Adding or deleting renumbers what follows, because nothing is stored.
- `START` and `END` are reserved: they are the ends of the set, are not stored, and no marker
  can be called them.

## Capabilities

### New Capabilities

- `track-markers`: a track set's markers, the rules for adding and moving them, and their names.

### Modified Capabilities

- `undo`: marker edits are steps like any other.

## Impact

- Migration `010_marker.sql`: a `marker` table, cascading from `media_group`.
- `domain/models.py` gains `Marker`; `db/repository.py` its SQL; `domain/marker_names.py` the
  pure numbering; `domain/markers.py` the writes, each in `undo.step`; `marker` joins
  `undo.JOURNALED`.
- No route, template or user-guide change: there is nothing to see yet. The Transcribe! reader
  (`loop.py`, the `markers` spec) stays until markers-replace-transcribe.
