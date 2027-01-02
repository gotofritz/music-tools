# track-markers Specification

## Purpose

Keeps the markers of a track set, keeps them one to a moment, and works out what they are called.

## Requirements

### Requirement: Markers belong to a track set
A marker SHALL belong to one track set, shared by all its tracks, and SHALL have a time in milliseconds from the start, a kind (section, phrase, bar, beat, off beat or cue) and an optional custom name. An off beat SHALL be a point halfway between two beats, and a cue any other point that is not part of the meter. The set's markers SHALL be listed in time order. They SHALL go when the set is removed. A time before the start SHALL be refused.

#### Scenario: Added
- **WHEN** a bar is added to a set at 2000 ms
- **THEN** the set's markers list it, with that time and kind

#### Scenario: A cue added
- **WHEN** a cue is added to a set at 2300 ms
- **THEN** the set's markers list it as a cue at that time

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
Two markers SHALL never be within 50 ms of each other. Section, phrase, bar and beat SHALL rank in that order, and an off beat and a cue below them all, level with each other. A marker added within 50 ms of one that ranks the same or higher SHALL change nothing. One added within 50 ms of a lower one SHALL raise that marker to the new kind, keeping its time and its custom name. A marker moved within 50 ms of another SHALL be refused.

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

#### Scenario: Cue and off beat
- **WHEN** a cue is added 10 ms from an off beat, or an off beat 10 ms from a cue
- **THEN** nothing changes

#### Scenario: Bar on a cue
- **WHEN** a bar is added 10 ms from a cue
- **THEN** the cue becomes a bar, keeping its time and its custom name

#### Scenario: Moved onto another
- **WHEN** a marker is moved within 50 ms of another
- **THEN** it is refused and nothing moves

### Requirement: Names and numbers
Each kind SHALL have a counter from 1 that never resets. In time order, a marker SHALL raise its own kind's counter and every one below it (section, phrase, bar, beat); off beats SHALL count alone, and so SHALL cues. A marker SHALL be shown by its custom name, or else by its letter (S, P, M, B, O, C) and counter, and SHALL answer to that and to the letter and counter of every kind below it. Names SHALL be worked out each time, never stored.

#### Scenario: Numbering
- **WHEN** a set has a section, three beats, a bar, three beats, a phrase, three beats and a bar, in that order
- **THEN** they are named S1, B2, B3, B4, M2, B6, B7, B8, P2, B10, B11, B12, M4

#### Scenario: Aliases
- **WHEN** the names of that phrase are asked for
- **THEN** they are P2, M3 and B9

#### Scenario: Off beats
- **WHEN** a bar, an off beat, a beat and an off beat follow each other
- **THEN** they are M1, O1, B2, O2

#### Scenario: Cues
- **WHEN** a cue, a bar, an off beat and a cue follow each other
- **THEN** they are C1, M1, O1, C2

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

### Requirement: Changing a marker's kind
One marker or several SHALL have their kind changed in one undo step, to any of section, phrase, bar, beat, off beat or cue, lower or higher. Each SHALL keep its time and its custom name, and the markers after it SHALL be renumbered. A marker given the kind it has SHALL not change, and a change that changes nothing SHALL record no step. Every marker named SHALL belong to the set.

#### Scenario: Lowered
- **WHEN** bar M3 is made a beat
- **THEN** it is a beat at its own time, the bars after it are numbered one lower, and one undo puts it back

#### Scenario: Several made bars
- **WHEN** three beats are made bars together
- **THEN** all three are bars, in one undo step

#### Scenario: Off beat made a cue
- **WHEN** off beat O2 is made a cue
- **THEN** it is a cue at its own time, the off beats after it are numbered one lower, and the set's drills are told

#### Scenario: Kind kept
- **WHEN** a bar is made a bar
- **THEN** nothing changes and no undo step is recorded

#### Scenario: Retyped grid marker
- **WHEN** a laid marker, detected or left by an earlier grid, has its kind changed
- **THEN** it stays through the next detection, as a marker placed by hand

### Requirement: Bars from a detection
A detection SHALL run between two markers of the set, START and END included, and lay a bar on each downbeat from the first to the second, as ordinary markers in one undo step. If asked, it SHALL also lay the other beats, off beats halfway between them, and a phrase every N bars counted from the first bar laid. Each point SHALL follow the moment rule, and a bar SHALL not be laid within 150 ms of a hand-placed bar, phrase or section.

