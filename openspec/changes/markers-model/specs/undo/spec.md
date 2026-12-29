## MODIFIED Requirements

### Requirement: Every write is a step
Every write the player makes on today, the catalogue, media, drills and markers SHALL be recorded as one undo step, however many rows it changes. Undoing a step SHALL leave every row it changed as it was before the step: changed rows get their old values, deleted rows come back with their ids, added rows are removed. Rendering and page state SHALL NOT be steps.

#### Scenario: Stop undone
- **WHEN** the running exercise is stopped with `normal`, and the step is undone
- **THEN** the exercise, the log line and the day are exactly as they were before the stop, and the line is running again

#### Scenario: Switch is one step
- **WHEN** the player switches to another exercise, stopping the running one with `short`, and undoes once
- **THEN** the first exercise is running again, the second has no line, and neither schedule has moved

#### Scenario: Delete undone
- **WHEN** an exercise with media is deleted, and the step is undone
- **THEN** the exercise and its media are back, with the same ids

#### Scenario: Log line edit undone
- **WHEN** a log line's start time is changed, and the step is undone
- **THEN** the line has its old start time

#### Scenario: Marker edit undone
- **WHEN** a marker is added, raised, moved, renamed or deleted, and the step is undone
- **THEN** the set's markers are exactly as they were before
