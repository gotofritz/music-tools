# A local practice app

## Context

Two things exist today and want to be one thing.

**A Google Sheets app** (retired, and its sample removed once the history was
imported — `git log` has it) tracked bass practice. One sheet per
practice area — `BASS SONGS`, `BASS SLAP`, `BASS TECHNIQUE` — each row an
exercise carrying a speed, a practice count, a last-practiced date and a due
date. A menu command marks an exercise done: it bumps the count, stamps today,
computes the next due date by a Fibonacci-ish spaced-repetition schedule, writes
a line into the `BASS` day log with the clock times, and re-sorts the sheet by
due date. The log accumulates day blocks with per-module subtotals and a day
total, all held together by spreadsheet formulas.

**A pile of Python scripts** in this repo. `loop.py` is the one under active
development: it takes a snippet of audio, a marker file exported from
Transcribe!, and a YAML config of sections, and builds a rhythm-training file
where chosen bars, beats or marked spans are replaced by silence.

They belong together. The exercise being practiced *is* the tune the loop is
built from. The scenario that drives this plan:

> Practising. The SLAP module says the next thing due is **Stomp!** — 8 times
> practised, currently at 80% speed. Click **start**: the exercise lands in the
> day log there and then, with the tune it carries drawn underneath — a
> waveform, ready to play, slow down, and loop a marked section of. Practise
> against it. Click **done**, and the schedule and the day log both move on.

This plan replaces the spreadsheet with a local Python app, then grows the
audio tooling into it. The audio phases (04–07) rebuild what Transcribe! is
actually used for — playback, slowdown, markers, loops — inside the app; the
YAML loop editor that used to be Phase 4 was parked at the back of the queue,
and Phase 11's loop scripts have since replaced it, the segments and the CLI.

## Assumptions

Recorded because they were not confirmed; each is cheap to flip, and the phase
that first depends on it is named.

- **A1 — Stack: FastAPI + Jinja2 + HTMX, server-rendered, no Node.** Tailwind, if
  wanted, via the standalone binary — never a `package.json`. A practice tracker
  is lists, tables and forms, which is exactly what HTMX is good at, and the loop
  grid stays one small island of hand-written JS. Flippable until Phase 3.
  Held, with one strain recorded: Phase 5b's multitrack player is several
  hundred lines of hand-written JS holding real logic, and no Node means no
  way to test it. Still no framework — a framework would not have made it
  testable either — but it is the first place the rule costs something.
  WebGL, Tauri and a native Rust rewrite were all weighed against it and all
  declined; `../archive/2026-10-10-2032-ed876f9-05-playback.md` keeps that
  reasoning, along with the one hedge that survived it — an audio sidecar
  owning playback, with the page as its remote control, if browser playback
  disappoints.
- **A2 — dropped with the loop editor.** Loop configs in SQLite, exported to
  `*.loop.yml` on every save, belonged to the YAML editor. Phase 11 stores a
  loop as script text in SQLite instead, and the YAML is gone.
- **A3 — History is migrated** (done, and the importer deleted with the sheet
  exports afterwards), by a one-off importer that ate the sheet
  exports. The practice counts and due dates are the whole value of the
  spreadsheet; starting fresh throws away the schedule. Phase 2.
- **A4 — All module sheets share the `BASS SONGS` column shape**, with an
  `extra` JSON column absorbing the odd per-module extras rather than a
  per-module field definition. Phase 2; if some sheet turns out to be wildly
  different, only the importer and one migration change. (Held; the import is
  done and the importer is gone.)
- **A5 — Single user, one machine, localhost only.** No auth, no accounts, bind
  `127.0.0.1`.

## What the spreadsheet actually does

Read from `bass.gs`, since the app has to reproduce it exactly. Naming used from
here on: a **module** is a practice area (a sheet — SLAP, SONGS, TECHNIQUE); a
**log group** is the coarser bucket the day log subtotals by (`TECHNIQUE`,
`REPERTOIRE`), which the script reads from cell `A1` of the module's sheet; a
**style** is the per-row tag in the sheet's own `MODULE` column (NEOSOUL, RNB,
DANCE), which no script reads and which is a plain label.

