# Spec Delta

## MODIFIED Requirements

### Requirement: Studio keys
Space SHALL stop and continue the player, and Enter SHALL jump to the start. Esc SHALL pick the playhead tool. While playing, `s`, `p`, `m`, `b`, `o` and `c` SHALL drop a section, phrase, bar, beat, off beat or cue at the playhead; while stopped they SHALL pick that tool. Keys SHALL act unless a text box or an open menu has focus: a focused button or toggle SHALL not take them from the player.

#### Scenario: Keys declared
- **WHEN** the studio is shown
- **THEN** the player declares the shortcuts `Space` and `Enter`, and each tool its own key

#### Scenario: Space after a click on a toggle
- **WHEN** a track's mute, or a kind toggle in the markers toolbar, has just been clicked and Space is pressed
- **THEN** the player starts, and the toggle keeps the state the click gave it

#### Scenario: Space in a text box
- **WHEN** a marker's name box has focus and Space is pressed
- **THEN** a space is typed, and the player does not start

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

### Requirement: Changes shown before the answer
Every change made in the studio to markers, loops or drills SHALL show on the page at once, before the server answers, and what the server works out, such as counted names and loop times, SHALL settle when the answer comes back. A change the server refuses, other than a new marker, SHALL be put back, with the reason shown in the problem slot.

#### Scenario: Loop made
- **WHEN** two markers are selected and made into a loop while the server has not yet answered
- **THEN** the loops list already shows the loop, and its name and times settle when the answer comes

#### Scenario: Change refused
- **WHEN** a loop is merged and the server refuses the merge
- **THEN** the loops list shows the loops as they were before, and the refusal's message is shown

### Requirement: The studio's data
The studio SHALL get the set's markers with their names, its loops with their names and times, and its drills in one answer, as data. Each of the studio's writes, asked for data, SHALL answer with the same, not with HTML.

#### Scenario: Answered in data
- **WHEN** the studio asks for the set's state, or makes a write, asking for JSON
- **THEN** the answer is the set's markers, loops and drills as data, with no HTML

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
