# Tasks

Tests first in each: a failing test, then the code. Each test names its scenario with
`# @openspec`.

## 1. Kinds

- [x] 1.1 `markers.retype`: one or several markers, lower or higher, keeping time and name, renumbering, clearing `laid`, with no step when nothing changes
- [x] 1.2 `POST /studio/{g}/markers/kind`, which answers with the markers list, and the kind pulldown in each row

## 2. The list and its toolbar

- [x] 2.1 The play icon on each row, sending the same seek as the double-click
- [x] 2.2 Change type and delete in the toolbar, enabled by the selection
- [x] 2.3 The filter checkboxes, hiding rows by class, deselecting hidden rows, and kept across redraws
- [x] 2.4 Cmd/Ctrl with → and ← zoom, declared on the zoom buttons
- [x] 2.5 User guide

## 3. Done

- [x] 3.1 Check by hand: play icon, change kind (one and several), delete, filter with a grid laid, the zoom keys
