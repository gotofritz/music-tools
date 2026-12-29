# Tasks

Tests first in each: a failing test, then the code. Each test names its scenario with
`# @openspec`.

## 1. Names in scripts

- [x] 1.1 `Score` keeps every marker's aliases and spans from `marker_names.names`; sections, phrases and beats span as designed, off beats are points
- [x] 1.2 The compiler resolves `S`, `P`, `M`, `B`, `O`, custom names and `<bar>.B<k>`; `BAR` gives the error with its replacement; errors list the names the set has
- [x] 1.3 `[a..b]` in the parser and the compiler

## 2. The note

- [x] 2.1 `marker_names.changes`: one line per change a script could notice, none for a harmless add or move
- [x] 2.2 Migration `014_drill_note.sql`; every marker write, and the span save's off beats, adds the note in the same undo step; undo takes it off
- [x] 2.3 Saving clears it; the dismiss route, an undo step; the editor shows it over the script and the pulldown marks the drill
- [x] 2.4 The editor's "what can be named" lists the counted names

## 3. Done

- [ ] 3.1 User guide: every `BAR` example, names, `..`, the note; AGENTS.md if a boundary moved
- [ ] 3.2 Check by hand: a script with `M`, `B`, `O` and `..` rendering, a tap that renumbers and the note it leaves, dismiss and undo
