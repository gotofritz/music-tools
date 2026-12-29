## ADDED Requirements

### Requirement: Laying a grid in the studio
Under the markers list, with exactly two bar markers picked, the player SHALL be able to lay a grid, with boxes for beats per bar, bars between the picks, off beats and a phrase every N bars. **Clear grid** SHALL show while the set has grid markers. Both SHALL answer with the markers list.

#### Scenario: Grid form
- **WHEN** the studio of a set with markers opens
- **THEN** the grid form is under the markers list, its lay button greyed out until two bar markers are picked

#### Scenario: Grid laid from the list
- **WHEN** lay grid is sent with two bar markers
- **THEN** the answer is the markers list with the grid's markers in it, and clear grid shows
