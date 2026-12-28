# Proposal: manage the catalogue in the browser

## Why

The command line is being retired, and the app becomes web only. Before a command goes, the page
has to do what it did. Practice itself (start, done, discard, the log, what is due) is already in
the page. Setting up the catalogue is not: modules can't be added, renamed, archived or deleted
in the browser, archived rows can't be restored or deleted, and a row's due date and count can't
be edited.

## What Changes

- A modules page at `/modules`, linked from the nav. It lists every live module with its count of
  rows and of rows due, then the archived ones.
- On it, a module is added (name, log group), renamed, given another log group or position,
  archived and restored, and deleted. Deleting a module with rows asks first and deletes them
  too. One with a practised row is refused, as now.
- A module's page lists its archived rows apart, each with restore and delete. A restore over a
  live name is refused, and so is a delete of a row in the log.
- A row's due date and count are edited in place like its other fields.
- Every action is a real form, and works without JavaScript.
- The rules all exist in `domain/catalogue.py` already. This change adds pages and routes, and
  no new behaviour to the catalogue.

## Capabilities

### New Capabilities

- `modules-page`: the list of modules, and adding, editing, archiving, restoring and deleting them.

### Modified Capabilities

- `module-page`: a row's due date and count are edited in place, and archived rows are restored
  or deleted from the page.

## Impact

- `web/routes/modules.py` (or a new `web/routes/catalogue.py`), `web/views.py`, new templates
  `modules.html` and `_module_row.html`, `module.html`, `_queue.html`, `base.html` (nav).
- `docs/user-guide.md`: setting up modules and rows in the page.
- No database change, no new dependency.
