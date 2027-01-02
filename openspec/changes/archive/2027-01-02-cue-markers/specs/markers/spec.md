## MODIFIED Requirements

### Requirement: Bars and beats from the set
A drill's score SHALL be built from its track set's markers. Every section, phrase and bar SHALL open a bar, and every beat SHALL be a beat of the bar it falls in. A bar's own marker SHALL be its first beat. Bars and beats SHALL cover the score from the first bar to its end with no gap or overlap. Off beats and cues SHALL not be read.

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


#### Scenario: Cues
- **WHEN** a bar has a cue between its beats
- **THEN** it is not a beat of the score, and a script can still name it
