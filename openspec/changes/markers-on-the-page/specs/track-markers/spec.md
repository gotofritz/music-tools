## ADDED Requirements

### Requirement: Several at once
Several markers SHALL be added, nudged or deleted in one step. A batch of additions SHALL follow the moment rule one marker at a time, in the order given. A nudge SHALL move each marker by the same amount, and SHALL be refused whole if any marker would land before the start or on the moment of a marker that is not moving. Every marker named SHALL belong to the set.

#### Scenario: Added together
- **WHEN** three beats are added in one batch
- **THEN** there are three more beats and one undo step

#### Scenario: Nudged together
- **WHEN** two markers are nudged by 10 ms
- **THEN** both move by 10 ms

#### Scenario: Nudge refused
- **WHEN** a nudge would move one of the markers onto another marker, or before the start
- **THEN** none of them moves

#### Scenario: Deleted together
- **WHEN** three markers are deleted in one step
- **THEN** they are gone, and the rest are renumbered

#### Scenario: Another set's marker
- **WHEN** a marker of another set is named in a nudge or a delete
- **THEN** it is refused and nothing changes
