# studio Specification

## Purpose

One page for each track set: its player, the rendered drill, the markers, loops and drills lists, and the script editor.

## Requirements

### Requirement: A studio for each track set
Every track set SHALL have a studio page, as wide as the window. From top to bottom it SHALL show the exercise's name and the set's, the player, the rendered drill, and then two columns: on the left the drills list, and under it the markers and loops lists side by side, together as wide as the drills list; on the right the script editor, as tall as the left column. The drills list SHALL have a toggle that hides it and shows it again. A set that is gone SHALL be a 404.

#### Scenario: Layout
- **WHEN** the studio of a set with two tracks is opened
- **THEN** it has the player with two lanes and the rendered drill area, then the drills list above the markers and loops lists, with the editor to their right

#### Scenario: Drills hidden
- **WHEN** the drills list's toggle is pressed
- **THEN** the list is hidden, the markers and loops lists move up beside the editor, and pressing it again shows the list

#### Scenario: Placeholders
- **WHEN** the studio is opened
- **THEN** the markers and loops lists say they are coming

#### Scenario: No such set
- **WHEN** the studio of a set that does not exist is asked for
- **THEN** the answer is 404

#### Scenario: Old addresses
- **WHEN** a set's drills page, or a drill's page, is asked for
- **THEN** it redirects to the studio, with that drill open

### Requirement: Drills in the studio
The drills list SHALL list the set's drills, with a form for a new one. Opening a drill SHALL put it in the editor without leaving the page, and the address SHALL name it. The open drill's name SHALL be the editor's heading, and the only place to rename it: clicked, it SHALL become a box that saves when it changes, and the list SHALL follow. With no drill open the editor SHALL say to pick or make one.

#### Scenario: Opened in place
- **WHEN** a drill in the list is clicked
- **THEN** only the editor is redrawn, with that drill, and the address names it

#### Scenario: New drill in the studio
- **WHEN** a drill is created from the list
- **THEN** the studio opens with it in the editor

#### Scenario: Renamed from the heading
- **WHEN** the open drill's heading is clicked, and a new name typed in it
- **THEN** the drill is saved with that name, the heading and the list show it, and the script being written is left as it is

#### Scenario: None open
- **WHEN** the studio is opened with no drill named
- **THEN** the editor says to pick a drill or make one

### Requirement: Studio keys
Space SHALL stop and continue the player, and Enter SHALL jump to the start, unless a text box, a menu or a button has focus.

#### Scenario: Keys declared
- **WHEN** the studio is shown
- **THEN** the player declares the shortcuts `Space` and `Enter`
