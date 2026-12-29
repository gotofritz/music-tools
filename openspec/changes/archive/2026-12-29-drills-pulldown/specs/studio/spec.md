## MODIFIED Requirements

### Requirement: A studio for each track set
Every track set SHALL have a studio page, as wide as the window. From top to bottom it SHALL show the exercise's name and the set's, the player with the markers tools in its controls, the rendered drill, and then one grid of three columns: the markers list, the loops list, and the drills box, a little wider than either list. A set that is gone SHALL be a 404.

#### Scenario: Layout
- **WHEN** the studio of a set with two tracks is opened
- **THEN** it has the player with the markers tools in its controls and two lanes, the rendered drill area, then the markers and loops lists, with the drills box to their right

#### Scenario: Placeholders
- **WHEN** the studio is opened
- **THEN** the loops list says it is coming

#### Scenario: No such set
- **WHEN** the studio of a set that does not exist is asked for
- **THEN** the answer is 404

#### Scenario: Old addresses
- **WHEN** a set's drills page, or a drill's page, is asked for
- **THEN** it redirects to the studio, with that drill open

## ADDED Requirements

### Requirement: The drills box
The drills box SHALL be one fieldset holding a pulldown of the set's drills, a delete button beside it, and the script editor under them. The pulldown SHALL open on a click and stay open until its button is pressed again, Esc is, or the page is clicked anywhere outside it. Its first entry, above the drills, SHALL make a new drill from a name, which is then selected.

#### Scenario: One box
- **WHEN** the studio is opened with a drill named
- **THEN** the drills fieldset has the pulldown, the delete button and that drill's script, and there is no other drills list

#### Scenario: New drill in the pulldown
- **WHEN** a name is typed in the pulldown's new-drill box
- **THEN** the drill is made and the studio opens with it selected

### Requirement: Selecting drills
A click on an entry SHALL select that drill alone, Cmd-click (Ctrl-click elsewhere) SHALL add or remove one, and Shift-click SHALL select a run. With one drill selected the editor SHALL show its script and the address SHALL name it; with none or several the editor SHALL go. The closed pulldown SHALL name the selection.

#### Scenario: One selected
- **WHEN** a single drill is selected
- **THEN** only the editor is redrawn, with that drill, and the address names it

#### Scenario: Several selected
- **WHEN** two drills are selected
- **THEN** the editor is gone and the pulldown says 2 drills

#### Scenario: None selected
- **WHEN** the studio is opened with no drill named
- **THEN** there is no editor, and the pulldown says no drill

### Requirement: Renamed in the pulldown
Double-clicking an entry SHALL make it a box that saves the drill's new name when it changes, leaving any script being written as it is.

#### Scenario: Drill renamed
- **WHEN** an entry is double-clicked and a new name typed
- **THEN** the drill has that name, the pulldown shows it, and the open script is left alone

### Requirement: Deleting selected drills
The delete button SHALL be disabled with nothing selected, and SHALL delete every selected drill as one undo step.

#### Scenario: Drills deleted together
- **WHEN** two drills are selected and deleted
- **THEN** both are gone, one undo brings both back, and the page goes back to the studio with none selected

#### Scenario: Nothing to delete
- **WHEN** no drill is selected
- **THEN** the delete button is disabled

## REMOVED Requirements

### Requirement: Drills fold away
**Reason**: The folding drills list goes; the drills box replaces it.
**Migration**: None.

### Requirement: Drills in the studio
**Reason**: Split into "The drills box", "Selecting drills" and "Renamed in the pulldown"; the heading is no longer where a drill is renamed.
**Migration**: None.
