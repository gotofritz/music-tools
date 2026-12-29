# Tasks

Tests first in each: a failing test, then the code. Each test names its scenario with
`# @openspec`.

## 1. Deleting several

- [x] 1.1 `drills.delete_many`, one undo step; `POST /groups/{g}/drills/delete`; tests for `studio#drills-deleted-together`

## 2. The drills box

- [ ] 2.1 The fieldset with the pulldown, delete button and editor; the left list, its form and the heading go; tests for `studio#layout`, `studio#one-box`, `studio#nothing-to-delete`, `studio#none-selected`, `studio#placeholders`
- [ ] 2.2 New drill and rename in the pulldown; tests for `studio#new-drill-in-the-pulldown`, `studio#drill-renamed`
- [ ] 2.3 `drills.js`: open and close, click, Cmd-click, Shift-click, the editor on one, gone on none or several, the button's text; tests for `studio#one-selected`, `studio#several-selected` (what the server sends; the rest by hand)
- [ ] 2.4 User guide; AGENTS.md
- [ ] 2.5 Check by hand: open, select one, Cmd-click a second (editor goes), Shift-click a run, Esc, rename, new, delete two and undo

## Workflow follow-up

- Archive the change in the same PR, with every scenario referenced, then mark the PR ready.
