# Tasks

Tests first in each: a failing test, then the code. Each test names its scenario with
`# @openspec`.

## 1. The page

- [ ] 1.1 `GET /studio/{group}` with `views.studio_context`: the player for the set, the rendered drill slot, the three lists and the editor; 404 for no set; tests for `studio#layout`, `studio#placeholders`, `studio#no-such-set`, `playback#one-file`, `playback#track-set`, `playback#no-javascript`, `playback#shift`
- [ ] 1.2 The player bound to the set's exercise: the speed slider and the mix; tests for `playback#starts-at-the-ratio`, `playback#moved`, `playback#no-target`, `playback#saved-mix`

## 2. Drills in the studio

- [ ] 2.1 The drills list, the new-drill form and the editor fragment (`HX-Target: studio-editor`, `HX-Push-Url`); tests for `studio#opened-in-place`, `studio#none-open`, `studio#new-drill-in-the-studio`, `drills#new-drill`
- [ ] 2.2 The old pages redirect, delete goes back to the studio, `drills.html` and `drill.html` go; tests for `studio#old-addresses`, `drills#deleted`
- [ ] 2.3 Today's card and the catalogue card link to the studio; a test for `today-page#drills`

## 3. Keys, docs, check

- [ ] 3.1 Space and Enter in `mixer.js`, declared on the player; a test for `studio#keys-declared`; `drill_editor.js` re-binds after a swap
- [ ] 3.2 User guide (the studio, with the player and drills under it) and AGENTS.md
- [ ] 3.3 Check by hand: play, seek, loop, mute, solo, gain, shift, speed and pitch on a set of two; space and Enter, and not in the editor; open, write, check, render and delete a drill

## Workflow follow-up

- Archive the change in the same PR, with every scenario referenced, then mark the PR ready.
