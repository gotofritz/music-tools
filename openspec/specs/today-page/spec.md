# today-page Specification

## Purpose

Runs a practice session from one page: start, see and hear what is being practised, finish it, pick the next thing, and look back at the days before.

## Requirements

### Requirement: The log of the day
The page SHALL show the lines of the practice day in the order they were started, with the subtotals of the log groups and the total. It SHALL not list what is due.

#### Scenario: Lines and totals
- **WHEN** the day has lines
- **THEN** they are shown in order with the subtotals

#### Scenario: Queues are elsewhere
- **WHEN** exercises are due
- **THEN** the page links to the catalogue and does not list them

### Requirement: Picker
The picker SHALL have a button for each live module, in order, which opens its live rows, those due first, read-only. Picking a row SHALL start it.

#### Scenario: Module opened
- **WHEN** a module's button is pressed
- **THEN** its rows are listed under its name

#### Scenario: Row picked
- **WHEN** a row is picked
- **THEN** it is running and the picker is gone

#### Scenario: Closed
- **WHEN** the open module's button, or close, is pressed
- **THEN** the list closes

#### Scenario: Module gone
- **WHEN** the module is unknown or archived
- **THEN** it is not found

### Requirement: The running card
The running line SHALL be a card with the exercise's name, speed, target and notes, editable in place, its media, a stop for each of the five intervals, and discard. A stop and a discard SHALL be followed by the picker. Editing the text SHALL not interrupt what is playing.

#### Scenario: Five stops
- **WHEN** one of the five stops is pressed
- **THEN** the line is finished with that interval and the picker is shown

#### Scenario: Discard
- **WHEN** discard is pressed
- **THEN** the line is gone and the picker is shown

#### Scenario: Text edited
- **WHEN** the notes are edited on the card
- **THEN** only the text is redrawn, not the player

#### Scenario: Media edited
- **WHEN** a file is attached, removed or moved on the card
- **THEN** the players are redrawn; a label or a gain leaves them alone

#### Scenario: Drills
- **WHEN** the exercise has a track set
- **THEN** the card links to its drills

### Requirement: END
END SHALL be offered when the day has lines and none is running. It SHALL move the day under Earlier and leave the page blank. START, or starting a row, SHALL bring the day back.

#### Scenario: Pressed
- **WHEN** END is pressed
- **THEN** the day is the first of Earlier and the page starts blank

#### Scenario: Not offered
- **WHEN** the day has no lines, or one is running
- **THEN** there is no END

#### Scenario: Brought back
- **WHEN** START is pressed after END
- **THEN** the day's log is back with a new line

### Requirement: Earlier days
The days before SHALL be under the log, newest first, twenty at a time, each closed to one line with its totals. One button SHALL open or close them all. A day SHALL also have a page of its own, shown open.

#### Scenario: Closed on load
- **WHEN** the page is opened
- **THEN** every earlier day is closed and today's log is not closable

#### Scenario: All at once
- **WHEN** there are earlier days
- **THEN** one button opens or closes them all

#### Scenario: Load more
- **WHEN** there are more than twenty
- **THEN** a button loads the next ones

#### Scenario: Day page
- **WHEN** the page of a day is opened
- **THEN** its lines are shown; a day with none is not found

### Requirement: Day summary
A day's line SHALL have a cell for every log group, in module order, even with no time, with its time and a bar. The bars SHALL share one scale over all the days shown.

#### Scenario: Group without time
- **WHEN** a group had no practice that day
- **THEN** its cell shows 00:00 and an empty bar

#### Scenario: One scale
- **WHEN** one day has 60 minutes of a group and another 20
- **THEN** the second bar is a third of the first

### Requirement: Correct the log in place
Every finished line, today's or an earlier day's, SHALL be editable in place, each cell saved when it changes, and removable after a question. The running line SHALL not be. An emptied cell SHALL clear its field, except the description. A time that cannot be read SHALL be refused.

#### Scenario: Cell changed
- **WHEN** a cell is changed
- **THEN** it is saved, and the day is redrawn with its totals

#### Scenario: Cell emptied
- **WHEN** a cell is emptied
- **THEN** the field is cleared; an emptied description stays as it was

#### Scenario: Unreadable time
- **WHEN** a time is typed as `half past`
- **THEN** it is refused and the line does not change

#### Scenario: Line removed
- **WHEN** remove is pressed on a line
- **THEN** the page asks first, and then the line is gone

#### Scenario: Running line
- **WHEN** a line is running
- **THEN** it has no boxes and no remove

### Requirement: START, then a row
START SHALL open a line called `Practice` from that moment, finishing whatever was running, with the picker under it. The row picked next SHALL take that line, and the time since START.

#### Scenario: Pressed
- **WHEN** START is pressed
- **THEN** the line is running and the picker is shown

#### Scenario: Then a row picked
- **WHEN** START is pressed, and then a row is picked
- **THEN** the line is that row's, from the moment START was pressed
