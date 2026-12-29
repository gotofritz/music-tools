# Design

## Context

`domain/media.py` has four kinds (`file`, `youtube`, `score`, `text`), and `file` covers
video as well as sound: `domain/render.py` takes the sound out of a video
(`extract_audio`, `is_video`, `VIDEO_SUFFIXES`) before it plays or renders. The `kind`
column stays in `media_source`; migrations are append-only, and nothing needs it dropped.
The undo journal (`undo_step`, `undo_row`) holds the rows each of today's steps touched,
so a step from before the upgrade could put a deleted row back.

## Goals / Non-Goals

**Goals:**
- One kind of attachment, a sound file, everywhere: domain, routes, templates, docs.
- The rows of the retired kinds gone, and nothing else.

**Non-Goals:**
- Telling a sound file from any other file by reading it. A path is refused only by a
  score's or a video's suffix, as today a score is recognised; anything else is attached
  and fails where it always did, when it is played.
- Dropping the `kind`, `url` or `body` columns.
- Touching any file on disk, the render cache included: it is disposable and keyed by
  content, so stale video extractions are just unused entries.

## Decisions

**Delete the retired rows in migration `011`.** The player chose this over keeping them
hidden. The migration deletes every `media_source` whose kind is not `file`, and every
`file` whose path ends, in any case, in one of `VIDEO_SUFFIXES`. It then deletes the
`media_group`s left with no member; `ON DELETE CASCADE` takes their drills and markers.
A set where a video sat beside sound files keeps the sound files. These are attachments,
not practice history: log lines snapshot the exercise, not its media, so no line changes.
The alternative, keeping them hidden behind a filter in `exercise_media`, kept code alive
for rows no page shows.

**Clear the undo journal in the same migration.** Undoing a step from before the upgrade
could restore a deleted link or video. Only the current practice day's steps are kept
anyway, so the cost is today's undo history, once. The alternative, deleting only the
journal rows for the deleted ids, still leaves steps that half-undo.

**Refuse in `attach` and `replace`, explain in the box.** `classify` goes. The add box
still posts one value; the domain refuses a link, a sentence, or a score or video path
with `BadMedia("only sound files can be attached")`, which the route already turns into
the message in the box. `KINDS` becomes `("file",)` so the kind check and the
`url`/`body` refusals stay, and `PATH_KINDS`, `columns` and the per-kind lookups fold into
"a file has a path".

**Remove video playback.** `extract_audio` and `is_video`'s use before a render go.
`VIDEO_SUFFIXES` moves to `media.py`, used to refuse an attach, by the migration's test,
and by the playable-path check in `web/routes/media.py`, which refuses a video's path so
that a row written by hand is not served.

**Remove the embed.** `youtube_embed`, its template global in `web/deps.py` and the
template branches for `youtube`, `score` and `text` go, with their icons.

## Risks / Trade-offs

- [Deleting can't be undone] → The player chose it. Back up with `make db-dump` before
  starting the upgraded app; the user guide's upgrade note says so.
- [Today's undo history is lost on upgrade] → Once, and only today's.
- [PR 88 and PR 90 touch `_media_list.html`, `_row_media.html` and the user guide, and may
  add a migration] → Whichever merges second renumbers its migration and resolves; the
  removals here are deletions of whole branches.

## Migration Plan

1. `make db-dump`.
2. Start the app; migration `011` runs once.
Rolling back the code does not bring the rows back: restore the dump for that.
