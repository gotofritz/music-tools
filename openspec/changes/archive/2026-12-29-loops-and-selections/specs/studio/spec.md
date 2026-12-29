## MODIFIED Requirements

### Requirement: A studio for each track set
Every track set SHALL have a studio page, as wide as the window. From top to bottom it SHALL show the exercise's name and the set's, the player with the markers tools in its controls, the rendered drill, and then one grid of three columns: the markers list, the loops list, and the drills box, a little wider than either list. A set that is gone SHALL be a 404.

#### Scenario: Layout
- **WHEN** the studio of a set with two tracks is opened
- **THEN** it has the player with the markers tools in its controls and two lanes, the rendered drill area, then the markers and loops lists, with the drills box to their right

#### Scenario: Placeholders
- **WHEN** the studio is opened for a set with no markers, loops or drills
- **THEN** each of the three lists says how to start one

#### Scenario: No such set
- **WHEN** the studio of a set that does not exist is asked for
- **THEN** the answer is 404

#### Scenario: Old addresses
- **WHEN** a set's drills page, or a drill's page, is asked for
- **THEN** it redirects to the studio, with that drill open

### Requirement: Markers tools
The player's controls SHALL have a fieldset of tools: playhead, section, phrase, bar, beat, off beat and loop, each a short label (the playhead an icon, the others their key) with its name and key as a tooltip, with the playhead picked first, and a tapping delay in milliseconds that is taken off every tap. With a marker tool picked, a click on the waveform SHALL place that marker where it was clicked; with the playhead, it SHALL seek.

#### Scenario: Tools
- **WHEN** the studio is opened
- **THEN** it offers the seven tools with their keys and tooltips, the playhead picked, and the tapping delay

#### Scenario: Placed
- **WHEN** a bar is placed at 2.5 s
- **THEN** the set has a bar at 2500 ms and the list shows it

## ADDED Requirements

### Requirement: The loop tool
With the loop tool picked, two clicks on the waveform SHALL make a loop between the markers nearest each, START and END included. A click with no marker within a few pixels SHALL be refused with a message.

#### Scenario: Looped with the tool
- **WHEN** the loop tool is used to click near M2 and then near M4
- **THEN** the set has the loop M2 – M4 and the loops list shows it

### Requirement: The loops list
The loops list SHALL show each loop's name and the times of its ends. Rows SHALL select as the markers list's do; selected loops SHALL be merged by a merge button, and deleted by a delete button or Delete or Backspace, each as one undo step. A double-click on a row SHALL loop the player over it. The markers list SHALL offer to create loops from its selected markers.

#### Scenario: Loops listed
- **WHEN** a set has the loop M5 – M9, M5 at 10 s and M9 at 18 s
- **THEN** the loops list shows M5 – M9 with 10.000 and 18.000

#### Scenario: No loops yet
- **WHEN** a set has no loops
- **THEN** the loops list says how to make one

#### Scenario: Created from the markers list
- **WHEN** three markers are selected and create loops is pressed
- **THEN** the set has a loop for each adjacent pair, and only the loops list is redrawn

#### Scenario: Merged in the list
- **WHEN** two loops are selected and merged
- **THEN** the list shows the one loop that replaces them

#### Scenario: Deleted in the list
- **WHEN** two loops are selected and deleted
- **THEN** the list no longer shows them

### Requirement: Selections saved as loops
A drag on the waveform with the playhead tool SHALL select the span dragged and loop over it, as before; with Option held, each end SHALL snap to the nearest marker. The player's controls SHALL offer to save any selection as a loop: an end on no marker SHALL get an off beat made there, and the markers list SHALL show it. With a selection, fit SHALL zoom to it, 30 pixels clear of each edge of the lane; pressed again, or with no selection, it SHALL show the whole tune.

#### Scenario: Saved
- **WHEN** a span from M2 to M3 is Option-dragged and saved as a loop
- **THEN** the set has the loop M2 – M3

#### Scenario: Freeform saved
- **WHEN** a freeform span from 1.2 s to 1.73 s is saved as a loop
- **THEN** the set has off beats at 1200 and 1730 ms and the loop between them, and the markers list is redrawn with them

#### Scenario: Fit to the selection
- **WHEN** fit is pressed with a span selected
- **THEN** the view is the span with 30 pixels either side, and fit pressed again shows the whole tune
