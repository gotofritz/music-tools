# Initial context

Architecture, boundaries and constraints. Read this before changing anything;
update it in the same PR as any change to the architecture, the boundaries or
the core patterns (`AGENTS.md`).

Describing the repo as it stands at the end of Phase 5 of
`docs/plans/00-practice-app.md` plus Phase 10 (`docs/plans/10-today-panel.md`),
not as that plan leaves it.

## What this repo is

A single musician's bass practice tooling, for one person on one machine.
Three things live here, and the plan in `docs/plans/` is about making them one
thing:

- **`practice`** — the practice tracker: modules, exercises, spaced repetition
  and a day log, over SQLite. It replaced a Google Sheets app; the history was
  imported, and the sheet's sample, its Apps Script and the one-off importer
  that read them have all been removed — this database is the only record now.
  It has two front ends over one domain: a click CLI, and a local browser app
  (`practice serve`).
- **`loop`** — the audio half. It takes a snippet of audio, a marker file
  exported from Transcribe!, and a YAML config, and builds a rhythm-training
  file in which chosen bars, beats or marked spans are replaced by silence of
  the same length.
- **`rearrange`** — an older, larger generator driven by a nested step DSL. It
  works and it is not being developed. Unifying it with `loop` is wanted
  eventually and is explicitly out of scope for the current plan.

The point of the plan is that the exercise being practised *is* the tune the
loop is built from: due → start → play → done. Phase 4 attached the tune's
media to the exercise and made **start** the thing that opens a log entry, so
the material is in front of the player at the moment it is wanted. What is
still two tools is the audio work: `loop` builds its output from a marker file
and a YAML config, not from what the browser has open.

## Layout

```
music_tools/
    cli.py               practice: the click group, and the only clock and rng
    db/
        connection.py    open_db, the pragmas, the transaction helper
        migrate.py       user_version-gated runner
        migrations/      numbered .sql, applied in order
        repository.py    hand-written SQL in, pydantic models out
    domain/
        models.py        Module, Exercise, PracticeDay, PracticeEntry, ...
        tempo.py         the speed grammar
        scheduling.py    the five algorithms, pure
        catalogue.py     modules and their rows: CRUD, moving, and what may
                         be deleted
        media.py         attachments: kinds, the roots guard, track sets
        render.py        the render cache and the ffmpeg work behind it:
                         extraction, pitch shift, keyed by content
        waveform.py      peaks as min/max pairs, cached through render.py
        session.py       start an exercise, finish it, discard it, day totals
    web/
        app.py           create_app(db_path), and the `practice serve` launcher
        deps.py          per-request connection, clock, rng, and the templates
        views.py         what each page reads, gathered off the routes
        routes/          practice.py (the day), modules.py (the catalogue),
                         media.py (attachments, and serving a file)
        templates/       base, today, module, and one fragment per swappable thing
                         (_now_playing, _picker, _picker_list, _day_block, ...)
        static/          htmx.min.js (vendored via pnpm, 2.0.4), app.css,
                         transport.js (the Web Audio transport, no DOM in it),
                         mixer.js (the player: lanes, strip, controls)
    loop.py              the loop tool: model, parsing, rendering, CLI
    main.py              rearrange: the CLI and the step interpreter
    config.py            rearrange: pydantic config models
    generator.py         rearrange: output assembly
    markers.py           rearrange: its own marker reader
    configs/             rearrange: worked example configs
tests/
    conftest.py          marker fixtures, the db fixture, the seeded rngs
    fixtures/*.txt       hand-written marker exports
    test_migrations.py test_tempo.py test_scheduling.py
    test_catalogue.py  test_session.py  test_cli.py  test_media.py
    test_score.py      test_patterns.py test_drills.py  test_web.py
docs/
    initial-context.md   this file
    user-guide.md        for the player, not the programmer
    plans/               the active plan, one document per phase
    archive/             completed plans
    raw/                 the spreadsheet being replaced, and its scripts
config/, tunes/          hand-kept example inputs and shell wrappers
```

## Vocabulary

The sheet used one word for three things, so, once and for all:

- A **module** is a practice area — one sheet: `SLAP`, `SONGS`, `TECHNIQUE`. It
  is the fundamental abstraction: a queue of its own, scheduled within itself,
  asked for a module at a time. `ROTATE` and `HOLD` scan one module's due dates
  and no other's, `next` prints a block per module, and archiving one takes its
  whole queue out of circulation. Nothing crosses modules except the day log,
  which adds their time up by log group.
- A **log group** is the coarser bucket the day log subtotals by — `TECHNIQUE`,
  `REPERTOIRE`. The Apps Script read it from cell `A1` of the module's sheet;
  here it is a column on `module`, set when the module is made.
- A **style** is the per-row tag in the sheet's own `MODULE` column — `NEOSOUL`,
  `RNB`, `DANCE`. No code reads it; it is a label.
- An **exercise** is a row of a module. An **entry** is a line of the day log.
- A **practice day** runs to 4am, not midnight (`END_OF_DAY_HOUR`).
- A **media source** is one thing an exercise is practised from: a file, a
  YouTube URL, a MuseScore file, or text. A **media group** is several audio
  files that are one thing to play — a **track set**: stems, or a backing track
  beside a click. A **card** is how one of those reads on the page, and a set of
  one is still a card.

## How `practice` is put together

```
CLI  ─── now, random.Random ───▶  domain/session   ──▶  db/repository ──▶ SQLite
                                    │      ▲                (SQL, pydantic)
                        domain/tempo│      │domain/scheduling
                          (pure)    ▼      │      (pure)
                                 Tempo   next_due
```

Three rules hold the shape:

