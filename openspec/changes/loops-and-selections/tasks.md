# Tasks

Tests first in each: a failing test, then the code. Each test names its scenario with
`# @openspec`.

## 1. The model

- [ ] 1.1 Migration `013_loop.sql`, journaled; repository create, list, delete; tests for `loops#made`, `loops#from-the-start`, `loops#order`, `loops#deleted-marker`
- [ ] 1.2 `domain/loops.py`: make one (refusals), names and spans worked out; tests for `loops#follows-its-markers`, `loops#crossed`, `loops#backwards`, `loops#twice`, `loops#another-set`
- [ ] 1.3 From a run, merge, delete several, each one step; tests for `loops#from-a-run`, `loops#merged`, `loops#merged-onto-one-that-is-there`, `loops#loops-deleted-together`

## 2. The studio

- [ ] 2.1 Routes and `_loops_list.html` replacing the placeholder; tests for `studio#loops-listed`, `studio#no-loops-yet`, `studio#placeholders`, `studio#merged-in-the-list`, `studio#deleted-in-the-list`, `studio#not-on-markers`
- [ ] 2.2 Create loops under the markers list; the loop tool button; tests for `studio#created-from-the-markers-list`, `studio#tools`, `studio#looped-with-the-tool`, `studio#saved`, `studio#layout`
- [ ] 2.3 `loops.js` and `mixer.js`: the list's selection, double-click to play, the loop tool's two clicks, Option-drag, save as loop
- [ ] 2.4 User guide; AGENTS.md
- [ ] 2.5 Check by hand: the tool's two clicks and a refused one, create loops from three markers, Option-drag and save, a freeform save refused, merge, delete and undo, double-click to play, a loop after its marker is moved

## Workflow follow-up

- Archive the change in the same PR, with every scenario referenced, then mark the PR ready.
