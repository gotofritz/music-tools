# Spec Delta

## MODIFIED Requirements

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

