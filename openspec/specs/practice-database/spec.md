# practice-database Specification

## Purpose

Keeps everything in one SQLite file on the player's machine, upgrades it safely, and copies it to text so that its history can be kept in git.

## Requirements

### Requirement: One file
The database SHALL be the file in `BEEMO_DB`, or else in `MUSIC_TOOLS_DB`, or else `~/.local/share/beemo/practice.db`. Every request SHALL close its connection when it ends.

#### Scenario: Closed
- **WHEN** a request ends, whether it succeeded or was refused
- **THEN** its connection is closed

#### Scenario: Two databases
- **WHEN** two apps are served over two files
- **THEN** neither sees the other's data

#### Scenario: Old setting
- **WHEN** only `MUSIC_TOOLS_DB` is set
- **THEN** the database is the file it names

#### Scenario: New setting wins
- **WHEN** both `BEEMO_DB` and `MUSIC_TOOLS_DB` are set
- **THEN** the database is the file in `BEEMO_DB`

### Requirement: Upgrades
Opening a database SHALL bring it to the current version, once and in order, keeping what is in it. One from a newer version SHALL be refused and left alone.

#### Scenario: New file
- **WHEN** a new database is opened
- **THEN** it has every table and the current version

#### Scenario: Older file
- **WHEN** an older database is opened
- **THEN** its rows are carried over to the new form

#### Scenario: Newer file
- **WHEN** the database is from a newer version
- **THEN** it is refused and not changed

### Requirement: All or nothing
A change that fails SHALL leave the database as it was, and rows that others refer to SHALL not be removed under them.

#### Scenario: Failure
- **WHEN** a change fails half way
- **THEN** none of it is kept

#### Scenario: References
- **WHEN** a module that still has rows is deleted directly
- **THEN** the database refuses

### Requirement: Backup as text
`make db-dump` SHALL write the whole database as SQL text to `backups/practice.sql`, or where `DUMP_TO` says, making the folder if it is missing.

#### Scenario: Dumped
- **WHEN** the database is dumped to a file
- **THEN** the file holds the tables and the rows

### Requirement: Undo journal
The database SHALL hold the journal of the current practice day's undo steps beside the practice history. The journal SHALL NOT be practice history: steps of earlier days SHALL be deleted, and the backup MAY include it.

#### Scenario: Pruned
- **WHEN** a step is recorded on a new practice day
- **THEN** the journal holds no step of an earlier day

### Requirement: Old data folder carried over
When the app starts, or `make beat-this` runs, and `~/.local/share/beemo` does not exist but `~/.local/share/music-tools` does, the old folder SHALL be moved to the new name, with a link left at the old name. Nothing in it SHALL be copied, changed or deleted. Otherwise neither folder SHALL be touched.

#### Scenario: Existing install
- **WHEN** the app starts with only `~/.local/share/music-tools` there, holding a database
- **THEN** the default database is `~/.local/share/beemo/practice.db`, with the same rows, and `~/.local/share/music-tools` links to `~/.local/share/beemo`

#### Scenario: Stored paths still found
- **WHEN** a sound file stored by its path under `~/.local/share/music-tools` is served after the move
- **THEN** it is found through the link, and allowed

#### Scenario: Both folders
- **WHEN** both folders exist
- **THEN** neither is moved or changed

#### Scenario: Fresh install
- **WHEN** neither folder exists
- **THEN** nothing is moved, and the database is made in `~/.local/share/beemo`
