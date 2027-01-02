# Spec Delta

## MODIFIED Requirements

### Requirement: Undo button
Every page SHALL have an undo button that names the newest step (`undo: done le freak`), and is disabled with nothing to undo. It SHALL show the new newest step after any write, without a reload. Cmd+Z or Ctrl+Z SHALL press it when no text field has focus. Undoing and redoing SHALL reload today and the catalogue. On a studio they SHALL redraw the studio from the set's state instead, with no reload, so the playhead, the view and the loaded audio stay.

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

#### Scenario: Undo in the studio
- **WHEN** a marker is added in the studio while it plays, and then undone
- **THEN** the marker is gone from the list and the canvas, and playback goes on where it was, with no reload
