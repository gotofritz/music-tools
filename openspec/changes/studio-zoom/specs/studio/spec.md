## ADDED Requirements

### Requirement: Zoom
The lanes SHALL zoom in and out together, from the whole tune down to two seconds across the lane, with buttons to zoom in, zoom out and fit, the keys `+` or `=`, `-` and `0`, and Cmd or Ctrl with the mouse wheel or a trackpad pinch, which zoom around the pointer. The time axis, the markers, the loop span and the playhead SHALL follow the zoom, and a click, a drag or a tap SHALL mean the time under it in the zoomed view. Zoom SHALL be page state: not saved, and not an undo step.

#### Scenario: Zoom controls
- **WHEN** the studio is shown
- **THEN** the player has zoom in, zoom out and fit buttons, each declaring its key

### Requirement: Pan and overview
When zoomed in, the wheel or a sideways swipe over the lanes SHALL move the view along the tune, and an overview strip SHALL show the whole tune with the visible part marked, which can be dragged, or clicked to jump there. While playing, the view SHALL turn the page when the playhead runs off its right edge, until the view is moved by hand.

#### Scenario: Overview strip
- **WHEN** the studio is shown
- **THEN** the player has an overview strip under the time axis