- **`domain/tempo.py` and `domain/scheduling.py` are pure.** No I/O, no clock,
  no global `random`. They take what they need and return a value.
- **`domain/session.py`, `domain/catalogue.py` and `domain/media.py` are where
  writes are composed.** They open one transaction per operation and call the
  repository inside it. `session.py` is a practice session — start, done,
  discard, the totals. `catalogue.py` is the shape of the catalogue itself —
  modules, their rows, and what may be renamed, moved, archived or deleted.
  `media.py` is the material hanging off a row — which kind carries which
  column, where a path may point, and what makes several files one set.
- **`db/repository.py` never opens a transaction** and never makes a decision.
  SQL in, models out. Refusing to delete a row with history is a decision, which
  is why that lives in `catalogue.py` and not next to the `DELETE`.

**The clock and the rng are injected everywhere.** Any function that would
otherwise call `datetime.now()` takes `now` as an argument, and anything random
takes a `random.Random`. Exactly two modules construct either — `cli.py` for
the terminal and `web/deps.py` for the browser, one front end each — so tests
assert exact dates without `freezegun` and without monkeypatching `random`.

**Both front ends let a test pin that one construction**, which is what makes
the suites deterministic rather than merely correct at the hour they run. The
browser app overrides `get_now` and `get_rng` through
`app.dependency_overrides`. The CLI takes a hidden `--now`: `ctx.obj` is an
`Env(db_path, now)`, `_now(ctx)` is the single read, and `Env.clock()` falls
back to the real clock when the flag is absent — the same trick `--db` plays
for storage. Without it `test_cli.py` compared the day log against
`date.today()`, which is not the practice day between midnight and 4am, so the
suite passed for twenty hours a day and failed for four. CI runs in UTC and
nothing ever merged in that window, so it went unnoticed. **No test may read
the wall clock**; the suite is pinned to `NOW = 2026-07-05 22:27` and passes at
any hour, in any timezone.

### The tempo grammar

The speed column is a small language, and different tools speak different
dialects of it — Transcribe! in percentages, metronomes in BPM. `parse_tempo`
resolves both against the exercise's `target_bpm`:

| Written | Means | BPM |
| --- | --- | --- |
| `123` | 123 BPM | 123 |
| `123/1` | the same, spelled out | 123 |
| `123/2` | 123 a minute, one every 2nd beat | 246 |
| `123/0.5` | 123 a minute, one every half beat | 61.5 |
| `66%` | 66% of the target | 88 at a target of 133 |

`ratio = bpm / target_bpm`, capped at 1.0, is what the scheduler reads: it is
what makes the two dialects comparable. Parsing is **total** — the column has
years of free text in it, so anything unreadable (and any percentage with no
target to resolve against) comes back as unknown, is kept verbatim, and simply
does not scale the schedule.

### Scheduling

`INTERVALS = (1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 104, 108, 112, 120)`, read
at the **post-increment** count, ±5% jitter, `SHORT` and `LONG` scaling the
whole table by 0.5 and 1.5 with `ceil`. `ROTATE` and `HOLD` ignore the table and
move the exercise to one end of the module's queue; `ROTATE`'s scan of the
module's due dates includes the exercise itself and `HOLD`'s excludes it,
because the sheet's two scans disagreed on exactly that.

Two things are deliberately not the sheet, and both are pinned by tests:

- **Tempo scaling is inverted from the sheet, and the floor moved with it.**
  `bass.gs` multiplied by `100/percent`, so a tune under tempo came back
  *later*. Here the interval is multiplied by the ratio, and the `max(1, …)`
  floor is applied **after** the scaling, so nothing can schedule below a day.
- **Rounding is half-up** (`math.floor(x + 0.5)`), because Apps Script's
  `Math.round` is and Python's `round` is banker's.

### The day log

The log used to be a clock. `mark_done` was `doneExercise_` — count +1,
`last_practiced`, `next_due`, close the running entry and open the next one at
the same instant — so entries tiled the session end to end, and `restart_clock`
and `stop_clock` existed to keep that tiling honest across a break. Phase 4
replaced all of it with three operations:

- **`start_exercise`** opens an entry, snapshotting `description`, `speed`,
  `bpm` and `log_group` *at the start* rather than at the close, because that is
  when the line becomes visible. It opens the day if there is not one, and does
  not touch *this* exercise's schedule — but the entry it closes is scheduled
  on the normal interval (below), which is why it takes an rng. Starting the
  exercise that is **already running** is a no-op: the line keeps the time it
  really began at.
- **`finish_entry`** stamps `ended_at` and moves the schedule: count +1,
  `last_practiced`, `next_due`, in one transaction. The snapshot the start took
  is left alone; only a note may be written now.
- **`stop_exercise`** is `finish_entry` addressed to an exercise instead of to a
  line of the log: it finishes the running entry when that entry is this
  exercise's, and returns `None` — writing nothing — when something else is
  running. Every row on a module page carries a stop button, so a stop aimed
  anywhere else is a click on the wrong row rather than an error. With
  **nothing** running it is the start that was never clicked, and the line is
  written backwards: `_backfill` opens it a microsecond after the day's last
  line closed, snapshots it as a start would, and closes it at `now` through
  the same `_finish`. That is the one place a line is written for time that was
  not attributed as it happened — the stretch since the last close is bounded
  by two clicks of the player's own, so it is honest — and it stops there: with
  no line to follow on from, or with the last one ending at `now` or later,
  nothing is written and no day is opened.
- **`discard_entry`** deletes a running entry — the false start.

`start_ad_hoc` is `start_exercise` with a typed description instead of an
exercise to snapshot, for practice the catalogue does not know about; there is
nothing to schedule when it finishes.

