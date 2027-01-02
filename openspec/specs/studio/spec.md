# studio Specification

## Purpose

One page for each track set: its player, the rendered drill, the markers and loops lists, and the drills box with the script editor.

## Requirements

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

### Requirement: Studio keys
Space SHALL stop and continue the player, and Enter SHALL jump to the start. Esc SHALL pick the playhead tool. While playing, `s`, `p`, `m`, `b`, `o` and `c` SHALL drop a section, phrase, bar, beat, off beat or cue at the playhead; while stopped they SHALL pick that tool. No key SHALL act while a text box, a menu or a button has focus.

#### Scenario: Keys declared
- **WHEN** the studio is shown
- **THEN** the player declares the shortcuts `Space` and `Enter`, and each tool its own key

### Requirement: Player controls
Every control of the player SHALL sit above the lanes, in fieldsets: controls (play and loop), adjust (speed, volume and pitch) and the marker tools. The time played and the total SHALL sit left of the time axis. In a set each lane's strip SHALL be a fieldset named after its track. The playhead SHALL have a head on the time axis.

#### Scenario: Controls above the lanes
- **WHEN** the studio of a set is opened
- **THEN** the controls, adjust and marker tools fieldsets come before the lanes, the time is left of the axis, and each lane's strip is a fieldset with its track's name

### Requirement: Markers tools
The player's controls SHALL have a fieldset of tools: playhead, section, phrase, bar, beat, off beat, cue and loop, each a short label (the playhead an icon, the others their key) with its name and key as a tooltip, with the playhead picked first, and a tapping delay in milliseconds that is taken off every tap. With a marker tool picked, a click on the waveform SHALL place that marker where it was clicked; with the playhead, it SHALL seek.

#### Scenario: Tools
- **WHEN** the studio is opened
- **THEN** it offers the eight tools with their keys and tooltips, the playhead picked, and the tapping delay

#### Scenario: Placed
- **WHEN** a bar is placed at 2.5 s
- **THEN** the set has a bar at 2500 ms and the list shows it

### Requirement: Taps
Markers tapped during playback SHALL be sent together, and a batch SHALL be one undo step. Each tap SHALL follow the moment rule as if added alone.

#### Scenario: A batch
- **WHEN** four beats are tapped and sent together
- **THEN** the set has four more beats, and one undo takes them all away

#### Scenario: A tap on a marker
- **WHEN** a beat is tapped 20 ms from a bar
- **THEN** the bar stays as it is

### Requirement: Shown at once
A marker placed or tapped SHALL be in the list and on the canvas at once, marked as not yet saved, and SHALL take its name when the save comes back. A save that fails SHALL be tried once more; if that fails too, the row SHALL be marked as failed with the reason, and SHALL stay until the page is reloaded.

#### Scenario: Not yet saved
- **WHEN** the studio is shown, with or without markers
- **THEN** the list has a table to add rows to, and an empty row, marked as not yet saved, for the page to fill in

### Requirement: Markers on the canvas
Every marker SHALL be drawn across every lane at its time, with its name on the time axis. Dragging a marker with the playhead tool SHALL move it.

#### Scenario: Drawn
- **WHEN** the studio of a set with markers is shown
- **THEN** each marker is on the page with its kind, its time and its shown name, for the canvas to draw

#### Scenario: Dragged
- **WHEN** a marker is dragged to 3.2 s
- **THEN** it is at 3200 ms, and a drag onto another marker is refused with a message

### Requirement: Jump to a marker
A double-click on a marker's row, outside its boxes, SHALL move the playhead to that marker, playing on if it was playing.

#### Scenario: Jump to a marker
- **WHEN** a marker's row is double-clicked outside its boxes
- **THEN** the playhead moves to the marker's time, and playing carries on if it was playing

### Requirement: START and END in the markers list
The markers list SHALL start with START at 0 and end with END at the tune's length. Neither SHALL be editable, but both SHALL be selectable with the markers, to make loops from.

