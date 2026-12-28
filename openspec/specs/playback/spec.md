# playback Specification

## Purpose

Plays an exercise's sound and video files in the page: a waveform, slower speeds at the same pitch, a pitch control, and a track set as one tune with a small mixer.

## Requirements

### Requirement: Waveform
The waveform SHALL be drawn from the lowest and highest sample in each of a requested number of slices, the same number however short the file is.

#### Scenario: Peaks
- **WHEN** the peaks of a file are asked for
- **THEN** there is a lowest and a highest value for every slice, and the length of the file

#### Scenario: Video
- **WHEN** the file is a video
- **THEN** its sound has peaks

#### Scenario: Too many slices
- **WHEN** more slices are asked for than could be drawn, or none
- **THEN** it is refused

### Requirement: Sound at a speed and a pitch
A file SHALL be served at 50% to 100% speed with its pitch kept, up to 12 semitones up or down with its length kept, and in mono for a set. Anything else SHALL be refused. At full speed with no shift it SHALL be the file itself, and for a video its sound.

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
- **WHEN** the file is a video
- **THEN** its sound is served

#### Scenario: Track of a set
- **WHEN** a track is asked for in mono
- **THEN** it is served in mono

### Requirement: Seeking and missing files
Files and rendered sound SHALL be served in ranges, so the player can seek. A file that is gone or cannot be decoded SHALL be a message that names it.

#### Scenario: Range
- **WHEN** a part of a file is asked for
- **THEN** that part is served

#### Scenario: Past the end
- **WHEN** the part begins after the end of the file
- **THEN** it is refused as out of range

#### Scenario: File gone
- **WHEN** the file is no longer on disk
- **THEN** the answer is a conflict that names the file

#### Scenario: Not decodable
- **WHEN** ffmpeg cannot read the file
- **THEN** the answer is a conflict that names the file

### Requirement: Disposable cache
Everything rendered SHALL be kept in a cache folder beside the database, found again by the content of the file and the settings, not its path. Any of it SHALL be safe to delete, and a failed render SHALL leave nothing behind.

#### Scenario: Same request
- **WHEN** the same sound is asked for twice
- **THEN** it is rendered once

#### Scenario: File changed
- **WHEN** the content of the file changes
- **THEN** it is rendered again

#### Scenario: Entry deleted
- **WHEN** a cached file was deleted
- **THEN** it is rendered again

#### Scenario: Render fails
- **WHEN** a render stops half way
- **THEN** the cache holds nothing of it

### Requirement: Speeds made ahead
Attaching a file SHALL render its whole set in the background at 60%, 70%, 80%, 90% and the exercise's own speed. A file that cannot be read SHALL be skipped.

#### Scenario: File attached
- **WHEN** a file is attached while the app is served
- **THEN** those speeds are in the cache

#### Scenario: Unreadable file
- **WHEN** one cannot be read
- **THEN** it is skipped
