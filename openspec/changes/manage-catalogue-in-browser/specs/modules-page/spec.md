# Spec Delta

## Purpose

Sets up the modules in the browser: lists them with their counts, and adds, edits, archives, restores and deletes them.

## ADDED Requirements

### Requirement: Modules listed
A modules page SHALL list the live modules in their order, each with its log group, its count of live rows and of rows due, and a link to its page. The archived modules SHALL be listed after them, apart. The nav SHALL link to the page.

#### Scenario: Counts
- **WHEN** the modules page is opened
- **THEN** each live module shows its rows and its rows due, without the archived rows

#### Scenario: Archived apart
- **WHEN** a module is archived
- **THEN** it is listed under the live ones, with no link to a queue

### Requirement: Add a module
A module SHALL be added from the page with a name and a log group, and go last unless a position is given. A name in use SHALL be refused with a message.

#### Scenario: Added
- **WHEN** a name and a log group are submitted
- **THEN** the module is listed, and has a page at its slug

#### Scenario: Name taken
- **WHEN** another module's name is submitted
- **THEN** nothing is added and the page says why

### Requirement: Edit a module in place
A module's name, log group and position SHALL be edited in place on the page, each saved when changed. A new name SHALL change the slug. A name in use SHALL be refused.

#### Scenario: Renamed
- **WHEN** a module is renamed
- **THEN** its page is at the new slug

#### Scenario: Log group and position
- **WHEN** a module's log group or position is changed
- **THEN** the list and the nav show the change

#### Scenario: Name taken
- **WHEN** another module's name is typed
- **THEN** it is refused with a message and the name stays

### Requirement: Archive and restore a module
A module SHALL be archived from the page after a question, and restored from the archived list. Its rows SHALL go and come back with it.

#### Scenario: Archived
- **WHEN** archive is pressed and confirmed
- **THEN** the module and its rows leave every queue and the nav, and are listed as archived

#### Scenario: Restored
- **WHEN** restore is pressed on an archived module
- **THEN** it and its rows are back

### Requirement: Delete a module
A module SHALL be deleted from the page after a question. A module with rows SHALL be deleted with them only when the question says so. One with a practised row SHALL be refused, with the reason.

#### Scenario: Empty
- **WHEN** an empty module is deleted
- **THEN** it is gone

#### Scenario: With rows
- **WHEN** a module with rows is deleted
- **THEN** the question names how many rows go with it, and confirming deletes them all

#### Scenario: In the log
- **WHEN** a module with a practised row is deleted
- **THEN** nothing is deleted and the page says why
