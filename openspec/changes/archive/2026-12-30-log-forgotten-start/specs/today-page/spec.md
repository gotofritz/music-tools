## ADDED Requirements

### Requirement: Logging a forgotten start
With nothing running and at least one line logged today, each exercise the finder lists SHALL offer **done**. It SHALL ask how the exercise ended: one of the five stops, or cancel. A stop SHALL write a line for that exercise from just after the day's last line ended until now, finished with that interval, and move its schedule on, as one undo step. Cancel SHALL change nothing. With nothing logged today, or with something running, **done** SHALL not be offered.

#### Scenario: Done with a stop
- **WHEN** nothing is running, a line was logged earlier today, and done is pressed on a listed exercise and a stop chosen
- **THEN** a line for it runs from just after the last line ended until now, finished with that interval

#### Scenario: Done cancelled
- **WHEN** done is pressed and cancel is chosen
- **THEN** nothing changes

#### Scenario: Nothing logged yet
- **WHEN** nothing has been logged today
- **THEN** the finder offers no done

#### Scenario: Something running
- **WHEN** an exercise is running
- **THEN** the finder offers no done, only the switch
