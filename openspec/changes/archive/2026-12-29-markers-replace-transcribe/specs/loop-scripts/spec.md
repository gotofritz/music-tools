## ADDED Requirements

### Requirement: Ranges of bars, beats and names
A range `[x:y]` SHALL run from the start of `x` to the end of `y`, and `[x]` be `x` alone. Each SHALL be a bar (`BAR2`), a beat (`BAR2.B3`), a marker's custom name in any case, quoted if it has spaces, or `START` or `END`, which are points. A range past the end of the score SHALL stop there.

#### Scenario: Bars
- **WHEN** the script says `[BAR2:BAR6]`
- **THEN** it plays from the start of bar 2 to the end of bar 6

#### Scenario: Beats
- **WHEN** the script says `[BAR2.B2:BAR2.B3]`
- **THEN** it plays those two beats

#### Scenario: Labels
- **WHEN** a range names a bar or a beat by its custom name, in any case or in quotes
- **THEN** it plays that bar or beat

#### Scenario: Intro
- **WHEN** the script says `[START:BAR1]` and bar 1 starts two seconds in
- **THEN** it plays from 0 to the end of bar 1

#### Scenario: Past the end
- **WHEN** a range ends after the score
- **THEN** it stops at the end of the score

#### Scenario: Ends before it starts
- **WHEN** the script says `[BAR6:BAR2]`
- **THEN** it plays nothing and there is a warning with its line

## REMOVED Requirements

### Requirement: Ranges
**Reason**: It made cues points at either end of a range; "Ranges of bars, beats and names" is the same without cues.
**Migration**: A script ending a range on a cue ends it on a named marker instead.

### Requirement: Old drills
**Reason**: It replayed the retired `loop` command's drills over a Transcribe! file, and that file is no longer read.
**Migration**: None needed: the scripts it proved are still valid where their names are bars and beats.
