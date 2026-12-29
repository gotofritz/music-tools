## ADDED Requirements

### Requirement: Peaks of a part
The peaks SHALL also be asked for a part of a file, from a start to an end in seconds, with the same number of slices over that part alone. A part that is empty, starts before 0 or ends after the file SHALL be refused.

#### Scenario: A part
- **WHEN** the peaks of the second half of a file are asked for
- **THEN** there is a lowest and a highest value for every slice of that half, and the quiet first half does not flatten them

#### Scenario: Part refused
- **WHEN** a part ends before it starts, or runs past the end of the file
- **THEN** it is refused
