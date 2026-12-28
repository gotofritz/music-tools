# Spec Delta

## MODIFIED Requirements

### Requirement: Sequence and repeats
Lines SHALL play from top to bottom. `* 8` SHALL repeat a range, and `repeat 8:` the lines indented under it, eight times. A time, as in `* 2m` or `* 90s`, SHALL repeat whole passes until it is filled. Blocks SHALL nest. `let name = [x:y]` SHALL name a range. `#` SHALL start a comment.

#### Scenario: Order
- **WHEN** a script has three lines
- **THEN** they play in that order

#### Scenario: Count
- **WHEN** a range is repeated `* 8`
- **THEN** it plays eight times

#### Scenario: Time
- **WHEN** a 14 second range is repeated `* 2m`
- **THEN** it plays nine whole times

#### Scenario: Block
- **WHEN** two lines are under `repeat 8:`
- **THEN** the pair plays eight times

#### Scenario: Named range
- **WHEN** `verse` is defined with `let` and used on a line
- **THEN** its range plays

#### Scenario: Nothing written
- **WHEN** the script is empty
- **THEN** it is a drill of no length and not an error

### Requirement: Header
Before the first range a script MAY set `speed` (50% to 100%, or a BPM against the exercise's target), `pitch` (12 semitones either way) and `tracks`, for the whole drill. A script SHALL use at most four tracks: a bigger set SHALL name its four, and the others are silent.

#### Scenario: Speed and pitch
- **WHEN** a script begins with `speed 80%` and `pitch -2`
- **THEN** the whole drill has them

#### Scenario: No speed
- **WHEN** the script gives none
- **THEN** the speed is left for the exercise to decide

#### Scenario: Big set
- **WHEN** a set of six names four with `tracks`
- **THEN** the other two are silent

#### Scenario: Big set, none named
- **WHEN** a set of six has no `tracks` line
- **THEN** the error shows how to write one

#### Scenario: Out of range or place
- **WHEN** the speed or pitch is out of range, or comes after the first range
- **THEN** it is an error
