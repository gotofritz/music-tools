## Why

A drill is the way to practise a passage over and over, but it is slow to write for the simplest
case: "loop bars 5 to 9 while I play along". The player can already loop a span dragged on the
waveform, but the span is forgotten on reload and has no name. Loops make that span a thing of
the set, between two of its markers, so it can be kept, listed, played again and, in a later
change, named in a script.

## What Changes

- **Loops are pairs of markers** on a track set: a start and an end, either of which may be the
  set's START or END. A loop holds its markers, so it follows a marker that is moved, renamed or
  renumbered, and goes when either marker is deleted (undo brings both back).
- **The loops list** in the studio (the placeholder goes): one row per loop, named after its
  markers (`M5 – M9`) with its times, in time order. Rows select as the markers list does
  (click, Cmd-click, Shift-click); **merge** replaces the selected loops with one from the
  earliest start to the latest end, and **delete** (or Delete/Backspace) removes them. A
  double-click on a row plays that loop.
- **Three ways to make one**, each one undo step:
  - **The loop tool** (`L`), beside the marker tools: two clicks on the waveform, each snapped
    to the nearest marker; a click with no marker near it is refused.
  - **Create loops** under the markers list: one loop for each pair of adjacent selected markers.
  - **Save as loop** in the player's controls, for the span dragged on the waveform. A plain drag
    is freeform, as today; an **Option-drag** snaps both ends to markers. Any selection can be
    saved: an end on no marker gets an off beat made there. With a selection, **fit** zooms to it.
- A loop on the same two markers as another is refused.

## Capabilities

### New Capabilities

- `loops`: loops as pairs of a set's markers; making, merging and deleting them; what happens
  when a marker moves or goes.

### Modified Capabilities

- `studio`: the loops list replaces its placeholder; the loop tool; create loops from the
  markers list; snapping drags and save as loop.

## Impact

- Migration `013_loop.sql`: a `loop` table (set, start marker, end marker, either null for
  START/END), cascading from markers and sets; journaled for undo.
- `domain/loops.py`, `db/repository.py`, `web/routes/loops.py`, `_loops_list.html`.
- `mixer.js` (the loop tool, Option-drag, save as loop, double-click to play), `markers.js`
  (create loops), a `loops.js` for the list's selection; all on the studio only.
- User guide: the studio and a new loops section. AGENTS.md lists the new files.
- Scripts do not name loops yet: that is `script-names-and-ranges`.
