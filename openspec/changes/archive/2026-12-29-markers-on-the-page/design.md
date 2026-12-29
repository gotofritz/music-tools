## Context

The studio (`studio.html`, full width since PR 90) has the player (`_player.html`, driven by
`mixer.js` over `transport.js`), and under the drills list the markers and loops lists side by
side, both placeholders. `domain/markers.py` adds, moves, renames and
deletes one marker at a time, each an undo step, and `marker_names` works out the names. The
canvas maps x to tune seconds already: `at(event)` in `mixer.js`, so a click or a drag is a
time in the set.

## Goals / Non-Goals

**Goals:**
- Make, see and edit markers in the studio, with taps, clicks, drags, the list and the keys.
- Every write a form field or an `hx-*` request answered with HTML; the canvas draws what the
  list says.

**Non-Goals:**
- Loops, selections, Option-drag snapping and the loop tool (change 8). The existing drag to
  loop a span stays with the playhead tool.
- Drills reading these markers (markers-replace-transcribe).
- Design: fieldsets and plain lines, as elsewhere.

## Decisions

- **The list is the source the canvas draws from.** `_markers_list.html` renders each marker as
  a row with `data-id`, `data-at-ms`, `data-kind` and `data-name`; every marker write answers
  with that fragment, and `mixer.js` re-reads it on `htmx:afterSettle`. One truth, no JSON, and
  the canvas can never show a marker the database does not have.
- **Canvas writes go through `htmx.ajax`** aimed at `#markers-list`, so a placed, tapped or
  dragged marker redraws the list and the undo button the same way a form does.
- **Taps are queued in the page** and sent when the queue is 1 s old or playback pauses, as
  repeated `kind` and `at_ms` fields. The domain's `add_many` adds them in order inside one
  outer step labelled "tap N markers"; each goes through the moment rule. The delay is
  subtracted in the browser, never below 0, and kept in `localStorage`: it is how this
  machine's audio and this player's hands lag, not part of the tune.
- **Nudge and delete of several** are `POST /studio/{group}/markers/nudge` (ids and `by_ms`) and
  `.../delete` (ids). `nudge` checks every new time against the markers that are not moving, and
  refuses the whole nudge if any would collide or go below 0: a half-done nudge would be worse
  than none.
- **Times in the list** are shown as `m:ss.mmm` and accepted as that or as plain seconds
  (`65.5`), parsed by a small pure helper in the route module; anything else is a 400.
- **Keys** join the studio's handler in `mixer.js`. While playing, a marker letter taps; while
  stopped it picks the tool; Esc picks the playhead. The list's own keys (arrows, Delete) are
  in `markers.js` and act only when the list holds a selection and focus is not in a box.
  Selection is page state, kept as a class on the rows and restored by id after a redraw.
- **Dragging**: with the playhead tool, a mousedown within 4 px of a marker line grabs it; the
  line follows the mouse and the mouseup sends `PATCH /markers/{id}` with `at_ms`. Elsewhere a
  mousedown seeks or loops, as now.
- **The tools sit above the player**, as the plan's layout has it, in a fieldset like the
  lists. The time axis is drawn for a lone file too, so its markers have names.
- **Drawn**: a 1 px line per marker across each lane, 2 px for phrases and 3 px for sections,
  off beats dashed, and the shown name on the axis, skipped where it would overlap the last.

## Risks / Trade-offs

- [Many markers on a long tune make the list long] → it scrolls inside its fieldset; the grid
  that lays bars and beats in one go is change 10.
- [A tap lost if the page is closed before the batch is sent] → the batch is sent on pause and
  on `pagehide`, and is at most a second of taps.
- [Undo reloads the page, which stops playback] → as everywhere today; acceptable for now.
- [The canvas is checked only by hand] → the routes and the domain are tested; the last task is
  the hand check.
