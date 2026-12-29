## Why

The player left today's card so that it could come back somewhere with room for it. The
studio is that place: one page for a track set, where its stems play, its drills are written
and rendered, and where markers and loops will be made in the next changes. Today the drills
live on two thin pages of their own, away from the sound they are written against.

## What Changes

- **A studio page for each track set**, `/studio/{group}`. From top to bottom: the player, the
  rendered drill, then three lists on the left (markers, loops, drills) and the script editor
  on the right.
- **The player comes back** as it was on today: waveforms, one transport for a set, the mixer
  strip (name, mute, solo, gain, shift), the speed slider bound to the exercise's speed, and
  pitch.
- **Drills move into the studio.** The list has a new-drill form. Clicking a drill opens it in
  the editor in place (the address follows). The rendered drill plays above the lists.
  `/groups/{id}/drills` and `/drills/{id}` redirect to the studio.
- **Markers and loops lists are placeholders** that say what is coming, until the markers and
  loops changes.
- **Keys**: space stops and continues, Enter jumps to the start, both ignored while a text box
  has focus.
- Today's card and the catalogue card link to the studio (today's link said "drills").

## Capabilities

### New Capabilities

- `studio`: the page, its layout, the drills on it, and its keys.

### Modified Capabilities

- `playback`: the player, the mixer strip and the speed slider come back, on the studio.
- `drills`: deleting a drill goes back to the studio.
- `today-page`: the running card links to the studio.

## Impact

- New route module `web/routes/studio.py` and `views.studio_context`; templates `studio.html`,
  `_studio_drill.html` (the editor), reusing `_media.html` for the player and the editor parts
  of `drill.html`. `drills.html` and `drill.html` go.
- `routes/drills.py` keeps its writes (create, save, check, audio, delete); its two pages
  redirect. Create and delete answer with the studio.
- `base.html` does not load the player scripts; `studio.html` loads `transport.js`, `mixer.js`
  and `drill_editor.js`, and a small key handler.
- User guide: the studio replaces "Drills, written as scripts" and the player sections move
  under it.
