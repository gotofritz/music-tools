## MODIFIED Requirements

### Requirement: A loop from a span
A loop SHALL be made from any span of the tune longer than a moment, as one undo step: each end SHALL be the marker on its moment if there is one, the set's START or END at the tune's ends, and otherwise a cue made at that time.

#### Scenario: A span with free ends
- **WHEN** a span from 1200 to 1730 ms, on no markers, is made a loop
- **THEN** the set has cues C1 at 1200 and C2 at 1730, and the loop C1 – C2; one undo removes all three

#### Scenario: A span on markers
- **WHEN** a span from 1020 ms, by M2 at 1000, to 2600 ms is made a loop
- **THEN** the loop runs from M2 to a new cue at 2600, and no marker is made at M2
