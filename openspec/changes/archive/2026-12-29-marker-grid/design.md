## Context

Markers are rows of `(group, kind, at_ms, name)`; names are worked out by
`marker_names`, and every write goes through `domain/markers.py` inside one undo step
that also notes changes on the set's drills. The moment rule (one marker per 50 ms; a
higher kind raises a lower one in place) already decides what a tap does on a marker.

## Goals / Non-Goals

**Goals:** a steady grid from two picks; hand markers kept; laying again replaces
only what the grid laid; one undo step.

**Non-Goals:** tempo changes inside a tune (lay it in parts later, or by hand);
beat detection (the spike, #69); sections; meters with uneven beats.

## Decisions

- **The two picks are bar markers** of any bar kind (section, phrase, bar). Their gap
  divided by "bars between" is the bar length, which must be at least 200 ms; beats
  are an equal share of it. Anything else is refused with a plain message.
- **`marker_grid.lay(first_ms, second_ms, bars, beats, offbeats, phrase_every,
  length_ms)`** is pure and returns `(kind, at_ms)` in time order. Bar times are
  `first + k * bar` for every whole `k` that lands in `[0, length]`, rounded to the
  millisecond only at the end, so that the grid does not drift. A bar is a phrase
  when `k % phrase_every == 0`.
- **The two picks themselves are not laid again**: their moments already hold a bar or
  higher, so the moment rule leaves them as they are.
- **`laid` is a column, not a table.** A grid marker is a marker. `move`, `rename`,
  `nudge` and a raise by the moment rule set `laid = 0`, so a marker someone touched
  is theirs. A grid point that lands on a marker already there leaves it, and does not
  mark it laid.
- **Laying again** deletes the set's `laid` markers, then lays, inside one step. A loop
  that held a deleted grid marker goes with it (the `loop` foreign key cascades), as
  with any delete; undo brings both back.
- **Off beats** sit halfway between consecutive beats, including the last beat of a
  bar and the next bar.
- **The form** sits under the markers list beside **create loops**: beats per bar,
  bars between, off beats, phrase every, and **lay grid**, enabled with exactly two bar
  markers picked; **clear grid** when the set has laid markers. Without JavaScript the
  form needs the two marker ids, so it is a JavaScript-only control, like create loops.
- **Labels:** "lay a grid of 64 bars", "clear the grid".

## Risks / Trade-offs

- A long tune at four beats with off beats is a few thousand rows → one insert each
  inside one transaction is fast enough at this size; the list is long, which #105's
  kind filters will help with.
- The tempo drifts in a live recording → "bars between" across a long stretch averages
  it; tunes that move need markers by hand, as now.
- Laying again deletes grid markers loops may hold → only untouched ones, and undo
  restores them.
