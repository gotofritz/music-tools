# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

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
- **WHEN** a laid marker, detected or left by an earlier grid, has its kind changed
- **THEN** it stays through the next detection, as a marker placed by hand

## REMOVED Requirements

### Requirement: Laying again
**Reason**: It was about laying the grid again, and the grid is gone.
**Migration**: Detecting again, added above, keeps the same rule for detected markers and for the ones an earlier grid laid.

### Requirement: A grid from two bars
**Reason**: The grid lays a fixed bar length, and live playing drifts: on four real tunes it placed 5 to 10% of the bars. Detection replaces it.
**Migration**: Detect bars instead. Markers an earlier grid laid, untouched, are cleared by clear laid or replaced by the next detection; edited ones stay as hand-placed markers.
