# Tasks

Tests first in each: a failing test, then the code. Each test names its scenario with
`# @openspec`.

## 1. Domain

- [ ] 1.1 `markers.add_many`, `markers.nudge` and `markers.delete_many`, each one step; tests for `track-markers#added-together`, `track-markers#nudged-together`, `track-markers#nudge-refused`, `track-markers#deleted-together`, `track-markers#another-set-s-marker`

## 2. Routes and the list

- [ ] 2.1 `_markers_list.html` in the studio, with the rows' data attributes, and the loops list still a placeholder; tests for `studio#layout`, `studio#placeholders`, `studio#listed`, `studio#drawn`
- [ ] 2.2 `POST /studio/{group}/markers`, one or a batch; tests for `studio#placed`, `studio#a-batch`, `studio#a-tap-on-a-marker`
- [ ] 2.3 `PATCH /markers/{id}` for name and time, with the time parser; tests for `studio#renamed-in-place`, `studio#retimed-in-place`, `studio#edit-refused`, `studio#dragged`
- [ ] 2.4 Nudge and delete of several; tests for `studio#nudged`, `studio#deleted-together`

## 3. The page

- [ ] 3.1 The tools fieldset and the tapping delay; keys in `mixer.js`; tests for `studio#tools`, `studio#keys-declared`
- [ ] 3.2 Markers drawn on the lanes and the axis, clicks, taps and drags in `mixer.js`; selection, nudge and delete keys in `markers.js`
- [ ] 3.3 User guide ("Markers" under the studio) and AGENTS.md
- [ ] 3.4 Check by hand: tap along while playing, click with each tool, drag, edit name and time in the list, select several and nudge and delete, undo each

## Workflow follow-up

- Archive the change in the same PR, with every scenario referenced, then mark the PR ready.
