# Spec Delta

## ADDED Requirements

### Requirement: Bars from a detection
A detection SHALL lay a bar on each downbeat over the whole tune, as ordinary markers in one undo step. If asked, it SHALL also lay the other beats, off beats halfway between them, and a phrase every N bars counted from the first bar laid. Each point SHALL follow the moment rule, and a bar SHALL not be laid within 150 ms of a hand-placed bar, phrase or section.

#### Scenario: Bars laid
- **WHEN** a detection with downbeats at 1.0 s, 3.0 s and 5.1 s is laid on a set with no markers
- **THEN** there are bars at those times, and one undo removes them all

#### Scenario: Beats and phrases asked for
- **WHEN** the same detection is laid with beats, off beats and a phrase every 2 bars
- **THEN** every detected beat is a beat, an off beat lies halfway between each two, and the bars at 1.0 s and 5.1 s are phrases

#### Scenario: Hand bar nearby
- **WHEN** a hand-placed bar lies 120 ms from a detected downbeat
- **THEN** the hand bar stays where it is, and no bar is laid beside it

#### Scenario: Hand beat on a downbeat
- **WHEN** a hand-placed beat lies 30 ms from a detected downbeat
- **THEN** it is raised to a bar, keeping its time and its name

#### Scenario: Nothing found
- **WHEN** a detection has no downbeats
- **THEN** nothing is laid, no undo step is recorded, and the message says no bars were found

## MODIFIED Requirements

### Requirement: Laying again
Laying a grid or a detection SHALL first remove the laid markers, the grid's or a detection's, that nobody has moved, renamed or retyped since, in the same step. A laid marker that is edited SHALL become an ordinary marker that stays. Clearing SHALL remove those untouched laid markers alone, as one step.

#### Scenario: Laid again
- **WHEN** a grid is laid twice with different meters
- **THEN** only the second grid's markers are there, beside the hand-placed ones

#### Scenario: Edited grid marker stays
- **WHEN** a grid bar is moved and the grid is laid again
- **THEN** the moved bar stays where it was put

#### Scenario: Grid cleared
- **WHEN** the grid is cleared
- **THEN** only the hand-placed and edited markers are left, and undo brings the grid back

#### Scenario: Detection after a grid
- **WHEN** bars are detected on a set that has a grid nobody touched
- **THEN** the grid's markers are gone and only the detected ones are laid, beside the hand-placed ones

#### Scenario: Corrected detection stays
- **WHEN** a detected bar is dragged to a new time and bars are detected again
- **THEN** the dragged bar stays where it was put, and no detected bar is laid beside it
