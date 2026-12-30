## Why

The studio's **render** plays a drill in the page, but the only way to keep the file
is the audio player's own menu, which saves it under a meaningless blob name (#111).
A drill worth practising away from the desk, on a phone or in a DAW, should come out
as a wav named after it.

## What Changes

- A **download** link beside the rendered drill, once it has rendered. It serves the
  wav from the render cache, so it costs nothing after the render, under the drill's
  name: `verse.wav`.
- The link goes while the script has unsaved changes, and comes back with the next
  render, so the file is always the one that was heard.
- The audio route answers with the drill's name as the file name, with any character
  a file system refuses (`/ \ : * ? " < > |`) made a hyphen.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `drills`: a rendered drill can be downloaded under its name.
- `studio`: the download link beside the rendered drill.

## Impact

- `web/routes/drills.py`: the audio route's file name, made safe.
- `_drill_render.html`: a hidden download link; `drill_editor.js` shows it after a
  render and hides it on an edit.
- `docs/user-guide.md`: downloading a drill.
- No migration, no new route, no domain change.
