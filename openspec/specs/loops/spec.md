# loops Specification

## Purpose

A track set's loops: spans between two of its markers, named and timed from them, made, merged and deleted as one undo step each.

## Requirements

### Requirement: A loop is two of a set's markers
A loop SHALL belong to a track set and run from one of its markers to a later one, either end of which MAY be the set's START or END. Its name SHALL be worked out from its markers' shown names each time, never stored, and its span from their times, so it follows a marker that is moved, renamed or renumbered. Loops SHALL be listed in the order of their starts, then their ends.

#### Scenario: Made
- **WHEN** a loop is made from M5 to M9
- **THEN** the set has a loop named M5 – M9, from M5's time to M9's

#### Scenario: From the start
- **WHEN** a loop is made from START to M3
- **THEN** it runs from 0 to M3's time

#### Scenario: Follows its markers
- **WHEN** M9 of a loop from M5 to M9 is moved, and a bar is added before M5
- **THEN** the loop runs to the moved time, and is named M6 – M10

#### Scenario: Order
- **WHEN** loops M5 – M9, M1 – M3 and M1 – M2 are made
- **THEN** they are listed M1 – M2, M1 – M3, M5 – M9

### Requirement: Loops that cannot be made
A loop SHALL be refused, changing nothing, when its end is not after its start, when either marker is of another set, or when the set already has a loop on the same two markers.

#### Scenario: Backwards
- **WHEN** a loop from M9 to M5, or from M5 to M5, is asked for
- **THEN** it is refused

#### Scenario: Twice
- **WHEN** a second loop from M5 to M9 is asked for
- **THEN** it is refused, and the set still has one

#### Scenario: Another set
- **WHEN** a loop is asked for with a marker of another set
- **THEN** it is refused

### Requirement: A loop from a span
A loop SHALL be made from any span of the tune longer than a moment, as one undo step: each end SHALL be the marker on its moment if there is one, the set's START or END at the tune's ends, and otherwise an off beat made at that time.

#### Scenario: A span with free ends
- **WHEN** a span from 1200 to 1730 ms, on no markers, is made a loop
- **THEN** the set has off beats O1 at 1200 and O2 at 1730, and the loop O1 – O2; one undo removes all three

#### Scenario: A span on markers
- **WHEN** a span from 1020 ms, by M2 at 1000, to 2600 ms is made a loop
- **THEN** the loop runs from M2 to a new off beat at 2600, and no marker is made at M2

### Requirement: A marker that goes
When a marker is deleted, every loop on it SHALL go with it, in the same undo step, and an undo SHALL bring both back. When a marker moves past the other end of a loop, the loop SHALL stay, with its ends taken in time order.

#### Scenario: Deleted marker
- **WHEN** M9 is deleted, and the delete undone
- **THEN** the loop from M5 to M9 is gone, then back

#### Scenario: Crossed
- **WHEN** M5 is moved after M9
- **THEN** the loop runs from M9's time to M5's

### Requirement: Several at once
Loops SHALL be made from a run of markers, one for each adjacent pair; merged, replacing several with one from the earliest start to the latest end; and deleted together. Each SHALL be one undo step. Pairs that already have a loop SHALL be skipped when making several. A run MAY start at START and end at END.

#### Scenario: From a run
- **WHEN** loops are made from M1, M2, M3 and M4
- **THEN** the set has M1 – M2, M2 – M3 and M3 – M4, and one undo removes all three

#### Scenario: A run from the start
- **WHEN** loops are made from START, M3 and END
- **THEN** the set has START – M3 and M3 – END

#### Scenario: Merged
- **WHEN** M1 – M2 and M3 – M5 are merged
- **THEN** they are replaced by one loop M1 – M5, and one undo puts them back

#### Scenario: Merged onto one that is there
- **WHEN** M1 – M2 and M2 – M3 are merged, and M1 – M3 already exists
- **THEN** M1 – M2 and M2 – M3 go, and M1 – M3 stays the one loop

#### Scenario: Loops deleted together
- **WHEN** two loops are deleted
- **THEN** both go, and one undo brings them back
