# Tasks

Tests first in each: a failing test, then the code. Each test names its scenario with
`# @openspec`.

## 1. The grid

- [ ] 1.1 `domain/marker_grid.py`, pure: bars, beats, off beats and phrases from two times and a meter, both ways to the ends, no drift
- [ ] 1.2 Migration `015_marker_laid.sql`; move, rename, nudge and a raise clear `laid`
- [ ] 1.3 `markers.lay_grid` and `markers.clear_grid`: the moment rule, laying again replaces only untouched grid markers, refusals, one step each

## 2. The studio

- [ ] 2.1 Routes for lay and clear, answering with the markers list; the form under the list
- [ ] 2.2 `markers.js`: lay grid enabled with two bar markers picked, sending their ids
- [ ] 2.3 User guide

## 3. Done

- [ ] 3.1 Check by hand: lay from M1 and M2, lay again after moving a grid bar, clear, undo
