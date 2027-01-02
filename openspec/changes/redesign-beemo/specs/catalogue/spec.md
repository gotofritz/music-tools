# Spec Delta

## ADDED Requirements

### Requirement: Column counts and path
Each column's heading SHALL show how many rows it holds, and a path above the columns SHALL name the chosen module and exercise. The path SHALL be redrawn with the columns when the choice changes.

#### Scenario: Counts and path
- **WHEN** the catalogue is opened on a module of six live exercises, with one of them chosen
- **THEN** the modules heading shows the number of live modules, the exercises heading shows 6, and the path names the module and the exercise
