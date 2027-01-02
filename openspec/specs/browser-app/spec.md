# browser-app Specification

## Purpose

Serves the practice app as a page on the player's own machine, usable with the network off and without JavaScript.

## Requirements

### Requirement: Local server
`make serve` SHALL serve the app for the database in `BEEMO_DB`, or `MUSIC_TOOLS_DB`, or the default one, on `127.0.0.1`, port 8567 unless `PORT` says otherwise. It SHALL print the address and the database, log each request, and open a browser unless `BROWSER=no` is given.

#### Scenario: Served
- **WHEN** the app is served with `BROWSER=no`
- **THEN** it prints the database and `http://127.0.0.1:8567/`, and opens no browser

#### Scenario: Requests logged
- **WHEN** the app is served
- **THEN** every request is logged in the terminal

### Requirement: Works without JavaScript
Starting, stopping, finishing, moving, attaching, removing and correcting SHALL be ordinary forms. Without JavaScript they SHALL lead back to the page they came from. Editing a cell in place needs JavaScript.

#### Scenario: Plain form
- **WHEN** a form is sent without JavaScript
- **THEN** the change is made and the page is loaded again

#### Scenario: More days and picker
- **WHEN** the link to more days or the picker is followed without JavaScript
- **THEN** it is a whole page

### Requirement: Refusals are messages
A refused change SHALL be explained in a sentence on the page, leaving what was there in place, and be logged with its reason.

#### Scenario: Shown
- **WHEN** a change is refused
- **THEN** the page shows the reason and the list stays

#### Scenario: Without JavaScript
- **WHEN** a form is refused without JavaScript
- **THEN** the answer is a page with the same reason

#### Scenario: Logged
- **WHEN** a change is refused
- **THEN** the terminal has the request and the reason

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
