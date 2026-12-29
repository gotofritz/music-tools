# Tasks

## 1. Domain: sound files only

- [ ] 1.1 Write failing tests for `media#kinds-of-attachment` and `media#one-box-for-a-sound-file` (a link, a sentence, a `.pdf` and a `.mp4` refused with "only sound files"; a `.wav` attached), then make `attach` and `replace` refuse them; verify with `make test ARGS="tests/test_media.py"`
- [ ] 1.2 Remove `classify`, `SCORE_SUFFIXES`, `PATH_KINDS`, `columns`' other kinds and `youtube_embed`, set `KINDS = ("file",)`, move `VIDEO_SUFFIXES` into `media.py`, and delete the tests of the removed behaviour (`media#one-box-for-every-kind`, `media#youtube-links`); verify `make test` passes
- [ ] 1.3 Write failing tests for `media#retired-kinds-stay-stored` (a stored link, score, text and a video in a set left out of `exercise_media`; rows still in the table; the studio of the video's group is 404), then add the filter; verify with `make test`
- [ ] 1.4 Test `media#order` with a hidden row between two shown cards, and verify a move swaps the shown ones

## 2. Playback: no video

- [ ] 2.1 Remove `extract_audio`, `is_video` and the extraction before a render in `domain/render.py`, and rewrite the `playback#waveform#video` and `playback#sound-at-a-speed-and-a-pitch#video` tests so a stored video's peaks and sound are 404, failing first; verify `make test` passes

## 3. Pages and docs

- [ ] 3.1 Update `catalogue#media-on-the-card` tests for a sound-file box, then remove the `youtube`, `score` and `text` branches and icons from `_row_media.html` and `_media_list.html`, the `youtube_embed` global in `web/deps.py`, and the other kinds from the titles and **?** help in `_media_form.html`, `_row_media.html` and `_now_playing.html`; verify `make test`
- [ ] 3.2 Rewrite "Attaching the tune to the row" in `docs/user-guide.md` for sound files only and drop the note on video in the player section; check the catalogue card by hand with `make serve`
- [ ] 3.3 Update the Purpose of `openspec/specs/media/spec.md` and `openspec/specs/playback/spec.md`, and the module docstring of `domain/media.py`, to say sound files only

## 4. Check

- [ ] 4.1 Run `make qa` (tests, 95% coverage, `make scenarios`, ruff, ty) and verify it passes

## Workflow follow-up

- Archive the change in the implementation PR, then mark it ready for review.
