# Tasks

Tests first in each: a failing test, then the code. Each test names its scenario with
`# @openspec`.

## 1. Kinds

- [ ] 1.1 `markers.retype`: one or several markers, lower or higher, keeping time and name, renumbering, clearing `laid`, with no step when nothing changes
- [ ] 1.2 `POST /studio/{g}/markers/kind`, which answers with the markers list, and the kind pulldown in each row

## 2. The list and its toolbar

- [ ] 2.1 The play icon on each row, sending the same seek as the double-click
- [ ] 2.2 Change type and delete in the toolbar, enabled by the selection
- [ ] 2.3 The filter checkboxes, hiding rows by class, deselecting hidden rows, and kept across redraws
- [ ] 2.4 Cmd/Ctrl with → and ← zoom, declared on the zoom buttons
- [ ] 2.5 User guide

## 3. Done

- [ ] 3.1 Check by hand: play icon, change kind (one and several), delete, filter with a grid laid, the zoom keys
