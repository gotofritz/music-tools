## MODIFIED Requirements

### Requirement: Checked while typed
The editor SHALL show a script's error, or its length, passes and warnings, without saving it, and what a script can name: the tracks and the bars. A set with no bars, or a missing file, SHALL be shown as a problem.

#### Scenario: Valid
- **WHEN** a script is checked
- **THEN** the answer has its length and its passes, silent ones marked

#### Scenario: Pass with levels in it
- **WHEN** a pass is split by a level that changes
- **THEN** it counts as one pass

#### Scenario: What can be named
- **WHEN** the editor opens
- **THEN** it lists the tracks and the bars

#### Scenario: Markers gone
- **WHEN** every bar marker of the set is deleted
- **THEN** the check says to mark the bars in the studio

## ADDED Requirements

### Requirement: Read from the set's markers
A drill SHALL read its bars and beats from its track set's markers each time it is checked or rendered, so that it follows every marker added, moved, renamed or deleted. It SHALL read no marker file, and none SHALL be asked for when a drill is made.

#### Scenario: New drill, name only
- **WHEN** a drill is made with a name and nothing else
- **THEN** it is made, reading its set's markers

#### Scenario: Tune with an intro
- **WHEN** the first bar marker is one second into the tune
- **THEN** bar 1 plays from there

#### Scenario: Follows the markers
- **WHEN** a bar marker is moved after the drill is written
- **THEN** the next render plays bar 1 from its new time

## REMOVED Requirements

### Requirement: Markers of a drill
**Reason**: A drill no longer names a Transcribe! export; "Read from the set's markers" replaces it.
**Migration**: The `marker_path` column is dropped; the drills and their scripts are kept.
