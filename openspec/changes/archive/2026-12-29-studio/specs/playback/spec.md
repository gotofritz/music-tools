## ADDED Requirements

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
