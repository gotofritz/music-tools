# drills Specification

## Purpose

Keeps drills, the scripts written for a tune, with its track set, checks them while they are typed, and renders them to sound.

## Requirements

### Requirement: Drills belong to a track set
A drill SHALL belong to a track set, have a name and a script, and be removed with the set. Its tracks SHALL be called by their labels, or by their file names without the extension. It SHALL be renamed and deleted on its own.

#### Scenario: New drill
- **WHEN** a drill is created
- **THEN** it is on its set with an empty script, and the studio opens with it

#### Scenario: No name
- **WHEN** the name is blank
- **THEN** it is refused

#### Scenario: Set removed
- **WHEN** the track set is removed
- **THEN** its drills go with it

#### Scenario: Deleted
- **WHEN** a drill is deleted
- **THEN** it is gone and the page goes back to the studio

### Requirement: Saved as written
A script SHALL be saved whether it is valid or not.

#### Scenario: Broken script
- **WHEN** a script with an error is saved
- **THEN** it is kept, and the editor shows it with its error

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

### Requirement: Rendered sound
A drill SHALL render to one sound file as long as its passes, each track at its level, gain and shift, at the script's speed or else the exercise's, with its pitch kept. A muted track SHALL sound only where the script sets its level. Cuts SHALL be faded so that they do not click.

#### Scenario: Passes in order
- **WHEN** a drill is rendered
- **THEN** its passes follow each other and silent ones keep their length

#### Scenario: Levels
- **WHEN** a script sets a track to 50
- **THEN** it plays at half its gain in the mixer

#### Scenario: Muted track
- **WHEN** a track is muted in the mixer
- **THEN** it is heard only where the script gives it a level

#### Scenario: Shifted track
- **WHEN** a track has a shift
- **THEN** it plays that much later

#### Scenario: Speed
- **WHEN** the script has no speed
- **THEN** the exercise's is used; with one, the script's is

#### Scenario: Cuts
- **WHEN** a pass is cut in the middle of a sound
- **THEN** the cut is faded

#### Scenario: Cannot be rendered
- **WHEN** the script has an error, or a file is gone
- **THEN** there is no sound and the message says why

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

### Requirement: Downloaded drill
A rendered drill SHALL be served as a download named after the drill, as `<name>.wav`, from the render cache when it is there. Characters a file system refuses SHALL be made hyphens in the file name.

#### Scenario: Named after the drill
- **WHEN** the drill verse is downloaded
- **THEN** the file is verse.wav

#### Scenario: Name a file system refuses
- **WHEN** the drill A/B: slow is downloaded
- **THEN** the file is A-B- slow.wav

#### Scenario: No second render
- **WHEN** a drill that was just rendered is downloaded
- **THEN** it comes from the render cache, with nothing rendered again
