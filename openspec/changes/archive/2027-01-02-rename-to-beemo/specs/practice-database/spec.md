## MODIFIED Requirements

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

## ADDED Requirements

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
