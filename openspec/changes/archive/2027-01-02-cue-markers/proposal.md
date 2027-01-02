# Proposal

## Why

An off beat means two things today. Detection lays one halfway between two beats, which is the standard meaning. The player has also been using it for any marker that is not on the grid, such as a cue for a fill or a loop end. One kind for both meanings muddles the list, the show boxes and the names in scripts. The player chose **cue** for the second meaning.

## What Changes

- A new marker kind, **cue**: a point in the tune that is not part of the meter. Its counted names are C1, C2, … and it counts on its own, like an off beat. It ranks lowest in the moment rule, with the off beat.
- An off beat only means halfway between two beats. Detection still lays off beats.
- A loop made from a span with free ends makes cues at those ends, not off beats.
- The studio has a cue tool with the key `c`, a **cue** box in the markers toolbar's show row, and cue in the change-type menu. The canvas draws a cue differently from an off beat.
- A script names a cue as C1, and the score ignores cues as it ignores off beats.
- **Migration**: every off beat placed by hand (not laid by a detection or the old grid) becomes a cue. Its custom name stays, and its counted name moves from O to C. Each drill of a set that had such off beats gets a note saying so. The undo history from before the migration is cleared, because undoing it would bring back the old kind.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `track-markers`: the kinds gain cue, with its place in the moment rule, its names and changing kind. The migration of hand-placed off beats.
- `loops`: a loop's free ends become cues.
- `studio`: the cue tool and its key.
- `markers`: the score does not read cues.

## Impact

- `db/migrations/016_cue.sql`: rebuilds the `marker` table, whose CHECK lists the kinds. `loop` refers to `marker` with ON DELETE CASCADE, so `db/migrate.py` must run this migration with foreign keys off, then check them.
- `domain/marker_names.py` (the letter C and counting), `domain/markers.py` (ranks), `domain/loops.py` (free ends), `domain/loopscript/` (the score skips cues).
- `web/static/mixer.js` (the tool, the key and the drawing), `_markers_toolbar.html` (show and change-type come from the kinds), `app.css`.
- `docs/user-guide.md`: off beat and cue explained.
- Stacked on the detect-bars PR (141), which it builds on.
