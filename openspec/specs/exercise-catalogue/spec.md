# exercise-catalogue Specification

## Purpose

Holds the modules and the exercises in them. A module is a practice area with a queue of its own; what leaves the catalogue never takes practice history with it.

## Requirements

### Requirement: Modules
A module SHALL have a name, unique, a slug made from it, a log group its time is added up under, and a position. All SHALL be changeable. Its queue SHALL be independent of every other module's.

#### Scenario: New module
- **WHEN** a module is added
- **THEN** it has a slug made from its name

#### Scenario: Renamed
- **WHEN** a module is renamed
- **THEN** its slug changes with it

#### Scenario: Name taken
- **WHEN** a module is given another module's name
- **THEN** it is refused

#### Scenario: Overview
- **WHEN** the modules are listed
- **THEN** each has its own count of rows and of rows due, without the archived ones

#### Scenario: Log group and position
- **WHEN** a module's log group or position is changed
- **THEN** the listing shows the change

### Requirement: Queue order
A module's exercises SHALL be listed by due date, earliest first, those without a date last, and without the archived ones.

#### Scenario: Undated rows
- **WHEN** some rows have no due date
- **THEN** they come after every dated one

### Requirement: Exercise names
An exercise's name SHALL be unique among the live rows of its module, whatever the case, when it is added, renamed, moved or restored.

#### Scenario: Taken
- **WHEN** a row is renamed to the name of another in its module
- **THEN** it is refused

#### Scenario: Used by an archived row
- **WHEN** only an archived row has the name
- **THEN** it is accepted

#### Scenario: Restored over a live row
- **WHEN** an archived row is restored and a live one has its name
- **THEN** it is refused

### Requirement: Archive
Archiving a module or an exercise SHALL take it out of every queue and be reversible. An archived module SHALL take its rows with it.

#### Scenario: Module archived
- **WHEN** a module is archived
- **THEN** neither it nor its rows are due

#### Scenario: Module restored
- **WHEN** it is restored
- **THEN** its rows are back

### Requirement: Delete never loses history
An exercise in the log SHALL not be deleted, nor a module with such an exercise, even by force. Any other exercise SHALL be deletable with its media. A module with rows SHALL be deleted only by force.

#### Scenario: Never practised
- **WHEN** an exercise with no line in the log is deleted
- **THEN** it is gone, and its media with it

#### Scenario: In the log
- **WHEN** an exercise with a line in the log is deleted
- **THEN** it is refused

#### Scenario: Module with rows
- **WHEN** a module with rows is deleted without force
- **THEN** it is refused; with force the module and its rows are gone

#### Scenario: Module in the log
- **WHEN** a module with a practised row is deleted by force
- **THEN** it is refused

#### Scenario: Empty module
- **WHEN** a module with no rows is deleted
- **THEN** it is gone

### Requirement: Move between modules
Exercises SHALL be movable to another live module, several at once, keeping their schedule and media. Lines already in the log SHALL not change. When one of them cannot move, none SHALL.

#### Scenario: Moved
- **WHEN** an exercise is moved
- **THEN** it has the same count, dates and media in the new module

#### Scenario: Log unchanged
- **WHEN** a practised exercise is moved
- **THEN** its old lines keep the old log group

#### Scenario: Name clash
- **WHEN** one of several names is taken in the target, or two of them are the same
- **THEN** it is refused, and every row stays where it was

#### Scenario: Archived name in the target
- **WHEN** only an archived row of the target has the name
- **THEN** the exercise moves

#### Scenario: Archived row or target
- **WHEN** the exercise or the target module is archived
- **THEN** it is refused
