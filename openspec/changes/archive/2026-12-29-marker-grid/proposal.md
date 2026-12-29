## Why

Marking every bar and beat of a tune by hand, even by tapping, is slow, and taps
wander. Most tunes this is for keep one tempo: two bars marked well and a meter
are enough to place the rest (#109). Hand-placed markers must survive, and laying
the grid again after fixing a bar must not pile up duplicates.

## What Changes

- **Lay a grid** from two bar markers, picked in the markers list, and a meter: beats per
  bar (default 4), bars between the two picks (default 1, so far-apart picks give a
  steadier tempo), off beats (on or off) and a phrase every N bars (default 4, 0 for
  none). It lays bars, beats, off beats halfway between beats, and phrases, forwards
  to the end of the tune and backwards to its start, counting phrases from the first
  pick.
- The grid's markers are ordinary markers: named, numbered, looped and scripted like
  any other. Each one remembers that the grid laid it.
- Where a grid point falls on a marker's moment, the moment rule decides, as for a
  tap: the grid never moves, renames or removes a marker placed by hand.
- **Laying again** first removes the markers the last grid laid and nobody touched
  since, then lays the new grid. A grid marker that is moved, renamed or retyped
  becomes a hand-placed marker and stays.
- **Clear grid** removes the untouched grid markers alone.
- Each lay or clear is one undo step, and leaves the note on the set's drills, as any
  marker write does.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `track-markers`: laying and clearing a grid, and which markers it may replace.
- `studio`: the grid's controls under the markers list.

## Impact

- Migration `015_marker_laid.sql`: `marker.laid INTEGER NOT NULL DEFAULT 0`. Already
  journaled with `marker`.
- `domain/marker_grid.py`, pure: the times and kinds of a grid from two times and a
  meter. `domain/markers.py`: `lay_grid` and `clear_grid`, and move, rename and retype
  clearing `laid`.
- A route each for lay and clear, answering with the markers list as other marker
  writes do; a small form under the markers list; `markers.js` sends the two picks.
- `docs/user-guide.md`: laying a grid.
