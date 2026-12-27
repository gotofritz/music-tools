## ADDED Requirements

### Requirement: Markers of a track set
Markers SHALL belong to a track set and be shared by all of its tracks. Each SHALL have a time, a kind (section, phrase, bar, beat, off beat or cue) and a label. They SHALL be removed with the set. A score built from them SHALL be the same as one built from the export they came from.

#### Scenario: Same score from both
- **WHEN** an export is imported and a score is built from the stored markers
- **THEN** its bars, beats, cues and length are those of a score built from the file

#### Scenario: First tap is not time zero
- **WHEN** the first marker tapped is 0.4 seconds into the file
- **THEN** it stays at 0.4 seconds of the file

#### Scenario: Shared by the tracks
- **WHEN** a set has four tracks
- **THEN** its markers are drawn across every lane

### Requirement: Edit markers
A marker SHALL be addable, movable, nameable and deletable, and several taps SHALL be savable at once. `END` SHALL stay reserved. An edit that leaves no usable score SHALL be refused. One that breaks a loop SHALL be accepted, and the page SHALL say which loop it breaks.

#### Scenario: Tapped while playing
- **WHEN** the tune plays and the bar key is pressed four times
- **THEN** four bar markers are stored where the tune was, less the tapping delay

#### Scenario: Dragged
- **WHEN** a bar line is dragged
- **THEN** every loop that names that bar plays from the new place

#### Scenario: Breaks a loop
- **WHEN** a marker that a loop names is deleted
- **THEN** the marker is gone and the page names the loop and its error

### Requirement: Grid from two bars
Two bar markers and a meter SHALL be enough to lay bars, beats, off beats and a phrase every four bars over the whole file at that tempo. These markers SHALL be editable like any other, and laying the grid again SHALL replace them without touching those placed by hand.

#### Scenario: Laid out
- **WHEN** bars 1 and 2 are marked, with four beats to the bar
- **THEN** the whole file has bars and beats at that spacing

#### Scenario: Laid out again
- **WHEN** the grid is laid again after a marker was placed by hand
- **THEN** that marker is still there

### Requirement: Import and export
A Transcribe! export SHALL be importable into a track set, and its markers SHALL be exportable in the same format. Importing what was exported SHALL give the same markers.

#### Scenario: Round trip
- **WHEN** markers are exported and the file is imported
- **THEN** the markers are the same

#### Scenario: File refused
- **WHEN** the export is missing, outside the allowed folders or not usable
- **THEN** nothing is imported and the page says why
