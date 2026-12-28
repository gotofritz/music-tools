# Design: rename loops to drills

## Context

See proposal.md for why. A stored script is a `loop_script` row (migration 007), a `LoopScript`
model, `domain/loops.py` (with `LoopProblem`), `domain/loop_render.py`, the routes in
`web/routes/loops.py`, the templates `loops.html` and `loop.html`, `loop_editor.js`, and
`practice loop` in `cli.py`. About 170 lines of Python outside `loopscript` say "loop".

"Loop" also means three other things, which stay:

- the script language (`loopscript`, the `loop-scripts` spec, "the loop language" in AGENTS.md);
- the loop variables of `repeat n in 1..4`, which are loops in the programming sense;
- the player's loop in `transport.js` and `mixer.js`: the "loop" checkbox and the dragged span.
  That is the future marker loop, so renaming it now would only rename it back.

## Goals / Non-Goals

**Goals:** every name that means "a stored script that renders a mix" says drill, in code, data,
URLs, page text, docs and specs, with every drill still opening and rendering as before.

**Non-Goals:** any change of behaviour; renaming the language or `loop.py` (the Transcribe! reader,
which goes in a later change); redirects from the old URLs.

## Decisions

- **Rename the table with `ALTER TABLE`, in a new migration (008).** Migrations are append-only, and
  SQLite renames a table and its columns in place, keeping the rows and the foreign key to
  `media_group`. The index is dropped and created under its new name, `drill_group`. The table
  becomes `drill`. The alternative, copying into a new table, risks losing rows for no gain.
- **No redirects from `/loops/…`.** One user, on one machine, and nothing links in from outside.
  A redirect would be code to delete again when the new loops take the path.
- **Rename modules, not only symbols:** `domain/drills.py`, `domain/drill_render.py`,
  `web/routes/drills.py`, `drills.html`, `drill.html`, `drill_editor.js`, and the tests with them
  (`tests/test_drills.py`, `tests/test_drill_render.py`), so that a grep for "loop" finds only
  what stays. `LoopScript` becomes `Drill`, and `LoopProblem` becomes `DrillProblem`.
- **`practice loop` becomes `practice drill`.** It is retired with the whole command line in the next
  change, but until then its name should match the page.
- **Archived plans and changes are not touched.** They are history.

## Risks / Trade-offs

- [A missed rename leaves a "loop" meaning a drill] → the last task greps for it and lists every
  remaining hit, each one one of the three meanings that stay.
- [The migration runs on the real database] → a migration test opens a database at 007 with a
  stored script and checks that, after 008, it is a drill with the same id, name, source and
  marker path. `make db-dump` before upgrading, as with every migration.
- [The `today-page` "Loops" scenario can't be renamed in the delta] → renamed to "Drills" in the main
  spec, by hand, in the archive commit, with its test reference.

## Migration Plan

Migration 008 runs when the app starts, as all do. To roll back, restore the dump: there is no down
migration, as for every other one.
