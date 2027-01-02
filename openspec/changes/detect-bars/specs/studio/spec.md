# Spec Delta

## ADDED Requirements

### Requirement: Detecting bars in the studio
The toolbar over the markers list, which stays put while the list scrolls and also holds create loops, SHALL have **detect bars**, needing no picks, with boxes for beats, off beats, and a phrase every N bars, each laid only when ticked. While it runs, it SHALL show that it is detecting and take no second press. It SHALL answer with the markers list, or leave it as it was and put the refusal in the page's problem slot.

#### Scenario: Detect form
- **WHEN** the studio of a set opens with the detector installed
- **THEN** detect bars and its boxes are in the toolbar over the markers list, beside create loops, with nothing to pick

#### Scenario: Detected from the list
- **WHEN** detect bars is sent for a set
- **THEN** the answer is the markers list with the detected bars in it, and clear laid shows

#### Scenario: Refused
- **WHEN** detection fails
- **THEN** the markers list is as it was, and the problem slot says why

### Requirement: No detector installed
Without the detector, detect bars SHALL be greyed out, and its title SHALL name `make beat-this`.

#### Scenario: No detector
- **WHEN** the studio opens and the detector is not installed
- **THEN** detect bars is greyed out, and its title names `make beat-this`

### Requirement: Clearing laid markers
**Clear laid** SHALL show in the toolbar while the set has laid markers nobody has touched, and SHALL answer with the markers list.

#### Scenario: Cleared from the list
- **WHEN** clear laid is sent
- **THEN** the answer is the markers list without the untouched laid markers, and clear laid is gone

## REMOVED Requirements

### Requirement: Laying a grid in the studio
**Reason**: The grid is replaced by detecting bars.
**Migration**: Use detect bars in the same toolbar; clear grid is now clear laid.
