# module-page Specification

## Purpose

Sets up a module's exercises in the browser: its queue, editing rows and their media in place, adding, moving and archiving them.

## Requirements

### Requirement: Queue
A module's page SHALL list its live rows, those due first, with the running one at the top and marked. A row's speed SHALL be shown resolved when it has a target, and a row without one SHALL say so. An unknown module SHALL not be found.

#### Scenario: Due first
- **WHEN** the page is opened
- **THEN** the rows are in the order they are due, without the archived ones

#### Scenario: Running row
- **WHEN** a row is running
- **THEN** it is first and marked

#### Scenario: No target
- **WHEN** a row has no target BPM
- **THEN** it is flagged and its speed is shown as typed

#### Scenario: Unknown module
- **WHEN** there is no such module
- **THEN** it is not found

### Requirement: Start and stop on a row
Every row SHALL have a start and a stop for each of the five intervals, at all times. After either, the queue SHALL be shown in its new order.

#### Scenario: Stop
- **WHEN** a stop is pressed on the running row
- **THEN** it is finished with that interval and the queue is sorted again

#### Scenario: Stop on another row
- **WHEN** a stop is pressed on a row that is not running, while another is
- **THEN** nothing changes

### Requirement: Edit a row in place
A row's name, speed, target BPM and notes SHALL be text until clicked, and be saved when changed. A speed SHALL be stored as typed and its BPM shown while typing. A target SHALL be a positive number or blank. A name in use SHALL be refused.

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

### Requirement: Add and archive rows
A row added on the page SHALL be due that day. A row SHALL be archived from the page after a question.

#### Scenario: Added
- **WHEN** a row is added
- **THEN** it is in the module and due today

#### Scenario: Archived
- **WHEN** archive is pressed on a row
- **THEN** the page asks first, and then the row leaves the queue and its log lines stay

### Requirement: Move rows
Rows SHALL be ticked and moved together to another live module.

#### Scenario: Moved
- **WHEN** rows are ticked and a module is chosen
- **THEN** they leave this queue for the other one

#### Scenario: Refused
- **WHEN** the target has a row of the same name
- **THEN** nothing moves and the page says why

#### Scenario: Nowhere to move
- **WHEN** there is no other live module
- **THEN** there is nothing to move with

### Requirement: Media of a row
A row SHALL list its attachments under its name, each with edit and remove. Adding and editing SHALL be a dialog with two boxes: the path, link or note, and a label. A refusal SHALL be shown in the dialog.

#### Scenario: Listed
- **WHEN** a row has attachments
- **THEN** each is on a line of its own, a set with its tracks

#### Scenario: Added
- **WHEN** a value is typed in the box
- **THEN** it is attached as the kind it is, and the list is redrawn

#### Scenario: Edited
- **WHEN** the path and the label are edited
- **THEN** both change and the mute stays

#### Scenario: Edit refused
- **WHEN** the new path is outside the allowed folders
- **THEN** there is a message and nothing changes
