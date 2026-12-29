## Why

The markers list calls a bar M7 and a beat B27, but a script still says `BAR7` and
`BAR7.B3`, and cannot name a section, a phrase, an off beat or a beat counted across
the tune. A script should name markers the way the list does (#107). A range also
always runs to the *end* of its last unit, so "up to the chorus" cannot be written.
And a drill is text that is never rewritten, so when its set's markers are
renumbered, nothing says it may now play something else.

## What Changes

- A script names a marker by any of its names: `S2`, `P3`, `M7`, `B27`, `O4`, its
  custom name, or any alias (P2 is also M3 and B9). `M7.B3` is beat 3 of bar 7.
  A section runs to the next section, a phrase to the next phrase or section, and so
  on down; an off beat is a point, like START and END.
- **BREAKING** `BAR7` and `BAR7.B3` go. A script that still says them gets an error
  that names the replacement (`write M7`). In a lane that runs in each bar, `B3`
  still means the bar's own third beat.
- `[a..b]` runs from the start of `a` to the start of `b`, beside `[a:b]`, which runs
  to the end of `b`.
- When a write renumbers or renames markers that a script could name, every drill
  of that set gets a note that says what changed ("a new bar before M7: check that
  the drill still plays what you meant"). The note shows over the script in the
  studio and in the drills pulldown, and goes when the drill is saved or the note is
  dismissed. Dismissing is an undo step; undoing the marker write takes the note
  back off.
- The editor's "what can be named" lists the counted names the set has.
- Stored drills are not rewritten. One that says `BAR` shows the error until edited.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `loop-scripts`: names, `..` ranges, and the errors that name the score's markers.
- `drills`: what the editor lists as nameable, and the note when markers change.

## Impact

- `domain/loopscript/score.py` and `compile.py`; `parse.py` and the tokens for `..`.
- `domain/marker_names.py`: a pure diff of two sets of names, for the note.
- `domain/markers.py` and `domain/loops.py` (whose span save makes off beats): every
  marker write adds the note. `domain/drills.py`: the note, dismiss, clear on save.
- Migration `014_drill_note.sql`: a nullable `note` on `drill`. `drill` is already
  journaled, so undo covers it.
- The studio editor and drills pulldown templates, one route to dismiss.
- `docs/user-guide.md`: every `BAR` example, the names, `..` and the note.
