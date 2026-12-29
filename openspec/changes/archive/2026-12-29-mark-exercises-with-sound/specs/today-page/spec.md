## ADDED Requirements

### Requirement: Sound files in the finder and the log
An exercise in the finder's list that has a sound file SHALL carry a mark that links to its studio. So SHALL a line of the log, today's or an earlier day's, whose exercise has a sound file now. The mark SHALL not start, stop or switch anything. A line with no exercise, or whose exercise has none, SHALL have no mark.

#### Scenario: In the finder
- **WHEN** the finder lists an exercise that has a sound file
- **THEN** its row has the mark beside the name, and it links to the studio

#### Scenario: Mark is only a link
- **WHEN** the mark is followed in the finder
- **THEN** the studio opens and nothing is started or switched

#### Scenario: In the log
- **WHEN** a line of the log is for an exercise that has a sound file
- **THEN** the line has the mark, and it links to the studio

#### Scenario: Attached later
- **WHEN** a sound file is attached to an exercise after a line was logged for it
- **THEN** that line has the mark too

#### Scenario: No exercise
- **WHEN** a line has no exercise, or its exercise has no sound file
- **THEN** it has no mark
