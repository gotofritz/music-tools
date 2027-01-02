# Spec Delta

## ADDED Requirements

### Requirement: Detecting bars in the studio
The toolbar over the markers list, which stays put while the list scrolls and also holds create loops, SHALL have **detect bars**, greyed out until exactly two markers are picked, START and END among those that can be. Its boxes for beats, off beats, and a phrase every N bars are laid only when ticked. While it runs, it SHALL show that it is detecting and take no second press. It SHALL answer with the markers list, or leave it and put the refusal in the problem slot.

#### Scenario: Detect form
- **WHEN** the studio of a set opens with the detector installed
- **THEN** detect bars and its boxes are in the toolbar over the markers list, beside create loops, greyed out until two markers are picked

#### Scenario: Detected from the list
- **WHEN** detect bars is sent with START and END picked
- **THEN** the answer is the markers list with the detected bars in it

#### Scenario: Refused
- **WHEN** detection fails
- **THEN** the markers list is as it was, and the problem slot says why

### Requirement: No detector installed
Without the detector, detect bars SHALL be greyed out, and its title SHALL name `make beat-this`.

#### Scenario: No detector
- **WHEN** the studio opens and the detector is not installed
- **THEN** detect bars is greyed out, and its title names `make beat-this`

### Requirement: Delete markers in the studio
The toolbar SHALL have **delete markers** with a box for manual markers and one for automatic, each greyed out while the set has none of that kind. Automatic SHALL be ticked at first and manual not. Delete markers SHALL be greyed out while no box that can be used is ticked, and SHALL answer with the markers list.

#### Scenario: Boxes follow the set
- **WHEN** the studio opens for a set with manual markers and no automatic ones
- **THEN** the manual box can be ticked, the automatic box is greyed out, and delete markers is greyed out until manual is ticked

#### Scenario: Cleared from the list
- **WHEN** delete markers is sent with automatic ticked
- **THEN** the answer is the markers list with only the manual markers, and the automatic box is greyed out

## REMOVED Requirements

### Requirement: Laying a grid in the studio
**Reason**: The grid is replaced by detecting bars.
**Migration**: Use detect bars in the same toolbar. Clear grid is now delete markers, with automatic ticked.
