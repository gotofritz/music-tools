# Spec Delta

## ADDED Requirements

### Requirement: Detecting bars in the studio
The toolbar over the markers list SHALL have **detect bars**, beside lay grid. It SHALL need no picks, and SHALL use the toolbar's beats, off beats and phrase boxes; beats per bar and bars between are the grid's alone. While it runs, it SHALL show that it is detecting and take no second press. It SHALL answer with the markers list, or with the refusal in the page's problem slot. Without the detector it SHALL be greyed out, and its title SHALL name `make beat-this`.

#### Scenario: Detected from the list
- **WHEN** detect bars is sent for a set
- **THEN** the answer is the markers list with the detected bars in it, and clear laid shows

#### Scenario: No detector
- **WHEN** the studio opens and the detector is not installed
- **THEN** detect bars is greyed out, and its title names `make beat-this`

#### Scenario: Refused
- **WHEN** detection fails
- **THEN** the markers list is as it was, and the problem slot says why

## MODIFIED Requirements

### Requirement: Laying a grid in the studio
In a toolbar over the markers list, which stays put while the list scrolls and also holds create loops, the player SHALL be able to lay a grid from exactly two picked bar markers, with boxes for bars between the picks, beats per bar, off beats, and a phrase every N bars; beats (with their off beats) and phrases are laid only when ticked, so the grid alone lays bars. **Clear laid** SHALL show while the set has laid markers, the grid's or a detection's. Both SHALL answer with the markers list.

#### Scenario: Grid form
- **WHEN** the studio of a set with markers opens
- **THEN** the grid form is in the toolbar over the markers list, beside create loops, its lay button greyed out until two bar markers are picked

#### Scenario: Grid laid from the list
- **WHEN** lay grid is sent with two bar markers
- **THEN** the answer is the markers list with the grid's markers in it, and clear laid shows