**Exercise rows.** Column A is speed, written freely as `100%`, `80%`, `66`,
`54`, `66/1` — a percentage for repertoire, a metronome marking for technique.
The next section takes that column seriously. Then description, style, practice
count `x`, last practiced, due, notes, and two recording columns.

**Marking one done** (`doneExercise_`): count +1, last practiced = now, next due
= *f*(count), then a line into the log, then a re-sort by due date, then the
formulas. Note the ordering — the schedule reads the count **after** the
increment, so a row at `x=8` is scheduled with `intervals[9]`.

**The schedule** (`addNextDue`):

```
intervals = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 104, 108, 112, 120]
days      = intervals[min(count, len - 1)]
days      = max(1, days + round(days * 0.05 * uniform(-1, 1)))   # ±5% jitter
if speed matches ^(\d+)%$:  days = days * 100 / percent
due       = last_practiced + round(days)
```

with two variants that scale the whole table — `Short` by 0.5, `Long` by 1.5,
both `ceil`ed — and two that ignore it entirely:

- **Simple Rotate**: due = (latest due anywhere in the module) + a random
  −1…+2 days. "Put it at the back of the queue."
- **No Rotation**: due = (earliest due among the *other* rows) − 1 day, applied
  only if that brings it forward. "Practised it, but it is not learned; keep it
  at the front."

Two notes on that:

- **The speed scaling is inverted, and the port fixes it.** At 80% the sheet
  computes `days * 100/80`, a 25% *longer* interval, so a tune still under tempo
  comes back *later* than one already at full speed — backwards. The port
  multiplies by how close to target the exercise is being played (see **Tempo**
  below), so 80% gives 0.8× the interval and returns sooner. The sheet applied
  its `max(1, …)` floor *before* the scaling — harmless while scaling could
  only stretch — so the floor moves after it, and nothing can schedule below a
  day. This scaling fix, direction and floor together, is the one deliberate
  behaviour change in the port. (Scaling by ratio also reaches the BPM dialect
  once a target is typed in, where the sheet only ever recognised percentages —
  but a null target means no scaling, so imported rows behave exactly as
  today.) Existing due dates are imported verbatim, so nothing shifts at the
  cutover; anything below target simply comes back sooner from its next `done`
  onward.
- **The table plateaus at 120 days**, and `Long` at 180. Pinned by test.

## Tempo

The sheet's speed column is really a small language, and different tools speak
different dialects of it — Transcribe! works in percentages of the original
recording, GarageBand and metronome apps in BPM. Both get typed into the same
column. The app parses it rather than treating it as a label, which means an
exercise has to know **what tempo it is aiming at**:

```
exercise.target_bpm     the goal — the tune's real tempo, or the marking on
                        the page for an exercise
exercise.speed          what it is currently practised at, in the notation
                        below, stored verbatim as typed
```

The notation, and what it resolves to:

| Written | Means | BPM |
| --- | --- | --- |
| `123` | 123 BPM | 123 |
| `123/1` | the same, spelled out | 123 |
| `123/2` | 123 a minute, one every 2nd beat | 246 |
| `123/0.5` | 123 a minute, one every half beat | 61.5 |
| `66%` | 66% of the target | 88 at a target of 133 |

So `N/D` is `N * D`, with a bare `N` the `D = 1` case, and `N%` is
`target_bpm * N / 100`. (`123/0.5` comes to 61.5, not the 62.5 in the note this
came from — the arithmetic is exact, the memory was rounding.) Division is by a
possibly fractional divisor, so the parser takes floats on both sides and
returns a float; only display rounds.

```python
Tempo(written="66%", bpm=88.0, target_bpm=133.0, ratio=0.66)
```

`ratio = bpm / target_bpm` is what the schedule uses, which is the point of
storing a target at all: it makes the two dialects comparable, so `88` and `66%`
against a target of 133 schedule identically instead of only the percentage
being recognised. Rules at the edges:

- **No target, or a percentage with no target to resolve against** → `bpm` and
  `ratio` are unknown, and the schedule does not scale. Nothing breaks; the
  exercise behaves exactly as it does today until a target is filled in.
- **Ratio above 1** — practised faster than target — is **capped at 1.0** rather
  than stretching the interval. Past the goal, more speed is not more retention.
  One line, flip it if the opposite feels right after a few weeks.