#### Scenario: Bars laid
- **WHEN** a detection with downbeats at 1.0 s, 3.0 s and 5.1 s is laid from START to END on a set with no markers
- **THEN** there are bars at those times, and one undo removes them all

#### Scenario: Between two markers
- **WHEN** the same detection is laid between markers at 2.0 s and 6.0 s
- **THEN** there are bars at 3.0 s and 5.1 s only

#### Scenario: Beats and phrases asked for
- **WHEN** the detection is laid from START to END with beats, off beats and a phrase every 2 bars
- **THEN** every detected beat is a beat, an off beat lies halfway between each two, and the bars at 1.0 s and 5.1 s are phrases

#### Scenario: Hand bar nearby
- **WHEN** a hand-placed bar lies 120 ms from a detected downbeat
- **THEN** the hand bar stays where it is, and no bar is laid beside it

#### Scenario: Hand beat on a downbeat
- **WHEN** a hand-placed beat lies 30 ms from a detected downbeat
- **THEN** it is raised to a bar, keeping its time and its name

#### Scenario: Not two markers
- **WHEN** a detection names no markers, one, or a marker of another set
- **THEN** it is refused and nothing changes

#### Scenario: Nothing found
- **WHEN** a detection has no downbeats between the two markers
- **THEN** nothing is laid, no undo step is recorded, and the message says no bars were found

### Requirement: Detecting again
Detecting again SHALL first remove, in the same step, the laid markers between the two markers that nobody has moved, renamed or retyped since. A laid marker that is edited SHALL become an ordinary marker that stays. Laid markers outside the two SHALL stay.

#### Scenario: Laid again
- **WHEN** bars are detected twice over the same stretch, the second time with beats
- **THEN** only the second detection's markers are there, beside the hand-placed ones

#### Scenario: Corrected detection stays
- **WHEN** a detected bar is dragged to a new time and bars are detected again
- **THEN** the dragged bar stays where it was put, and no detected bar is laid beside it

#### Scenario: Another stretch kept
- **WHEN** bars are detected from 0 s to 30 s and then from 60 s to 90 s
- **THEN** the bars of both stretches are there

#### Scenario: Old grid replaced
- **WHEN** bars are detected over a stretch that still has markers an earlier grid laid, untouched
- **THEN** those markers are gone and only the detected ones are laid, beside the hand-placed ones

### Requirement: Clearing markers
A set's markers SHALL be cleared in one undo step, the manual ones, the automatic ones or both. Automatic markers are the laid ones nobody has touched. Manual markers are all the others, edited laid markers included. Clearing a kind the set has none of SHALL be refused.

#### Scenario: Automatic cleared
- **WHEN** a set's automatic markers are cleared
- **THEN** only its manual markers are left, and undo brings the automatic ones back

#### Scenario: Both cleared
- **WHEN** both manual and automatic markers are cleared
- **THEN** the set has no markers, in one undo step

#### Scenario: None of that kind
- **WHEN** automatic markers are cleared on a set that has none
- **THEN** it is refused and nothing changes

### Requirement: Hand-placed off beats become cues
Upgrading the database SHALL turn every off beat placed by hand into a cue, keeping its time and its custom name, and leave every laid off beat an off beat. Each drill of a set that had such an off beat SHALL get a note that its off beats placed by hand are now cues, named C instead of O. The undo history from before the upgrade SHALL be cleared. No other marker, loop or drill SHALL change.

#### Scenario: Off beats sorted
- **WHEN** a database with a hand-placed off beat, a laid off beat and a loop between two hand-placed off beats is upgraded
- **THEN** the hand-placed ones are cues, the laid one is an off beat, and the loop still runs between the same two markers

#### Scenario: Drills told
- **WHEN** a set with a hand-placed off beat and a drill is upgraded
- **THEN** the drill has a note that the set's off beats placed by hand are now cues, and its text is unchanged

#### Scenario: Nothing to sort
- **WHEN** a database whose sets have no hand-placed off beats is upgraded
- **THEN** no drill gets a note
