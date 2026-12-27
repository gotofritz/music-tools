# practice-log Specification

## Purpose

Records what was practised, when and for how long, as it happens, and moves the schedule when an exercise is finished. It is the only record of the practice history.

## Requirements

### Requirement: Practice day
A practice day SHALL run to 4:00, so practice after midnight belongs to the evening it started on. Starting anything SHALL open the day.

#### Scenario: Past midnight
- **WHEN** practice happens before 4:00
- **THEN** it belongs to the previous date

#### Scenario: Day opened by practice
- **WHEN** an exercise is started and the day has no block yet
- **THEN** the block is made

### Requirement: Start
Starting an exercise SHALL write a running line with its description, speed, resolved BPM and log group as they are at that moment, and SHALL not change its schedule. Starting the exercise that is already running SHALL change nothing. Practice that is not in the catalogue SHALL be startable by a description.

#### Scenario: Line appears at once
- **WHEN** an exercise is started
- **THEN** the log holds a line for it with a start and no end

#### Scenario: Snapshot
- **WHEN** the exercise is renamed afterwards
- **THEN** the line keeps the old name

#### Scenario: Already running
- **WHEN** the running exercise is started again
- **THEN** its line keeps its start

#### Scenario: Not in the catalogue
- **WHEN** something is started by a description
- **THEN** the line has that description and belongs to no exercise

#### Scenario: Unknown exercise
- **WHEN** an exercise that does not exist is started
- **THEN** it is refused and nothing is written

### Requirement: One line at a time
Starting something SHALL finish whatever is running, at that moment, and schedule it on the normal interval.

#### Scenario: Next exercise
- **WHEN** a second exercise is started
- **THEN** the first line ends then, and its exercise is counted and scheduled

### Requirement: Unnamed line
A running line called `Practice`, with no exercise, SHALL be claimed by the next exercise that is started or stopped: it becomes that exercise's line and keeps its start. A line the player named SHALL be finished by a start, and keep its name when a stop claims it.

#### Scenario: Claimed by a start
- **WHEN** `Practice` is running and an exercise is started
- **THEN** the line becomes that exercise's, from its original start

#### Scenario: Claimed by a stop
- **WHEN** `Practice` is running and an exercise is stopped
- **THEN** the line becomes that exercise's and is finished

#### Scenario: Named by the player
- **WHEN** a line called `warm-up` is running and an exercise is started
- **THEN** `warm-up` is finished and a new line begins

### Requirement: Finish
Finishing a line SHALL set its end, add one to the exercise's count, set when it was last practised and move its due date by the chosen interval, all or nothing. It SHALL keep the snapshot, and MAY add a note. A finished line SHALL not be finished again.

#### Scenario: Done
- **WHEN** the running line is finished
- **THEN** it has an end, and the exercise has its new count and due date

#### Scenario: With a note
- **WHEN** a note is given
- **THEN** it is on the line

#### Scenario: Without an exercise
- **WHEN** a line that belongs to no exercise is finished
- **THEN** it ends and nothing is scheduled

#### Scenario: Twice
- **WHEN** a finished line is finished again
- **THEN** it is refused

#### Scenario: Failure half way
- **WHEN** a write fails while finishing
- **THEN** neither the line nor the exercise changes

### Requirement: Stop an exercise
Stopping an exercise SHALL finish its running line, and SHALL do nothing when another exercise is running. With nothing running it SHALL log the time since the day's last line ended as that exercise's, and do nothing when there is no such line or no time since it.

#### Scenario: Running
- **WHEN** the running exercise is stopped
- **THEN** its line is finished with the chosen interval

#### Scenario: Another one is running
- **WHEN** an exercise that is not running is stopped
- **THEN** nothing changes

#### Scenario: Forgot to start
- **WHEN** nothing is running, the last line ended at 22:10 and an exercise is stopped at 22:27
- **THEN** the log gets a line for it from 22:10 to 22:27, and it is scheduled

#### Scenario: Nothing to follow on from
- **WHEN** nothing is running and the day has no line, or its last one ends now
- **THEN** nothing is written

### Requirement: Discard
A running line SHALL be discardable, which leaves no trace of it. A finished line SHALL not be discarded. A line left running from an earlier day SHALL be discarded, not given an invented end.

#### Scenario: False start
- **WHEN** the running line is discarded
- **THEN** it is gone and nothing is scheduled

#### Scenario: Finished line
- **WHEN** a finished line is discarded
- **THEN** it is refused

#### Scenario: Left running overnight
- **WHEN** a line from an earlier day is still running
- **THEN** it is discarded

### Requirement: Totals
Durations, the subtotal of each log group and the total of the day SHALL be computed from the lines. Time between lines SHALL not count. A running line SHALL count up to now.

#### Scenario: Sample day
- **WHEN** a day has lines in two log groups
- **THEN** each group has its subtotal, wherever its lines are, and the day has their sum

#### Scenario: Gap
- **WHEN** there is a break between two lines
- **THEN** it is in no total

#### Scenario: Still running
- **WHEN** a line is running
- **THEN** the day's total includes it up to now

### Requirement: Correct a line
A finished line's fields SHALL be changeable one at a time. It SHALL stay on its practice day: a time before 4:00 is read as past midnight. A finished line MAY be removed. The running line SHALL be refused for both.

#### Scenario: Only what was given
- **WHEN** one field is changed
- **THEN** the others stay as they were

#### Scenario: Time changed
- **WHEN** a line's times change
- **THEN** the day's total follows

#### Scenario: Back across midnight
- **WHEN** an end at 00:05 is changed to 23:58
- **THEN** the line ends on the same evening

#### Scenario: Forward across midnight
- **WHEN** an end at 23:55 is changed to 00:10
- **THEN** the line ends on the next date

#### Scenario: Removed
- **WHEN** a finished line is removed
- **THEN** it is gone from the log and the day stays

#### Scenario: Running line
- **WHEN** the running line is changed or removed by hand
- **THEN** it is refused

### Requirement: End the day
Ending the day SHALL stamp it and keep its lines. It SHALL be refused while a line is running, and do nothing for a day with no lines. Starting anything SHALL reopen the day.

#### Scenario: Ended
- **WHEN** the day is ended
- **THEN** it is marked ended and keeps its lines

#### Scenario: Something running
- **WHEN** the day is ended while a line is running
- **THEN** it is refused

#### Scenario: Empty day
- **WHEN** a day with no lines is ended
- **THEN** nothing changes

#### Scenario: Started again
- **WHEN** something is started on an ended day
- **THEN** the day is open again

### Requirement: Earlier days
Earlier days SHALL be read newest first, in pages that continue from a date.

#### Scenario: Next page
- **WHEN** a page ends on a date
- **THEN** the next one begins with the practice day before it
