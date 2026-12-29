# undo Specification

## Purpose

Every change the player makes is one step on a stack for the practice day, which can be undone and redone.

## Requirements

### Requirement: Every write is a step
Every write the player makes on today, the catalogue, media, drills and markers SHALL be recorded as one undo step, however many rows it changes. Undoing a step SHALL leave every row it changed as it was before the step: changed rows get their old values, deleted rows come back with their ids, added rows are removed. Rendering and page state SHALL NOT be steps.

#### Scenario: Stop undone
- **WHEN** the running exercise is stopped with `normal`, and the step is undone
- **THEN** the exercise, the log line and the day are exactly as they were before the stop, and the line is running again

#### Scenario: Switch is one step
- **WHEN** the player switches to another exercise, stopping the running one with `short`, and undoes once
- **THEN** the first exercise is running again, the second has no line, and neither schedule has moved

#### Scenario: Delete undone
- **WHEN** an exercise with media is deleted, and the step is undone
- **THEN** the exercise and its media are back, with the same ids

#### Scenario: Log line edit undone
- **WHEN** a log line's start time is changed, and the step is undone
- **THEN** the line has its old start time

#### Scenario: Marker edit undone
- **WHEN** a marker is added, raised, moved, renamed or deleted, and the step is undone
- **THEN** the set's markers are exactly as they were before

### Requirement: One stack for the day
There SHALL be one stack of steps for every page, newest on top, kept in the database. Undo SHALL undo the newest step and remove it from the stack. The stack SHALL hold only steps of the current practice day; steps of earlier days SHALL NOT be undone, and SHALL be pruned.

#### Scenario: Newest first
- **WHEN** the player edits a note on the catalogue, then discards on today, and undoes once
- **THEN** the discard is undone and the note is still edited

#### Scenario: Stops at the day
- **WHEN** a step was made at 23:00 and the player undoes at 04:30 the next morning
- **THEN** nothing is undone, and the stack is empty

#### Scenario: Survives a reload
- **WHEN** a step was made, and the app is started again over the same database
- **THEN** that step can still be undone

### Requirement: Undo button
Every page SHALL have an undo button that names the newest step (`undo: done le freak`), and is disabled with nothing to undo. It SHALL show the new newest step after any write, without a reload. Cmd+Z or Ctrl+Z SHALL press it when no text field has focus. Undoing SHALL reload the page, so everything on it shows the rows as they are now.

#### Scenario: Named
- **WHEN** the newest step is stopping `le freak`
- **THEN** the button reads `undo: done le freak`

#### Scenario: Nothing to undo
- **WHEN** the stack is empty
- **THEN** the button is disabled, and posting an undo answers 409 with a message

#### Scenario: Refreshed after a write
- **WHEN** any write succeeds
- **THEN** its answer tells the page to redraw the button

#### Scenario: Keyboard
- **WHEN** a page is shown
- **THEN** the button declares the shortcut `Meta+Z Control+Z`

### Requirement: Redo
Undoing a step SHALL put it on a redo stack, and redo SHALL make the newest undone step again, leaving every row it changed as it was after the step, and put it back on the undo stack. Any new write SHALL empty the redo stack. A redo button beside undo SHALL name the step it will redo (`redo: done le freak`), be disabled with nothing to redo, and be pressed by Cmd+Shift+Z or Ctrl+Shift+Z when no text field has focus. The redo stack SHALL hold only steps of the current practice day.

#### Scenario: Undo then redo
- **WHEN** the running exercise is stopped with `normal`, undone, then redone
- **THEN** the exercise, the log line and the day are exactly as they were after the stop

#### Scenario: A write empties redo
- **WHEN** a step is undone, and then a note is edited
- **THEN** there is nothing to redo, and the redo button is disabled

#### Scenario: Redo named
- **WHEN** the newest undone step is stopping `le freak`
- **THEN** the redo button reads `redo: done le freak` and declares the shortcut `Meta+Shift+Z Control+Shift+Z`
