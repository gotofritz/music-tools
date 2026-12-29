# Spec Delta

## MODIFIED Requirements

### Requirement: Waveform
The waveform SHALL be drawn from the lowest and highest sample in each of a requested number of slices, the same number however short the file is.

#### Scenario: Peaks
- **WHEN** the peaks of a file are asked for
- **THEN** there is a lowest and a highest value for every slice, and the length of the file

#### Scenario: Video
- **WHEN** the peaks of a video attached before videos were refused are asked for
- **THEN** it is not found

#### Scenario: Too many slices
- **WHEN** more slices are asked for than could be drawn, or none
- **THEN** it is refused

### Requirement: Sound at a speed and a pitch
A file SHALL be served at 50% to 100% speed with its pitch kept, up to 12 semitones up or down with its length kept, and in mono for a set. Anything else SHALL be refused. At full speed with no shift it SHALL be the file itself.

#### Scenario: Unchanged
- **WHEN** a file is asked for at full speed and pitch
- **THEN** it is served as it is

#### Scenario: Slower
- **WHEN** a file is asked for at half speed
- **THEN** it lasts twice as long at the same pitch

#### Scenario: Transposed
- **WHEN** a file is asked for 12 semitones up
- **THEN** it sounds an octave higher and lasts as long

#### Scenario: Out of range
- **WHEN** the speed or the pitch is out of range
- **THEN** it is refused

#### Scenario: Video
- **WHEN** a video attached before videos were refused is asked for
- **THEN** it is not found

#### Scenario: Track of a set
- **WHEN** a track is asked for in mono
- **THEN** it is served in mono
