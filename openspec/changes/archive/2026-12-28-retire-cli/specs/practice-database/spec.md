## MODIFIED Requirements

### Requirement: One file
The database SHALL be the file in `MUSIC_TOOLS_DB`, or `~/.local/share/music-tools/practice.db`. Every request SHALL close its connection when it ends.

#### Scenario: Closed
- **WHEN** a request ends, whether it succeeded or was refused
- **THEN** its connection is closed

#### Scenario: Two databases
- **WHEN** two apps are served over two files
- **THEN** neither sees the other's data

### Requirement: Backup as text
`make db-dump` SHALL write the whole database as SQL text to `backups/practice.sql`, or where `DUMP_TO` says, making the folder if it is missing.

#### Scenario: Dumped
- **WHEN** the database is dumped to a file
- **THEN** the file holds the tables and the rows
