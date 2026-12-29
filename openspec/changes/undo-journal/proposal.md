## Why

Every change the player makes should be undoable, unless it is only cosmetic. Today a wrong
stop button, an END pressed too early or a deleted exercise can only be put right by hand,
when it can be put right at all. The markers and loops coming next need undo from their
first write, so the journal comes first.

## What Changes

- **One undo stack**, kept in the database so it survives a reload, shared by every page.
- **Every write is one step**: today (start, switch, every stop, discard, END, editing and
  removing log lines, the running card's fields), the catalogue (modules and exercises: add,
  edit, move, archive, restore, delete), media (attach, edit, order, sets, the mix) and drills
  (create, save, delete). A write that changes several rows, such as a switch, is one step.
- **Undo puts back exactly the rows the step changed**, as they were before it: changed rows
  get their old values, deleted rows come back with their ids, added rows go.
- **The stack covers the current practice day.** At 4am it starts empty, so undo never reaches
  into yesterday's log.
- **An undo button on every page names the step** (`undo: done le freak`), and is disabled when
  there is nothing to undo. Cmd+Z, or Ctrl+Z, presses it when no text field has focus.
- No redo for now (open on the proposal's decision card).
- Not recorded: rendering, the render cache, page state such as open days or chosen columns.

## Capabilities

### New Capabilities

- `undo`: the journal, what is a step, the day limit, and the undo button.

### Modified Capabilities

- `practice-database`: the database also holds the journal of the current day's steps, which
  is not practice history and is pruned.

## Impact

- New migration `009_undo.sql`: `undo_step` (label, practice day, time) and `undo_row` (the
  table, the row id and its before image as JSON, or none for a row the step added).
- New `domain/undo.py`. `db/connection.transaction()` becomes reentrant (a savepoint), so a
  step can hold the domain's own transaction.
- Every write function in `domain/session.py`, `catalogue.py`, `media.py` and `drills.py` runs
  as a step with a label. Those in `catalogue.py`, `media.py` and `drills.py` take `now`, to
  know the practice day.
- New routes `GET /undo` (the button) and `POST /undo`. The button is in `base.html`, and
  refreshes after every write through an `HX-Trigger` header. `app.js` gains Cmd+Z.
- AGENTS.md: the journal is a rule easy to break (every write is a step), and
  `transaction()` is reentrant. User guide: undo.
