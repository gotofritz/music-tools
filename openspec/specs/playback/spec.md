# playback Specification

## Purpose

Plays an exercise's sound files in the page: a waveform, slower speeds at the same pitch, a pitch control, and a track set as one tune with a small mixer.

## Requirements

### Requirement: Waveform
The waveform SHALL be drawn from the lowest and highest sample in each of a requested number of slices, the same number however short the file is.

#### Scenario: Peaks
- **WHEN** the peaks of a file are asked for
- **THEN** there is a lowest and a highest value for every slice, and the length of the file

#### Scenario: Video
- **WHEN** the peaks of a video are asked for
- **THEN** it is refused, as only sound files are attached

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
- **WHEN** a video is asked for
- **THEN** it is refused, as only sound files are attached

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

### Requirement: Player
A track set SHALL play in its studio with its waveforms: one transport and one time axis, a lane for each track, and a volume over the whole mix. A set of one SHALL be a single lane with no mixer strip. Without JavaScript each file SHALL have the browser's own player.

#### Scenario: One file
- **WHEN** the set has one file
- **THEN** the studio has a player for it, with no mixer strip

#### Scenario: Track set
- **WHEN** the set has two files
- **THEN** there is one player with two lanes and one play button

#### Scenario: No JavaScript
- **WHEN** scripts are off
- **THEN** the page still has a player for every file

### Requirement: Mixer strip
Each lane of a set SHALL have its track's name, mute, solo, gain and shift, starting from the saved values. All but solo SHALL be saved on the track.

#### Scenario: Saved mix
- **WHEN** a gain, a mute or a shift is changed in the strip
- **THEN** it is kept for the next time

#### Scenario: Shift
- **WHEN** a set is in the studio
- **THEN** each lane shows its track's shift

### Requirement: The speed slider is the exercise's speed
The slider SHALL start at the exercise's tempo ratio, and moving it SHALL save the exercise's speed, as an undoable step. With no target BPM it SHALL be disabled, at full speed.

#### Scenario: Starts at the ratio
- **WHEN** the exercise is at 66% of its target
- **THEN** the slider is at 0.66

#### Scenario: Moved
- **WHEN** the slider is moved
- **THEN** the exercise's speed is saved and the page shows it

#### Scenario: No target
- **WHEN** the exercise has no target BPM
- **THEN** the slider is disabled and a ratio is refused

### Requirement: Peaks of a part
The peaks SHALL also be asked for a part of a file, from a start to an end in seconds, with the same number of slices over that part alone. A part that is empty, starts before 0 or ends after the file SHALL be refused.

#### Scenario: A part
- **WHEN** the peaks of the second half of a file are asked for
- **THEN** there is a lowest and a highest value for every slice of that half, and the quiet first half does not flatten them

#### Scenario: Part refused
- **WHEN** a part ends before it starts, or runs past the end of the file
- **THEN** it is refused

### Requirement: The cache is trimmed when the app starts
When the app is served, the render cache SHALL be trimmed to 1 GB before the first request, deleting the least recently used files first. A render that is read again SHALL count as used then. Nothing outside the cache folder SHALL be touched.

#### Scenario: Over the limit
- **WHEN** the app is served and the cache holds more than 1 GB
- **THEN** the least recently used files are deleted until it holds 1 GB or less

#### Scenario: Under the limit
- **WHEN** the app is served and the cache holds 1 GB or less
- **THEN** nothing is deleted

#### Scenario: Used again
- **WHEN** an old render was played again since it was made
- **THEN** it is kept ahead of renders that were not