- **Unparseable** (`fast`, `medium-ish`, an empty cell) → kept verbatim, shown
  as typed, no scaling. The column has years of free text in it and the app must
  not reject any of it.

The day log stores both: `speed` verbatim as a snapshot of what was typed, and
`bpm` resolved at the time, so a later change of target does not rewrite
history. The UI shows the pair — `88 BPM (66%)` — because the notation carries
intent the number loses.

**The day log** is a running clock, not a form. `New Day` appends a row stamped
with today and `FROM = now`. Each `done` sets that row's `TO = now`, fills in
speed and description, and writes `FROM = now` into the *next* row, so entries
tile the session end-to-end. `MODULE` is written only when it changes within the
block; blanks mean "same as above". Subtotals are `SUM` over the (possibly
non-contiguous) rows of each log group, placed on that group's first row; the
day total sums the subtotals.

**Constants declared and unused** in the sample: `END_OF_DAY_HOUR = 4`,
`SLOT_INCREMENT = 18`, `NO_ESTIMATE`, `TOKEN_INVALID`. The first is worth
adopting — practice past midnight belongs to the previous day. The rest are
dropped until they mean something.

**What disappears in the port.** `bassReorder` is `ORDER BY next_due`.
`updateSummaryFormulas`, `compressRowsToRanges_`, `findLastRowWithData`,
`findDayStartRow_` and every `setFormula` call are `SUM`s over a query. The
"walk upward to find the effective module" logic is a foreign key. Roughly 250
of the 413 lines of `bass.gs` are spreadsheet mechanics with no counterpart.

## Shape

```
music_tools/
    loop.py                  # moved from ./loop.py — model, parsing, CLI
    db/
        connection.py        # open, PRAGMA foreign_keys, user_version
        migrations/001_initial.sql, 002_loops.sql, …
        repository.py        # hand-written SQL, returns pydantic models
    domain/
        models.py            # Module, Exercise, PracticeDay, PracticeEntry, …
        scheduling.py        # the five algorithms, pure, injected clock + rng
        session.py           # start day, mark done, close entry, totals
    web/
        app.py               # FastAPI + uvicorn launcher
        routes/…             # practice.py, modules.py, loops.py, media.py
        templates/…          # Jinja2, HTMX fragments
        static/…             # vendored htmx.min.js, css, loop grid js
    cli.py                   # click group: practice, db, serve
tests/
docs/initial-context.md      # written in Phase 2 — AGENTS.md points at it and
                             # it does not exist yet
```

**Storage.** `~/.local/share/music-tools/practice.db`, overridable with
`MUSIC_TOOLS_DB`. Audio and marker files are *referenced by path*, never copied
into the app; uploaded marker files are written beside the audio they describe.

**Migrations** are numbered `.sql` files applied in order, gated by
`PRAGMA user_version`. No ORM, no Alembic: hand-written SQL against `sqlite3`
from the standard library, with pydantic models on the boundary. The whole
schema is eight tables by the end and the queries are all
`SELECT … ORDER BY next_due`.
Adding SQLAlchemy would be more new surface than the app it holds.

**Backups.** The spreadsheet gave version history for free and a local SQLite
file does not. `make db-dump` writes `practice.sql` (`sqlite3 .dump`, stable
line ordering) into a backup directory, so the practice history can live in a
git repo and diff row by row. Run it from the app on shutdown too.

## Schema

Sketch, not final; the migration in Phase 2 is the specification.

