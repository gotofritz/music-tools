# Tasks

Tests first in each: a failing test, then the code. Each test names its scenario with
`# @openspec`.

## 1. The score from markers

- [ ] 1.1 `domain/loopscript/score.py`: `Score.of(markers, duration)`; tests for `markers#four-bars-of-four`, `#no-gaps`, `#uneven-bar`, `#sections-and-phrases`, `#off-beats`, `#first-marker`, `#last-bar`, `#beats-before-the-first-bar`, `#numbered`, `#custom-name`
- [ ] 1.2 Move the compile and render tests onto `score_of(...)` from marker rows; `loop-scripts` scenarios renamed (`#labels`, `#intro`)

## 2. Drills read the set

- [ ] 2.1 `drills._context` reads `markers.for_group`, origin 0; tests for `drills#tune-with-an-intro`, `#follows-the-markers`, `markers#no-bars`, `drills#markers-gone`
- [ ] 2.2 Migration `011` drops `drill.marker_path`; `create` and the new-drill form take a name only; tests for `drills#new-drill-name-only` and that existing drills survive the migration
- [ ] 2.3 Remove `loop.py`, `parse_markers`, cues, the pickup and closing-barline rules, `test_cli_parity.py` and the `.txt` fixtures; `grep -r parse_markers` finds nothing
- [ ] 2.4 Editor shows the bar range instead of the marker path; user guide (drills, and Part 2's marking-up section, for the studio); AGENTS.md architecture
- [ ] 2.5 Check by hand: mark bars in the studio, write `[BAR1:BAR2] * 2`, render and hear it; move a bar and render again

## Workflow follow-up

- Archive the change in the same PR, with every scenario referenced, then mark the PR ready.
