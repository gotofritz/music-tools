## ADDED Requirements

### Requirement: Changing a marker's kind
One marker or several SHALL have their kind changed in one undo step, to any of section, phrase, bar, beat or off beat, lower or higher. Each SHALL keep its time and its custom name, and the markers after it SHALL be renumbered. A marker given the kind it has SHALL not change, and a change that changes nothing SHALL record no step. Every marker named SHALL belong to the set.

#### Scenario: Lowered
- **WHEN** bar M3 is made a beat
- **THEN** it is a beat at its own time, the bars after it are numbered one lower, and one undo puts it back

#### Scenario: Several made bars
- **WHEN** three beats are made bars together
- **THEN** all three are bars, in one undo step

#### Scenario: Kind kept
- **WHEN** a bar is made a bar
- **THEN** nothing changes and no undo step is recorded

#### Scenario: Retyped grid marker
- **WHEN** a marker the grid laid has its kind changed
- **THEN** it stays through the next lay, as a marker placed by hand
