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

### Requirement: The running card
The running line SHALL be shown under the finder, at the page's reading width: the exercise's name, speed, target and notes, editable in place, the list of its media with a link to the studio of each track set, a stop for each of the five intervals, and discard. It SHALL not play the media. A stop and a discard SHALL leave the finder with nothing running.

#### Scenario: Five stops
- **WHEN** one of the five stops is pressed
- **THEN** the line is finished with that interval, and only the finder is shown

#### Scenario: Discard
- **WHEN** discard is pressed
- **THEN** the line is gone, and only the finder is shown

#### Scenario: Text edited
- **WHEN** the notes are edited on the card
- **THEN** only the text is redrawn, not the card

#### Scenario: Media edited
- **WHEN** a file is attached, removed or moved on the card
- **THEN** the media list is redrawn, with no player in it

#### Scenario: Drills
- **WHEN** the exercise has a track set
- **THEN** the card links to its studio

### Requirement: END
END SHALL be offered when the day has lines and none is running. It SHALL move the day under Earlier and leave the page blank. Picking an exercise SHALL bring the day back.

#### Scenario: Pressed
- **WHEN** END is pressed
- **THEN** the day is the first of Earlier and the page starts blank

#### Scenario: Not offered
- **WHEN** the day has no lines, or one is running
- **THEN** there is no END

#### Scenario: Brought back
- **WHEN** an exercise is picked after END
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

### Requirement: Finder
Under the date, the card SHALL have a text box for part of an exercise's name and a menu of the live modules. Under them, a list of live exercises SHALL appear only when the box has at least 3 characters or a module is chosen. With both, it SHALL list that module's exercises whose names contain the text. The list SHALL be due first. Picking an exercise with nothing running SHALL start it. The finder SHALL stay while an exercise is running, and a start or a switch SHALL clear it.

#### Scenario: Empty until asked
- **WHEN** the box has fewer than 3 characters and no module is chosen
- **THEN** no exercises are listed

#### Scenario: Typed
- **WHEN** at least 3 characters are typed
- **THEN** the live exercises of every module whose names contain them are listed, case aside

#### Scenario: Module chosen
- **WHEN** a module is chosen
- **THEN** its live exercises are listed, due first

#### Scenario: Both
- **WHEN** a module is chosen and at least 3 characters are typed
- **THEN** only that module's exercises containing them are listed

#### Scenario: Picked
- **WHEN** an exercise is picked with nothing running
- **THEN** a line for it starts now, and its card shows under the finder

#### Scenario: Cleared
- **WHEN** an exercise is started, or switched to
- **THEN** the box is empty, no module is chosen, and nothing is listed

### Requirement: Switching exercise
Picking an exercise while another is running SHALL first ask how the running one ends: one of the five stops, discard, or cancel. A stop or discard SHALL close the running line that way and start the picked one, in one operation. Cancel SHALL change nothing.

#### Scenario: Switched with a stop
- **WHEN** another exercise is picked and a stop is chosen
- **THEN** the running line is finished with that interval and a line for the picked one starts

#### Scenario: Switched with discard
- **WHEN** another exercise is picked and discard is chosen
- **THEN** the running line is gone and a line for the picked one starts

#### Scenario: Switch cancelled
- **WHEN** another exercise is picked and cancel is chosen
- **THEN** nothing changes

### Requirement: Sound files in the finder and the log
An exercise in the finder's list that has a sound file SHALL carry a mark that links to its studio. So SHALL a line of the log, today's or an earlier day's, whose exercise has a sound file now. The mark SHALL not start, stop or switch anything. A line with no exercise, or whose exercise has none, SHALL have no mark.

#### Scenario: In the finder
- **WHEN** the finder lists an exercise that has a sound file
- **THEN** its row has the mark beside the name, and it links to the studio

#### Scenario: Mark is only a link
- **WHEN** the mark is followed in the finder
- **THEN** the studio opens and nothing is started or switched

#### Scenario: In the log
- **WHEN** a line of the log is for an exercise that has a sound file
- **THEN** the line has the mark, and it links to the studio

#### Scenario: Attached later
- **WHEN** a sound file is attached to an exercise after a line was logged for it
- **THEN** that line has the mark too

#### Scenario: No exercise
- **WHEN** a line has no exercise, or its exercise has no sound file
- **THEN** it has no mark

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
