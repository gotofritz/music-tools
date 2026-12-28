# Tasks

Tests first in each: rename or write the test, see it fail, then rename the code. `make qa` at the
end of each group.

## 1. Database

- [x] 1.1 Migration test first: a database at 007 with a stored script, then 008, finds a `drill` row with the same id, group, name, source and marker path, and no `loop_script` table; verify with `make test ARGS=tests/test_migrations.py`
- [x] 1.2 Add `008_drill.sql` (rename the table, drop `loop_script_group`, create `drill_group`), and rename `LoopScript` to `Drill` and the repository's loop functions to drill ones; verify the repository tests pass

## 2. Domain and rendering

- [x] 2.1 Rename `domain/loops.py` to `domain/drills.py`, `LoopProblem` to `DrillProblem`, and `domain/loop_render.py` to `domain/drill_render.py`, with `tests/test_loops.py` and `tests/test_loop_render.py` renamed to match; verify with `make test ARGS="tests/test_drills.py tests/test_drill_render.py"`
- [x] 2.2 Reword the docstrings and comments that call a stored script a loop in `media.py`, `render.py` and `models.py`, leaving the comments in migrations 002 and 006 as they are; verify `make lint` passes

## 3. Web

- [x] 3.1 Route tests first for `/groups/{id}/drills`, `/drills/{id}`, `/drills/{id}/check`, `/drills/{id}/audio` and `/drills/{id}/delete`, and a 404 for `/loops/1`; then rename `web/routes/loops.py` to `drills.py` and register it; verify with `make test ARGS=tests/test_web.py`
- [x] 3.2 Rename `loops.html`, `loop.html` and `loop_editor.js` to drill names, the page text ("Drills", "New drill", "No drills for this one yet"), the CSS classes, and the card's link in `_media.html`; verify a route test reads "drills" on the card and on both pages
- [x] 3.3 Check by hand: open a set's drills, open one, edit it, check it, render it and play it

## 4. Command line

- [x] 4.1 CLI tests first for `practice drill`, then rename the command, its help and its messages; verify with `make test ARGS="tests/test_cli.py tests/test_cli_parity.py"`

## 5. Docs and specs

- [x] 5.1 `docs/user-guide.md`: a stored loop is a drill, the page and command are renamed; the language and its loop variables keep their names; verify by reading the sections the grep in 5.3 lists
- [x] 5.2 AGENTS.md architecture section: `domain/drills.py` and `drill_render.py`, "Drills hang off the group"; verify by reading it
- [x] 5.3 `grep -rni loop music_tools tests docs/user-guide.md AGENTS.md`, and confirm each hit is the language, `loop.py`, a loop variable, the player's loop or a migration before 008

## Workflow follow-up

- Archive the change (`retire_capabilities` deletes the `loops` spec), rename the `today-page` "Loops" scenario to "Drills" in the main spec, and move every `@openspec loops#…` and `today-page#loops` reference in the tests to `drills#…` and `today-page#drills`, so `make scenarios` passes.
- Mark the PR ready for review.
