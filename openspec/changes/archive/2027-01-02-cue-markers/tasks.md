# Tasks

## 1. The kind

- [x] 1.1 Tests in `test_marker_names.py` and `test_markers.py` for the cue scenarios of track-markers: adding, the moment rule, C names, changing kind
- [x] 1.2 Add `cue` to `marker_names` (letter C, counts alone, rank 0) and to the kinds the domain accepts

## 2. The migration

- [x] 2.1 Tests in `test_migrate.py`: a version-15 database with every kind, a loop on hand-placed off beats and a drill; after upgrading, hand-placed off beats are cues, laid ones are off beats, the loop and drill text stay, the drill has the note, the undo history is empty. A set with no hand-placed off beats gets no note
- [x] 2.2 A test that a `-- foreign keys: off` migration fails on a broken reference and leaves the database at the old version
- [x] 2.3 `migrate.py` runs such a migration with foreign keys off and checks them before COMMIT
- [x] 2.4 `016_cue.sql`

## 3. Loops and scripts

- [x] 3.1 Tests: a loop's free ends are cues; a script plays `[C1:C2]`, and the score does not read cues
- [x] 3.2 `loops.py` makes cues at free ends

## 4. The studio

- [x] 4.1 Page tests: the cue tool and key, the show box and change-type option, hiding cues
- [x] 4.2 `mixer.js` (tool, key, drawing), `app.css`
- [x] 4.3 Check the tool, the key, the drawing and the show box by hand

## 5. Documents

- [x] 5.1 `docs/user-guide.md`: off beat and cue, the key `c`
- [x] 5.2 Archive the change and add the scenario references
