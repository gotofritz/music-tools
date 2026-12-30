# Design

## Context

Drill scripts are parsed by `loopscript/parse.py` against a `Score` (the set's markers as bars of beats, every marker by its names) and compiled to a `Timeline`. They never write. Every marker, loop and drill write already exists in the domain, each in its own `undo.step`, and `undo.step` nests.

## Goals / Non-Goals

**Goals:** one run, one undo step; the drill scripts' names and ranges, unchanged; errors with a line and column, as drill scripts give them.

**Non-Goals:** variables, loops or conditions in command scripts; editing the exercise or its media; keeping a history of runs; laying a grid (the toolbar already does).

## Decisions

- **A separate box, not a mode of the drill editor.** A drill's text is stored and rendered; a console's is run and thrown away. Putting both in one editor makes it too easy to run a drill or save a command. Alternative: a "run once" entry in the drills pulldown. Rejected for that reason.
- **Statements, not a function-call syntax.** `M3 += 2.933s` and `loop [M5:M9]` read like the drill scripts and need no parentheses or quoting beyond names with spaces. The issue's `loop("my loop") = …` assumed loops had names; they no longer do, since a loop's name is worked out from its markers.
- **Sequential, inside one transaction.** Each command is applied as it is read, so a later line sees an earlier one's renumbering, as a console would. All of it is one outer `undo.step`, so the inner steps nest as savepoints and an error rolls the lot back. Alternative: resolve every name against the markers as they were before the run. Rejected: `del M3` then `del M3` would then mean the same marker twice, which surprises more.
- **Parse before run.** The whole script is parsed first, so a line out of shape is reported without touching anything; a name that does not resolve is reported as its line runs, and rolls the run back.
- **A run reloads the studio.** It can change the markers, the loops, the drills and the open drill's text at once, so the answer is `HX-Refresh`, as undo is, rather than four lists out of band.
- **Offsets and times use the script units**, `s` and `ms`; no `m:ss` form is added. A move onto another marker's moment is refused, as a drag is.

## Risks / Trade-offs

- [Counted names shift during a run] → The guide says so, with `del M3` twice as the example; the undo label names the run.
- [A long run is one undo step] → That is the point of it. Undo takes it all back.
- [The parser grows a second grammar] → Commands get their own small parser module; only the token rules and the range parser are shared.

## Open Questions

- Whether **run** also needs a key (Cmd+Enter). It can be added without changing the specs.
