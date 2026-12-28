# Proposal: rename loops to drills

## Why

A stored script that renders a practice mix is called a loop. The practice page planned next
uses "loop" for something else: a span between two markers, kept on the track set. The two
cannot share a name, so the scripts become drills first, while nothing else is moving.

## What Changes

- A stored loop becomes a drill: in the database, the domain, the routes and their URLs
  (`/groups/{id}/drills`, `/drills/{id}`), the templates, the page text and the user guide.
- `practice loop` becomes `practice drill`. It goes with the rest of the command line in the
  next change, but until then it says what it renders.
- The stored rows are kept and stay usable. Nothing a drill does changes.
- Kept as they are: the script language and its `loop-scripts` capability, the `loopscript`
  package, the loop variables of `repeat n in 1..4`, and the player's own loop (the checkbox
  and the dragged span), which is the future "loop" in all but name.
- **BREAKING** for bookmarks only: the old `/loops/...` URLs answer 404.

## Capabilities

### New Capabilities

- `drills`: the requirements of `loops`, moved and reworded, with no change in behaviour.

### Modified Capabilities

- `loops`: retired. Every requirement moves to `drills`, and the spec is deleted. The loops
  between markers will add it back, with requirements of their own.
- `loop-scripts`: the two requirements that call the result a loop call it a drill.
- `today-page`: the running card links to the exercise's drills. (OpenSpec cannot rename a
  scenario in a delta, so its "Loops" scenario is renamed "Drills" by hand when archiving.)

## Impact

- Database: a migration renames `loop_script` and its index. No row is lost.
- `domain/loops.py`, `domain/loop_render.py`, `domain/models.py`, `db/repository.py`,
  `web/routes/loops.py`, `web/app.py`, `cli.py`, `loops.html`, `loop.html`, `loop_editor.js`,
  `app.css`, the card template, `docs/user-guide.md`, the AGENTS.md architecture section.
- Tests renamed with their modules, and their `@openspec loops#…` references moved to `drills#…`.
- No new dependency.
