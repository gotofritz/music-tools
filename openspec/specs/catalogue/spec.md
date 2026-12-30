# catalogue Specification

## Purpose

Sets up the modules and their exercises in the browser, in three columns: the modules, a module's exercises, and the card of the one chosen.

## Requirements

### Requirement: Three columns
The catalogue SHALL show the live modules in their order in the first column, the chosen module's live exercises in the second, and the chosen exercise's card in the third. Choosing SHALL redraw only the columns to its right. The choice SHALL be in the address, so that a reload or a link opens the same columns. The nav SHALL link to today and to the catalogue.

#### Scenario: Module chosen
- **WHEN** a module is clicked
- **THEN** its exercises fill the second column and the third is empty

#### Scenario: Exercise chosen
- **WHEN** an exercise is clicked
- **THEN** its card fills the third column

#### Scenario: Opened from the address
- **WHEN** the catalogue is opened with a module and an exercise in the address
- **THEN** both are chosen and the card is shown

#### Scenario: Unknown choice
- **WHEN** the address names a module or exercise that does not exist
- **THEN** it is not found

### Requirement: The exercises column
A module's exercises SHALL be listed by due date, those overdue marked and those with no date last, each with its speed, resolved when it has a target and flagged when it has none.

#### Scenario: Due first
- **WHEN** a module is chosen
- **THEN** its exercises are in the order they are due, without the archived ones

#### Scenario: No target
- **WHEN** an exercise has no target BPM
- **THEN** it is flagged and its speed is shown as typed

### Requirement: Add from a column
The modules column and the exercises column SHALL each end with a **+**. A module SHALL be added with a name and a log group, and go last. An exercise SHALL be added to the chosen module with a name, and be due that day. A name in use SHALL be refused with a message.

#### Scenario: Module added
- **WHEN** a name and a log group are given under the modules
- **THEN** the module is last in the column

#### Scenario: Exercise added
- **WHEN** a name is given under the exercises
- **THEN** the exercise is in the module, due today, and its card is open

#### Scenario: Name taken
- **WHEN** the name of another module, or of another exercise in the module, is given
- **THEN** nothing is added and the page says why

### Requirement: Exercise card
An exercise's name, speed, target BPM, style, notes, due date and count SHALL be edited on its card, as one form. **Done** SHALL save them together; **cancel** SHALL put back what is stored. A speed SHALL be stored as typed, its BPM shown while typing. A target SHALL be a positive number or blank, a due date a date or blank, a count a whole number of 0 or more. A bad value or a name in use SHALL refuse the whole card, which stays open. Media, the move, archive and delete act when pressed.

#### Scenario: Saved on done
- **WHEN** fields are changed on the card and done is pressed
- **THEN** they are all stored, and the exercises column shows the change

#### Scenario: Card cancelled
- **WHEN** fields are changed on the card and cancel is pressed
- **THEN** the card shows what is stored and nothing is saved

#### Scenario: Speed changed
- **WHEN** a speed is typed and done is pressed
- **THEN** it is stored as typed and the card shows what it resolves to

#### Scenario: While typing
- **WHEN** a speed is half typed
- **THEN** the preview shows `?` and no error

#### Scenario: Bad value
- **WHEN** the target, the due date or the count is not of its kind and done is pressed
- **THEN** it is refused with a message, nothing on the card is stored, and the card stays open

#### Scenario: Name taken
- **WHEN** the name of another exercise in the module is typed and done is pressed
- **THEN** it is refused, and nothing on the card is stored

#### Scenario: Order follows
- **WHEN** the due date is changed and done is pressed
- **THEN** the exercises column is in its new order

### Requirement: Module card
The pencil on a module SHALL open its card in the second column, in place of the exercises, to edit its name, log group and position. **Done** SHALL save them together and bring the list back; **cancel** SHALL bring it back with nothing saved. A new name SHALL change the module's slug. A name in use SHALL be refused, and the card stay open.

#### Scenario: Edited
- **WHEN** a module's name, log group or position is changed on its card and done is pressed
- **THEN** the exercises list is back and the modules column shows the change

#### Scenario: Cancelled
- **WHEN** fields are changed on the card and cancel is pressed
- **THEN** the exercises list is back and nothing is saved

#### Scenario: Name taken
- **WHEN** another module's name is typed
- **THEN** it is refused with a message, nothing is saved, and the card stays open

### Requirement: Move an exercise
An exercise SHALL be moved to another live module by dragging it onto that module, or by choosing the module on its card. Its schedule and media SHALL go with it. A move the catalogue refuses SHALL leave it where it was, with the reason.

