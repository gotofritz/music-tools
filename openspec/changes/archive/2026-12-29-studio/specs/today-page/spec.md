## MODIFIED Requirements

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