```sql
CREATE TABLE module (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,        -- "SLAP", "SONGS"
  slug TEXT NOT NULL UNIQUE,
  log_group TEXT NOT NULL,          -- "TECHNIQUE", "REPERTOIRE" (sheet A1)
  instrument TEXT NOT NULL DEFAULT 'bass',
  position INTEGER NOT NULL,
  archived_at TEXT
);

CREATE TABLE exercise (
  id INTEGER PRIMARY KEY,
  module_id INTEGER NOT NULL REFERENCES module(id),
  name TEXT NOT NULL,               -- "Stomp!"
  style TEXT,                       -- the row's own MODULE tag
  speed TEXT,                       -- verbatim: "80%", "66", "66/1", "123/0.5"
  target_bpm REAL,                  -- the goal tempo; null = unknown
  practiced_count INTEGER NOT NULL DEFAULT 0,
  last_practiced TEXT,              -- ISO date
  next_due TEXT,                    -- ISO date
  notes TEXT,
  recorded TEXT, last_recorded TEXT,
  extra TEXT,                       -- JSON, per-module oddities (A4)
  archived_at TEXT
);
CREATE INDEX exercise_due ON exercise(module_id, next_due);
CREATE UNIQUE INDEX exercise_name ON exercise(module_id, name)
  WHERE archived_at IS NULL;      -- was the importer's natural key

CREATE TABLE practice_day (
  id INTEGER PRIMARY KEY,
  day TEXT NOT NULL UNIQUE,         -- ISO date, 4am boundary
  notes TEXT
);

CREATE TABLE practice_entry (
  id INTEGER PRIMARY KEY,
  day_id INTEGER NOT NULL REFERENCES practice_day(id),
  exercise_id INTEGER REFERENCES exercise(id),   -- null = ad-hoc entry
  started_at TEXT NOT NULL,
  ended_at TEXT,                    -- null = the entry running right now
  speed TEXT,                       -- snapshot, verbatim
  bpm REAL,                         -- snapshot, resolved at the time
  description TEXT NOT NULL,        -- snapshot; exercises get renamed
  log_group TEXT,                   -- snapshot of module.log_group
  notes TEXT
);
CREATE INDEX entry_day ON practice_entry(day_id, started_at);
```

Durations, subtotals and day totals are computed, never stored. `description`,
`speed`, `bpm` and `log_group` are **snapshots** — the log is a record and
must not change when an exercise is renamed or moved. That is also what the
spreadsheet did, by accident of being a spreadsheet.

Media tables (`media_group` / `media_source`, then `marker_source` / `marker`,
then the segment sequences) are added by Phases 4, 6 and 7 and sketched in
their documents; the loop-editor tables are parked with `08-loop-editor.md`.
The group is there because a tune is often several files — stems split out of
one recording — which play as one thing and are marked as one thing; markers
and sequences hang off the group, never off a member.

## Phases

Each phase leaves a working app and is worth stopping at. TDD throughout
(`.claude/skills/tdd.md`): failing test, watch it fail, minimal green, refactor.
Each has its own document with the steps; this is the map, not the territory.

Phases 1–3 are done. Phases 4–7 are a direction rather than a promise — a
wishlist with an ordering: the documents say what is wanted and in what
sequence, not what is certain to be feasible. Each is firmed up into red/green
steps as its phase starts, and is expected to bend on contact with reality.

| | Phase | Document | Leaves you with |
| --- | --- | --- | --- |
| 1 | Foundations | `../archive/2026-08-15-1222-af747ab-01-foundations.md` (done) | A test suite, CI, and an importable `loop.py` |
| 2 | Domain, database, importer | `../archive/2026-08-15-1541-647ef39-02-domain.md` (done) | The sheet's brain in Python, plus a CLI and the migrated history |
| 3 | The app, and the cutover | `../archive/2026-08-16-1213-21118f2-03-web.md` (done) | The spreadsheet retired |
| 4 | Exercise media, and the log rework | `../archive/2026-08-17-1951-4f9262a-04-exercise-media.md` (done) | Start it and it is in the log, tune showing; done when done |
| 5 | Playback | `../archive/2026-10-10-2032-ed876f9-05-playback.md` (done) | The tune plays in the page: waveform, playhead, speed, pitch — then 3–8 stems from one transport, with a mixer |
| 6 | Markers | `06-markers.md` | Markers placed, edited, guessed, exported — no Transcribe! |
| 7 | Segments | `../archive/2026-12-27-0237-ff506ae-07-segments.md` (superseded by 11) | `loop.py`'s output built by pointing, no YAML in sight |
| 8 | Loop editor | `../archive/2026-12-27-0237-ff506ae-08-loop-editor.md` (superseded by 11) | The YAML grid editor, if it is ever missed |
| 11 | Loop scripts | `11-loop-script.md` | Loops written as short scripts over markers and tracks; the `loop` CLI retired |

