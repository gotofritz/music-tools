# Tasks

Tests first in each: a failing test, then the code. Each test names its scenario with
`# @openspec`.

## 1. The table

- [x] 1.1 Migration `010_marker.sql` (group, `at_ms`, kind, custom name; cascade from `media_group`), `Marker` in `models.py`, and repository functions; tests for `track-markers#set-removed` and a migration test

## 2. Names

- [x] 2.1 `domain/marker_names.py`, pure: counters, shown names and aliases; tests for `track-markers#numbering`, `track-markers#aliases`, `track-markers#off-beats`

## 3. Writes

- [x] 3.1 `markers.add` and `markers.for_group`, with `marker` in `undo.JOURNALED`; tests for `track-markers#added`, `track-markers#in-time-order`, `track-markers#before-the-start`, `track-markers#no-such-set`, `track-markers#inserted`
- [x] 3.2 The moment rule in `add`; tests for `track-markers#lower-on-higher`, `track-markers#higher-on-lower`, `track-markers#beat-on-an-off-beat`, `track-markers#off-beat-on-a-beat`
- [x] 3.3 `markers.move` and `markers.delete`; tests for `track-markers#moved-onto-another`, `track-markers#deleted`
- [x] 3.4 `markers.rename`; tests for `track-markers#renamed`, `track-markers#sticks`, `track-markers#cleared`, `track-markers#name-refused`
- [x] 3.5 Undo of each write, and the AST scan in `test_undo.py` covers `markers`; a test for `undo#marker-edit-undone`

## 4. Docs

- [x] 4.1 AGENTS.md: `domain/markers.py` and the pure `marker_names.py` in the architecture

## Workflow follow-up

- Archive the change in the same PR, with every scenario referenced, then mark the PR ready.
