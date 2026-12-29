## MODIFIED Requirements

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
