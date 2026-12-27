# markers Specification

## Purpose

Reads the marks of a tune, exported from Transcribe!, into a score of bars, beats and cues that a loop script can name.

## Requirements

### Requirement: Bars and beats
Section and measure markers SHALL open bars, and beat and auto markers SHALL be beats of the bar they fall in. A bar's own marker SHALL be its first beat. Bars and beats SHALL cover the score with no gap or overlap.

#### Scenario: Four bars of four
- **WHEN** a file marks four bars and their beats
- **THEN** the score has four bars of four beats

#### Scenario: No gaps
- **WHEN** a score is built
- **THEN** each bar and each beat begins where the one before ends, up to the end of the score

#### Scenario: Uneven bar
- **WHEN** a bar has five beats marked
- **THEN** it has five beats

#### Scenario: Auto markers
- **WHEN** Transcribe! worked some beats out itself
- **THEN** they count as beats

### Requirement: Cues
A text block SHALL be a cue: a point in time with its text as its name. One after the end of the score SHALL still name its point.

#### Scenario: Named
- **WHEN** a text block says `JOHN`
- **THEN** `JOHN` names its time

#### Scenario: Past the end
- **WHEN** a text block comes after the end of the score
- **THEN** it can still be named

### Requirement: Where the score starts and ends
The first marker SHALL be time 0. The score SHALL end with the audio, or at a marker called `END`. A last bar marker with no beats SHALL close the last bar and not shorten the score.

#### Scenario: First marker
- **WHEN** the first marker is 12 seconds into the tune
- **THEN** the first bar begins at 0

#### Scenario: Last bar
- **WHEN** nothing closes the last bar
- **THEN** it ends with the audio

#### Scenario: Closing barline
- **WHEN** the last bar marker has no beats after it
- **THEN** it can be named, is not played as a bar, and the score still ends with the audio

#### Scenario: END marker
- **WHEN** a marker is called `END`
- **THEN** the score ends there

### Requirement: Numbering
Bars SHALL be numbered from 1. A first bar shorter than the usual SHALL be a pickup, numbered 0, and beats before the first bar marker SHALL form one. When two bar lengths are as common, the longer SHALL be the usual one.

#### Scenario: Pickup
- **WHEN** the first bar is short
- **THEN** it is bar 0 and the first full bar is bar 1

#### Scenario: No pickup
- **WHEN** the first bar is full
- **THEN** it is bar 1

#### Scenario: Loose beats
- **WHEN** there are beats before the first bar marker
- **THEN** they are bar 0

#### Scenario: Tie
- **WHEN** bars have 2, 4, 4 and 2 beats
- **THEN** the usual length is 4

### Requirement: Unusable markers
A file with no markers, with no bar markers, or whose markers do not fit the audio SHALL be refused with the reason.

#### Scenario: Empty file
- **WHEN** the file has no markers
- **THEN** the message says so

#### Scenario: Beats only
- **WHEN** the file has beats and no bars
- **THEN** the message says that bar markers are missing

#### Scenario: Another tune's markers
- **WHEN** the markers run past the end of the audio
- **THEN** the message says they do not belong to it
