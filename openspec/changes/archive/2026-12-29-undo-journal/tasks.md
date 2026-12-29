# Tasks

Tests first in each: a failing test, then the code. Each test names its scenario with
`# @openspec`.

## 1. The journal

- [x] 1.1 `transaction()` as a savepoint that nests; a test that an inner failure rolls back the whole and an inner success commits only with the outer
- [x] 1.2 Migration `009_undo.sql`, the temp triggers made by `open_db`, and `domain/undo.py` (`step`, `undo`, `redo`, `newest`, pruning); tests over a bare table for insert, update, delete, a cascade, `practice-database#pruned`, `undo#stops-at-the-day`, `undo#undo-then-redo` and `undo#a-write-empties-redo`

## 2. Every write is a step

- [x] 2.1 `session.py`: start, switch, stop, discard, END, reopen, amend and delete a line; tests for `undo#stop-undone`, `undo#switch-is-one-step`, `undo#log-line-edit-undone`
- [x] 2.2 `catalogue.py`, with `now`: modules and exercises; a test for `undo#delete-undone`
- [x] 2.3 `media.py` and `drills.py`, with `now`; a test that walks every public write of the four modules and checks each records a step, and a day of writes undone back to the first dump (`undo#newest-first`, `undo#survives-a-reload`)

## 3. The button

- [x] 3.1 `GET /undo`, `POST /undo` and `POST /redo`, both buttons in `base.html`, the `HX-Trigger` middleware; tests for `undo#named`, `undo#nothing-to-undo`, `undo#refreshed-after-a-write`, `undo#keyboard`, `undo#redo-named`
- [x] 3.2 Cmd+Z and Cmd+Shift+Z in `app.js`; AGENTS.md and the user guide
- [x] 3.3 Check by hand: stop, switch, END, an exercise delete and a drill save undone and redone from the buttons and from the keyboard

## Workflow follow-up

- Archive the change in the same PR, with every scenario referenced, then mark the PR ready.
