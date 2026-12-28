# Tasks

Tests first in each: a failing route or domain test, then the code. Each test names its scenario
with `# @openspec`. `make qa` at the end of each group.

## 1. The page

- [x] 1.1 `GET /catalogue` with the three columns and the choice in the address; route tests for `catalogue#module-chosen`, `#exercise-chosen`, `#opened-from-the-address`, `#unknown-choice`, `#due-first` and `#no-target`, and the nav linking to today and the catalogue; verify with `make test ARGS="tests/test_catalogue_page.py"`
- [x] 1.2 Column fragments for HTMX (`hx-get` with `hx-push-url`); a route test that a fragment answer carries only the columns to the right, each id once

## 2. Adding and editing

- [x] 2.1 `catalogue.add_module` (taken name raises `InUse`, goes last), with a domain test; verify with `make test ARGS=tests/test_catalogue.py`
- [x] 2.2 The **+** under each column; route tests for `#module-added`, `#exercise-added` and `catalogue#add-from-a-column#name-taken`
- [x] 2.3 The exercise card as one form saved on done, cancel puts back what is stored, with `next_due` and `practiced_count` editable; route tests for `#saved-on-done`, `#card-cancelled`, `#speed-changed`, `#while-typing`, `#bad-value`, `catalogue#exercise-card#name-taken` and `#order-follows`
- [x] 2.4 The module card behind the pencil, in the second column, saved on done; route tests for `#edited`, `#cancelled` and `catalogue#module-card#name-taken`

## 3. Moving, media, archive and delete

- [x] 3.1 `POST /catalogue/exercises/{id}/move` from the card's select and from a drop; route tests for `#dragged` (the route a drop posts to), `#chosen-on-the-card` and `catalogue#move-an-exercise#refused`; the drag in `app.js`
- [x] 3.2 Media on the card, without players, and the studio link; route tests for `catalogue#media-on-the-card#listed`, `#added`, `#removed` and `#studio`
- [x] 3.3 Archive, the archived filter and restore; route tests for `#exercise-archived`, `#module-archived`, `#shown-and-restored` and `#restore-refused`
- [x] 3.4 Delete with its question; route tests for `#exercise-deleted`, `#module-deleted` and `#in-the-log`

## 4. Removing the module pages

- [x] 4.1 Today links to the catalogue; route tests for `today-page#queues-are-elsewhere`, `#pressed` and `#then-a-row-picked`
- [x] 4.2 Remove `/modules/{slug}`, its move route, its templates and its tests, and every route nothing posts to any more; verify `make qa` passes and `grep -rn "modules/" music_tools` finds nothing
- [x] 4.3 AGENTS.md: the HTMX-first rule and the catalogue in the architecture; `docs/user-guide.md`: the catalogue replaces the module pages; verify by reading both
- [x] 4.4 Check by hand in a browser: choose, add, edit, drag, archive, restore and delete a module and an exercise; add and remove media; follow the studio link; reload and use back

## Workflow follow-up

- File the "forgot to press START" button on today as an issue.
- Archive the change in the same PR, with every scenario referenced, so `make scenarios` passes, then mark the PR ready for review.
