# browser-app Specification

## Purpose

Serves the practice app as a page on the player's own machine, usable with the network off and without JavaScript.

## Requirements

### Requirement: Local server
`make serve` SHALL serve the app for the database in `MUSIC_TOOLS_DB`, or the default one, on `127.0.0.1`, port 8567 unless `PORT` says otherwise. It SHALL print the address and the database, log each request, and open a browser unless `BROWSER=no` is given.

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
