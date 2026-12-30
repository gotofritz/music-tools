# Proposal: split a sound file into stems

Not accepted yet. Issue: #96.

## Why

Most tunes arrive as one mixed file, and the bass is easier to hear, and to play along to
muted, as a stem of its own. Splitting is done today in `audio-playground`, outside the app,
with a conda install of SAM Audio and Demucs that takes a day to set up and runs out of
memory past fifteen seconds. Separators now run natively on Apple Silicon through MLX from a
plain `pip` install, so the app can do the splitting itself.

## What Changes

- The box that adds or edits a sound file gets a **split into stems** option. It applies to a
  file alone in its set.
- Splitting runs in the background: bass, drums, vocals and other. The studio opens on the whole
  track at once, so markers can be laid and drills written while it runs, and it shows how the
  split is going.
- The first time, the file is split by two separators, BS-RoFormer and htdemucs_ft, and the
  studio lets the player listen to both and pick one. The pick is remembered: after that, a
  split uses that separator alone, unless the player asks to compare both again. The
  separators are one list in the code: once it is clear which is better, the other is taken
  out, and with one left a split runs it and never waits for a pick.
- The stems take the single track's place in its set. The set, its markers and its drills stay
  as they were. Putting the stems in is one undo step.
- The app writes the stems to a stems folder of its own, beside the database, and never
  deletes them. They are the first files the app writes that the database refers to.
- `make split SRC=…` runs a separator on any file from the command line and writes the four
  stems to a folder, without the app or the database.
- The separators' models are downloaded once by a `make` target. The app itself still fetches
  nothing.

Not in this change: SAM Audio, or any splitting by text prompt (its prompts were too poor in
`audio-playground`), six stems (guitar, piano), splitting a file that is already in a set
with others, cancelling a running split (#97), and cleaning up stems no track uses (#98).

## Capabilities

### New Capabilities

- `stem-splitting`: splitting a sound file into stems in the background, choosing between
  separators, and putting the stems in the track's place.

### Modified Capabilities

- `media`: the add and edit box offers to split. Files the app wrote are an exception to
  "never copied", and the stems folder is always an allowed folder.
- `studio`: the studio shows a split that is running, failed or waiting for a pick, and lets
  the player listen to each separator's stems before picking.

## Impact

- Database: a migration for split jobs and their candidate stems, and for the remembered
  separator.
- `music_tools/domain/`: a new `stems.py` (jobs, the pick, putting the stems in) and a
  separator behind an injected interface, like the clock, so that no test runs a model.
- `music_tools/web/`: a worker that runs one split at a time beside the server; routes for the
  split status, listening to a candidate and picking it; the studio template and `mixer.js`.
- Dependencies: `mlx-audio-separator`, as an optional extra for Apple Silicon only. Linux CI
  and a machine without it run the app with splitting turned off.
- `Makefile`: `stems-models`, which downloads the models into the app's data folder, and
  `split`, which splits a file from the command line.
- `docs/user-guide.md`: splitting a tune into stems.
- `audio-playground` is unchanged.
