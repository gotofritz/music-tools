# Proposal: mark the exercises that have a sound file

## Why

An exercise has a studio only once a sound file is attached to it, and today the only way
to find out is to open its card. In a list of exercises, the ones with a sound file look
the same as the ones without.

## What Changes

- Wherever exercises are listed, one that has a sound file carries a small mark, ♪, that
  links straight to its studio:
  - the exercises column of the catalogue,
  - the finder on the today page,
  - the lines of the day log, today's and those of earlier days, when the line's exercise
    has a sound file now.
- An exercise with no sound file has no mark. A video, score, YouTube link or note does not
  count: only a sound file makes a studio.
- With more than one track set, the mark goes to the first, the same one the card's
  **open in the studio** link opens.

Not in this change: a filter that lists only the exercises with sound files. If the mark is
not enough on its own, it can come later.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `catalogue`: the exercises column marks an exercise that has a sound file.
- `today-page`: the finder and the log mark an exercise that has a sound file.

## Impact

- `db/repository.py`: one query, the first track set of each exercise that has one.
- `web/views.py`: the contexts that draw these lists carry it.
- Templates: `_catalogue_exercises.html`, `_finder_list.html`, `_entry_row.html`, and a
  shared macro for the mark. A little CSS.
- `docs/user-guide.md`: the mark, in the catalogue and today sections.
- No migration, no new dependency, no JavaScript.
