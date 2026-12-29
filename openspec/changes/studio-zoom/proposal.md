## Why

The studio always shows the whole tune across the lanes, so on a four-minute song a bar is a
few pixels wide. Placing, dragging and checking markers needs a closer look, and so will loops.
There is no way to zoom in.

## What Changes

- **Zoom the lanes** in and out, from the whole tune down to two seconds across the lane:
  **+** and **−** buttons and a **fit** button in a **timeline** fieldset beside the player's other controls; the keys `+` (or
  `=`), `-` and `0`; and Cmd/Ctrl + mouse wheel, or a trackpad pinch, which zooms around the
  pointer.
- **Pan** when zoomed in: the wheel or a sideways trackpad swipe over the lanes, and an
  **overview strip** under the axis showing the whole tune with the visible part as a box that
  can be dragged or clicked.
- **Everything shares one view**: every lane, the time axis (with finer ticks as it zooms), the
  markers, the loop span and the playhead. Clicks, drags, placing and tapping use the time
  under the pointer in the zoomed view.
- **The view follows the playhead** while playing: when it runs off the right edge, the view
  turns the page. Panning by hand stops following until play is pressed again.
- **A finer waveform** when zoomed: peaks of only the visible part, asked for once the zoom
  settles, drawn over the coarse whole-file peaks until they arrive.
- Zoom is page state: not stored, not an undo step, back to fit on reload.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `playback`: the waveform's peaks can be asked for a part of a file.
- `studio`: zoom, pan, the overview strip and following the playhead; the new keys.

## Impact

- `domain/waveform.py`: `peaks` takes an optional start and end in seconds; cached per part.
- `GET /media/{id}/peaks` takes `start` and `end`; a part out of the file, or empty, is a 400.
- `_player.html`: the zoom buttons and the overview strip; `mixer.js` gains a view (start and
  span in seconds) that every drawing and every pointer-to-time conversion goes through.
- User guide: "Zooming" under the player.
- Depends on PR 88 (markers on the page), which draws markers on the same canvas.
