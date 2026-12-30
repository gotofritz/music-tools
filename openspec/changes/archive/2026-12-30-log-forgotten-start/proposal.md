# Proposal

## Why

With the module pages gone (#71, PR 73), nothing on the page can say "I was already playing this" (#74). A row's **stop** with nothing running used to write the line backwards, from where the day's last line ended to now, and schedule the row: the fix for forgetting to press START. `session.stop_exercise` still does that, but no button calls it.

## What Changes

- With nothing running, and at least one line logged today, each exercise the finder lists gets a small **done** beside its name.
- **done** asks how it ended, as the switch dialog does: one of the five stops, or cancel. A stop writes the forgotten line, from just after the day's last line ended to now, and moves the exercise's schedule on, in one undo step. Cancel changes nothing.
- Without JavaScript, **done** is a page of its own with the same choice, like the switch page.
- With nothing logged today yet there is no line to follow on from, so **done** is not offered.

## Capabilities

### New Capabilities

### Modified Capabilities
- `today-page`: the Finder requirement gains **done** for an exercise that was being played without START.

## Impact

- `music_tools/web/templates/_finder_list.html`: the **done** link, and a dialog beside the switch dialog (`_switch_form.html` is the model).
- `music_tools/web/routes/practice.py`: `GET /exercises/{id}/done` (the page without JavaScript) and `POST /exercises/done` with the exercise in the form, as the switch dialog sends it (calls `session.stop_exercise`, answers with the day log like the stops do).
- `music_tools/domain/session.py`: `last_close`, the read the finder needs to know whether to offer **done**, shared with the backfill.
- `music_tools/web/static/app.js`: open the dialog from `data-done`, as it does from `data-switch`.
- `docs/user-guide.md`: a paragraph in "A practice session".
- No migration.
