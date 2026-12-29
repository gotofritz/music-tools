# Tasks

Tests first in each. Nothing starts before the proposal is accepted.

## 1. Which exercises have a studio

- [x] 1.1 `repo.studio_groups`: exercise to its first track set with a member; none for an exercise with only a video, score, link or note
- [x] 1.2 `card_context` picks its studio the same way, and agrees with the map for two sets

## 2. The lists

- [x] 2.1 The `studio_mark` macro and its CSS
- [x] 2.2 Catalogue exercises column: the mark beside the row's link (`catalogue#sound-files-in-the-exercises-column#…`)
- [x] 2.3 Finder: the mark beside the start button or the switch link, and following it starts nothing
- [x] 2.4 Day log: today's lines, earlier days' blocks and the day page, and a row redrawn after an edit
- [x] 2.5 Check by hand on the three pages: the mark shows and links to the studio (starting and switching are covered by the tests; dragging was not tried by hand)

## 3. The studio's layout

- [x] 3.1 The studio is full width, and the other pages keep their reading width
- [x] 3.2 Left column: drills in a `<details open>`, markers and loops side by side under it; the editor on the right (`studio#layout`, `studio#drills-hidden`)
- [x] 3.3 Rounded corners on fieldsets
- [x] 3.4 Check by hand at a wide and a narrow window: the toggle hides and shows the drills, the editor still fits
- [x] 3.5 The open drill's name is its heading, edited in place (`studio#renamed-from-the-heading`); the list and the render link follow

## 4. Finish

- [x] 4.1 `docs/user-guide.md`: the ♪ mark, in the catalogue and the today sections, and the studio's layout
- [x] 4.2 `make qa`
