## Context

`loop.py` reads a Transcribe! export into a `Score` (bars of beats, text blocks, a
name-to-time map), shifted so that the first marker is 0, with a pickup bar 0 guessed from the
bar lengths and a closing-barline rule. `domain/drills.py` builds the score from the drill's
`marker_path` for each check and render, and passes `origin` (where score 0 is in the audio) to
the renderer. The compiler (`domain/loopscript/compile.py`) resolves names through
`Score.address` and `Score.textblocks`. Since PR 86 and PR 88 every track set has markers of
its own (`marker` table, `domain/markers.py`), with counted names from
`domain/marker_names.py`.

## Goals / Non-Goals

**Goals:**
- One source of markers: the studio's. Nothing reads a marker file.
- Today's scripts that name `BARn`, `BARn.Bm`, `START` and `END` keep working.

**Non-Goals:**
- The studio's names in scripts (`M3`, `P2`, `B9`, `M7.B3`) and `[a..b]`: change 9,
  script-names-and-ranges. Custom names are read now because they are already what a script
  calls a labelled bar.
- Off beats in scripts.
- The note on drills when their set's markers are renumbered: change 9.

## Decisions

- **`Score` moves to `domain/loopscript/score.py`**, built by `Score.of(markers, duration)` from
  `Marker` rows: bar-or-higher kinds open bars, beats join the bar they fall in, off beats are
  skipped. `loop.py` is deleted, and with it the click exceptions (`drills.py` no longer
  translates any). `rearrange` does not use it.
- **Tune time throughout.** `origin` is 0, so the renderer's arithmetic is unchanged and simply
  gets 0; it is removed from `_Context` and the render call.
- **Custom names** go into `by_name` as bar or beat labels did. Counted names are not added yet.
- **Keep the drills.** The plan said to delete them with their marker paths. The scripts are
  text, and `BARn` still means the n-th bar, so dropping only the column loses nothing worth
  having. Migration `011`: `ALTER TABLE drill DROP COLUMN marker_path`.
- **No bars** is a `DrillProblem`, like a missing file: the check shows it and the render is
  refused, with "mark the bars in the studio".
- **Tests build scores from markers.** A `score_of(*bars, beats=..., duration=...)` helper in
  `tests/conftest.py` replaces the Transcribe! fixtures; the existing compile tests keep their
  shape. `test_cli_parity.py` and its fixtures go with the requirement they proved.

## Risks / Trade-offs

- [A script that named a cue, or `BAR0`, breaks] → it shows the error with the names there are;
  scripts are few and the editor is beside the markers.
- [Bars renumber when a bar is inserted, so a script's `BAR7` silently moves] → accepted for
  now; change 9 adds the note on drills when markers are renumbered.
- [The renderer and the compiler both change in one PR] → each keeps its own tests, and the
  render tests are rebuilt on marker rows before anything is removed.
