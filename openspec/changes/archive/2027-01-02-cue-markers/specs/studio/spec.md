## MODIFIED Requirements

### Requirement: Studio keys
Space SHALL stop and continue the player, and Enter SHALL jump to the start. Esc SHALL pick the playhead tool. While playing, `s`, `p`, `m`, `b`, `o` and `c` SHALL drop a section, phrase, bar, beat, off beat or cue at the playhead; while stopped they SHALL pick that tool. No key SHALL act while a text box, a menu or a button has focus.

#### Scenario: Keys declared
- **WHEN** the studio is shown
- **THEN** the player declares the shortcuts `Space` and `Enter`, and each tool its own key

### Requirement: Markers tools
The player's controls SHALL have a fieldset of tools: playhead, section, phrase, bar, beat, off beat, cue and loop, each a short label (the playhead an icon, the others their key) with its name and key as a tooltip, with the playhead picked first, and a tapping delay in milliseconds that is taken off every tap. With a marker tool picked, a click on the waveform SHALL place that marker where it was clicked; with the playhead, it SHALL seek.

#### Scenario: Tools
- **WHEN** the studio is opened
- **THEN** it offers the eight tools with their keys and tooltips, the playhead picked, and the tapping delay

#### Scenario: Placed
- **WHEN** a bar is placed at 2.5 s
- **THEN** the set has a bar at 2500 ms and the list shows it

## ADDED Requirements

### Requirement: Cues in the markers list
The markers toolbar's show row and its change-type menu SHALL offer cue beside the other kinds, and the list SHALL mark each cue as a cue, so a cue can be hidden, shown and retyped like any marker.

#### Scenario: Hiding cues
- **WHEN** the show box for cues is unticked
- **THEN** the list hides its cues and keeps its off beats
