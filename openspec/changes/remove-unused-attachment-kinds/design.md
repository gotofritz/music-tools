# Design

## Context

`domain/media.py` has four kinds (`file`, `youtube`, `score`, `text`), and `file` covers
video as well as sound: `domain/render.py` takes the sound out of a video
(`extract_audio`, `is_video`, `VIDEO_SUFFIXES`) before it plays or renders. Every page
reads an exercise's media through `media.exercise_media`, which `move` also uses to find
a card's neighbours. The `kind` column stays in `media_source`; migrations are
append-only, and nothing needs it dropped.

## Goals / Non-Goals

**Goals:**
- One kind of attachment, a sound file, everywhere: domain, routes, templates, docs.
- Nothing already stored is lost.

**Non-Goals:**
- Telling a sound file from any other file by reading it. A path is refused only by a
  score's or a video's suffix, as today a score is recognised; anything else is attached
  and fails where it always did, when it is played.
- Dropping the `kind`, `url` or `body` columns.

## Decisions

**Keep the stored rows, hidden (assumed; not yet the player's choice).** Rows of a retired
kind stay in `media_source`, and `exercise_media` leaves them out, along with any group
that has a video in it. Everything downstream (the card, today's list, `move`, the studio
lookup) reads through it, so hiding is one filter and order works among the shown cards
for free. The studio of a hidden group answers 404, and so do a hidden source's file, peaks and renders. The alternative is migration `011`
deleting those rows and the groups, drills and markers hanging off a video: less code, and
it cannot be undone except from a `make db-dump` backup. If the player picks it, the filter
and the "Retired kinds stay stored" requirement become that migration and a requirement
that the rows are gone.

**Refuse in `attach` and `replace`, explain in the box.** `classify` goes. The add box
still posts one value; the domain refuses a link, a sentence, or a score or video path
with `BadMedia("only sound files can be attached")`, which the route already turns into
the message in the box. `KINDS` becomes `("file",)` so the kind check and the
`url`/`body` refusals stay, and `PATH_KINDS`, `columns` and the per-kind lookups fold into
"a file has a path".

**Remove video playback.** With no video attachable or shown, `extract_audio` and
`is_video` have no caller. `VIDEO_SUFFIXES` moves to `media.py`, where it is used to
refuse and to hide.

**Remove the embed.** `youtube_embed`, its template global in `web/deps.py` and the
template branches for `youtube`, `score` and `text` go, with their icons.

## Risks / Trade-offs

- [A hidden row with a video in a set hides the whole set and its drills] → The player
  does not use videos; nothing is deleted, so bringing video back shows them again.
- [Hidden rows still hold positions] → `move` swaps among shown cards' positions, so a
  hidden row between two shown ones does not block a move.
- [PR 88 and PR 90 touch `_media_list.html`, `_row_media.html` and the user guide] →
  Whichever merges second resolves; the removals here are deletions of whole branches.

## Migration Plan

No migration. Rolling back is reverting the PR: the rows were never touched.