#### Scenario: Dragged
- **WHEN** an exercise is dropped on another module
- **THEN** it leaves the column, and is in that module with its dates, count and media

#### Scenario: Chosen on the card
- **WHEN** another module is chosen on the card
- **THEN** the exercise moves there

#### Scenario: Refused
- **WHEN** the target module has a live exercise of the same name
- **THEN** nothing moves and the page says why

### Requirement: Media on the card
An exercise card SHALL list the exercise's media, a set with its tracks, each with remove, and a box that adds a sound file. It SHALL not play them. When the exercise has a track set, the card SHALL link to its studio.

#### Scenario: Listed
- **WHEN** an exercise has attachments
- **THEN** each is on the card, a set with its tracks

#### Scenario: Added
- **WHEN** a path to a sound file is given in the box
- **THEN** it is attached, and the list is redrawn

#### Scenario: Removed
- **WHEN** remove is pressed on an attachment
- **THEN** it is gone from the card, and the file stays where it is

#### Scenario: Studio
- **WHEN** the exercise has a track set
- **THEN** the card links to the set's studio

### Requirement: Archive and restore
A module or an exercise SHALL be archived from its card after a question. Archived ones SHALL be hidden until a column's filter shows them, dimmed, each with restore. An archived module SHALL take its exercises with it, and bring them back.

#### Scenario: Exercise archived
- **WHEN** archive is pressed on an exercise's card, and confirmed
- **THEN** it leaves the column and every queue, and its log lines stay

#### Scenario: Module archived
- **WHEN** archive is pressed on a module's card, and confirmed
- **THEN** it and its exercises leave the column and every queue

#### Scenario: Shown and restored
- **WHEN** the filter shows archived ones and restore is pressed on one
- **THEN** it is live again, with its dates and count

#### Scenario: Restore refused
- **WHEN** a live exercise has the archived one's name
- **THEN** nothing changes and the page says why

### Requirement: Delete
A module or an exercise SHALL be deleted from its card after a question. A module's question SHALL say how many exercises go with it. The card of an exercise in the log, or of a module with one, SHALL offer no delete, and SHALL still offer archive or restore. A delete of one that arrives anyway SHALL be refused with the reason. An exercise's media SHALL go with it, and its files stay.

#### Scenario: Exercise deleted
- **WHEN** an exercise with no line in the log is deleted and confirmed
- **THEN** it is gone, and its media with it

#### Scenario: Module deleted
- **WHEN** a module is deleted and the question, which names its exercises, is confirmed
- **THEN** it and its exercises are gone

#### Scenario: No delete on the card
- **WHEN** the card of an exercise with a line in the log, or of a module with such an exercise, is shown
- **THEN** it has no delete button, and it has archive or restore

#### Scenario: In the log
- **WHEN** a delete arrives for an exercise, or a module with one, that has a line in the log
- **THEN** nothing is deleted and the page says why

### Requirement: Sound files in the exercises column
An exercise in the exercises column that has a sound file SHALL carry a mark that links to its studio, to the first of its track sets when it has more than one. An exercise without one SHALL have no mark.

#### Scenario: With a sound file
- **WHEN** a module is chosen and one of its exercises has a sound file
- **THEN** that exercise's row has the mark, and it links to the exercise's studio

#### Scenario: Without a sound file
- **WHEN** an exercise has no sound file
- **THEN** its row has no mark

#### Scenario: Two track sets
- **WHEN** an exercise has two track sets
- **THEN** the mark links to the studio of the first, the one its card opens

### Requirement: Search
Above the columns, the catalogue SHALL have a text box for part of an exercise's name. With at least 3 characters, a list under it SHALL show the live exercises of every module whose names contain them, case aside, each with its module, due first. Fewer characters SHALL list nothing. Picking one SHALL open its module and its card in the columns, with both in the address, and empty the box.

#### Scenario: Searched
- **WHEN** at least 3 characters are typed in the catalogue's box
- **THEN** the live exercises of every module whose names contain them are listed with their modules, case aside

#### Scenario: Too short
- **WHEN** fewer than 3 characters are typed
- **THEN** nothing is listed

#### Scenario: Archived left out
- **WHEN** an archived exercise's name matches
- **THEN** it is not listed

#### Scenario: Result picked
- **WHEN** a listed exercise is picked
- **THEN** its module and its card fill the columns, both are in the address, and the box is empty
