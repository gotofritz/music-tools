# Design

## Context

`marker.kind` is one of section, phrase, bar, beat and offbeat, enforced by a CHECK in `010_marker.sql`. `marker_names` counts off beats on their own with the letter O, and `markers.rank` puts them below beat. `loops.py` makes an off beat at a loop's free end. The studio's tools, keys, show boxes and change-type menu list the kinds. Detection lays off beats as laid markers (`laid = 1`).

## Decisions

### Cue is a kind, not a flag

A cue is a sixth value of `kind`, stored as `cue`. It counts alone like an off beat, with the letter C, and ranks 0 with the off beat. A flag on off beats would keep one counter for two meanings, and the O names would still mix them.

### The score ignores cues

The loop-script score reads sections, phrases, bars and beats only, so it already skips anything else. A script can still name a cue (`[C1:C2]`), because names come from `marker_names` for every kind.

### The migration rebuilds the table, with foreign keys off

SQLite cannot change a CHECK in place. `016_cue.sql` makes `marker_new` with the new CHECK, copies the rows (a hand-placed `offbeat` becomes `cue` on the way), drops `marker`, renames `marker_new` and recreates its index. `loop` refers to `marker` with ON DELETE CASCADE, so with foreign keys on, dropping `marker` would delete every loop. `PRAGMA foreign_keys` does nothing inside a transaction, so `migrate.py` learns one thing: a migration whose first line is `-- foreign keys: off` runs with `PRAGMA foreign_keys = OFF` around its transaction, runs `PRAGMA foreign_key_check` before COMMIT, and fails if that finds a row. This is the procedure the SQLite documentation gives for schema changes.

The undo triggers on `marker` are made by `undo._ensure_triggers` from the columns, so they go with the old table and are made again for the new one at the next step. The migration drops them explicitly first.

### Drills are told, in SQL

For each set that had a hand-placed off beat, the migration appends one line to the note of each of its drills: "off beats placed by hand are now cues: O names are now C names". A migration cannot run `marker_names`, so it cannot list each rename. The line is as specific as SQL allows, and the player sees it where they already look. The text of a drill is never rewritten.

### The undo history is cleared

A step from before the upgrade holds rows with `offbeat`, so undoing it would bring the old kind back. The history only holds today's steps, so clearing it loses little. The migration deletes from `undo_step`, and `undo_row` goes with it by cascade.

### The studio

- `mixer.js`: the tool `c`, in the fieldset after off beat. The canvas draws a cue as a short full-height tick in its own colour, so it doesn't look like an off beat.
- The show row and change-type menu come from `KIND_WORDS`, so cue appears in both once it is in the kinds. `app.css` gets `.hide-cue .marker-cue`.

## Risks

- **The rebuild loses rows.** A migration test builds a database at version 15 with markers of every kind, loops on hand-placed off beats and a drill, runs the upgrade, and checks every row.
- **The user's existing O names in drills stop working.** The drill note says so, and the drill check already reports a name it doesn't know.
