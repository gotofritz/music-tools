## ADDED Requirements

### Requirement: Undo journal
The database SHALL hold the journal of the current practice day's undo steps beside the practice history. The journal SHALL NOT be practice history: steps of earlier days SHALL be deleted, and the backup MAY include it.

#### Scenario: Pruned
- **WHEN** a step is recorded on a new practice day
- **THEN** the journal holds no step of an earlier day