Two rules hold the shape. **One entry runs at a time**: `_close_running` closes
whatever was running as the next thing starts, at that instant, because it was
attributed when it was started — and says `done` for it on `Algorithm.NORMAL`,
through the same `_finish` body `finish_entry` uses. That is the sheet's chained
log, brought back: the player has gone on to the next exercise, so nothing else
would ever move the schedule of the one they left. A different algorithm is
what a deliberate `finish_entry` is for, and a line that should not be
scheduled at all is `discard_entry`.
And **time nobody attributed is not practice time**: the gaps between entries
are gaps, nothing re-tiles, a discarded entry leaves nothing behind, and an
entry left running from an earlier day is **discarded** rather than closed at an
invented time — it is the dangling `FROM` the sheet left behind.

`start_day` survives as "open today's block", with no entry and no clock:
starting an exercise opens the day anyway, so it is only for a day that wants
notes on it before anything is played.

### Moving a row between modules

`catalogue.move_exercises` writes `exercise.module_id` and nothing else, so the
row keeps its id and its schedule, its media and every day-log entry pointing
at it come with it. There is no migration behind the feature: `module_id` was
always a column.

- **Names stay unique within a module.** Arriving by a move is the third way to
  collide, after `add_exercise` and a rename, and it is refused the same way.
  An *archived* row of that name in the target does not block the move —
  `find_exercises` is live-only, and `restore_exercise` owns the other side of
  that trade.
- **A bulk move is all-or-nothing.** The clash check runs over every row before
  any of them is written, inside one transaction: half a move cannot be read
  off the page it leaves behind.
- **The log does not follow.** An entry snapshots its `log_group` when it is
  started, so finished days read as they always did and only what is practised
  from now on subtotals into the new module's group.

The page is a tick box per row and one bar under the table
(`POST /modules/{slug}/move`). The boxes sit in the rows but belong to the bar's
form, tied to it by `form="move"`, because a form cannot wrap rows that already
carry forms — the browser and HTMX both read the attribute, so it degrades with
the JavaScript off like everything else. The answer is the queue the rows left
rather than a row — `_queue.html`, the same tbody that a start or a stop swaps,
because a move takes rows off the page and there is no single row to hand back.
The terminal says the same thing as `practice move EXERCISE... --to MODULE`.

### Archiving and deleting

`archived_at` on both `module` and `exercise` is the normal way things leave:
reversible, and the day log stays intelligible. `exercises_due` excludes
archived rows *and* the rows of archived modules, so archiving a module retires
its queue in one move.

Hard deletes are for mistakes and stop at history: `catalogue.delete_exercise`
refuses once any entry points at the row, and `delete_module` refuses unless it
is empty or `force`d, and refuses either way once any of its rows has been
practised. The rule is that the day log is a record — the catalogue may not
punch holes in it.

The log is written as practice happens, and it can be corrected afterwards:
`amend_entry` rewrites the fields it is passed on one finished entry. The
limits on it are practical, not solemn — this is one player's practice log,
and a wrong correction costs a wrong number about a tune:

- **An entry keeps the day it happened on.** Moving one between days would
  change two days' totals from one edit, which is more surprise than the edit
  is worth. Only the time of day is editable, and a typed time is read within
  the entry's practice day: before 4am is past midnight, on the next date. So
  an entry that crossed midnight keeps both its dates, and an end moved back
  from 00:05 to 23:58 lands on the same evening, not the next one.
- **The running entry is refused** (`EntryRunning`). That one is what is being
  practised; `finish_entry` and `discard_entry` write it, and a hand-edit would
  put the two out of step. A finished line refuses the opposite way
  (`EntryClosed`): there is nothing left to close or discard.
- **Nothing re-tiles.** Shortening an entry leaves a gap, and a gap is time
  that is not in the total — the same rule as everywhere else here.
- **A line can be removed** (`delete_entry`), for the block that should never
  have been written down — a session logged twice, or against the wrong thing
  entirely. Correcting it is the usual move; removing it is for when there is
  nothing to correct. The day itself stays, empty totals and all.

**Editing is in place, a cell at a time.** Every finished line is a row of
cells (`_cells.html`) that are plain text until clicked or tabbed to: the
server renders the real input inside an inert `<template>` beside the text and
`static/app.js` swaps the two, so the markup, `hx-patch` and ids are the
server's. Each box is its own `hx-patch` on `change` — the browser's
"committed", which fires on blur and on Enter and not on a keystroke — and one
left unchanged goes back to text, so there is no edit mode, no save button and no `/days/{day}/edit`. Only the changed
field is sent; `PATCH /entries/{id}` reads the raw form, because a declared
`Form` field cannot tell an emptied box (clear it) from one that was not sent
(leave it). An emptied description is the exception and changes nothing: a line
cannot go nameless. The response redraws the whole day, and every box carries a
stable id, and after a redraw `app.js` reopens the box that had the cursor, so
Tab goes on to the next cell; `static/app.js` makes Esc restore a cell. The same pattern covers the
exercise row (its form listens to `change, submit`) and the media rows and set
labels. The cost is that editing needs JavaScript; reading and the buttons do
not. Removal is `DELETE /entries/{id}`, with `POST /entries/{id}/delete` as the
same handler for a form, and `hx-confirm` in front of it.

`description`, `speed`, `bpm` and `log_group` on an entry are **snapshots**: the
log is a record and must not change when an exercise is renamed, retuned or
moved. Durations, subtotals and day totals are **computed, never stored** —
which is what `updateSummaryFormulas` and `compressRowsToRanges_` were doing by
hand, and what a `GROUP BY` does. Time not yet attributed to a log group (the
entry running right now) counts towards the day total but has no subtotal.

