## Why

A set's drills live in two places in the studio: a folding list on the left, and the open
drill's script on the right under its name. It reads as two things for one job, and there is no
way to act on more than one drill at a time.

## What Changes

- **One drills box** on the right, in a rounded fieldset like the others: a pulldown of the
  set's drills and a **delete** button on one row, and the script editor under them.
- **The pulldown** opens on a click and stays open until it is closed (its button again, Esc,
  or a click anywhere else). Its entries select as a list does on a Mac: a click selects one, Cmd-click adds or
  removes one, Shift-click a run. Closed, its button names the selection: the drill's name,
  "2 drills", or "no drill".
- **One drill selected** shows its script in the editor, as opening one does today, and the
  address names it. **None, or several**, and the editor goes.
- **Delete** sits beside the pulldown, disabled with nothing selected, and deletes every
  selected drill as one undo step ("delete verse", "delete 3 drills").
- **New drill** is the first entry of the pulldown, so it is in view however long the list: a name box that creates and selects it.
- **Renaming** moves from the editor's heading into the pulldown: double-click an entry and it
  becomes a box that saves when it changes. The heading goes.
- **Removed**: the folding drills list on the left and its new-drill form; the markers list,
  the loops list and the drills box are one grid of three columns, the drills a little wider.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `studio`: the layout, the drills box, selecting drills, deleting several, renaming in the
  pulldown. "Drills fold away" and "Drills in the studio" are replaced.

## Impact

- `studio.html`, `_drill_list.html` (becomes the pulldown), `_drill_heading.html` (goes),
  `_studio_editor.html`.
- `POST /groups/{id}/drills/delete` with `id[]`; `drills.delete_many` in the domain, one step.
- A small `drills.js` for the pulldown's selection (HTMX does the requests); loads on the
  studio only.
- User guide: the studio and the drills sections. AGENTS.md lists `drills.js`.
- Builds on PR 95 (drills read the studio's markers), which changed the new-drill form.
