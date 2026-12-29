## ADDED Requirements

### Requirement: Sound files in the exercises column
An exercise in the exercises column that has a sound file SHALL carry a mark that links to its studio, to the first of its track sets when it has more than one. An exercise without one SHALL have no mark, whatever else is attached to it.

#### Scenario: With a sound file
- **WHEN** a module is chosen and one of its exercises has a sound file
- **THEN** that exercise's row has the mark, and it links to the exercise's studio

#### Scenario: Without a sound file
- **WHEN** an exercise has no attachment, or only a video, a score, a link or a note
- **THEN** its row has no mark

#### Scenario: Two track sets
- **WHEN** an exercise has two track sets
- **THEN** the mark links to the studio of the first, the one its card opens
