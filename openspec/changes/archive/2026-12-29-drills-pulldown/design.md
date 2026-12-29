## Context

Today `studio.html` has a `<details class="studio-drills">` list (`_drill_list.html`) with a
new-drill form, and `_studio_editor.html` with `_drill_heading.html` (click to rename) over the
script. Opening a drill is an `hx-get` of `/studio/{g}?drill=` with `HX-Target: studio-editor`,
which answers the editor and the render slot out of band. Deleting is `POST /drills/{id}/delete`.

## Goals / Non-Goals

**Goals:** one box for drills; several selectable; delete several in one step.

**Non-Goals:** acting on several drills in any other way; reordering drills; keyboard
navigation inside the pulldown beyond Esc to close.

## Decisions

- **The pulldown is a button and a list, not a `<select multiple>`.** A select cannot hold the
  new-drill box or an inline rename, and it closes on its own. `<button aria-expanded>` toggles
  a `<ul role="listbox" aria-multiselectable="true">`; each entry is an `<li role="option">`
  holding the drill's link, so with JavaScript off the links still open a drill.
- **Selection lives in the page** (`drills.js`, about the size of `markers.js`' selection):
  click, Cmd/Ctrl-click and Shift-click as in the markers list. When it settles on one drill the
  script issues the same `hx-get` as today's links; on none or several it empties the editor
  slot and pushes `/studio/{g}`. The button's text and the delete button's `disabled` follow.
- **Delete several**: `POST /groups/{g}/drills/delete` with `id[]`, `drills.delete_many`, one
  `undo.step` labelled "delete verse" or "delete 3 drills", then a redirect to the studio
  (HTMX follows it). The single-drill route stays for the no-JS fallback.
- **Rename**: the entry's double-click swaps in a text box with `hx-post` to the existing
  `/drills/{id}/name`, which answers the pulldown out of band as the list today.
- **New drill**: the existing form, moved into the first entry, above the drills, so a long list does not hide it.

## Risks / Trade-offs

- [More page JavaScript, with no tests] → the routes and templates are tested; the hand check
  covers click, Cmd-click, Shift-click, Esc, rename, new and delete.
- [A deleted drill that was open] → the redirect lands on the studio with none selected.