**Phase 1 — Foundations.** `loop.py` is a PEP 723 single-file script, so nothing
can import `Score` or `parse_markers` from it, and there is no suite at all.
Move it into the package, add `pytest`/`ruff`/`ty`, a `poe` task set and a
workflow — AGENTS.md already assumes both `task` and CI exist. Then pin the
marker, pattern and drill behaviour with characterisation tests, so the later
refactors have something to break loudly.

**Phase 2 — Domain, database, importer.** The schema above, the tempo grammar,
the five scheduling algorithms, marking done as one transaction, the day totals,
and the importer that carries the sheet's history over. A thin click CLI comes
with it — the domain proved before any HTML, and still useful after. The
spreadsheet is technically redundant at the end of this phase; Phase 3 only
makes it pleasant.

**Phase 3 — The app, and the cutover.** FastAPI + Jinja2 + HTMX over the same
functions: today's log with live totals, a page per module ordered by due date,
one click to mark done. Then the cutover — the history imported for real and
the sheet retired, in one move rather than the fortnight of parallel running
the plan allowed for.

**Phase 4 — Exercise media, and the log rework.** An exercise carries the
material it is practised from: a local audio or video file, a YouTube URL, a
MuseScore file, plain text — or a combination, since a tune can be audio
downloaded from YouTube plus a score kept in a separate file beside it. Audio
files also group: 3–8 of them can be one tune's stems, which Phase 5b plays
as one thing, so the grouping and the per-track mix state are stored here
where nothing yet depends on them. And
the log stops being a clock: **start** creates the entry, visible in the day
log immediately with the exercise's media drawn on it, and **done** closes it
and moves the schedule on. The tiling FROM/TO machinery — `restart_clock`,
`stop_clock`, entries opening on the previous one's close — goes; it made
sense against a spreadsheet, and here it is ceremony.

**Phase 5 — Playback.** The attached file plays in the page: waveform with a
moving playhead, plain transport, audio only even when the file is a video.
Slow-down and speed-up wired to the exercise's tempo dialect, and pitch
shift — the two Transcribe! habits worth keeping. Then 5b: 3–8 tracks at
once, one transport, a mixer strip, every track sample-locked. That second
half is a Web Audio player rather than an `<audio>` element, because separate
media elements drift against each other, and it moves the speed control from
`playbackRate` to a server-side render — the two costs the phase document
argues out. It also settles Phase 4's schema, which is why the grouping lands
there and not here.

**Phase 6 — Markers.** Place and edit markers on that waveform, let the app
guess a first draft where the audio cooperates (beats and bars, feasibility
permitting), and export exactly Transcribe!'s `.txt` so nothing is locked in.
Import stays forever, for the tunes already marked.

**Phase 7 — Segments** *(superseded by Phase 11, archived)*. What `loop.py` does, done by pointing: pick marked
spans, sequence them with repeats and silences, render server-side through
the same engine the CLI uses, and export the file. The YAML stays a CLI
format; the browser never shows it.

**Phase 8 — the loop editor** *(superseded by Phase 11, archived)*. The grid-and-YAML editor that used to
be this plan's Phase 4. The CLI covers hand-written configs and Phase 7
rebuilds the useful output in the page, so the editor waits at the back of
the queue until it is missed — which it may never be.

**Phase 11 — Loop scripts.** Loops written in a small parsed language against
the group's markers and up to four tracks — passages, repeats, per-track level,
mute and solo per pass, loop variables — instead of named drills or YAML. It
replaces Phase 7's segment tables and UI (its render-through-the-cache half
stays), supersedes Phase 8, adds track offsets and two marker kinds (phrase,
off beat) with seeded generation, and ends with the `loop` CLI running scripts
and its YAML retired. Steps 1 and 3–7 are done: scripts run on the page and
from `practice loop`, and `uv run loop` only points there.

## Out of scope

Recorded so they do not creep in:

- **`rearrange` and its nested step DSL** (`music_tools/main.py`,
  `music_tools/configs/`). Unifying it with `loop.py` is wanted eventually and
  is not this plan.
- **Merging `Score` with `markers.MarkerFile`**, and the third copy of
  `parse_timestamp` in `main.py`. They answer different questions; consolidating
  belongs to the unify step.
- **Any JavaScript framework**, multi-user, remote hosting, mobile, and
  instruments other than bass beyond the `instrument` column existing.