### Media on an exercise

`media_group` and `media_source` (migration `002_media.sql`), and
`domain/media.py` over them. Four decisions are load-bearing:

- **Media is rows; files stay on disk.** A `media_source` per attachment,
  `kind` (`file` | `youtube` | `score` | `text`) saying which of `path`,
  `url` and `body` means anything. Nothing is copied.
- **Every path in is confined to configured roots.** `MUSIC_TOOLS_MEDIA_ROOTS`
  (`:`-separated), defaulting to the home directory plus the app data
  directory — the player's files, not the machine's, since a narrower default
  turned out to be a guess about how one person files their music and refused
  a real tune for it. A path is resolved before it is compared, so `..` and a
  symlink out of a root are refused rather than followed, and a relative path is
  refused outright. The check runs again when a file is *served*, because the
  roots can be narrowed after a row was written and a stored path is not a
  promise.
- **A module row carries its attachments.** Under the row's name, a framed
  list, one line per source (`_row_media.html`, fed by `views.row_media`):
  edit, remove, kind, label. Adding and editing are one small `<dialog>` of
  two boxes (`_media_form.html`; `data-opens` in `app.js`), a value and a
  label. The add posts `value` with no `kind`, and `media.classify` works the
  kind out from what was typed (a link, a path — `.pdf`/`.mscz` a score — or a
  note). The edit is `POST /media/{id}/edit` — its own route because the mix
  form reads an absent `muted` as unmuted — and runs `media.replace` (same
  rules as an attach; label, mix and place kept) only when the value changed,
  before the label is written. A write aimed at `HX-Target: row-media-N`
  answers with that block; a refusal goes to `#problem` as everywhere, and
  `app.js` copies it into the open dialog. There is no media page any more.
- **Every audio file is in a group, and most groups have one member.** A single
  attached file gets a group made for it, so a set of one and a set of stems are
  one shape downstream: Phase 5b plays a set, Phase 6 hangs markers off the
  group. Adding a file to an existing group is the only way to make a track set.
  Only `kind = 'file'` may carry a `group_id` — an embed cannot be sample-locked
  to anything, and text has no timeline.
- **A file is attached to an exercise once.** The resolved path is compared, so
  a quoted or dotted spelling of the same file is the same file; `DuplicateMedia`
  is a 409. Another exercise may use the same file, and removing it frees it.
- **Members of a set must agree, and there are at most eight**
  (`DURATION_TOLERANCE`, `MAX_TRACKS`). Both are checked on attach, where the
  message can name the file that disagrees, rather than in the browser where it
  is a stall or a crash. The length comes from pydub, so a file it cannot decode
  cannot join a set; a lone attachment is never probed, and an `.mp4` therefore
  attaches without ffmpeg being asked anything.

The mix state (`gain`, `pan`, `muted`) lives on the member because that is what
Phase 5b reads. Solo is not stored: it is a view over the mute state, and which
track is soloed does not deserve to outlive the page. Ordering is two sequences
in one namespace — a card's place in the exercise is its group's `position`, or
its own when it has no group, and a member's `position` is its place in the set.

### Playback (Phase 5)

An audio or video file plays in the page, and a track set plays as one tune:
a lane per track with its waveform, a shared playhead and time axis, click to
seek, drag to loop a span, a speed slider, a semitone control, and for a set a
mixer strip — name, M, S and gain in a column left of each lane, the waves
stacked with nothing between them. A
`pan` column exists from Phase 4 but nothing plays or edits it: the player
did not want one. One engine for both: a lone
file is a set of one without the strip. `static/transport.js` is the audio and
has no DOM in it; `static/mixer.js` is the page around it. A1 still holds — no
framework, no Node. Five decisions are load-bearing:

- **The browser plays a URL, the server prepares it.** `GET /media/{id}/audio`
  returns the file's audio: a plain file untouched, and through the render
  cache a video extracted to wav, `?speed=` (0.5–1.0) slowed down at the same
  pitch, `?semitones=N` (±12) transposed and `?mono=1` downmixed to mono at
  22.05 kHz — speed, pitch and downmix in one ffmpeg pass. `GET
  /media/{id}/peaks` returns the waveform as `buckets` min/max pairs plus the
  duration. Both go through the same roots guard as `/file`, re-checked on
  every request; a file that has gone, or one ffmpeg cannot read, is a 409
  naming it. Ranges (206, 416) come from `FileResponse`.
- **The render cache is disposable.** `domain/render.py` keys every derived file
  by a hash of the source's *content* and the render's parameters, under
  `<db dir>/cache`. Writes go to a partial file renamed into place, a deleted
  entry is simply rendered again, and `evict` drops least-recently-used files
  without consulting the database, which holds no reference to any of them.
  `rubberband` where the ffmpeg build has it, `asetrate`/`aresample` and a
  chain of `atempo` where not.
- **One clock: Web Audio, not `<audio>` elements.** Separate media elements each
  run their own clock and drift apart audibly. The transport decodes every
  track into an `AudioBuffer`, and starts one `AudioBufferSourceNode` per track
  with the same `start(when, offset)` on one `AudioContext`; seek stops them all
  and starts them again, loop is the same `loopStart`/`loopEnd` on all of them.
  The playhead is read off the context clock. A track that plays to its end
  reports how far it was from the clock (the drift check the plan asks for).
