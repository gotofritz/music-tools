## Context

Today's card (`_now_playing.html`) has three states: START with nothing running, START's
untitled `Practice` line with the module-button picker under it, and a running exercise with
its cells, players, media list, stop box and discard. The card breaks out of the reading width
(`main > :not(#day-log)` and `#day-log > :not(#now-playing)` in `app.css`) to give the waveform
room. The picker is `GET /picker` and `GET /picker/{slug}`, and picking posts
`/exercises/{id}/start`, which already closes whatever was running with the normal interval.

## Goals / Non-Goals

**Goals:**
- One finder, always at the top of the card, that narrows by text, by module, or both.
- A running exercise's details and stops under the finder.
- Choosing how the running line ends when switching.

**Non-Goals:**
- Building the studio. The player waits for it.
- Retiring `start_ad_hoc` and `practice start --ad-hoc`. That is `retire-cli`.
- A button for a stretch you forgot to START (#74).

## Decisions

- **The finder is one form**, `GET /picker` with `q` and `module`. The box sends it on
  `keyup changed delay:300ms` and the menu on `change`, both via `hx-get` with `hx-include` of
  the form, into `#finder-list`. Without JavaScript, the form's submit button loads the page with
  the list filled in. Fewer than 3 characters and no module means an empty list, decided by the
  route, so the rule lives in one place.
- **The matching is a repository read**: live exercises in live modules, `name LIKE %q%` (case
  aside), optionally in one module, ordered like `exercises_due`. It goes in `views.py` as
  `finder_context`.
- **A pick with nothing running posts `/exercises/{id}/start`**, as now. A start or a switch
  redraws the card with the finder empty; a stop or a discard keeps what was typed and chosen,
  because those forms include the finder (`hx-include`).
- **A pick while running opens a `<dialog>`** that `app.js` fills with the picked exercise's id.
  The dialog has one form, posting `POST /entries/{running}/switch` with `exercise_id` and the
  button pressed (`algorithm=normal|short|long|rotate|hold`, or `discard=1`). Cancel closes the
  dialog. Without JavaScript, each row is a link to a page with the same form. This keeps the
  existing `data-opens` dialog pattern.
- **`session.switch_exercise(entry_id, exercise_id, algorithm | None, now, rng)`** closes the
  line (finished with the algorithm, or discarded when `None`) and starts the new one in one
  transaction, so a refusal leaves both as they were. `finish_entry` and `discard_entry` are
  reused for their checks.
- **START goes**: `POST /entries` and the `picker_open` state are removed. `start_ad_hoc` stays
  in the domain for the CLI until `retire-cli`.
- **The card is at reading width**: the `#now-playing` exception in `app.css` is removed.
- **The player is taken off, not deleted**: today stops including `_media_players.html` and
  `base.html` stops loading `transport.js` and `mixer.js`. The files, the sound and peaks routes
  and their tests stay, because the studio brings the player back soon. The media list on the
  card answers without players (`players=False`).

## Risks / Trade-offs

- [No START means the minutes spent finding the tune are not logged] → They were "Practice"
  minutes with no exercise. Finding is now one or two keystrokes.
- [Nowhere to play a file until the studio] → Accepted. The studio is next in line after
  `retire-cli`.
- [Unused templates and scripts in the tree] → For one change only. The studio uses them.
- [Two dialogs on the card: media and switching] → Both use the existing `data-opens` pattern.
  Only one can be open.
