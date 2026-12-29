## MODIFIED Requirements

### Requirement: A studio for each track set
Every track set SHALL have a studio page, as wide as the window. From top to bottom it SHALL show the exercise's name and the set's, the player, the rendered drill, the drills list across the whole width, and then the markers and loops lists side by side with the script editor to their right. The drills list SHALL have a toggle that hides it and shows it again. A set that is gone SHALL be a 404.

#### Scenario: Layout
- **WHEN** the studio of a set with two tracks is opened
- **THEN** it has the player with two lanes, the rendered drill area, the drills list, then the markers and loops lists and the editor, in that order

#### Scenario: Drills hidden
- **WHEN** the drills list's toggle is pressed
- **THEN** the list is hidden, the markers, loops and editor move up, and pressing it again shows the list

#### Scenario: Placeholders
- **WHEN** the studio is opened
- **THEN** the markers and loops lists say they are coming

#### Scenario: No such set
- **WHEN** the studio of a set that does not exist is asked for
- **THEN** the answer is 404

#### Scenario: Old addresses
- **WHEN** a set's drills page, or a drill's page, is asked for
- **THEN** it redirects to the studio, with that drill open
