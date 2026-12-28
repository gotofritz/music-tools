# Spec Delta

## MODIFIED Requirements

### Requirement: The log of the day
The page SHALL show the lines of the practice day in the order they were started, with the subtotals of the log groups and the total. It SHALL not list what is due.

#### Scenario: Lines and totals
- **WHEN** the day has lines
- **THEN** they are shown in order with the subtotals

#### Scenario: Queues are elsewhere
- **WHEN** exercises are due
- **THEN** the page links to the catalogue and does not list them

## REMOVED Requirements

### Requirement: START
**Reason**: Its "Then stop on a row" scenario needs a module page's stop, and the module pages go.
**Migration**: Replaced by "START, then a row", where the row picked next takes the time.

## ADDED Requirements

### Requirement: START, then a row
START SHALL open a line called `Practice` from that moment, finishing whatever was running, with the picker under it. The row picked next SHALL take that line, and the time since START.

#### Scenario: Pressed
- **WHEN** START is pressed
- **THEN** the line is running and the picker is shown

#### Scenario: Then a row picked
- **WHEN** START is pressed, and then a row is picked
- **THEN** the line is that row's, from the moment START was pressed
