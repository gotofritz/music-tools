## Context

Drills read bars, beats and cues from a Transcribe! export (`loop.py` builds a `Score`).
The plan replaces that with markers the app makes itself, on the studio's canvas, in three
changes: this one (the model), markers-replace-transcribe (drills read them) and
markers-on-the-page (the tools). A track set is a `media_group`; drills hang off it, and so
will markers. Every write is an undo step, journaled by triggers on the tables in
`undo.JOURNALED`.

## Goals / Non-Goals

**Goals:**
- A `marker` table and the four writes, each an undo step.
- The one-per-moment rule, enforced in the domain.
- Names as a pure function of a set's markers: shown name and every alias.

**Non-Goals:**
- Any page, route or script syntax (changes 7 and 9).
- Reading markers into a `Score` (change 6).
- Batches of taps and the tapping delay (change 7). `add` takes one marker.

## Decisions

- **Times in whole milliseconds** (`at_ms INTEGER`). Taps are good to tens of milliseconds and
  the renderer counts frames, so a millisecond is fine enough, and integers compare exactly:
  the 50 ms rule needs no float tolerance. Alternative, seconds as REAL: rounding in every test.
- **Kinds as text with a CHECK** (`section`, `phrase`, `bar`, `beat`, `offbeat`), ranked in
  code. Readable in a dump.
- **START and END are not rows.** They are the set's ends, known from its length when a script
  is compiled. Here they are only reserved names.
- **Names are computed, never stored** (`domain/marker_names.py`, pure: no I/O). It takes the
  markers in time order and returns, for each, the shown name and its aliases; the shown name
  is the custom one or the counted one. Storing numbers would mean rewriting rows on every
  insert, and journaling all of them.
- **Off beats rank lowest for the moment rule.** The plan says an off beat and a beat never
  share a moment; ranking it lowest gives that with one rule: an off beat near anything does
  nothing, anything near an off beat raises it. Raising keeps the marker's id, time and custom
  name, so later loops that hold it keep holding it.
- **A raise or a no-op answers with the marker that is there**, so a caller (a tap, later)
  always learns which marker it hit. A no-op records no undo step (an empty step is dropped).
- **A custom name may not look like a counted one** (`^[SPMBO]\d+$`, any case) nor be START or
  END, and must be unique among the set's custom names and current aliases, so a script name
  always means one marker. Names are compared case-insensitively, as scripts will be.
- **Move refuses a collision** rather than merging: a drag that lands on another marker is a
  mistake to show, not to resolve silently.
- **Labels** name the marker as shown after the write: "add M3", "raise B9 to P2", "move M3",
  "rename P2 to chorus", "delete M3".

## Risks / Trade-offs

- [A rename can clash later: an insert makes another marker's counted alias equal a custom
  name] → impossible, as custom names cannot look like counted ones.
- [Markers past the end of the audio] → not checked here (the domain does not probe lengths);
  a script compiled in change 6 ignores what is past the end, and the canvas cannot place one.
- [Nothing reads markers yet] → the model is covered by its own tests, and change 6 follows.
