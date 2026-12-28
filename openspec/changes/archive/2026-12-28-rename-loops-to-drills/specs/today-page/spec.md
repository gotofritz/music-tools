# Spec Delta

## MODIFIED Requirements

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

#### Scenario: Loops
- **WHEN** the exercise has a track set
- **THEN** the card links to its drills
