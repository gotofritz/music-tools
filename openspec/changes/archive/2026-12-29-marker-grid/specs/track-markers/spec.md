## ADDED Requirements

### Requirement: A grid from two bars
Two bar markers, the number of bars between them and a meter SHALL lay bars, beats, off beats halfway between beats if asked, and a phrase every N bars counted from the first, over the whole tune in both directions, as ordinary markers in one undo step. A grid point on a marker's moment SHALL follow the moment rule, so a marker placed by hand is never moved, renamed or removed.

#### Scenario: Laid
- **WHEN** a grid of four beats with off beats is laid from bars at 1.0 s and 3.0 s on an 8 s tune
- **THEN** there are bars every 2 s from 1.0 s, beats every 0.5 s, off beats between them, and a phrase on the first bar

#### Scenario: Backwards to the start
- **WHEN** the first pick is at 5.0 s and the bar is 2 s long
- **THEN** bars are laid at 3.0 s and 1.0 s too

#### Scenario: Bars between
- **WHEN** the picks are 32 s apart with 16 bars between
- **THEN** each bar is 2 s long, with no drift across the tune

#### Scenario: Hand markers kept
- **WHEN** a hand-placed beat lies on a grid bar's moment
- **THEN** it is raised to a bar, keeping its name, and a hand-placed bar on a grid beat's moment is left alone

#### Scenario: Refused
- **WHEN** the picks are not two bar markers of the set, or the bar would be shorter than 200 ms
- **THEN** nothing is laid and the message says why

### Requirement: Laying again
Laying a grid again SHALL first remove the markers the grid laid that nobody has moved, renamed or retyped since, in the same step. A grid marker that is edited SHALL become an ordinary marker that stays. Clearing the grid SHALL remove those untouched grid markers alone, as one step.

#### Scenario: Laid again
- **WHEN** a grid is laid twice with different meters
- **THEN** only the second grid's markers are there, beside the hand-placed ones

#### Scenario: Edited grid marker stays
- **WHEN** a grid bar is moved and the grid is laid again
- **THEN** the moved bar stays where it was put

#### Scenario: Grid cleared
- **WHEN** the grid is cleared
- **THEN** only the hand-placed and edited markers are left, and undo brings the grid back
