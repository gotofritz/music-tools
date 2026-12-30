# track-markers Specification

## Purpose

Keeps the markers of a track set, keeps them one to a moment, and works out what they are called.

## Requirements

### Requirement: Markers belong to a track set
A marker SHALL belong to one track set, shared by all its tracks, and SHALL have a time in milliseconds from the start, a kind (section, phrase, bar, beat or off beat) and an optional custom name. The set's markers SHALL be listed in time order. They SHALL go when the set is removed. A time before the start SHALL be refused.

#### Scenario: Added
- **WHEN** a bar is added to a set at 2000 ms
- **THEN** the set's markers list it, with that time and kind

#### Scenario: In time order
- **WHEN** markers are added out of order
- **THEN** they are listed by time

#### Scenario: Set removed
- **WHEN** the track set is removed
- **THEN** its markers go with it

#### Scenario: Before the start
- **WHEN** a marker is added or moved to a negative time
- **THEN** it is refused

#### Scenario: No such set
- **WHEN** a marker is added to a set that does not exist
- **THEN** it is refused

### Requirement: One marker per moment
Two markers SHALL never be within 50 ms of each other. Section, phrase, bar and beat SHALL rank in that order, and an off beat below them all. A marker added within 50 ms of one that ranks the same or higher SHALL change nothing. One added within 50 ms of a lower one SHALL raise that marker to the new kind, keeping its time and its custom name. A marker moved within 50 ms of another SHALL be refused.

#### Scenario: Lower on higher
- **WHEN** a beat is added 20 ms from a bar
- **THEN** nothing changes and no undo step is recorded

#### Scenario: Higher on lower
- **WHEN** a phrase is added 30 ms from a beat
- **THEN** the beat becomes a phrase at its own time, and there is still one marker there

#### Scenario: Beat on an off beat
- **WHEN** a beat is added 10 ms from an off beat
- **THEN** the off beat becomes a beat

#### Scenario: Off beat on a beat
- **WHEN** an off beat is added 10 ms from a beat
- **THEN** nothing changes

#### Scenario: Moved onto another
- **WHEN** a marker is moved within 50 ms of another
- **THEN** it is refused and nothing moves

### Requirement: Names and numbers
Each kind SHALL have a counter from 1 that never resets. In time order, a marker SHALL raise its own kind's counter and every one below it (section, phrase, bar, beat); off beats SHALL count alone. A marker SHALL be shown by its custom name, or else by its letter (S, P, M, B, O) and counter, and SHALL answer to that and to the letter and counter of every kind below it. Names SHALL be worked out each time, never stored.

#### Scenario: Numbering
- **WHEN** a set has a section, three beats, a bar, three beats, a phrase, three beats and a bar, in that order
- **THEN** they are named S1, B2, B3, B4, M2, B6, B7, B8, P2, B10, B11, B12, M4

#### Scenario: Aliases
- **WHEN** the names of that phrase are asked for
- **THEN** they are P2, M3 and B9

#### Scenario: Off beats
- **WHEN** a bar, an off beat, a beat and an off beat follow each other
- **THEN** they are M1, O1, B2, O2

#### Scenario: Inserted
- **WHEN** a bar is added before M3
- **THEN** the old M3 is called M4

#### Scenario: Deleted
- **WHEN** a bar is deleted
- **THEN** the bars after it are numbered one lower

### Requirement: Custom names
A marker SHALL be renamed with a custom name that sticks through any renumbering, and keeps its kind; a blank name SHALL clear it. A name SHALL be refused if another marker of the set already answers to it, if it is START or END, or if it has the shape of a counted name (a letter S, P, M, B or O and a number).

#### Scenario: Renamed
- **WHEN** P2 is renamed "chorus"
- **THEN** it is shown as chorus and still answers to M3 and B9

#### Scenario: Sticks
- **WHEN** a bar is added before the renamed marker
- **THEN** it is still called chorus

#### Scenario: Cleared
- **WHEN** a blank name is given
- **THEN** the marker is shown by its counted name again

#### Scenario: Name refused
- **WHEN** a marker is named END, M7, or the custom name of another marker of the set
- **THEN** it is refused

### Requirement: Several at once
Several markers SHALL be added, nudged or deleted in one step. A batch of additions SHALL follow the moment rule one marker at a time, in the order given. A nudge SHALL move each marker by the same amount, and SHALL be refused whole if any marker would land before the start or on the moment of a marker that is not moving. Every marker named SHALL belong to the set.

#### Scenario: Added together
- **WHEN** three beats are added in one batch
- **THEN** there are three more beats and one undo step

#### Scenario: Nudged together
- **WHEN** two markers are nudged by 10 ms
- **THEN** both move by 10 ms

#### Scenario: Nudge refused
- **WHEN** a nudge would move one of the markers onto another marker, or before the start
- **THEN** none of them moves

#### Scenario: Deleted together
- **WHEN** three markers are deleted in one step
- **THEN** they are gone, and the rest are renumbered

#### Scenario: Another set's marker
- **WHEN** a marker of another set is named in a nudge or a delete
- **THEN** it is refused and nothing changes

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

### Requirement: Changing a marker's kind
One marker or several SHALL have their kind changed in one undo step, to any of section, phrase, bar, beat or off beat, lower or higher. Each SHALL keep its time and its custom name, and the markers after it SHALL be renumbered. A marker given the kind it has SHALL not change, and a change that changes nothing SHALL record no step. Every marker named SHALL belong to the set.

#### Scenario: Lowered
- **WHEN** bar M3 is made a beat
- **THEN** it is a beat at its own time, the bars after it are numbered one lower, and one undo puts it back

#### Scenario: Several made bars
- **WHEN** three beats are made bars together
- **THEN** all three are bars, in one undo step

#### Scenario: Kind kept
- **WHEN** a bar is made a bar
- **THEN** nothing changes and no undo step is recorded

#### Scenario: Retyped grid marker
- **WHEN** a marker the grid laid has its kind changed
- **THEN** it stays through the next lay, as a marker placed by hand
