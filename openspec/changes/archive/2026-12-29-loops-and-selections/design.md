## Context

Markers are rows of `marker` (set, kind, time, custom name); their shown names are worked out
by `marker_names` and never stored. The studio's player already loops a span dragged with the
playhead tool (`mixer.js`: `span`, `transport.setLoop`), forgotten on reload. The loops list is
a placeholder. The markers list selects rows in `markers.js` and sends every marker write.

## Goals / Non-Goals

**Goals:** loops kept per set as two markers; made by tool, from selected markers, or from a
selection; listed, merged, deleted, played; all undoable.

**Non-Goals:** naming loops in scripts (`script-names-and-ranges`); custom loop names; loops on
one stem only; editing a loop's ends in the list (delete and make it again).

## Decisions

- **Table.** `loop(id, group_id, start_marker_id, end_marker_id, created_at)`, each marker id
  nullable (null start is START, null end is END), `ON DELETE CASCADE` from `marker` and
  `media_group`, and a unique index on `(group_id, coalesce(start, 0), coalesce(end, 0))`.
  It goes in `undo.JOURNALED`, so a marker deleted with its loops comes back with them.
- **Ends are markers, not times.** The route takes `start` and `end`, each a marker id or
  `START`/`END`. A blank one is the 400 "a loop runs between two markers". So snapping is the
  page's job (it knows the pixels) and the refusal is the server's.
- **Name and span are worked out** in `domain/loops.py` from `markers.for_group`: the shown
  names joined by " – ", the times in order (so a crossed loop still plays forwards). END's time
  is the set's length, as the drills read it (`renders.duration_seconds` of the first track).
- **Merging** deletes the selected loops and makes one from the earliest start to the latest
  end, unless that loop exists, in one step: "merge 2 loops".
- **Page.** `_loops_list.html` (`div#loops-list`) answers every loop write, as the markers list
  does. `loops.js` keeps its selection and sends merge and delete; a double-click sets the
  player's span (`window.studioPlayer.loopOver(start, end)`, added to `mixer.js`). The loop tool
  remembers its first click's marker until the second. Option-drag snaps each end to the marker
  nearest in time. **Save as loop** sits by the loop checkbox and saves any span:
  `POST /studio/{g}/loops/span` with its two times, where each end takes the marker on its
  moment, START or END at the tune's ends, or an off beat made there, all in one step. It
  answers with the loops list and the markers list out of band. With a span, **fit** zooms to
  it, 30 px clear of each edge. With JavaScript off, there is no span to save.
- **Create loops** under the markers list posts the selected markers' ids to
  `POST /studio/{g}/loops/run`, answered with the loops list.

## Risks / Trade-offs

- [Option-click on a Mac canvas is free; in some Linux desktops Alt-drag moves the window] →
  only Option/Alt is spec'd; Shift could be added later.
- [A crossed loop surprises] → its name is still in start, end order as made; the span is in
  time order. The hand check covers it.
