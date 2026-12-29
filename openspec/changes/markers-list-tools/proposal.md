## Why

The markers list is where a tune's markers get tidied, and some of that tidying is
still slow or impossible (#105):

- A wrong kind can only be fixed by deleting the marker and placing it again.
- With a grid laid, the beats bury the bars you want to find.
- Jumping to a marker needs a double-click on the right spot.
- Delete is only a key.
- Zooming the lanes needs the mouse, or keys that are far from the arrows.

## What Changes

- **A play icon** (▶) starts each marker row. A click moves the playhead to that marker, and playing carries on if it was playing. The double-click stays.
- **Change a marker's kind** from a pulldown in its kind cell, which offers section, phrase, bar, beat and off beat. Unlike a tap, a change of kind may lower a marker as well as raise it. It keeps the marker's time and custom name, renumbers the markers after it, and takes one undo step.
- **Change type** sits in the markers toolbar beside create loops, and shows when two or more markers are selected. It sets all of them to one kind in one undo step.
- **Delete** sits in the toolbar too, and deletes the selected markers, as the Delete key does.
- **A filter** in the toolbar has a checkbox for each kind, all ticked to start with, to show any of them or none. START and END always show.
  - The filter is page state: it is kept while the list redraws, and it is not saved.
  - The waveform still draws every marker.
  - A marker that the filter hides is no longer selected.
- **Cmd+→ and Cmd+← (Ctrl on other systems)** zoom the lanes in and out, beside `+` and `-`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `track-markers`: changing the kind of one marker or several.
- `studio`: the play icon, the kind pulldown, change type, delete, the filter and the zoom keys.

## Impact

- `domain/markers.py`: `retype(conn, *, group_id, marker_ids, kind, now)`, with one step for one marker or several. It clears `laid`, as other edits do, and leaves the note on drills.
- A route `POST /studio/{g}/markers/kind` (`id[]`, `kind`) that answers with the markers list.
- `_markers_list.html`: the play button and the kind `<select>`.
- `_markers_toolbar.html`: change type (a kind pulldown and a button), delete, and the filter checkboxes.
- `markers.js`: the filter (a class on the list, so that the rows stay for the canvas), change type and delete.
- `mixer.js`: the Cmd/Ctrl arrow keys.
- `docs/user-guide.md`: the markers list and the zoom keys.
- No migration.
