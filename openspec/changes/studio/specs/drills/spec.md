## MODIFIED Requirements

### Requirement: Drills belong to a track set
A drill SHALL belong to a track set, have a name and a script, and be removed with the set. Its tracks SHALL be called by their labels, or by their file names without the extension. It SHALL be renamed and deleted on its own.

#### Scenario: New drill
- **WHEN** a drill is created
- **THEN** it is on its set with an empty script, and the studio opens with it

#### Scenario: No name
- **WHEN** the name is blank
- **THEN** it is refused

#### Scenario: Set removed
- **WHEN** the track set is removed
- **THEN** its drills go with it

#### Scenario: Deleted
- **WHEN** a drill is deleted
- **THEN** it is gone and the page goes back to the studio
