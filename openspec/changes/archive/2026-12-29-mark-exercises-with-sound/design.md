# Design

## Context

A sound file is a `media_source` of kind `file`, and every one is in a `media_group`: the
group is the studio (`/studio/{group_id}`). `views.card_context` already picks the first file
group of one exercise for the card's link. The three lists are drawn from several contexts:
`finder_context`, `catalogue_context`, and the day log, whose rows (`_entry_row.html`) are
also redrawn by the routes that edit a line.

## Goals / Non-Goals

**Goals:** one cheap answer to "which exercises have a studio, and which one", used by every
list.

For the studio: a layout that places the lists for the markers work to come.

**Non-Goals:** a filter by sound file; marks for videos, scores or links; a visual design of the
studio (colours, type, the player's own look).

## Decisions

- **One query for the whole page.** `repo.studio_groups(conn) -> dict[int, int]`, exercise id
  to the id of its first group that has a member, ordered as `media_groups_for_exercise` orders
  them (position, then id). A join over `media_group` and `media_source`, grouped by exercise.
  A query per row was the alternative; the lists are short, but the log of earlier days is not,
  and one query costs nothing.
- **`card_context` uses the same rule**, so the mark and the card's link cannot disagree. A
  test pins that they agree for an exercise with two sets.
- **The map rides in the contexts**, as `studios`, wherever one of these lists is drawn:
  `finder_context`, `catalogue_context`, `today_context`, `day_context`, `history_context`, and
  the line-editing routes that render `_entry_row.html`. Not in `chrome()`, which every page
  reads and most do not need it.
- **One macro**, `studio_mark(group_id)` in a small `_studio_mark.html`: an `<a class="studio-mark">`
  with ♪, `title="open in the studio"` and an `aria-label` naming the exercise. ♪ is already the
  sign for a sound file on the card's media list.
- **Beside, not inside.** A catalogue row is already an `<a>`, and a finder row is a button or a
  link that starts or switches. A link inside either is invalid HTML or would start the exercise,
  so the mark is a sibling of the row's own link or button.
- **A log line reads its exercise's studio now.** The snapshot rule is about what the line
  says (name, speed, group); the mark is a way to the exercise as it is today, like a link,
  and stores nothing. A line whose exercise was deleted has a null `exercise_id` and no mark.

- **The studio's width** comes from a `wide` class on `<main>`, set by a block in `base.html`
  that only the studio fills, so the 60rem reading width stays everywhere else. The catalogue's
  `.miller` exception works the same way.
- **The drills toggle is a `<details open>`**, its `<summary>` the list's heading. No JavaScript
  and no stored state: the list is open each time the page loads. Remembering it would need
  `localStorage` in `mixer.js`, and can come later if it is missed.
- **Two columns, and a grid inside the left one.** `.studio-work` stays a two-column grid,
  `minmax(22rem, 30rem) minmax(0, 1fr)`: the left column, the editor. The left column is a grid
  of two equal columns: drills spanning both, then markers and loops. Hiding the drills leaves
  the markers and loops at the top of the column, beside the editor. Under about 60rem of window
  the editor goes below the left column rather than being squeezed.
- **Rounded fieldsets everywhere**: `fieldset { border-radius: 6px }`, once, so the running card
  and the switch dialog match the studio.

- **The drill's name is a click-to-edit heading**, with the `editable` macro the log's cells
  use, so `app.js` already opens it, saves on change and puts it back on Escape. It posts to
  `POST /drills/{id}/name`, which answers with the heading, and the drills list and the render
  link out of band. Not the whole editor: that would throw away a script being typed.

## Risks / Trade-offs

- [A row is redrawn by a route that forgot `studios`] → the template treats a missing map as
  empty, so the mark goes missing rather than the page failing; the route tests check the mark
  on a redrawn row.
- [PR 88 changes the markers box] → the layout here only moves the box; whichever PR merges
  second keeps the other's contents in the new place.
- [The ♪ is small] → it has a title and an aria-label; checked by hand on the three pages.
