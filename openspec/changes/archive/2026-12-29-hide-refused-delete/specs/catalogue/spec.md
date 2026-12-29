## MODIFIED Requirements

### Requirement: Delete
A module or an exercise SHALL be deleted from its card after a question. A module's question SHALL say how many exercises go with it. The card of an exercise in the log, or of a module with one, SHALL offer no delete, and SHALL still offer archive or restore. A delete of one that arrives anyway SHALL be refused with the reason. An exercise's media SHALL go with it, and its files stay.

#### Scenario: Exercise deleted
- **WHEN** an exercise with no line in the log is deleted and confirmed
- **THEN** it is gone, and its media with it

#### Scenario: Module deleted
- **WHEN** a module is deleted and the question, which names its exercises, is confirmed
- **THEN** it and its exercises are gone

#### Scenario: No delete on the card
- **WHEN** the card of an exercise with a line in the log, or of a module with such an exercise, is shown
- **THEN** it has no delete button, and it has archive or restore

#### Scenario: In the log
- **WHEN** a delete arrives for an exercise, or a module with one, that has a line in the log
- **THEN** nothing is deleted and the page says why
