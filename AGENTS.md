# AGENTS.md

Read these first. They apply here, and frip manages them: don't edit them in this
repository.

@.agents/rules/common.md
@.agents/rules/tdd.md
@.agents/rules/openspec.md
@.agents/rules/python.md
@.agents/rules/fastapi.md
@.agents/rules/htmx.md
@.agents/rules/starlette.md

## Read First

- The Architecture section below
- Not by default, because they are long. Read only what your change touches:
  - `openspec/specs/<area>/spec.md`: what the app does. The folder names say the area
  - `docs/user-guide.md`: find the section with `grep -n '^#' docs/user-guide.md`

## Architecture

Bass practice tooling for one player, on one machine. `practice` is a tracker of
exercises: a local browser app (FastAPI, Jinja2, HTMX) over one domain, in SQLite.
It has no command line: `make serve` starts it and `make db-dump` backs it up. The app's pages are today (the session and its log), the catalogue
(modules, exercises and their cards, in miller columns) and the studio (a track set's player, its markers, and its drills in a pulldown over the script editor, `/studio/{group}`, with a console under them). Its drills are built from scripts.

```
beemo/
  web/routes/            thin: parse input, call the domain, render
  web/__main__.py        make serve; db/dump.py is make db-dump
  web/views.py           what a page reads; a write re-reads through it
  web/static/            transport.js the audio, no DOM; mixer.js the player around it, its zoom,
                         its keys and the markers on it; markers.js the markers list and
                         every marker write; drills.js the drills pulldown and its
                         selection; loops.js the loops list; all load on the studio only
  domain/                the rules: session (the day log), catalogue, media, tempo,
                         scheduling, render (the cache, ffmpeg), waveform, undo
  domain/loopscript/     the loop language: tokens, parse, the score (a set's markers as
                         bars of beats, and every marker by its names), compile to a Timeline;
                         commands.py, the console's own grammar, sharing tokens and ranges
  domain/console.py      runs a command script once: existing writes, in one outer step
  domain/drills.py       stored drills; drill_render.py mixes a Timeline into a wav
  domain/markers.py      a track set's markers; marker_names.py, pure, what they are called
                         and what a change renamed; every marker write notes that on drills
  domain/beat_detection.py  a set's beats and downbeats, from beat-this (make beat-this),
                         run on the set as heard; the mix and the answer are render cache
  domain/marker_grid.py  pure: the bars, beats and phrases a detection lays between two times
  domain/loops.py        a set's loops: two of its markers, named and timed from them
  paths.py               the app's name on disk: BEEMO_ settings (MUSIC_TOOLS_ still read),
                         the data folder, and moving the old one on start
  db/repository.py       SQL in, models out
  db/migrations/         numbered .sql, applied in order
```

Easy to break, and not obvious from any one file:

- **`domain/tempo.py`, `domain/scheduling.py` and `domain/marker_names.py` are pure**: no
  I/O, clock or `random`.
- **The clock and the random generator are injected.** Only `web/deps.py` makes
  them. No test reads the wall clock: `dependency_overrides` pins it.
- **The domain composes writes**, one transaction for each operation. `db/repository.py`
  never opens one, and never decides anything. `transaction()` nests, as a savepoint.
- **Every write the player makes is an undo step**: the domain wraps it in `undo.step`
  with a label, and triggers journal the rows it touches. A route never writes to
  `repo` itself. `test_undo.py` fails on a public write without a step. A new table the
  player edits goes in `undo.JOURNALED`.
- **The domain raises plain exceptions.** Routes turn them into status codes.
- **The database is the only record of the practice history.** Never lose a row of it.
- **Migrations are append-only.** Never change what one does; add one. One that rebuilds a table
  others refer to starts `-- foreign keys: off`: `migrate.py` runs it with them off and
  checks them before COMMIT, so ON DELETE CASCADE doesn't empty the tables that refer to it.
- **A marker's counted names (M3, B9) are worked out, never stored**; only a custom name is.
  Lists and scripts both take them from `marker_names`. A drill's text is never rewritten.
  A loop stores only its two markers: its name and times are worked out from them.
  The canvas draws the markers from the list's rows, never from data of its own.
- **A log line is a snapshot** of its exercise. Durations and totals are computed, never
  stored.
- **Media files are referenced by path, never copied**, and only inside the allowed roots,
  checked again each time one is served.
- **Every sound file is in a media group**, even alone. Drills hang off the group.
- **The render cache is disposable.** Its keys are content and settings; the database never
  refers to it.
- **A drill script never writes; a command script only writes.** The console runs once, is
  never stored, and composes the domain's existing writes inside one `undo.step`.
- **The compiler knows nothing about audio, and the renderer nothing about syntax.** A
  `Timeline` is all that passes between them. It is counted in sample frames, so that
  drills do not drift.
- **Routes answer with HTML fragments, not JSON** (the player, the drill check and the speed
  slider excepted). Other parts of the page ride along out of band, and an id must not
  appear twice in one answer.
- **A redraw keeps the scroll.** A scroll box with an id (the markers and loops lists)
  stays where it was scrolled when a write swaps in a fresh one: `app.js` puts it back
  after every HTMX swap, and a script that inserts markup itself calls
  `window.keepScrolls()`. A new scrolling list needs an id, and nothing more.
- **HTMX first.** Every write is a form or an `hx-*` request, with a plain-form fallback where
  it costs nothing; dragging needs JavaScript (`app.js`). A form cannot span table cells: use
  `form="…"`, or one `hx-patch` for each box.
- **The browser app binds to `127.0.0.1`** and has no login, by design. It fetches nothing
  from the network, except YouTube embeds.
- **No Node and no JavaScript framework.** `htmx.min.js` is vendored. So the JavaScript has no
  tests: check the player and in-place editing by hand after changing them.

Before merging a change to the architecture, boundaries or core patterns, update this
section.

## Scenarios and tests

A test names the scenario it covers in a comment above it:

```python
# @openspec practice-log#snapshot
def test_the_snapshot_does_not_follow_a_rename(...):
```

- The reference is `<area>#<scenario>`, in lower case, every run of other characters one
  hyphen. Use `<area>#<requirement>#<scenario>` when two requirements share a scenario name.
- `make scenarios` (part of `make qa`) fails on a scenario with no test, and on a reference
  to no scenario. It needs `pnpm install -g @fission-ai/openspec@2.4.1`.
- It does not check `openspec/changes/`. Add the references in the PR that archives the change.
- `docs/archive/` holds the plans from before OpenSpec. History only.

## Only here

- Coverage must be at least 95% (`make test-cov`, part of `make qa`).
- `pydantic` for models.
- A PR that changes what the player sees or does updates `docs/user-guide.md`.
- The repository's settings are in `infra/main.tf` (Terraform): change them there, not on
  GitHub. A PR that touches it gets a plan, and the merge to `main` applies it.
