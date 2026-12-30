## ADDED Requirements

### Requirement: Markers row tools
Each marker row SHALL start with a play icon that moves the playhead to the marker, playing on if it was playing, and SHALL show its kind in a pulldown that changes it.

#### Scenario: Row tools
- **WHEN** the studio of a set with markers opens
- **THEN** each marker row starts with a play icon, and its kind is a pulldown of the five kinds with its own picked

#### Scenario: Kind changed in the list
- **WHEN** a marker's kind pulldown is changed to beat
- **THEN** the answer is the markers list with that marker a beat

### Requirement: Markers toolbar tools
The toolbar over the markers list SHALL have change type, shown with two or more markers selected, to give them all one kind; delete, for the selected markers; and a checkbox for each kind, all ticked at first, that shows or hides that kind's rows. START and END SHALL always show. Hidden rows SHALL not stay selected, and the waveform SHALL still draw every marker.

#### Scenario: Toolbar tools
- **WHEN** the studio of a set with markers opens
- **THEN** the toolbar has change type, delete, and a ticked checkbox for each of the five kinds

### Requirement: Zoom keys
Cmd or Ctrl with the right arrow SHALL zoom the lanes in, and with the left arrow SHALL zoom them out, unless a text field has focus.

#### Scenario: Zoom keys declared
- **WHEN** the studio is shown
- **THEN** the zoom in and zoom out buttons also declare Cmd+→ and Cmd+←
