# Tasks

Tests first in each. Nothing starts before the proposal is accepted.

## 1. Spike on the Mac

- [ ] 1.1 Install `mlx-audio-separator` under Python 3.14 (or a separate 3.12 environment if it has no wheels), split two of the player's tunes by hand with htdemucs_ft and with BS-RoFormer checkpoints, and record in design.md which checkpoint is used, the time and memory taken, and whether `MUSIC_TOOLS_SPLITTER_PYTHON` is needed

## 2. The separator

- [ ] 2.1 The `Separator` protocol and a fake in `tests/conftest.py` that writes four short silent FLACs; verified by a test that the fake's stems are as long as the source
- [ ] 2.2 The child-process separator: runs a command, returns the four paths, turns a non-zero exit into an error carrying stderr, runs with `HF_HUB_OFFLINE=1`; verified with a stand-in script in the tests
- [ ] 2.3 `stems.SEPARATORS`, the one list, with the output layout `<out>/<separator>/<stem>.flac`; verified by tests that a list of one or two drives what runs
- [ ] 2.4 `music_tools/stems_cli.py`, `make stems-models` and `make split SRC= SEPARATOR= OUT=`; verified by the `stem-splitting#splitting-from-the-command-line` tests with the fake separator, and by hand on the Mac by downloading both models, then running `make split` on a tune with the network off
- [ ] 2.5 `stems.available()`: missing interpreter, missing separator or missing model each give a message naming the fix; verified by tests over a temporary model folder

## 3. Splits in the database

- [ ] 3.1 Migration `012_stem_split.sql` (`stem_split`, `stem_candidate`, `app_setting`); verified by the migration tests, with the practice history untouched
- [ ] 3.2 Asking for a split: lone file only, one per set, refused when not available, separators chosen from the remembered pick or both; verified by the `stem-splitting#asking-for-a-split` and `#which-separators` scenario tests
- [ ] 3.3 Stems on disk by content hash, written through a temporary folder and reused when whole; verified by the `#the-stems` scenario tests, including one where the separator fails halfway and leaves nothing
- [ ] 3.4 `put_in` as one undo step: four stems in order, the track's shift, the group and its markers and drills kept, the track's file left alone, refused when the track changed; verified by the `#stems-take-the-track-s-place` and `#the-track-changed-meanwhile` tests and a case in `test_undo.py`
- [ ] 3.5 Picking between two remembers the separator and leaves the other's files, and a remembered pick no longer in the list is ignored; verified by the `#picking-between-two` and `#which-separators` tests

## 4. The worker

- [ ] 4.1 `worker.run_one()`: takes the oldest queued split, runs each separator, ends as `waiting` (two) or puts the stems in (one), or `failed` with the reason; verified by tests with the fake separator and a pinned clock
- [ ] 4.2 Interrupted splits failed on start; the thread is started by `make serve` only; verified by a test that runs the start-up step over a `running` row
- [ ] 4.3 Update the Architecture section of `AGENTS.md` for the worker thread, the stems folder, the separator's child process and `make split`; verified by reading it against the design

## 5. Media

- [ ] 5.1 The stems folder is always an allowed root, and the app never deletes a stem; verified by the media scenario tests `#stems-folder-always-allowed` and `#stem-removed`
- [ ] 5.2 Split and compare in the add and edit boxes, offered only for a lone file where splitting is available, the file saved before the split is queued; verified by the `media#split-from-the-box` route tests
- [ ] 5.3 `docs/user-guide.md`: splitting a tune into stems, under "Attaching the tune to the row", and `make split` from the terminal; verified by reading it against the boxes

## 6. Studio

- [ ] 6.1 The split strip and its status route, polling only while queued or running, a retry button when failed, **load stems** when in; verified by the `studio#a-split-in-the-studio` and `#stems-arrive-while-open` route tests
- [ ] 6.2 Listening to a candidate: the player JSON for a separator's stems, the stems served from the stems folder only, and the pick route; verified by the `studio#listening-before-picking` route tests
- [ ] 6.3 `mixer.js` swaps in a candidate's lanes with the markers kept; checked by hand in the studio (JavaScript has no tests)
- [ ] 6.4 `docs/user-guide.md`: the split strip, listening and picking, under "The studio"; verified by reading it against the page

## 7. Check end to end

- [ ] 7.1 On the Mac: attach a tune with split ticked, lay markers while both separators run, listen to each, pick one, undo it, split again (immediate), pick the other; then `make qa` passes

## Workflow follow-up

- Add the `@openspec` references to the tests and archive the change in the implementation PR, then mark it ready for review.
