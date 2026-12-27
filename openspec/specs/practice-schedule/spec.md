# practice-schedule Specification

## Purpose

Decides when an exercise comes back after it is practised: growing intervals, sooner for a tune still under tempo, and two ways to put it at one end of its module's queue.

## Requirements

### Requirement: Interval table
The normal interval SHALL be read from 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 104, 108, 112, 120 days, at the practice count after it is increased, staying at the last value beyond the table, with a random jitter of up to 5% either way and rounding half up.

#### Scenario: Count after the increase
- **WHEN** a row practised 8 times is finished again
- **THEN** the interval is the one for count 9

#### Scenario: Beyond the table
- **WHEN** the count is past the end of the table
- **THEN** the interval stays at 120 days before the jitter

#### Scenario: Jitter
- **WHEN** many intervals are drawn for one count
- **THEN** every one is within 5% of the table

#### Scenario: Half days
- **WHEN** an interval falls on half a day
- **THEN** it is rounded up

### Requirement: Short and long
`short` SHALL use half of every interval and `long` one and a half times it, both rounded up to whole days.

#### Scenario: Scaled intervals
- **WHEN** a row is finished with `short` or `long`
- **THEN** it comes back after the scaled interval

### Requirement: Under tempo comes back sooner
The interval SHALL be multiplied by the exercise's tempo ratio when that is known. The result SHALL be at least one day, and that floor SHALL be applied after the scaling.

#### Scenario: Practised at 80%
- **WHEN** the ratio is 0.8
- **THEN** the interval is 0.8 of what it would be at full tempo

#### Scenario: Never the same day
- **WHEN** a scaled interval comes to less than a day
- **THEN** the row is due the next day

### Requirement: Rotate
`rotate` SHALL put the exercise behind the latest due date in its module, its own included, moved by a random -1 to +2 days. With no dates in the module it SHALL count from the day it was practised.

#### Scenario: Back of the queue
- **WHEN** a row is finished with `rotate`
- **THEN** it is due from one day before to two days after the module's latest due date

#### Scenario: Nothing to rotate behind
- **WHEN** no row of the module has a due date
- **THEN** the offset counts from the day it was practised

### Requirement: Hold
`hold` SHALL make the exercise due a day before the earliest due date among the other rows of its module, and SHALL never move its date later.

#### Scenario: Front of the queue
- **WHEN** a row is finished with `hold`
- **THEN** it is due one day before the earliest of the other rows

#### Scenario: Already in front
- **WHEN** the row is already due before all the others
- **THEN** its date does not change

#### Scenario: No other dates
- **WHEN** no other row of the module has a due date
- **THEN** its date does not change
