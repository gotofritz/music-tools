# Design: the catalogue

## Context

See proposal.md for why. `domain/catalogue.py` already has every rule: `module_overview`,
`rename_module`, `update_module`, `archive_module`, `restore_module`, `delete_module(force=)`,
`add_exercise`, `update_exercise`, `move_exercises`, `archive_exercise`, `restore_exercise` and
`delete_exercise`. `practice module add` calls `repo.create_module` directly and leans on the
table's unique name. The module page (`web/routes/modules.py`, `module.html`, `_queue.html`,
`_exercise_row.html`) edits a row in place, moves ticked rows, archives, and lists media with
`_row_media.html`. Today's picker already lets a picked row claim START's `Practice` line
(`session.start_exercise`).

## Goals / Non-Goals

**Goals:** everything the catalogue commands do, on one page in three columns, so that the module
pages and later the CLI can go.

**Non-Goals:** removing the CLI (the next change); the studio itself (change 4 of the plan; the
card links to today's drills page until then); undo (a later change); visual design; reordering
modules by dragging (position is a number on the module card for now).

## Decisions

- **One page, `/catalogue`, with the choice in the query string** (`?module=<id>&exercise=<id>`, or
  `?module=<id>&edit=1` for the module card). A click is an `hx-get` of the columns to its right, with `hx-push-url`, so the back
  button and a reload give the same columns. Without HTMX the same links load the whole page. Ids
  rather than slugs, because a rename would otherwise break the address.
- **Columns are fragments**: `_catalogue_modules.html`, `_catalogue_exercises.html`,
  `_catalogue_card.html` (exercise or module). A write answers with the fragment it changed, and the
  columns it affects out of band (a rename redraws the column it is listed in, a due date redraws the
  exercises' order, a move redraws both lists). An id appears once per answer.
- **The module card is one form** in the second column: done posts it whole and answers with the
  exercises list (and the modules column out of band); cancel is a plain `hx-get` of the list. A
  refusal answers with the card again, its message and the values typed.
- **The exercise card is one form too**, like the module card: done posts it whole to
  `POST /exercises/{id}` (the route the running card already uses) and answers with the card and the
  exercises column out of band, since a name or a due date changes the list; cancel is an `hx-get` of
  the card. A refusal is a 4xx into the page's problem slot, so the card is not swapped and keeps what
  was typed. The raw form is read so a field the running card does not send is left alone. `_fields`
  and `_bpm` move to the catalogue routes, and `EDITABLE` gains `next_due` and `practiced_count`.
  Media, the move, archive and delete stay outside the form and act when pressed.
- **`catalogue.add_module` and `catalogue.edit_module`**, so the domain refuses a taken name with
  `InUse` instead of an `IntegrityError` from the repository, and the module card saves in one
  update. `add_module` puts the module last. `catalogue.exercise` reads one, archived or not.
- **Dragging is HTML5 drag and drop** in `app.js`, a few lines with no library: an exercise row is
  `draggable`, a module row is a drop target, and a drop sends `hx-post /catalogue/exercises/{id}/move`
  with the module id. The card's module select is the same route, and the fallback.
- **Archived ones behind a filter**: the ▽ at the top of each list column toggles `archived=1` in the
  address, and archived rows are drawn dimmed with a restore button instead of a pencil.
- **Deletes ask with `hx-confirm`**. A module's question is written by the template with its count
  of exercises, and posts `force=1`. The domain still refuses anything in the log.
- **Media on the card reuses the media routes** (`POST /exercises/{id}/media`, `POST /media/{id}/delete`)
  and a list without players. The studio link is the group's drills page.
- **HTMX first.** AGENTS.md's "Every action is a real form, which works without HTMX" becomes "every
  write is a form or an `hx-*` request; a plain-form fallback where it costs nothing." Dragging and
  in-place saving need JavaScript.
- **The module pages go in this change**, with their routes, templates and tests, and the nav's
  module links. `/modules/{slug}/move` and the row routes the catalogue doesn't reuse are removed.
  `POST /exercises/{id}/stop` stays only if something still posts to it; otherwise it goes too.

## Risks / Trade-offs

- [Forgetting to press START no longer has a fix in the page] → today, a row's stop on a module page
  with nothing running wrote the line backwards from the last one. With the module pages gone, that
  path has no button. The domain keeps it; a button for it on today is a follow-up issue.
- [Out-of-band redraws get the ids wrong] → each write's route test checks the ids in the answer
  appear once.
- [The JavaScript has no tests] → the drag and the in-place saving are checked by hand, as AGENTS.md
  says.
