# Proposal: sound files only

Not accepted yet.

## Why

An exercise can carry a sound file, a video, a YouTube link, a score or a note, and only
sound files are used: they play in the studio, form track sets and carry drills and
markers. The other four kinds are code, templates, tests and help text kept up for nothing,
and they will not be used for a while. Taking them out now keeps the media code to the one
kind that matters. They can come back as a change of their own.

## What Changes

- **BREAKING** Only a sound file can be attached. A video file, a YouTube link, a score
  (`.pdf`, `.mscz`) or a note typed in the add box is refused, with a message in the box
  saying that only sound files are attached.
- The YouTube embed goes: no embedded player, no link shown as a link.
- A video file is no longer played as its sound; the step that took the sound out of a
  video goes.
- The icons for the other kinds (▶, 📄, ¶) and their wording in the add box, its **?**
  help and the user guide go.
- Rows of the other kinds already in the database are kept and not shown. This is an
  assumption, not yet your choice: the other way is a migration that deletes them, which
  cannot be undone (see the design).
- Practice notes on an exercise and on a log line are not attachments, and stay.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `media`: one kind of attachment, a sound file; the YouTube requirement goes; stored rows
  of a retired kind are kept and not shown.
- `playback`: a video's sound is no longer played or drawn.
- `catalogue`: the card's add box takes a sound file only.

## Impact

- `music_tools/domain/media.py`: `KINDS`, `PATH_KINDS`, `classify`, `columns`, `attach`,
  `replace`, `youtube_embed` and `SCORE_SUFFIXES`.
- `music_tools/domain/render.py`: `extract_audio`, `is_video` and the extraction before a
  render.
- `music_tools/web/views.py` and `web/deps.py`: what an exercise's media are; the
  `youtube_embed` template global.
- Templates: `_row_media.html`, `_media_list.html`, `_media_form.html`, `_now_playing.html`.
- `docs/user-guide.md`: "Attaching the tune to the row" and the player's note on video.
- Tests for the retired kinds, the embed and video playback are removed with them.
- No migration if the rows are kept. PR 88 (markers) and PR 90 (♪ marks and studio
  layout) touch some of the same templates; whichever merges second rebases.
