# Proposal: manage the catalogue in the browser

## Why

The command line is being retired, and the app becomes web only, so the page has to do what the
catalogue commands did. Practice itself (start, done, discard, the log, what is due) is already in
the page. Setting up the catalogue isn't: modules can't be added, renamed, archived or deleted in
the browser, archived rows can't be restored or deleted, and a row's due date and count can't be
edited. The module pages that do part of it are one page per module, which is wasteful.

## What Changes

- The app has three kinds of page: **today** (home), the **catalogue**, and the **studio** of an
  exercise's tracks (today the drills page; the studio itself is a later change).
- **BREAKING** The module pages (`/modules/{slug}`) and their links in the nav go. The nav links to
  today and the catalogue.
- The catalogue (`/catalogue`) is three miller columns: the modules, the chosen module's exercises,
  and the chosen exercise's card. Each list column ends with a **+** that adds a module or an
  exercise. A pencil on a module opens its card in the second column, in place of the exercises; done or cancel brings the list back.
- An exercise card edits the name, speed, target BPM, style, notes, due date and count, saved together on done or put back on cancel, moves the
  exercise to another module, lists its media with add and remove, links to its studio, and has
  archive and delete. A module card edits the name, log group and position, saved together on done, and has
  archive and delete. Each delete asks first.
- Exercises are dragged onto another module to move them.
- Archived modules and exercises are hidden until a column's filter shows them, dimmed, with
  restore.
- Today's "Then stop on a row" goes with the module pages: after START, picking a row in the picker
  gives it the time since START, which is how the page already behaves.
- The page uses HTMX throughout. Plain-form fallbacks stay where they cost nothing; dragging and
  the inline cards need JavaScript.
- Every rule already exists in `domain/catalogue.py`. The only domain addition is `add_module`.

## Capabilities

### New Capabilities

- `catalogue`: the catalogue page, and adding, editing, moving, archiving, restoring and deleting
  modules and exercises in it.

### Modified Capabilities

- `module-page`: retired. Its queue, start and stop go (today's picker starts a row); its row
  editing, moving, archiving and media move to `catalogue`.
- `today-page`: today links to the catalogue rather than to module pages, and START hands its time
  to the row picked next.

## Impact

- New `web/routes/catalogue.py` and templates; `web/routes/modules.py`, `module.html`, `_queue.html`,
  `_queue_head.html` and `_exercise_row.html` removed where nothing else uses them; `base.html` nav;
  `web/views.py`; `app.js` for dragging; `app.css`.
- AGENTS.md: "Every action is a real form" is relaxed to HTMX first, with plain forms where cheap.
- `docs/user-guide.md`: the catalogue replaces the module pages.
- No database change, no new dependency.
