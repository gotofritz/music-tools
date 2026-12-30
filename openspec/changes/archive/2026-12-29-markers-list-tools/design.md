## Context

The markers list (`_markers_list.html`, `markers.js`) has rows of name and time boxes and a kind
cell. Selection is page state in `markers.js`, and every marker write goes through `send()` and
answers with the list. The canvas (`mixer.js`) draws markers from the list's rows, never from data
of its own. The toolbar over the list (`_markers_toolbar.html`) holds create loops and the grid.
`domain/markers.py` wraps every write in `undo.step` together with `noting`, which leaves the note
on drills.

## Goals / Non-Goals

**Goals:**
- Fix a marker's kind in place, for one marker or many, in one step.
- Find markers of one kind quickly.
- One-click jumps, delete without the keyboard, and zoom from the keyboard.

**Non-Goals:**
- Filtering the waveform.
- Saving the filter.
- Filtering by name.
- Changing the kind of START or END.

## Decisions

- **A change of kind is not a tap.** The moment rule (a lower kind on a higher one does nothing) is about adding markers at a moment. Choosing a kind from the pulldown is a deliberate edit, so it can lower a bar to a beat.
  - It keeps the time, the moment and the custom name, and renumbers the markers after it.
  - It sets `laid = 0`, as a move or a rename does.
  - Picking the kind a marker already has changes nothing and records no step.
  - The step label is "make M7 a beat" for one marker, or "make 3 markers bars" for several.
- **One domain function for one marker or many:** `retype(marker_ids, kind)`. It refuses an id that belongs to another set, and it refuses an unknown kind.
- **The kind cell holds a `<select>`** styled as plain text until it is focused, like the read-only boxes. A change sends one `hx-post` to the kind route. A click on it still selects the row.
- **Change type is a kind pulldown and a button**, shown with two or more markers selected. It posts the selected ids to the same route.
- **The delete button** calls the same `send()` as the Delete key, and is disabled with nothing selected.
- **The filter hides rows with CSS**, through a class on the list for each kind that is unticked (`hide-beat` and so on). The rows stay in the DOM, so the canvas still draws every marker and the rule that the canvas draws from the list's rows still holds.
  - Unticking a kind deselects its hidden rows, so that a nudge or a delete never touches a marker you can't see.
  - The ticked boxes live in `markers.js` and are applied again after each swap of the list.
- **The play icon** is a `<button>` in the first cell. It sends the same `marker-seek` event as the double-click, so playing carries on.
- **The zoom keys:** Cmd or Ctrl with → or ← call `player.zoomIn()` and `player.zoomOut()`, with `preventDefault`, so that the browser doesn't go back. They are ignored while a text field has focus, as the other keys are.

## Risks / Trade-offs

- On macOS, Chrome uses Cmd+← for Back. The page takes the key first and prevents it. In a text field the page leaves the key alone, so it moves the caret as usual.
- A marker lowered from bar to beat drops a bar from every drill that names the bars after it. Drills get the note, as for any renumbering.
