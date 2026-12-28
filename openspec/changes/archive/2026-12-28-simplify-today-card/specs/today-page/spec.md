## MODIFIED Requirements

### Requirement: The running card
The running line SHALL be shown under the finder, at the page's reading width: the exercise's name, speed, target and notes, editable in place, the list of its media, a stop for each of the five intervals, and discard. It SHALL not play the media. A stop and a discard SHALL leave the finder with nothing running.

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
- **THEN** the card links to its drills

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

## ADDED Requirements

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

## REMOVED Requirements

### Requirement: Picker
**Reason**: The finder replaces the row of module buttons.
**Migration**: Choose the module in the finder's menu, or type part of the name.

### Requirement: START, then a row
**Reason**: The clock starts when an exercise is picked; there is no untitled line to claim.
**Migration**: Pick the exercise in the finder.
