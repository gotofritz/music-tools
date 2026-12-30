## ADDED Requirements

### Requirement: Search
Above the columns, the catalogue SHALL have a text box for part of an exercise's name. With at least 3 characters, a list under it SHALL show the live exercises of every module whose names contain them, case aside, each with its module, due first. Fewer characters SHALL list nothing. Picking one SHALL open its module and its card in the columns, with both in the address, and empty the box.

#### Scenario: Searched
- **WHEN** at least 3 characters are typed in the catalogue's box
- **THEN** the live exercises of every module whose names contain them are listed with their modules, case aside

#### Scenario: Too short
- **WHEN** fewer than 3 characters are typed
- **THEN** nothing is listed

#### Scenario: Archived left out
- **WHEN** an archived exercise's name matches
- **THEN** it is not listed

#### Scenario: Result picked
- **WHEN** a listed exercise is picked
- **THEN** its module and its card fill the columns, both are in the address, and the box is empty
