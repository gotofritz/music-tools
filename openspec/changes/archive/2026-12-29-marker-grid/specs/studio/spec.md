## ADDED Requirements

### Requirement: Laying a grid in the studio
In a toolbar over the markers list, which stays put while the list scrolls and also holds create loops, the player SHALL be able to lay a grid from exactly two picked bar markers, with boxes for bars between the picks, beats per bar, off beats, and a phrase every N bars; beats (with their off beats) and phrases are laid only when ticked, so the grid alone lays bars. **Clear grid** SHALL show while the set has grid markers. Both SHALL answer with the markers list.

#### Scenario: Grid form
- **WHEN** the studio of a set with markers opens
- **THEN** the grid form is in the toolbar over the markers list, beside create loops, its lay button greyed out until two bar markers are picked

#### Scenario: Grid laid from the list
- **WHEN** lay grid is sent with two bar markers
- **THEN** the answer is the markers list with the grid's markers in it, and clear grid shows
