# Proposal: mark the exercises that have a sound file, and lay out the studio

## Why

An exercise has a studio only once a sound file is attached to it, and today the only way
to find out is to open its card. In a list of exercises, the ones with a sound file look
the same as the ones without.

The studio is the reading width of the other pages, with the markers, loops and drills lists
stacked in a narrow column. Markers will be tied to their loops, and that is easier to see with
the two lists side by side.

## What Changes

- Wherever exercises are listed, one that has a sound file carries a small mark, ♪, that
  links straight to its studio:
  - the exercises column of the catalogue,
  - the finder on the today page,
  - the lines of the day log, today's and those of earlier days, when the line's exercise
    has a sound file now.
- An exercise with no sound file has no mark. (Sound files are now the only attachment, since #91; when this was proposed, a video, score, YouTube link or note did not
  count: only a sound file makes a studio.)
- With more than one track set, the mark goes to the first, the same one the card's
  **open in the studio** link opens.

- The studio is laid out again, as a layout, not a design:
  - the page is as wide as the window;
  - on the left, the drills list, with a toggle that hides it, and under it the markers and
    loops lists side by side, a little narrower;
  - on the right, the script editor, narrower to make room, as tall as the left column;
  - fieldsets keep their border, with rounded corners, on every page.
  - the open drill's name is the editor's heading, edited by clicking it, instead of a
    heading and a name box.

Not in this change: a filter that lists only the exercises with sound files. If the mark is
not enough on its own, it can come later.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `catalogue`: the exercises column marks an exercise that has a sound file.
- `today-page`: the finder and the log mark an exercise that has a sound file.
- `studio`: the page is full width, with the drills list above the markers and loops, which
  sit side by side, and the editor to their right. The drill is renamed from its heading.

## Impact

- `db/repository.py`: one query, the first track set of each exercise that has one.
- `web/views.py`: the contexts that draw these lists carry it.
- Templates: `_catalogue_exercises.html`, `_finder_list.html`, `_entry_row.html`, and a
  shared macro for the mark. A little CSS.
- `studio.html` and `app.css` for the studio's layout. The markers work (PR 88) touches the
  markers box too, so whichever merges second takes the other's layout.
- `docs/user-guide.md`: the mark, in the catalogue and today sections, and the studio's layout.
- No migration, no new dependency, no JavaScript.
