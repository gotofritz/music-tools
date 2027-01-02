## MODIFIED Requirements

### Requirement: Local server
`make serve` SHALL serve the app for the database in `BEEMO_DB`, or `MUSIC_TOOLS_DB`, or the default one, on `127.0.0.1`, port 8567 unless `PORT` says otherwise. It SHALL print the address and the database, log each request, and open a browser unless `BROWSER=no` is given.

#### Scenario: Served
- **WHEN** the app is served with `BROWSER=no`
- **THEN** it prints the database and `http://127.0.0.1:8567/`, and opens no browser

#### Scenario: Requests logged
- **WHEN** the app is served
- **THEN** every request is logged in the terminal
