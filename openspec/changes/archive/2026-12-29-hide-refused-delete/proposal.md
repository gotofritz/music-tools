# Proposal: no delete button that would be refused

## Why

On the card of an exercise the day log has a line for, **delete** is shown, asks its
question, and is then refused. The reason lands in the problem line at the top of the
page, far from the card, so the click looks like it did nothing. The player wants the
button gone when it cannot work.

## What Changes

- An exercise's card shows no **delete** when the day log has a line for it. **archive**
  (or **restore**) stays.
- A module's card shows no **delete** when the day log has a line for any of its
  exercises, archived ones included.
- The server keeps refusing such a delete with the reason, for a plain form or a stale
  page. Only what the card offers changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `catalogue`: the Delete requirement. A card offers delete only when it would succeed;
  the refusal stays for a request that arrives anyway.

`exercise-catalogue` (the domain's "Delete never loses history") does not change.

## Impact

- `web/views.py`: the catalogue context says whether the chosen exercise, and the chosen
  module, can be deleted.
- `_catalogue_card.html`, `_catalogue_exercises.html`: the delete form is drawn only then.
- `docs/user-guide.md`: the delete paragraph.
- No migration, no new route, no JavaScript.
