# Spec Delta

## ADDED Requirements

### Requirement: Local settings file
`make` SHALL read the file `.env` at the project root, if there is one, one `KEY=value` a line, and pass its variables to every command it runs. A variable set in the shell or on the `make` command line SHALL win over `.env`. `.env.example` SHALL list every variable the app and `make` read, commented out, with its default. `.env` SHALL be ignored by git.

#### Scenario: Read from .env
- **WHEN** `.env` sets `PORT=9000` and the shell sets no `PORT`
- **THEN** the command `make` runs sees `PORT=9000`

#### Scenario: Shell wins
- **WHEN** `.env` sets `PORT=9000` and the shell sets `PORT=7000`
- **THEN** the command `make` runs sees `PORT=7000`

#### Scenario: Command line wins
- **WHEN** `.env` sets `PORT=9000` and `make` is run with `PORT=7500`
- **THEN** the command `make` runs sees `PORT=7500`

#### Scenario: No .env
- **WHEN** there is no `.env`
- **THEN** `make` runs as before, with the app's own defaults

#### Scenario: Every variable listed
- **WHEN** the app or the Makefile reads a variable
- **THEN** `.env.example` names it
