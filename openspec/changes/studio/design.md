## Context

The pieces all exist. `_media.html` renders the player for a card (a track set is one player
with a lane per track), driven by `transport.js` and `mixer.js`, which `base.html` stopped
loading when the player left today. The peaks, the audio at a speed and pitch, the render
cache, the mix writes (`PATCH /media/{id}`) and the speed slider route
(`POST /exercises/{id}/speed`) stayed. Drills have two pages: `/groups/{id}/drills` (a list and
a new-drill form) and `/drills/{id}` (the editor, `drill_editor.js`, and the rendered drill).
`_media.html` decides whether to draw a player from `running_exercise`, a leftover of today.

## Goals / Non-Goals

**Goals:**
- One page per track set with the player, the rendered drill, the lists and the editor.
- Drills open in place; every write keeps working without JavaScript.
- No new player code: the same scripts, loaded by the studio.

**Non-Goals:**
- Markers and loops themselves (changes 7 and 8); their lists are placeholders.
- Design: fieldsets and a plain grid, as elsewhere.
- Playing YouTube, scores or text in the studio: the studio is a track set's.

## Decisions

- **`/studio/{group_id}`, with `?drill={id}`** for the drill in the editor. The set is the unit,
  as drills hang off the group. The old `GET` pages redirect (303) so links and bookmarks keep
  working; the old `POST` routes stay where they are, and create and delete redirect to the
  studio.
- **The editor is a fragment**, `_studio_drill.html`, which `GET /studio/{group}` answers alone
  when `HX-Target: studio-editor`, with `HX-Push-Url`, the same pattern as the catalogue's
  columns. A drill link is a plain `<a href="/studio/{g}?drill={d}">` with `hx-get`, so it works
  without JavaScript. The editor's own fragment carries `drill_editor.js`'s data attributes, and
  the script re-binds on `htmx:afterSwap`.
- **The player template takes the exercise, not `running_exercise`.** `_media.html` is passed the
  set's single card and `exercise`, so the speed slider is bound to the exercise that owns the set.
  Today no longer uses the player branch, so `running_exercise` goes from it.
- **Scripts load per page**: `studio.html` adds `transport.js`, `mixer.js` and `drill_editor.js`
  in a block of `base.html`. Nothing else loads them.
- **Keys** live in `mixer.js`, which owns the transport: space toggles play, Enter seeks to 0,
  unless the event's target is an input, textarea, select, button or contenteditable. The player
  element declares `aria-keyshortcuts="Space Enter"`, which is what the test can check; the keys
  are checked by hand.
- **The rendered drill** has its own slot between the player and the lists, so it stays when
  another drill is opened (it is cleared on switch, as the old page did on load).

## Risks / Trade-offs

- [The player scripts were written for a card on today] → `mixer.js` reads data attributes,
  not page structure; the hand check covers play, seek, loop, mix, speed and pitch.
- [Two ways to reach a drill during the change] → the redirects make the old ones land in the
  studio; nothing else links to them once today and the catalogue are changed.
- [The speed slider is now an undo step on every drag end] → it posts on change, not on input,
  so one drag is one step.
