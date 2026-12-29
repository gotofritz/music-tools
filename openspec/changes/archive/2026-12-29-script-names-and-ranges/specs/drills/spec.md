## MODIFIED Requirements

### Requirement: Checked while typed
The editor SHALL show a script's error, or its length, passes and warnings, without saving it, and what a script can name: the tracks, and the counted names of the set's markers by kind, such as `M1–M8` and `O1–O3`. A set with no bars, or a missing file, SHALL be shown as a problem.

#### Scenario: Valid
- **WHEN** a script is checked
- **THEN** the answer has its length and its passes, silent ones marked

#### Scenario: Pass with levels in it
- **WHEN** a pass is split by a level that changes
- **THEN** it counts as one pass

#### Scenario: What can be named
- **WHEN** the editor opens
- **THEN** it lists the tracks, and the names of each kind of marker the set has

#### Scenario: Markers gone
- **WHEN** every bar marker of the set is deleted
- **THEN** the check says to mark the bars in the studio

## ADDED Requirements

### Requirement: A note when the markers change
When a write renumbers, renames, retypes or deletes markers a script could name, every drill of that set SHALL get a note saying what changed, in the same undo step. Adding a marker after the last of its kind, or moving one without changing the order, SHALL leave none. The note SHALL show over the script and mark the drill in the pulldown until the drill is saved or the note is dismissed, which is an undo step of its own.

#### Scenario: Renumbered
- **WHEN** a bar marker is added before M7 on a set with two drills
- **THEN** both drills have a note that a new bar came before M7

#### Scenario: Harmless
- **WHEN** a bar marker is added after the last bar, or a marker moved without passing another
- **THEN** no drill gets a note

#### Scenario: Undone with its write
- **WHEN** the write that left the note is undone
- **THEN** the note is gone too

#### Scenario: Saved or dismissed
- **WHEN** a drill with a note is saved, or its note dismissed
- **THEN** the note is gone, and undoing the dismiss brings it back

#### Scenario: Many changes
- **WHEN** more than five changes pile up on one drill
- **THEN** the note keeps the last five and says there were more
