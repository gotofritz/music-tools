## Why

Markers are in the database but nothing shows them, so there is nothing to try. This change
puts them in the studio: placed by tapping along or clicking the waveform, drawn across the
lanes, listed, renamed, retimed, nudged, dragged and deleted. It is moved ahead of
markers-replace-transcribe so there is something to see and use sooner. Drills still read their
Transcribe! export until that change, and the guide says so.

## What Changes

- **A markers fieldset of tools** above the player: playhead (the default, Esc), section `s`,
  phrase `p`, bar `m`, beat `b`, off beat `o`. The highlighted button and the cursor show the
  tool. It has the tapping delay, a number of milliseconds kept in the browser.
- **While playing**, a marker letter drops that marker at the playhead, less the tapping delay.
  Taps are sent in batches, and a batch is one undo step. **While stopped**, a letter picks the
  tool, and a click on the waveform places the tool's marker (or seeks, with the playhead tool).
- **Markers are drawn across every lane**, heavier for higher kinds, with their names on the
  time axis. With the playhead tool, dragging a marker moves it.
- **The markers list** replaces its placeholder: each marker's name and time, editable in place
  (one `hx-patch` per box). Click a row to select it, shift or Cmd/Ctrl-click for several;
  left and right nudge the selection by 10 ms (shift: 100 ms), Delete or Backspace deletes it.
  A nudge or a delete of several is one undo step.
- Keys stay off while a text box has focus, as space and Enter do now.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `studio`: the markers list is real; new requirements for the tools, taps, the canvas and the
  list.
- `track-markers`: several markers added, nudged or deleted as one step.

## Impact

- `domain/markers.py`: `add_many`, `nudge`, `delete_many`, each one step.
- Routes in a new `web/routes/markers.py`: `POST /studio/{group}/markers` (one or a batch),
  `PATCH /markers/{id}` (name or time), `POST /studio/{group}/markers/nudge`,
  `POST /studio/{group}/markers/delete`. Each answers with the list fragment
  `_markers_list.html`; a refusal is a 400 with the message.
- `studio.html` gains the tools fieldset; `mixer.js` draws markers from the list's data
  attributes and sends clicks, taps and drags; a small `markers.js` for the list's selection and
  keys. Hand check at the end, since the JavaScript has no tests.
- User guide: a "Markers" section under the studio.
