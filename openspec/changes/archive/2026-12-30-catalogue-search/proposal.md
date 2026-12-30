# Proposal

## Why

The catalogue has no way to find an exercise by name (#77): you have to know its module and scroll the column. Today's finder already searches every module; the catalogue should too.

## What Changes

- A search box above the catalogue's columns. With 3 or more characters typed, a list under it shows the live exercises of every module whose names contain them, case aside, each with its module's name, due first, as the finder does.
- Picking one opens its module and its card in the columns, the same as clicking them, with both in the address. The box empties and the list goes.
- Fewer than 3 characters list nothing. Archived exercises are not listed, as in the finder.
- Without JavaScript the box is a form that reloads the catalogue with the list filled in, and each result is a plain link.

## Capabilities

### New Capabilities

### Modified Capabilities
- `catalogue`: a new requirement, "Search", beside "Three columns".

## Impact

- `music_tools/web/views.py`: the matching moves out of `finder_context` into a helper that both the finder and the catalogue use, so the two never disagree on what matches.
- `music_tools/web/routes/catalogue.py`: `GET /catalogue/search?q=` answers with the result list; `GET /catalogue?q=` fills it without JavaScript.
- New template `_catalogue_search.html`, included above the columns in `catalogue.html`.
- `docs/user-guide.md`: a line where the catalogue is described.
- No domain change, no migration.
