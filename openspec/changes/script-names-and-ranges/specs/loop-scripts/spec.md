## MODIFIED Requirements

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
