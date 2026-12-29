## Context

The domain writes through `db/connection.transaction()`, which is a plain `BEGIN` and is not
reentrant. `session.py` wraps its writes in it, but most of `catalogue.py`, `media.py` and
`drills.py` are single statements with no transaction. Seven tables hold what the player
edits: `module`, `exercise`, `practice_day`, `practice_entry`, `media_group`, `media_source`,
`drill`. Foreign keys cascade (deleting an exercise takes its media). The clock is injected
from `web/deps.py`; a practice day runs to 4am (`session.practice_day_for`).

## Goals / Non-Goals

**Goals:**
- Undo of any step restores the rows exactly, with no inverse written by hand for each write.
- A new write, or a new table, is undoable without new undo code.
- One stack, today only, named on a button on every page.

**Non-Goals:**
- Undoing anything outside the database: renders, the cache, files.
- Undo of an older step out of order.

## Decisions

- **Before images, captured by triggers.** `undo_row(step_id, tbl, row_id, before)` holds each
  row a step touched, once, as it was before the step: `before` is the row as JSON, or NULL
  for a row the step added. They are written by `TEMP` triggers on the seven tables
  (`AFTER INSERT/UPDATE/DELETE`), created on each connection by `open_db` from
  `PRAGMA table_info`, so a migration that adds a column needs nothing else. A trigger fires
  only while a step is open (a row in `temp.undo_open`), so migrations and the journal's own
  writes are not captured. `INSERT OR IGNORE` on `(step_id, tbl, row_id)` keeps the first,
  oldest image. Cascaded deletes fire the triggers too.
  - Rejected: an inverse function per operation. It is one more thing to forget on every new
    write, and getting it wrong loses history.
  - Rejected: a whole-database snapshot per step. Simple, but heavy for a file that holds
    years of history.
- **Undo** reads the step's rows newest first and, with `PRAGMA defer_foreign_keys = ON` in one
  transaction: deletes the rows it added, `UPDATE`s rows that still exist to their before image,
  and `INSERT`s rows that are gone, with their ids. Never `INSERT OR REPLACE`: a replace is a
  delete, and the cascade would take the children with it.
- **Redo comes from the same triggers.** Undoing a step is itself recorded, as a step of kind
  `redo` with the same label: its before images are the rows as the step left them. Redo applies
  those images the same way, and that is recorded as a step of kind `undo` again. So redo needs no
  after images of its own. Recording any other step deletes every `redo` step.
- **A step is a context manager**, `undo.step(conn, label=..., now=...)`, used by each domain
  write in place of `transaction()`. The domain composes writes, so it is where the step and its
  label belong (it knows the names: `done le freak`, `delete module SLAP`). The label may be set
  inside the block, once the names are known.
- **`transaction()` becomes a savepoint**, so it nests: a step can call a domain helper that
  opens its own. The outermost one commits. AGENTS.md says so.
- **`now` for every write.** The step stores the practice day of `now`. Catalogue, media and
  drill writes gain a `now` keyword, which the routes already have from `get_now`.
- **The day limit**: recording a step, reading the button and undoing all first delete steps
  whose day is not the current practice day. So the stack is empty after 4am with no job to run.
- **The buttons**: `GET /undo` answers both buttons; `base.html` loads it with
  `hx-trigger="load, undo-changed from:body"`. A middleware adds `HX-Trigger: undo-changed` to
  any answer whose request recorded a step (the step marks `request.state` through the
  connection dependency). `POST /undo` and `POST /redo` answer `HX-Refresh: true`, or a redirect to
  `Referer` without HTMX, and 409 when their stack is empty. `app.js` presses undo on Cmd+Z or
  Ctrl+Z, and redo with Shift, unless the focus is in an input, textarea, select or
  contenteditable.
- **Labels** are short and say what the button will undo: `done le freak`, `switch to espresso`,
  `END`, `edit log line`, `delete exercise espresso`, `attach verse.wav`, `save drill verse`.

## Risks / Trade-offs

- [A step undone after rows it touched were changed outside the stack] → Everything that writes
  goes through steps, and the stack is LIFO, so the newest step is always on the state it left.
  A test walks a day of writes back to the morning's dump.
- [A write left outside a step is silently not undoable] → A test patches every public write
  function of the four domain modules and checks each records a step.
- [Undoing a start that opened the day deletes the day row] → That is the state before. Its
  `practice_day` id may be reused by SQLite later, which nothing depends on.
- [Journal growth] → One day of steps at most; pruned on the next write.
