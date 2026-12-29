# loop-scripts Specification

## Purpose

Defines the small language a practice loop is written in: which bars and beats play, in what order, how often, and how loud each track is meanwhile.

## Requirements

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

### Requirement: Levels
A range MAY set levels for its pass: `bass=50` and `bass=-6dB` relative to the mixer's gain, `all=50`, `silent`, `mute bass` and `solo drums`, later ones winning. A track SHALL be named by its label in any case, or `t1` to `t4`. A track not named SHALL play as the mixer has it. Silence SHALL last as long as the range.

#### Scenario: Track not named
- **WHEN** a line sets no level
- **THEN** every track plays at the mixer's level

#### Scenario: Percent and decibels
- **WHEN** a line sets `bass=50 drums=-6dB`
- **THEN** the bass is at half its gain and the drums about half

#### Scenario: Words
- **WHEN** a line says `solo drums`
- **THEN** only the drums play

#### Scenario: Later wins
- **WHEN** a line says `silent drums=100`
- **THEN** only the drums play

#### Scenario: Silent passage
- **WHEN** a range is `silent`
- **THEN** its length passes in silence

### Requirement: Levels over part of a range
An indented line under a range SHALL set one track's level over parts of it, as in `bass: [M2]=0`, or in every bar, as in `bass each bar: [B1:B2]=0`, where `B1` is each bar's own first beat. Where two overlap the later SHALL win. The range SHALL keep its length and be one pass.

#### Scenario: One bar of the range
- **WHEN** `bass: [M2]=0` is under `[M1:M2]`
- **THEN** the bass is out in bar 2 only

#### Scenario: Every bar
- **WHEN** `bass each bar: [B3:B4]=0` is under a range
- **THEN** the bass is out on beats 3 and 4 of every bar

#### Scenario: Overlap
- **WHEN** two such lines cover the same beat
- **THEN** the later one decides

#### Scenario: Outside the range
- **WHEN** the part is outside the range above it
- **THEN** it is an error

### Requirement: Loop variables
`repeat n in 1..4:` SHALL count `n` through the values, up or down, and `{…}` SHALL work out whole numbers from variables with `+`, `-`, `*` and brackets, in a name or as a bound. Anything else in the braces SHALL be an error. An empty range in an indented line SHALL give no warning.

#### Scenario: Counting
- **WHEN** `[M{n}]` is under `repeat n in 1..3:`
- **THEN** bars 1, 2 and 3 play

#### Scenario: Arithmetic
- **WHEN** the script says `[M{2*n}:M{2*n + 1}]`
- **THEN** the numbers are worked out for each value

#### Scenario: Shrinking beat
- **WHEN** a bass line plays one beat fewer of every bar on each of four passes
- **THEN** the four passes have four, three, two and one beats of bass, at the same length

#### Scenario: Not arithmetic
- **WHEN** the braces hold something else, or a variable that does not exist
- **THEN** it is an error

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

### Requirement: Errors say where and what
Every mistake in a script SHALL be reported with its line, its column and what was expected, and with the names that exist when a name is unknown.

#### Scenario: Unknown bar
- **WHEN** the second line names a bar the score does not have
- **THEN** the message is `line 2, column 2: no bar called M19; the set has M1–M8`

#### Scenario: Unknown track
- **WHEN** a line names a track that is not in the set
- **THEN** the message lists the tracks there are

#### Scenario: Wrong shape
- **WHEN** a colon, a bracket, an indent, a count or a level is wrong or missing
- **THEN** the message says where and what was expected

#### Scenario: None of that kind
- **WHEN** a script names `P1` and the set has no phrase marker
- **THEN** the message says the set has no phrases

### Requirement: Ranges of bars, beats and names
A range `[x:y]` SHALL run from the start of `x` to the end of `y`, `[x..y]` from the start of `x` to the start of `y`, and `[x]` be `x` alone. Each SHALL be any name the markers list gives a marker (`S2`, `P3`, `M7`, `B27`, `O4`, a custom name in any case, quoted if it has spaces), any of its aliases, `M7.B3` for a bar's beat, or `START` or `END`. A range past the end of the score SHALL stop there.

#### Scenario: Bars
- **WHEN** the script says `[M2:M6]`
- **THEN** it plays from the start of bar 2 to the end of bar 6

#### Scenario: Beats
- **WHEN** the script says `[M2.B2:M2.B3]`
- **THEN** it plays those two beats

#### Scenario: Labels
- **WHEN** a range names a bar or a beat by its custom name, in any case or in quotes
- **THEN** it plays that bar or beat

#### Scenario: Intro
- **WHEN** the script says `[START:M1]` and bar 1 starts two seconds in
- **THEN** it plays from 0 to the end of bar 1

#### Scenario: Past the end
- **WHEN** a range ends after the score
- **THEN** it stops at the end of the score

#### Scenario: Ends before it starts
- **WHEN** the script says `[M6:M2]`
- **THEN** it plays nothing and there is a warning with its line

#### Scenario: Up to the start
- **WHEN** the script says `[M2..M6]`
- **THEN** it plays bars 2 to 5, and stops where bar 6 starts

#### Scenario: Any alias
- **WHEN** the second bar is a phrase, P1, and the script says `[P1]`, `[M2]` or `[B5]`
- **THEN** `[P1]` plays the phrase up to the next phrase or section, `[M2]` that bar, and `[B5]` its first beat

#### Scenario: Global beats
- **WHEN** the script says `[B9:B12]` outside an each-bar lane
- **THEN** it plays the ninth to the twelfth beat of the tune, counted across bars

#### Scenario: Off beats
- **WHEN** the script says `[O1:O2]`
- **THEN** it plays from the first off beat to the second, and `[O1]` alone is an error that asks for an end

#### Scenario: Old bar names
- **WHEN** the script says `[BAR7]` or `[BAR7.B3]`
- **THEN** it is an error that says to write `M7` or `M7.B3`
