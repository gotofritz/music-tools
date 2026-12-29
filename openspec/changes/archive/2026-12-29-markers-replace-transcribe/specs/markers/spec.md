## ADDED Requirements

### Requirement: Bars and beats from the set
A drill's score SHALL be built from its track set's markers. Every section, phrase and bar SHALL open a bar, and every beat SHALL be a beat of the bar it falls in. A bar's own marker SHALL be its first beat. Bars and beats SHALL cover the score from the first bar to its end with no gap or overlap. Off beats SHALL not be read.

#### Scenario: Four bars of four
- **WHEN** a set has four bars and the beats between them
- **THEN** the score has four bars of four beats

#### Scenario: No gaps
- **WHEN** a score is built
- **THEN** each bar and each beat begins where the one before ends, up to the end of the score

#### Scenario: Uneven bar
- **WHEN** a bar has five beats marked
- **THEN** it has five beats

#### Scenario: Sections and phrases
- **WHEN** a set has a section, then two bars, then a phrase
- **THEN** the score has four bars, the section and the phrase among them

#### Scenario: Off beats
- **WHEN** a bar has off beats between its beats
- **THEN** they are not beats of the score

### Requirement: Tune time
Score time SHALL be the tune's own time. The first bar SHALL begin at its marker, and the last bar SHALL end with the audio. `START` SHALL name 0 and `END` the end of the audio.

#### Scenario: First marker
- **WHEN** the first bar marker is 12 seconds into the tune
- **THEN** the first bar begins at 12 seconds, and `START` is still 0

#### Scenario: Last bar
- **WHEN** nothing follows the last bar marker
- **THEN** the last bar ends with the audio

#### Scenario: Beats before the first bar
- **WHEN** there are beats before the first bar marker
- **THEN** they belong to no bar

### Requirement: Bar numbers and names
Bars SHALL be numbered from 1 in time order, and beats from 1 within their bar. A marker's custom name SHALL name its bar or beat as well.

#### Scenario: Numbered
- **WHEN** a set has three bars
- **THEN** they are bars 1, 2 and 3, and the first beat of bar 2 is 2.1

#### Scenario: Custom name
- **WHEN** a phrase is renamed chorus
- **THEN** chorus names that bar

### Requirement: A set with no bars
A set with no section, phrase or bar marker SHALL have no score, and its drills SHALL say so.

#### Scenario: No bars
- **WHEN** a set has only beats, or no markers at all
- **THEN** a check of its drill says to mark the bars in the studio

## REMOVED Requirements

### Requirement: Bars and beats
**Reason**: It read Transcribe! section, measure, beat and auto markers; "Bars and beats from the set" reads the studio's.
**Migration**: Mark the tune in the studio.

### Requirement: Cues
**Reason**: Cues were Transcribe! text blocks. The studio has none.
**Migration**: Give the marker the cue stood on a custom name, and name that in the script.

### Requirement: Where the score starts and ends
**Reason**: The first-marker shift, the closing barline and the END marker belonged to the export; "Tune time" replaces them.
**Migration**: None: `START` and `END` still name the ends of the tune.

### Requirement: Numbering
**Reason**: The pickup bar 0 and the usual-length rule guessed at a cut snippet; the studio's bars are numbered from 1 as marked.
**Migration**: A script naming `BAR0` names the bar before the first; mark it as a bar, or use `START`.

### Requirement: Unusable markers
**Reason**: There is no file to be empty or to belong to another tune; "A set with no bars" covers what is left.
**Migration**: None.
