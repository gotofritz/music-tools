# Tasks

## 1. Domain: sound files only

- [x] 1.1 Write failing tests for `media#kinds-of-attachment` and `media#one-box-for-a-sound-file` (a link, a sentence, a `.pdf` and a `.mp4` refused with "only sound files"; a `.wav` attached), then make `attach` and `replace` refuse them; verify with `make test ARGS="tests/test_media.py"`
- [x] 1.2 Remove `classify`, `SCORE_SUFFIXES`, `PATH_KINDS`, `columns`' other kinds and `youtube_embed`, set `KINDS = ("file",)`, move `VIDEO_SUFFIXES` into `media.py`, and delete the tests of the removed behaviour (`media#one-box-for-every-kind`, `media#youtube-links`); verify `make test` passes

## 2. Migration

- [ ] 2.1 Write failing tests for `media#retired-kinds-are-deleted` (a database at migration 010 with a link, a score, a text, a lone video with a drill and markers, and a video in a set with a sound file; after upgrading, only the sound files, their sets and the rest remain, the files are on disk, and the undo journal is empty), then add `db/migrations/011_sound_files_only.sql`; verify with `make test`

## 3. Playback: no video

- [ ] 3.1 Rewrite the `playback#waveform#video` and `playback#sound-at-a-speed-and-a-pitch#video` tests so a stored row with a video's path is refused for peaks and sound, failing first; then make the playable-path check refuse it and remove `extract_audio` and the extraction before a render in `domain/render.py`; verify `make test` passes

## 4. Pages and docs

- [ ] 4.1 Update `catalogue#media-on-the-card` tests for a sound-file box, then remove the `youtube`, `score` and `text` branches and icons from `_row_media.html` and `_media_list.html`, the `youtube_embed` global in `web/deps.py`, and the other kinds from the titles and **?** help in `_media_form.html`, `_row_media.html` and `_now_playing.html`; verify `make test`
- [ ] 4.2 Rewrite "Attaching the tune to the row" in `docs/user-guide.md` for sound files only, with a note to run `make db-dump` before upgrading, and drop the note on video in the player section; check the catalogue card by hand with `make serve`
- [ ] 4.3 Update the Purpose of `openspec/specs/media/spec.md` and `openspec/specs/playback/spec.md`, and the module docstring of `domain/media.py`, to say sound files only

## 5. Check

- [ ] 5.1 Run `make qa` (tests, 95% coverage, `make scenarios`, ruff, ty) and verify it passes

## Workflow follow-up

- Archive the change in the implementation PR, then mark it ready for review.
