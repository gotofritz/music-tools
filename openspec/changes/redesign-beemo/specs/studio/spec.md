# Spec Delta

## MODIFIED Requirements

### Requirement: Player controls
Every control of the player SHALL sit above the lanes, in labelled groups: transport (play, loop and save as loop), adjust (speed, volume and pitch), the marker tools, and zoom. A readout above them SHALL show the position and the length of the tune, the bar and beat at the playhead, and the tempo at the current speed. In a set each lane SHALL have a strip at its left, named after its track, with its mute, solo, gain and shift. The playhead SHALL have a head on the time axis.

#### Scenario: Controls above the lanes
- **WHEN** the studio of a set is opened
- **THEN** the transport, adjust, marker tools and zoom groups come before the lanes, the readout comes before them, and each lane's strip carries its track's name

#### Scenario: Readout
- **WHEN** the playhead is on the third beat of bar 21 of a set marked in bars and beats, played at 66% of 133 BPM
- **THEN** the readout shows the position, the length, M21.B3 and 87.8 BPM

### Requirement: Markers toolbar tools
The toolbar over the markers list SHALL have change type, shown with two or more markers selected, to give them all one kind; delete, for the selected markers; and a toggle button for each kind, pressed at first, that shows or hides that kind's rows, with the kind's name and its colour on the waveform. START and END SHALL always show. Hidden rows SHALL not stay selected, and the waveform SHALL still draw every marker.

#### Scenario: Toolbar tools
- **WHEN** the studio of a set with markers opens
- **THEN** the toolbar has change type, delete, and a pressed toggle for each kind

## ADDED Requirements

### Requirement: Smooth playback
The studio SHALL keep up with the screen while it plays, zooms and pans. While it plays, it SHALL do no layout of the page and SHALL spend under 20 ms a second of script on drawing. While zooming or panning, no frame SHALL take the player more than 8 ms. These limits SHALL hold for a set of four four-minute tracks with 500 markers, with every list of the page open.

#### Scenario: Playing
- **WHEN** a set of four four-minute tracks with 500 markers plays for five seconds
- **THEN** the page does no layout, the player spends under 20 ms a second of script, and no more than one frame in a hundred is late

#### Scenario: Zooming and panning
- **WHEN** the same set is zoomed in and out and panned while it plays
- **THEN** no frame takes the player more than 8 ms, and no more than one frame in fifty is late

#### Scenario: A long markers list
- **WHEN** the same set plays with its markers list scrolled to the middle
- **THEN** the rows out of the list's view are not painted, and the limits of Playing still hold
