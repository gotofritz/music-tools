# studio Specification

## Purpose

One page for each track set: its player, the rendered drill, the markers, loops and drills lists, and the script editor.

## Requirements

### Requirement: A studio for each track set
Every track set SHALL have a studio page, as wide as the window. From top to bottom it SHALL show the exercise's name and the set's, the player with the markers tools in its controls, the rendered drill, and then two columns: on the left the drills list, and under it the markers and loops lists side by side, together as wide as the drills list; on the right the script editor, as tall as the left column. A set that is gone SHALL be a 404.

#### Scenario: Layout
- **WHEN** the studio of a set with two tracks is opened
- **THEN** it has the player with the markers tools in its controls and two lanes, the rendered drill area, then the drills list above the markers and loops lists, with the editor to their right

#### Scenario: Placeholders
- **WHEN** the studio is opened
- **THEN** the loops list says it is coming

#### Scenario: No such set
- **WHEN** the studio of a set that does not exist is asked for
- **THEN** the answer is 404

#### Scenario: Old addresses
- **WHEN** a set's drills page, or a drill's page, is asked for
- **THEN** it redirects to the studio, with that drill open

### Requirement: Drills fold away
The drills list SHALL have a toggle that hides it and shows it again, and SHALL be hidden when the page loads.

#### Scenario: Drills hidden
- **WHEN** the studio is opened
- **THEN** the drills list is hidden, the markers and loops lists sit beside the editor, and pressing the toggle shows the list and pressing it again hides it

### Requirement: Drills in the studio
The drills list SHALL list the set's drills, with a form for a new one. Opening a drill SHALL put it in the editor without leaving the page, and the address SHALL name it. The open drill's name SHALL be the editor's heading, and the only place to rename it: clicked, it SHALL become a box that saves when it changes, and the list SHALL follow. With no drill open the editor SHALL say to pick or make one.

#### Scenario: Opened in place
- **WHEN** a drill in the list is clicked
- **THEN** only the editor is redrawn, with that drill, and the address names it

#### Scenario: New drill in the studio
- **WHEN** a drill is created from the list
- **THEN** the studio opens with it in the editor

#### Scenario: Renamed from the heading
- **WHEN** the open drill's heading is clicked, and a new name typed in it
- **THEN** the drill is saved with that name, the heading and the list show it, and the script being written is left as it is

#### Scenario: None open
- **WHEN** the studio is opened with no drill named
- **THEN** the editor says to pick a drill or make one

### Requirement: Studio keys
Space SHALL stop and continue the player, and Enter SHALL jump to the start. Esc SHALL pick the playhead tool. While playing, `s`, `p`, `m`, `b` and `o` SHALL drop a section, phrase, bar, beat or off beat at the playhead; while stopped they SHALL pick that tool. No key SHALL act while a text box, a menu or a button has focus.

#### Scenario: Keys declared
- **WHEN** the studio is shown
- **THEN** the player declares the shortcuts `Space` and `Enter`, and each tool its own key

### Requirement: Player controls
Every control of the player SHALL sit above the lanes, in fieldsets: controls (play and loop), adjust (speed, volume and pitch) and the marker tools. The time played and the total SHALL sit left of the time axis. In a set each lane's strip SHALL be a fieldset named after its track. The playhead SHALL have a head on the time axis.

#### Scenario: Controls above the lanes
- **WHEN** the studio of a set is opened
- **THEN** the controls, adjust and marker tools fieldsets come before the lanes, the time is left of the axis, and each lane's strip is a fieldset with its track's name

### Requirement: Markers tools
The player's controls SHALL have a fieldset of tools: playhead, section, phrase, bar, beat and off beat, each a short label (the playhead an icon, the others their key) with its name and key as a tooltip, with the playhead picked first, and a tapping delay in milliseconds that is taken off every tap. With a marker tool picked, a click on the waveform SHALL place that marker where it was clicked; with the playhead, it SHALL seek.

#### Scenario: Tools
- **WHEN** the studio is opened
- **THEN** it offers the six tools with their keys and tooltips, the playhead picked, and the tapping delay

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
The lanes SHALL zoom in and out together, from the whole tune down to two seconds across the lane, with buttons to zoom in, zoom out and fit in a timeline fieldset among the player's controls, the keys `+` or `=`, `-` and `0`, and Cmd or Ctrl with the mouse wheel or a trackpad pinch, which zoom around the pointer. Zoom SHALL be page state: not saved, and not an undo step.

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
