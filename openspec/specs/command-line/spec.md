# command-line Specification

## Purpose

Tracks practice from the terminal, over the same database and rules as the browser app.

## Requirements

### Requirement: What is next
`practice next [MODULE]` SHALL list each module's rows, those due first, with when they are due, their speed and their count, ten for each module unless `--limit` says otherwise.

#### Scenario: Overdue first
- **WHEN** `practice next` is run
- **THEN** each module has a block with how many rows are due, the most overdue first

#### Scenario: One module
- **WHEN** a module is named
- **THEN** only its rows are listed

#### Scenario: Nothing there
- **WHEN** the database is empty
- **THEN** it says there is nothing

### Requirement: Start, done and discard
`practice start` SHALL start an exercise, or anything with `--ad-hoc`. `practice done` SHALL finish what is running, with `--short`, `--long`, `--rotate` or `--hold` for another interval, and print the new due date and the log line. `practice discard` SHALL drop it.

#### Scenario: Started
- **WHEN** `practice start "le freak"` is run
- **THEN** the log shows it running

#### Scenario: Next one started
- **WHEN** another is started
- **THEN** the first is closed and scheduled, and the command says so

#### Scenario: Finished
- **WHEN** `practice done` is run
- **THEN** what is running is finished, and the due date and the line are printed

#### Scenario: Nothing running
- **WHEN** `practice done` is run with nothing running
- **THEN** it says so

#### Scenario: Another one is running
- **WHEN** `practice done` names an exercise that is not the running one
- **THEN** it is refused

#### Scenario: Discarded
- **WHEN** `practice discard` is run
- **THEN** nothing is logged

### Requirement: Naming an exercise
An exercise SHALL be named by `NAME`, or `MODULE/NAME` when several modules have it. An unknown name SHALL be refused with the closest ones.

#### Scenario: Misspelt
- **WHEN** an exercise is misspelt
- **THEN** the message suggests the closest names

#### Scenario: In two modules
- **WHEN** two modules have the name
- **THEN** it is refused until the module is given

### Requirement: The log
`practice log` SHALL print the lines and totals of today, or of the day given with `--day`. `practice day new` SHALL open today's block.

#### Scenario: Today
- **WHEN** `practice log` is run
- **THEN** it prints today's lines

#### Scenario: Day opened
- **WHEN** `practice day new` is run
- **THEN** today's block is open

### Requirement: Catalogue commands
Modules and exercises SHALL be listed, added, edited, moved, archived, restored and deleted from the terminal, under the rules of the catalogue. A refusal SHALL be a message and a failed exit.

#### Scenario: Modules
- **WHEN** modules are added, listed, shown, edited, archived and restored
- **THEN** each command does it and prints the result

#### Scenario: Exercises
- **WHEN** exercises are edited, given a speed, archived and deleted
- **THEN** each command does it and prints the result

#### Scenario: Move
- **WHEN** `practice move A B --to MODULE` is run
- **THEN** both are in that module with their schedule

#### Scenario: Refusal
- **WHEN** a module with rows, or an exercise in the log, is deleted
- **THEN** it is refused with a message