#### Scenario: Start and end listed
- **WHEN** the list of a four second set is shown
- **THEN** its first row is START at 0.000 and its last END at 4.000

### Requirement: Markers list
The markers list SHALL show each marker's shown name and its time in seconds to the millisecond, both editable in place, the time in a number box stepped 10 ms by its arrows. A time SHALL be accepted as seconds or as `m:ss.mmm`. Selected markers SHALL be nudged together by the left and right keys, 10 ms at a time or 100 ms with shift, and deleted together by Delete or Backspace, each as one undo step. A refused edit SHALL say why and change nothing.

#### Scenario: Listed
- **WHEN** a set has a bar at 62.35 s
- **THEN** the list shows it as M1 at 62.350

#### Scenario: Renamed in place
- **WHEN** the name box of P2 is changed to chorus
- **THEN** only the list is redrawn, with chorus

#### Scenario: Retimed in place
- **WHEN** a time box is changed to 1:05.5 or to 65.5
- **THEN** the marker is at 65500 ms

#### Scenario: Edit refused
- **WHEN** a name box is changed to END, or a time box to a time on another marker or to no time at all
- **THEN** the answer is a 400 that says why, and the marker is unchanged

#### Scenario: Nudged
- **WHEN** two selected markers are nudged right by 10 ms
- **THEN** both are 10 ms later, and one undo puts them back

#### Scenario: Deleted together
- **WHEN** three selected markers are deleted
- **THEN** they are gone, and one undo brings them back

### Requirement: Zoom
The lanes SHALL zoom in and out together, from the whole tune down to two seconds across the lane, with buttons to zoom in, zoom out and fit in a timeline fieldset among the player's controls, the keys `+` or `=`, `-` and `0`, and Cmd or Ctrl with the mouse wheel or a trackpad pinch, which zoom around the pointer. Zoom SHALL be page state: not saved, and not an undo step. Undo and redo SHALL leave the zoom and the playhead where they were.

#### Scenario: Zoom controls
- **WHEN** the studio is shown
- **THEN** the player has zoom in, zoom out and fit buttons, each declaring its key

### Requirement: One view
The time axis, the markers, the loop span and the playhead SHALL follow the zoom, and a click, a drag or a tap SHALL mean the time under it in the zoomed view.

#### Scenario: Zoomed axis
- **WHEN** the studio is shown
- **THEN** the time axis and every lane are drawn by the one player, so they share its view

### Requirement: Pan and overview
When zoomed in, the wheel or a sideways swipe over the lanes SHALL move the view along the tune, and an overview strip SHALL show the whole tune with the visible part marked, which can be dragged, or clicked to jump there. While playing, the view SHALL turn the page when the playhead runs off its right edge, until the view is moved by hand.

#### Scenario: Overview strip
- **WHEN** the studio is shown
- **THEN** the player has an overview strip over the time axis, as wide as it

### Requirement: The drills box
The drills box SHALL be one fieldset holding a pulldown of the set's drills, a delete button beside it, and the script editor under them. The pulldown SHALL open on a click and stay open until its button is pressed again, Esc is, or the page is clicked anywhere outside it. Its first entry, above the drills, SHALL make a new drill from a name, which is then selected.

#### Scenario: One box
- **WHEN** the studio is opened with a drill named
- **THEN** the drills fieldset has the pulldown, the delete button and that drill's script, and there is no other drills list

#### Scenario: New drill in the pulldown
- **WHEN** a name is typed in the pulldown's new-drill box
- **THEN** the drill is made and the studio opens with it selected

### Requirement: Selecting drills
A click on an entry SHALL select that drill alone, Cmd-click (Ctrl-click elsewhere) SHALL add or remove one, and Shift-click SHALL select a run. With one drill selected the editor SHALL show its script and the address SHALL name it; with none or several the editor SHALL go. The closed pulldown SHALL name the selection.

