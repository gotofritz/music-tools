# Spec Delta

## MODIFIED Requirements

### Requirement: Edit a row in place
A row's name, speed, target BPM, notes, due date and count SHALL be text until clicked, and be saved when changed. A speed SHALL be stored as typed and its BPM shown while typing. A target SHALL be a positive number or blank. A due date SHALL be a date or blank, and a count a whole number of 0 or more. A name in use SHALL be refused.

#### Scenario: Speed changed
- **WHEN** a speed is typed
- **THEN** it is stored as typed and the row shows what it resolves to

#### Scenario: While typing
- **WHEN** a speed is half typed
- **THEN** the preview shows `?` and no error

#### Scenario: Bad target
- **WHEN** the target is not a number
- **THEN** it is refused with a message

#### Scenario: Name taken
- **WHEN** the name of another row is typed
- **THEN** it is refused

#### Scenario: Due date and count
- **WHEN** a row's due date and count are changed
- **THEN** they are stored, and the queue is sorted again

#### Scenario: Bad count
- **WHEN** the count is not a whole number of 0 or more
- **THEN** it is refused with a message

## ADDED Requirements

### Requirement: Archived rows
A module's page SHALL list its archived rows apart, under the queue, each with restore and delete. A restore over a live row's name, and the delete of a row in the log, SHALL be refused with the reason. A delete SHALL ask first, and take the row's media with it.

#### Scenario: Listed apart
- **WHEN** a module has archived rows
- **THEN** they are listed under the queue, and not in it

#### Scenario: Restored
- **WHEN** restore is pressed on an archived row
- **THEN** it is back in the queue with its dates and count

#### Scenario: Restore refused
- **WHEN** a live row has the archived row's name
- **THEN** nothing changes and the page says why

#### Scenario: Deleted
- **WHEN** delete is pressed on an archived row with no line in the log, and confirmed
- **THEN** it is gone, and its media with it

#### Scenario: Delete refused
- **WHEN** the archived row has a line in the log
- **THEN** nothing is deleted and the page says why
