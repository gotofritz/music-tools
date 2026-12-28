# drills Specification

## Purpose

Keeps drills, the scripts written for a tune, with its track set, checks them while they are typed, and renders them to sound.

## Requirements

### Requirement: Drills belong to a track set
A drill SHALL belong to a track set, have a name and a script, and be removed with the set. Its tracks SHALL be called by their labels, or by their file names without the extension. It SHALL be renamed and deleted on its own.

#### Scenario: New drill
- **WHEN** a drill is created
- **THEN** it is on its set with an empty script, and its editor opens

#### Scenario: No name
- **WHEN** the name is blank
- **THEN** it is refused

#### Scenario: Set removed
- **WHEN** the track set is removed
- **THEN** its drills go with it

#### Scenario: Deleted
- **WHEN** a drill is deleted
- **THEN** it is gone and the page goes back to the set's drills

### Requirement: Markers of a drill
A drill SHALL read its bars, beats and cues from a Transcribe! export named when it is made, which SHALL exist and be in the allowed folders. The times in it SHALL be the tune's own.

#### Scenario: File refused
- **WHEN** the export is missing or outside the allowed folders
- **THEN** the drill is not made and the page says why

#### Scenario: Tune with an intro
- **WHEN** the first marker is one second into the tune
- **THEN** bar 1 plays from there

### Requirement: Saved as written
A script SHALL be saved whether it is valid or not.

#### Scenario: Broken script
- **WHEN** a script with an error is saved
- **THEN** it is kept, and the editor shows it with its error

### Requirement: Checked while typed
The editor SHALL show a script's error, or its length, passes and warnings, without saving it, and what a script can name: the tracks, the bars and the cues. A missing file SHALL be shown as a problem.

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
- **WHEN** the marker file was deleted
- **THEN** the check names it as the problem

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

### Requirement: Drills from the terminal
`practice drill SCRIPT --audio FILE --markers FILE` SHALL render a script without the database, with each `--audio` a track, to the script's name as `.wav` or to `--output`. The audio SHALL begin at the first marker, unless `--whole` says the markers' times are the file's own.

#### Scenario: Rendered
- **WHEN** a script is run with two audio files
- **THEN** the sound file is written, and the tracks, passes and length are printed

#### Scenario: Whole file
- **WHEN** `--whole` is given
- **THEN** the marker times are read as the file's own

#### Scenario: Script error
- **WHEN** the script has an error
- **THEN** the message has the script's name, line and column

#### Scenario: No audio
- **WHEN** `--audio` is missing
- **THEN** it is refused