#### Scenario: One selected
- **WHEN** a single drill is selected
- **THEN** only the editor is redrawn, with that drill, and the address names it

#### Scenario: Several selected
- **WHEN** two drills are selected
- **THEN** the editor is gone and the pulldown says 2 drills

#### Scenario: None selected
- **WHEN** the studio is opened with no drill named
- **THEN** there is no editor, and the pulldown says no drill

### Requirement: Renamed in the pulldown
Double-clicking an entry SHALL make it a box that saves the drill's new name when it changes, leaving any script being written as it is.

#### Scenario: Drill renamed
- **WHEN** an entry is double-clicked and a new name typed
- **THEN** the drill has that name, the pulldown shows it, and the open script is left alone

### Requirement: Deleting selected drills
The delete button SHALL be disabled with nothing selected, and SHALL delete every selected drill as one undo step.

#### Scenario: Drills deleted together
- **WHEN** two drills are selected and deleted
- **THEN** both are gone, one undo brings both back, and the page goes back to the studio with none selected

#### Scenario: Nothing to delete
- **WHEN** no drill is selected
- **THEN** the delete button is disabled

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

#### Scenario: From start in the list
- **WHEN** START and M2 are selected and create loops is pressed
- **THEN** the set has the loop START – M2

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

### Requirement: Download in the studio
Beside the rendered drill, the studio SHALL offer a download link once the drill has rendered. The link SHALL go while the script has unsaved changes, and come back with the next render.

#### Scenario: Download link
- **WHEN** the studio of a set opens on a drill
- **THEN** the render area has a download link to the drill's audio, named after the drill, hidden until a render

### Requirement: Detecting bars in the studio
The toolbar over the markers list, which stays put while the list scrolls and also holds create loops, SHALL have **detect bars**, greyed out until exactly two markers are picked, START and END among those that can be. Its boxes for beats, off beats, and a phrase every N bars are laid only when ticked. While it runs, it SHALL show that it is detecting and take no second press. It SHALL answer with the markers list, or leave it and put the refusal in the problem slot.

#### Scenario: Detect form
- **WHEN** the studio of a set opens with the detector installed
- **THEN** detect bars and its boxes are in the toolbar over the markers list, beside create loops, greyed out until two markers are picked

#### Scenario: Detected from the list
- **WHEN** detect bars is sent with START and END picked
- **THEN** the answer is the markers list with the detected bars in it

#### Scenario: Refused
- **WHEN** detection fails
- **THEN** the markers list is as it was, and the problem slot says why

### Requirement: No detector installed
Without the detector, detect bars SHALL be greyed out, and its title SHALL name `make beat-this`.

#### Scenario: No detector
- **WHEN** the studio opens and the detector is not installed
- **THEN** detect bars is greyed out, and its title names `make beat-this`

### Requirement: Delete markers in the studio
The toolbar SHALL have **delete markers** with a box for manual markers and one for automatic, each greyed out while the set has none of that kind. Automatic SHALL be ticked at first and manual not. Delete markers SHALL be greyed out while no box that can be used is ticked, and SHALL answer with the markers list.

#### Scenario: Boxes follow the set
- **WHEN** the studio opens for a set with manual markers and no automatic ones
- **THEN** the manual box can be ticked, the automatic box is greyed out, and delete markers is greyed out until manual is ticked

#### Scenario: Cleared from the list
- **WHEN** delete markers is sent with automatic ticked
- **THEN** the answer is the markers list with only the manual markers, and the automatic box is greyed out

### Requirement: Cues in the markers list
The markers toolbar's show row and its change-type menu SHALL offer cue beside the other kinds, and the list SHALL mark each cue as a cue, so a cue can be hidden, shown and retyped like any marker.

#### Scenario: Hiding cues
- **WHEN** the show box for cues is unticked
- **THEN** the list hides its cues and keeps its off beats
