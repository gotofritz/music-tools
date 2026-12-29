## Context

`Score.of` turns a set's markers into bars of beats and numbers the bars itself.
`compile.py` resolves `BAR<n>`, `BAR<n>.B<k>`, a custom name, START and END against
it. `marker_names.names` is the pure function that gives every marker its shown name
and its aliases, and is what the markers list and the loops list use. Two numberings
of the same markers is where they would drift apart.

## Goals / Non-Goals

**Goals:** one source of names for lists and scripts; `..` ranges; a note on drills
whose names may have moved.

**Non-Goals:** rewriting stored scripts to follow a renumbering; command scripts
(later, in the plan); naming loops in a script.

## Decisions

- **Names come from `marker_names.names`.** `Score` keeps, beside its bars, a table of
  every alias, lower case, to the marker's span. A marker of a nested kind spans to the
  next marker of its kind or higher, or to the end of the tune; a beat to the next
  nested marker. An off beat is a point. A custom name that clashes with a counted
  name wins, as today, so a marker someone called `M2` is that marker.
- **`<bar>.B<k>`** takes any name of a marker that opens a bar (section, phrase, bar),
  counted or custom: `M7.B3`, `P2.B1`, `chorus.B2`. A quoted name is taken whole, dot
  and all. Beat `k` is the bar's `k`-th beat, its own marker being B1.
- **Each-bar lanes keep `B<k>` relative.** Inside `bass each bar:` only `B<k>` is
  allowed, as now, and it means the bar's own beat. Everywhere else `B27` is global.
- **`BAR` gets an error, not an alias.** `BAR7` → "BAR7 is not a name any more: write
  M7". It costs one regular expression and saves the player hunting.
- **`..` in the parser.** The tokenizer already has `..` for `repeat n in 1..4`. A
  `Range` gets `to_start: bool`; `[a..b]` is that with an end. `[a..]` is an error.
  With a point at `b` the two forms are the same.
- **Errors name the markers there are**: "no bar called M19; the set has M1–M8", and
  the same for S, P, B and O. With none of a kind: "the set has no phrases".
- **The note.** `marker_names.changes(before, after)` compares two lists of names by
  marker id and gives a line per change a script could notice: a marker deleted, a
  custom name given or taken, a marker added before others of its kind ("a new bar
  before M7"), a kind changed, or a reorder ("M3 is now M4"). A marker added after the
  last of its kind, or a move that keeps the order, gives nothing. Pure, so tested on
  its own.
- **Where the note is written.** Every public marker write already sits in an
  `undo.step`. A small context manager in `domain/markers.py` reads the names before,
  runs the write, reads them after, and appends the lines to each drill's `note` in the
  same step. `loops.create_from_span` uses it for the off beats it makes. The note
  keeps at most five lines, the newest last, then "and more".
- **Clearing.** Saving a drill's script clears its note in the same step. `POST
  /studio/{g}/drills/{id}/note/dismiss` clears it as its own step, "dismiss the note on
  verse". Both answer with the editor and the pulldown, as saves do now.
- **Migration 014** adds `drill.note TEXT`. Nothing is backfilled.

## Risks / Trade-offs

- Every stored drill that says `BAR` breaks until edited → the error names the fix,
  and the user said stored drills may go. The check shows it before a render.
- A busy tapping session writes many notes → five lines, then "and more"; one dismiss.
- Global `B27` against the each-bar `B3` is two meanings of one letter → only inside an
  `each bar` lane, which is where the language already said so, and the user guide
  says it.
