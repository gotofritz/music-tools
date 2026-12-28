# Design: manage the catalogue in the browser

## Context

See proposal.md for why. `domain/catalogue.py` already has every rule: `module_overview`,
`rename_module`, `update_module`, `archive_module`, `restore_module`, `delete_module(force=)`,
`restore_exercise` and `delete_exercise`. The CLI calls them; no route does. Module add is the
exception: `practice module add` calls `repo.create_module` directly, and leans on the table's
unique name. A row's in-place edit (`PATCH /exercises/{id}`) takes only `EDITABLE = name, speed,
target_bpm, style, notes`.

## Goals / Non-Goals

**Goals:** everything the catalogue commands do, done from the page, as real forms that work
without JavaScript, with in-place editing where the module page already uses it.

**Non-Goals:** removing the CLI (the next change); new catalogue rules; undo (a later change); a
design pass on the pages.

## Decisions

- **A `/modules` page, not module management on today or in the nav.** It mirrors `module list`,
  holds the archived modules, which have no page of their own, and keeps today minimal, as the plan
  wants. The nav gets one more link.
- **`catalogue.add_module`**, so the domain decides a taken name (raising `InUse`, which the routes
  already turn into a message) instead of an `IntegrityError` from the repository. It is the only
  domain addition. Position defaults to last.
- **Routes in a new `web/routes/catalogue.py`** for modules: `GET /modules`, `POST /modules`,
  `PATCH|POST /modules/{id}`, `POST /modules/{id}/archive`, `/restore` and `/delete`. Rows stay in
  `web/routes/modules.py`: `POST /exercises/{id}/restore` and `/delete`. The module page is found by
  slug and modules by id elsewhere, as rows are.
- **In-place module edits reuse the row pattern**: text until clicked, `hx-patch` per box, the raw
  form read so a missing field is left alone. A rename answers with an `HX-Location` (or a redirect
  without HTMX) when the slug changes, since the page's links move.
- **Due date and count join `EDITABLE`.** The due date is an `<input type="date">`; blank clears it.
  The count must be a whole number of 0 or more, refused with a message otherwise. Saving either
  redraws the queue, because the order may change.
- **Deleting a module with rows** posts `force=1` from a button whose `hx-confirm` names the row
  count. Without JavaScript there is no question, the same as archiving a row today; the refusal for
  a practised row still holds either way.
- **Archived rows** are a second table under the queue, read-only except restore and delete.

## Risks / Trade-offs

- [The no-JS path skips confirmations] → the same trade the page already makes; a delete still
  never touches a row in the log.
- [Renaming a module changes every URL under its slug] → the answer moves the page to the new slug.
