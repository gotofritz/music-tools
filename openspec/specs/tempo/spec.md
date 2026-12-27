# tempo Specification

## Purpose

Reads the speed column. Transcribe! speaks in percentages and metronomes in BPM, and both get typed into the same box, so a speed is resolved against the exercise's target before anything compares it.

## Requirements

### Requirement: Speed notation
A speed SHALL be read as `N` (N BPM), `N/D` (N a minute, one every D beats, so N times D BPM) or `N%` (N percent of the exercise's target BPM). Spaces around the parts SHALL not matter, and the text SHALL be kept exactly as typed.

#### Scenario: BPM with a divisor
- **WHEN** the speed is `123/2`
- **THEN** it resolves to 246 BPM

#### Scenario: Percentage of a target
- **WHEN** the speed is `66%` and the target is 133 BPM
- **THEN** it resolves to about 88 BPM

#### Scenario: Kept as typed
- **WHEN** a speed is read
- **THEN** the text it was read from is kept byte for byte

### Requirement: Ratio to the target
The ratio SHALL be the resolved BPM over the target BPM, capped at 1. It SHALL be unknown when the BPM or the target is unknown or the target is 0. The two notations SHALL give the same ratio for the same tempo.

#### Scenario: Two notations, one ratio
- **WHEN** `88` and an equal percentage are read against the same target
- **THEN** they have the same ratio

#### Scenario: Faster than the target
- **WHEN** the speed is above the target
- **THEN** the ratio is 1

#### Scenario: No usable target
- **WHEN** the target is 0
- **THEN** the ratio is unknown

### Requirement: Free text is accepted
Reading a speed SHALL never fail. Text that is not a speed, and a percentage with no target, SHALL resolve to unknown and be shown as typed.

#### Scenario: Not a speed
- **WHEN** the speed is `fast`
- **THEN** its BPM and its ratio are unknown and nothing is refused

### Requirement: Display
A resolved speed SHALL be shown as its BPM, to one decimal at most, followed by what was typed when that says more than the number.

#### Scenario: Percentage with a target
- **WHEN** `66%` of 133 is shown
- **THEN** it reads `87.8 BPM (66%)`

### Requirement: Writing a ratio back
A new ratio SHALL be written in the notation the exercise already uses: a percentage stays a percentage, a BPM stays a BPM and keeps its `/D`. Free text and an empty speed SHALL become a percentage. A ratio outside 0 to 1, or with no target, SHALL be refused.

#### Scenario: Notation kept
- **WHEN** 0.8 is written over `66%` and over `88`, both with a target of 120
- **THEN** the first becomes `80%` and the second `96`

#### Scenario: Written and read back
- **WHEN** a ratio is written and the result is read
- **THEN** it gives the ratio that was written

#### Scenario: Nothing to write against
- **WHEN** the exercise has no target
- **THEN** writing a ratio is refused

#### Scenario: Ratio out of range
- **WHEN** the ratio is 0 or above 1
- **THEN** writing it is refused