- **Speed is a render, and it is the exercise's speed.** Web Audio has no
  `preservesPitch`, so moving the slider fetches every track again at the new
  speed and swaps the buffers in at the same place in the tune; the page keeps
  time in the original file's seconds. Attaching a file renders its set at
  60–90% and the exercise's own speed behind the answer (FastAPI background
  task; `create_app(prerender=True)`, which `serve` sets and tests leave off),
  so the common moves are cache hits. The slider is bound to the row's ratio
  and `POST /exercises/{id}/speed` writes it back through `tempo.write_ratio`,
  in the dialect the row already uses: `66%` stays a percentage, `88` stays a
  BPM, a `/divisor` is carried over, and free text becomes a percentage. No
  `target_bpm` means no ratio: the slider sits at 1.0, disabled. The log
  entry's own `speed` is a snapshot and does not follow the slider.
- **Decoded audio is the budget.** A set is fetched mono at 22.05 kHz and
  decoded through an `OfflineAudioContext` at that rate (an `AudioContext`
  would decode at the device's); a lone file keeps its stereo. The eight-track
  cap is `media.MAX_TRACKS`, enforced on attach. Gain and mute are the
  member's own columns, written through `PATCH /media/{id}` — the same handler
  as the attachment list, which follows the strip and which the strip follows;
  solo is a view and is not stored. A card swapped off the page closes its
  context.
- **A track can be shifted, and the lock still holds.** `offset_ms` on the
  member (migration 006, ±`media.MAX_OFFSET_MS`) is the strip's **shift**,
  saved through the same `PATCH /media/{id}`; the attachment list leaves it
  alone. Positive is later. The transport starts a shifted source against the
  same `when` at `offset - shift` into its own file, or late by the
  difference when that is negative, so it is a fixed offset between sources
  on the one clock. The tune's length is where the last track ends, shift
  included, and the lane's wave is drawn where it plays. It is a property of
  the recording, which is why it lives on the member and not on a loop
  (`docs/plans/11-loop-script.md`).
- **The JS has no suite.** There is no Node toolchain to run one; the Python
  side (routes, cache, renders, tempo write-back, markup) is tested and the
  player is checked by hand against the list in the plan.

### Storage

`~/.local/share/music-tools/practice.db`, overridable with `MUSIC_TOOLS_DB` or
`--db`. Audio and marker files are *referenced by path*, never copied.

No ORM and no Alembic: `sqlite3` from the standard library, hand-written SQL,
numbered `.sql` migrations gated by `PRAGMA user_version` and applied in their
own transaction. `open_db` sets `foreign_keys = ON` (off by default in SQLite,
which would silently void every `REFERENCES`) and `journal_mode = WAL`. A
database stamped newer than the code is refused rather than touched.
`open_db(..., check_same_thread=False)` is for the web app alone: its handlers
run on a thread pool, and a connection opened and closed inside one request is
not shared with anything, which is what the check exists to catch.

Six tables — `module`, `exercise`, `practice_day`, `practice_entry`, and
`media_group` / `media_source`, the last two cascading on the exercise they
hang off, which is what the `foreign_keys` pragma is there for. The
schema sketch in `00-practice-app.md` also gave `module` an `instrument`
column, against a second instrument turning up one day; it is not here. One
player, one instrument, and nothing would ever have read it. Two natural keys
outlive the importer that needed them: `(module, name)` for exercises, enforced
by a partial unique index, and `(day, started_at)` for entries, which is a
lookup rather than a constraint because two exercises marked done in the same
second share an instant.

`practice db dump` (and `make db-dump`) writes `backups/practice.sql` through
`sqlite3.iterdump`, so no `sqlite3` binary is needed and the practice history
can live in a git repository and diff row by row. The spreadsheet gave version history
for free and a local file does not.

## How the browser app is put together

`practice serve` is the second front end over the same domain. It is FastAPI +
Jinja2 + HTMX, server-rendered, with no Node and no JavaScript framework
(assumption A1 of `00-practice-app.md`).

```
browser ──form/hx-post──▶ routes/ ──▶ domain/session, catalogue, media ──▶ SQLite
                             │                    ▲
                          views.py ───────────────┘   (what a page reads)
                             ▼
                       Jinja2 fragments ── hx-swap-oob ──▶ log, totals, the card
```

- **`app.py` is a factory.** `create_app(db_path)` takes a path, migrates it
  once, mounts `static/` and includes the three routers. Tests get their own
  database without touching `MUSIC_TOOLS_DB`, and two apps in one process
  cannot share one. `serve` binds `127.0.0.1` and opens a browser.
- **`deps.py` is the wiring**: a connection per request, `get_now`, `get_rng`,
  and the Jinja environment. The clock and the rng are dependencies for the
  same reason the CLI passes them down — a test overrides them with
  `app.dependency_overrides` and asserts exact dates.
- **`views.py` is what a page reads.** A route writes, then re-reads through
  the same context builder that rendered the page, so a fragment and the page
  it is swapped into cannot disagree.
- **`routes/` is thin.** Every handler is a domain call and a render. Domain
  refusals map to status codes there and only there: `UnknownExercise` and
  `NotFound` are 404, `InUse`, `EntryClosed`, `SetTooBig` and `MembersDisagree`
  are 409, and a path that is outside the roots, missing or malformed is 400 —
  it is something the player typed and can retype. Serving a file whose stored
  path now falls outside the roots is 403.

Three rules hold this shape, and the tests in `tests/test_web.py` enforce them:

- **Fragments, not JSON.** `POST /exercises/{id}/start`,
  `POST /exercises/{id}/stop` and `POST /entries/{id}/done` change two or three
  things at once, so whichever
  piece was clicked answers and the rest ride along out of band
  (`hx-swap-oob`). Which one that is comes off the referer: a click on a module
  page is targeting that module's whole queue (`_queue.html`), a click on the
  today page is targeting the log. The queue rather than the one row, because
  these three writes move due dates and the queue is ordered by them — swapping
  the row alone left it where the page had drawn it until a reload. The same id
  must not appear twice in one response, or the swaps fight.
- **Every action is a real form.** HTML forms send only GET and POST, so the
  inline edit is registered for both `PATCH` and `POST`, and a request without
  the `HX-Request` header gets a 303 back to the page it came from instead of a
  fragment. A broken `htmx.min.js` costs page reloads, not the app.
- **A form never spans table cells.** The parser closes it at the first
  `</td>`, and every box after that belongs to no form at all. The exercise row
  keeps its `<form>` inside one cell with its boxes. The log's row has no form
  for its cells at all: each cell is its own `hx-patch` input, which sends only
  itself, so nothing needs to be gathered across columns.
- **A refusal is a message on the page.** The domain writes a sentence, the
  route turns it into a status code, and `create_app`'s handler renders that
  sentence: HTMX gets it retargeted to the `#problem` slot `base.html` carries
  — the list the write was aimed at is left alone — and a browser with no
  JavaScript gets the same message as a page. The page's `htmx-config` meta is
  what makes it arrive at all: HTMX drops a 4xx body by default, which is why
  a mistyped path used to be a click that did nothing and said nothing.
- **Nothing is fetched over the network.** `htmx.min.js` is vendored in
  `static/`; there is no CDN link and no build step. Leaving Sheets was about
  practising with the network off.

**History is paginated by date, not by offset.** `GET /days?before=<iso>`
reads the twenty finished days before that date, and the button asks for the
oldest day it just drew — no counting, no `OFFSET`, and a page that cannot
shift under an insert. One row past the page is read and thrown away, which is
how the button knows whether to draw itself. The same URL is the link's `href`
and HTMX's `hx-get`: with JavaScript the next page swaps in over the button,
without it the link opens a page of history that carries its own button.

Two behaviours are the web layer's own, both because of what the domain
already does: a row added from the page is due **today** (`exercises_due` drops
undated rows, so an undated one would never reach the list it was typed into),
and a speed typed into the row resolves live through
`GET /exercises/{id}/tempo`, which answers a quiet `?` rather than an error
because it is reading a keystroke, not a submission.

**Today is where a session is run** (Phase 10). Everything below lives on `/`;
the module pages are where the catalogue is *configured*, and keep start and
stop because they are still useful.

- **START opens an unassigned line.** It posts `POST /entries`: an untitled
  `Practice` line from now (`start_ad_hoc`), which a row's stop then claims
  (`stop_exercise`), keeping its start. That is how the player works — START,
  off to a module tab, stop on the row — and a START that only revealed the
  picker logged nothing when they did. The picker (`GET /picker`) is drawn
  under that line (`today_context` adds it while the running line has no
  exercise), and after a stop or discard: one button per live module, in tab
  order. `GET /picker/{slug}` is the same block with that module's live rows,
  read-only, under the buttons; a row posts the ordinary
  `/exercises/{id}/start`, and `start_exercise` claims a running `Practice`
  line with no exercise rather than closing it, so the time since START is the
  row's. A line given its own name (`start --ad-hoc warm-up`) is closed as
  before.
- **Any stop is a start for the next one.** The running card carries the five
  stop buttons, each posting its `algorithm` to `/entries/{id}/done`; stop,
  done and discard answer from the today page with the log redrawn and the
  picker open (`picker_open`). A start answers with the running state and no
  picker. From a module page the same writes still answer with the queue.
- **The running card is the tab row plus its media.** The exercise's cells are
  the same macros as the row (`_exercise_cells.html`), aimed at `#now-exercise`;
  `PATCH /exercises/{id}` reads `HX-Target` and answers with that block alone,
  so a text edit never rebuilds the player. The player lives in
  `#media-players`, and the media list and the add dialog are embedded
  as `#now-media-list`; a media write aimed at it (`HX-Target`) answers with the
  list, plus `#media-players` out of band only when the source set changed
  (attach, remove, move) — a label or gain leaves the audio playing. The media
  page keeps `#media-list` and is unchanged. Known gap: a typed speed does not
  move the player's slider until the card is next drawn.
- **END ends the day, START reopens it.** `practice_day.ended_at` (migration
  004) is a stamp, not a deletion: `session.end_day` sets it (refused with a line
  running; a day with nothing in it has nothing to end) and `_start_day` — so any
  start, from either front end — clears it. An ended day is the first of Earlier
  and today's log and totals render blank; `POST /day/end`, and `POST /entries`
  on an ended day, redraw the log and swap `#history` out of band, which is the only time that
  list is redrawn, since doing it on every start would close the days the
  player has opened.
- **Earlier days are `<details>`**, collapsed on every load; today's log is
  never collapsible. A day shown on its own, or redrawn after an edit, is
  open. `app.js` owns the collapse-all / expand-all button and applies its mode
  to days that arrive by load more.

**The running entry is a card**, at the top of the day log: what is being
practised, since when, its media, and the buttons that end it. `chrome`
reads the running entry, its exercise and that exercise's cards, so every page
can draw it. A module row carries **start** and **stop** at all times — the
buttons do not move about as rows change state, and the server decides what a
click means (`start_exercise` and `stop_exercise` above) — plus **discard**
while it is the one running. A file card is the player above; with the
JavaScript off it is a bare `<audio>` per track, stacked and unsynchronised.
The rest is minimal by design — the YouTube embed with the
plain link behind it (the one thing in the app that reaches the network, and
what it degrades to with the network off), a link for a score, text as text.

## How `loop` is put together

One module, four stages, each a plain function or method:

```
marker .txt  ──parse_markers──▶  [(seconds, kind, label)]
                                       │
                                  Score.build
                                       ▼
                                     Score  ──parse_pattern──▶ [(start, end, silent)]
                                       ▲                              │
                             YAML config ──read_pattern──┘             ▼
                                                              pydub renders and exports
```

- **`parse_markers`** is text in, tuples out. It knows about Transcribe!'s two
  line shapes — `Marker (kind): "label"` and a `Textblock (colour):` followed by
  its lines — and nothing else.
- **`Score.build`** turns those tuples into `Bar`s holding `Beat`s. It is where
  every timing decision lives, and the invariants below are its doing.
- **`Score`** is the whole addressing surface: `address` resolves one name,
  `resolve` a `FROM-TO` pair, `span` a token including its trailing `x`, and
  `parse_pattern` a whole pattern. Everything downstream works in seconds.
- **`main`** is a click command that reads the config, expands drills, builds
  the score, resolves each section to spans, and concatenates audio with pydub.

`expand_drill` sits to one side: it rewrites one drill section into the many
plain sections it stands for, purely textually. It needs no score and no audio,
which is what makes `--expand` work on a config whose snippet is not to hand.

### Invariants

These are load-bearing, and the tests in `tests/` exist to make breaking them
loud:

- **The score is anchored on its first marker.** Every timestamp is shifted back
  by it, so bar one starts at 0.0. Audio before the first marker cannot be
  addressed.
- **Ends are exclusive.** `[1-3]` stops where bar 3 begins.
- **A bare span is closed by its neighbour**, or by the end of the snippet if
  nothing follows it. Repeating or reordering therefore needs explicit ends.
- **`END` is reserved** and always names the end of the score. A marker labelled
  `end` truncates the score there — and so names the same point anyway.
- **A trailing bar marker with no beats under it closes the last bar** rather
  than opening one. It lands in `score.end_marker` as the `Bar` it was parsed
  as, is addressable at its own timestamp, and is never played. It does not
  shorten the score: hand-dropped markers sit short of the audio, so the tail
  after it is the last bar's, and `END` stays the end of the snippet. `report`
  states the tail, and warns when it runs longer than `beat_length`.
- **A marker past the end of the score still names a point.** A text block
  written after the snippet stops stays addressable, so a span may end on it,
  and `parse_pattern` clamps that end to the score. A span *opening* there has
  no audio in front of it and is skipped, once per point in time
  (`score.warned`), which keeps a drill's dozens of sections from repeating
  the same warning. A pattern with nothing left after that is an error.
- **A short first bar is a pickup**, numbered 0 the way MuseScore numbers one,
  so `[1]` stays the first full bar. `modal_beats` breaks a tie toward the
  longer count, so a 2+4+4+2 loop reads as two full bars between two partial
  ones.
- **Beats before the first bar marker open that pickup bar.** A cut that falls
  mid-bar leaves loose beats with no barline in front of them; they become an
  implicit bar named `0` rather than being dropped, and the bars after it keep
  their numbering.
- **A literal label always beats the trailing-`x` reading.** A bar called
  `D51x` is played by `[D51x]`, not silenced.
- **Bars and beats tile the snippet** with no gaps and no overlaps.

### Error handling

Everything user-facing raises `click.ClickException`, and every message names
the token that caused it. On failure `main` calls `diagnose`, which prints the
section as written and the score as read, because nearly every failure is a
mismatch between what the markers say and what the pattern assumed. Extracting a
`PatternError` from `ClickException` belongs to Phase 7 (segments), where a web
layer needs to catch these without depending on click.

The practice half raises `click.ClickException` only from `cli.py`; the domain
raises plain Python exceptions (`UnknownExercise`, `MigrationError`) so a web
layer can catch them without depending on click.

### Loop scripts (Phase 11)

`music_tools/domain/loopscript/` is the language that is replacing the YAML
and the drills: text → `tokens` → `parse` (a `Script`, no score needed) →
`compile_script(source, score=, tracks=, target_bpm=)` → a `Timeline`. A
timeline is a list of `Clip`s — score seconds in, a level per track — plus
the loop's speed, pitch and warnings, and it is the only thing the renderer,
the page and any preview will read. Four rules are load-bearing:

- **Ranges include their end unit.** `[BAR2:BAR6]` runs to the end of bar 6,
  the opposite of the CLI's `[2-6]`; the colon is what tells them apart. A
  cue is a point and names itself at either end; `[UP1]` alone is an error.
  An empty range plays nothing and warns, once per line.
- **A level of None is the mixer's.** A passage that names no track plays
  the strip as it is; a number is a fraction of the strip's gain and is heard
  even through the strip's mute. `silent`, `mute` and `solo` are levels in
  words, applied left to right.
- **Four tracks at most.** A bigger set must name its four with `tracks`;
  the rest are 0.0 in every clip, and cannot be set.
- **Every error has a line and a column** (`ScriptError`), and its message is
  the interface, so the tests pin each one verbatim.
- **Lanes split, they do not curve.** Lines indented under a passage set one
  track's level over parts of it (`bass each bar: [B1:B2]=0`); the passage
  becomes contiguous clips cut wherever a level changes, only the first with
  `opens_pass`. Loop variables (`repeat n in 1..4`) fill `{…}` in a name when
  it is resolved, so a `let` range takes the value where it is played; the
  arithmetic is whole numbers, `+ - *` and brackets, never `eval`.

`domain/loop_render.py` turns a timeline into one wav: each member fetched
at the loop's speed and pitch through `render.playable_audio`, cut into the
clips at its own level and `offset_ms`, faded 5 ms at every cut that is not
a straight continuation, and summed. It counts in sample frames, so hundreds
of clips do not drift, and the result is a `render.cached` entry keyed by
every member's content and mix plus the clips — the render cache's one
multi-file key. `origin` is where score 0.0 falls in the files.

Stored loops are `loop_script` rows (migration 007) on a media group:
`domain/loops.py` keeps them, `check`s a script for the editor (never
raising: a script error or a missing file is the answer) and `render`s the
saved one, filling in the exercise's own speed when the script has none.
Until Phase 6 a loop names a Transcribe! export; its timestamps are the
files' own, so `origin` is the first marker's. `routes/loops.py` serves
`/groups/{id}/loops`, the editor at `/loops/{id}` (a plain form; save is a
POST), `POST /loops/{id}/check` as JSON for `static/loop_editor.js`, and
`GET /loops/{id}/audio` — 422 for a script error, 409 for a missing file.
A track is called by its label, or its file's stem.

It reuses `Score` for the bars, beats and cues, but none of `Score`'s
addressing: `address`/`resolve` keep the CLI's exclusive ends for as long as
the CLI exists.

## Constraints

- **Python 3.14, `uv` 0.11+ for everything.** Dependency resolution is bounded
  by `exclude-newer = "7 days"` in `pyproject.toml`: a rolling window, so a
  release a few days old is never picked up, and — being project-level — it
  overrides whatever fixed stamp a developer keeps in their own uv config.
  Relative values need uv 0.11; the lock records the window as
  `exclude-newer-span = "P7D"`.
- **Dependencies** are `click`, `pydantic`,
  `pydub`, `pyyaml`, and — for the browser app — `fastapi`, `jinja2`,
  `uvicorn` and `python-multipart`; dev dependencies are `pytest`, `httpx`
  (which `TestClient` needs), `ruff` and `ty`.
- **`ffmpeg` must be on `PATH`** for anything that is not a `.wav`; pydub shells
  out to it. CI installs it. The practice half needs it in one place only:
  reading a file's length when it joins a track set. A lone attachment is never
  probed, so everything else works without it.
- **One machine, one user, local files.** No auth, no accounts, no sessions:
  `practice serve` binds `127.0.0.1` and that is the whole of the security
  model. Anything multi-user would need one from scratch. The roots guard on
  media paths is not a security model either — it is there so that a typo, or a
  URL somebody pasted, cannot make the app read or serve an arbitrary file.
- **No Node, and no JavaScript framework.** Recorded in the plan as assumption
  A1 and worth keeping until something forces it. The only JavaScript in the
  repo is the vendored `htmx.min.js` (2.0.4), fetched with `pnpm` in a throwaway
  directory and copied in — there is no `package.json`, no lockfile and no
  build step in this repository. Upgrading it means repeating that fetch and
  saying so in the commit; the README has the two lines.
- **One macOS-only line**: `main` ends by launching Transcribe! on the output.
  Nothing in CI may call `main` until Phase 7 puts that behind a flag.
- **`ruff` is pinned to the `E`/`F`/`I` rules** at line length 88, which is what
  the existing code was written against; ruff 0.16's wider defaults flag ~30
  pre-existing things across the repo. `ty` is scoped away from the `rearrange`
  modules for the same reason. Both exclusions are documented in
  `pyproject.toml` and are clean-ups of their own, not silent suppressions.

## Testing

`make qa` runs lint, types and tests. The Phase 1 suite is
**characterisation** — it pins `loop` behaviour that already existed so later
refactors break loudly. Everything from Phase 2 on is red-first
(`.claude/skills/tdd.md`): a failing test, watched failing, then the minimal
green.

Fixtures are hand-written text, small enough to read in a diff: marker exports
in `tests/fixtures/`. There are no binary fixtures anywhere: audio in tests
comes from `AudioSegment.silent(duration=…)`, exported to `.wav` under a
`tmp_path` root when a test needs a real file to attach — `.wav` because that
path through pydub needs no ffmpeg. `MUSIC_TOOLS_MEDIA_ROOTS` is pointed at that
directory, so no test reads anything of the developer's own. The `sample_day` fixture is a day
block copied out of the spreadsheet by hand, kept because the subtotals its own
formulas produced — 00:19, 00:34, 00:53 — are what the port reproduces.

The database fixture is in-memory and migrated per test; `steady_rng` dials the
jitter out for exact assertions and `rng` is a seeded `random.Random` for the
statistical ones.

## Where this is going

`docs/plans/00-practice-app.md` is the map. Phases 1 (test suite, CI, an
importable `loop.py`), 2 (the domain, the database and the CLI), 3 (the
browser app, and the cutover) and 4 (media on an exercise, and the log rework)
are done: the history is imported and the
spreadsheet is no longer used, so this repo is now the only record of what was
practised and when. The importer, and the sheet exports it was tested against,
have been deleted now that the backfill is complete — a one-off job that had
been done, and git history has it if it is ever needed again. Two things follow
from being the only record. `make db-dump` and a committed
`backups/practice.sql` are the whole of the version history a spreadsheet used
to give away. And `target_bpm` is still missing on the rows the import could not
fill; the module view flags them, and they get filled in by use.

Phase 4 is done: an exercise carries its material, and the log stops being a
clock — start opens the entry, done closes it, discard drops a false start.
Phases 5 to 7 play that material in the browser — waveform, slow-down, pitch,
and then 3–8 stems from one transport with a mixer — mark it up there, and
rebuild the loop output from the markers by pointing at the page, replacing
Transcribe! piece by piece. The YAML loop editor is parked at the back of the
queue (`docs/plans/08-loop-editor.md`).

Out of scope throughout: `rearrange` and its step DSL, merging
`Score` with `markers.MarkerFile`, and anything multi-user or remote.
