## Why

Today's card was built around a full-width player and a row of module buttons, with START
in front. Now that the catalogue is where exercises are set up, the card only has to do two
things: find the exercise, then run it. It can sit at reading width like the rest of the page.

## What Changes

- The card is at reading width, under the date. The full-width exception goes.
- **A finder replaces START and the picker** (**BREAKING**):
  - a text box for part of an exercise's name, and under it a menu of the live modules
  - under them, a list that stays empty until the box has at least 3 characters, or a module
    is chosen, or both. With both, it lists that module's matches.
  - Picking an exercise starts it.
- **START goes.** The clock starts when an exercise is picked, so the "untitled `Practice` line,
  claimed later" flow is retired (**BREAKING**). END stays, offered when nothing is running.
- **Once an exercise is running**, its details (name, speed, target, notes and its media list)
  and the stop box appear under the finder. The finder stays, cleared by the start.
- **Picking another exercise while one is running** opens a dialog: the five stops and discard
  for the running one, or cancel. Choosing one closes the running line that way and starts the
  new one.
- **The player leaves today** (**BREAKING**): no waveform, mixer or speed slider on the card. It
  comes back with the studio. The routes that serve sound and peaks stay.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `playback`: the player, the mixer strip and the speed slider are removed until the studio.
- `today-page`: the picker and START are replaced by the finder. The running card sits under the
  finder, and picking another exercise asks how to close the running one. END is brought back by
  picking an exercise.

## Impact

- `web/templates/_now_playing.html`, `_picker.html` and `_picker_list.html` are rewritten as the
  finder and the card. `app.css` loses the full-width card.
- `routes/practice.py`: `GET /picker` takes `q` and `module`. A new `POST /entries/{id}/switch`
  finishes the running line with the chosen stop, or discards it, then starts the picked
  exercise. `POST /entries` (START) and `/picker/{slug}` go.
- `domain/session.py` gains `switch_exercise`, which finishes or discards the running line and
  starts another in one transaction. `start_ad_hoc` stays for the CLI until `retire-cli`.
- `_media_players.html` is no longer included on today. It, `transport.js` and `mixer.js` stay
  in the tree for the studio, which brings them back soon. `base.html` stops loading the two
  scripts until then.
- Tests that cover START and the module-button picker are replaced. `docs/user-guide.md` is
  updated.
