# Design

## Context

See proposal.md for why. What shapes the approach:

- The app is one process on one Mac, with a connection per request and no long-lived state:
  `create_app` takes a path. Background work today is FastAPI's `BackgroundTasks` (the speeds
  made ahead), which runs after an answer, in order, and is forgotten if the app stops.
- Splitting a five-minute tune takes minutes and several GB of memory, and would be asked for
  again after a restart. `BackgroundTasks` doesn't fit.
- The app has never written a file the database refers to. Media is referenced where it is,
  the render cache is disposable, and the app fetches nothing from the network.
- CI runs on Linux. MLX runs on Apple Silicon only. The app is on Python 3.14, and the
  separator's wheels may lag behind it.
- Every write the player makes is an undo step, and the domain opens the transaction.

## Goals / Non-Goals

**Goals:**

- A split survives a page reload, and an app restart reports it instead of losing it quietly.
- No test runs a model, or needs MLX. Linux CI covers everything but the one script that
  calls the separator.
- A separator that crashes or runs out of memory can't take the server down with it.

**Non-Goals:**

- Cancelling a running split (#97). Stopping the app fails it as interrupted.
- Progress as a percentage. The studio shows the time it has run.
- Any separator besides the two, or a choice of checkpoint in the page.

## Decisions

### The separator runs in a child process, behind a small interface

`domain/stems.py` depends on a `Separator` protocol, `separate(source, *, model, into) -> dict[str, Path]`,
which is injected the way the clock is: `web/deps.py` makes the real one, and tests use a fake
that writes four short silent files. The real one runs `music_tools/stems_cli.py` as a child
process, with the interpreter named by `MUSIC_TOOLS_SPLITTER_PYTHON`, or else the app's own.

- A crash or an out-of-memory error ends the child, not the server, and its stderr becomes the
  reason the split failed.
- The separator need not install into the app's environment. If `mlx-audio-separator` has no
  wheels for 3.14 yet, it can live in a 3.12 virtual environment of its own, and only that
  variable changes.
- *Alternative: import `mlx_audio_separator` in the server.* It's simpler, but a model's
  memory would stay in the server process, and the separator's Python version would be pinned
  to the app's.

`stems_cli.py` is the only code that imports the separator, and is also what `make split`
runs (below). Its argument parsing and folder layout are in `domain/stems.py` and tested; what
is left in the script is the call to the separator. It can't run on Linux, so it's
left out of coverage, the way `rearrange` is, and checked by hand on the Mac (task 2.3). This
is the one coverage exception the change asks for.

### The separators are one list

`stems.SEPARATORS` is a tuple of `(name, model file)`, BS-RoFormer and htdemucs_ft, and
everything else reads it: which separators a split runs, whether the box offers to compare,
and what the studio offers to pick. Taking one out is a one-line change, plus its model in
`make stems-models`. With one left, a split never waits, and the compare option and the pick
buttons don't appear. A remembered pick that isn't in the list is ignored. The `stem_split`
rows of a removed separator stay as history, and its stems stay on disk.

- *Alternative: an environment variable or a setting in the page.* The choice is made once,
  after listening, and is the developer's. A setting would be one more thing to test and to
  show for something that changes once.

### `make split`: the same separator without the app

`make split SRC=<file> [SEPARATOR=<name>] [OUT=<folder>]` runs `stems_cli.py` straight, the
same script the worker runs, with the same interpreter, models and offline setting. It writes
`<OUT>/<separator>/<stem>.flac`, `OUT` defaulting to a folder beside the source named after it,
and splits by every separator in the list when none is named. It doesn't open the database or
the stems folder, and doesn't check the allowed roots, because it is the player at a terminal
and not the browser. That makes it the tool for the spike (task 1.1), and for comparing the
separators on a tune before splitting it in the app.

The Architecture section says `practice` has no command line beyond `make serve` and
`make db-dump`. `make split` is added there as the third, and like those two, it's a make
target and not a console script.

### One worker thread, with the queue in the database

`web/worker.py` has one daemon thread, started by `make serve` (in `web/__main__.py`, beside
`prerender`), not by `create_app`. It takes the oldest queued split, runs it, and sleeps on an
event that a new split sets. It opens a connection of its own, and gets its clock and separator
from the same factories as `deps.py`. Tests don't start the thread: they call `worker.run_one()`
with fakes, so the code is the same and there's no timing to wait on.

On start, any split left `running` is set to `failed` with `interrupted`.

- *Alternative: `BackgroundTasks`.* It's lost on restart, can't report status, and nothing stops
  two splits from running at once.
- *Alternative: a process pool, or a task queue such as RQ.* That's more machinery than one
  split at a time on one machine needs.

The Architecture section of `AGENTS.md` gets a line for this. It's the app's first long-lived
thread, and its only one.

### Tables

Migration `012_stem_split.sql`:

- `stem_split`: `id`, `group_id`, `source_id`, `source_sha256`, `separators` (JSON list),
  `status` (`queued`, `running`, `waiting`, `done`, `failed`), `reason`, `asked_at`,
  `started_at`, `ended_at`.
- `stem_candidate`: `split_id`, `separator`, `stem`, `path`. A separator's four rows are written
  once its four files exist.
- `app_setting`: `key`, `value`. It holds `stem_separator`, the remembered pick.

None of the three is in `undo.JOURNALED`. A split's status is what happened to a job, not an
edit, and undoing a pick must not claim that a finished split is running again. The pick, and
putting the stems in when one separator ends, write `media_source` rows inside
`undo.step("stems")`, which is journaled already. After an undo, splitting the same file again
is immediate, because its stems are found by content (below).

### Stems on disk, found by content

`<db folder>/stems/<sha256 of the source, first 16 hex>/<separator>/<stem>.flac`. A split
writes into a temporary folder beside it, and renames it into place when all four files exist,
so a failure leaves nothing half written. Before running a separator, the worker looks for
that folder, and if it's whole, the separator is skipped.

- FLAC, not WAV: lossless, about half the size, and ffmpeg and the player already read it.
  A first split runs two separators, so a five-minute tune leaves eight stems, around 200 MB
  as FLAC and 400 MB as WAV.
- *Alternative: write beside the source file.* That's easier to find in Finder, but the source
  may be in a read-only or synced folder, outside the roots, or shared by two exercises.
- The stems folder is always an allowed root, so narrowing `MUSIC_TOOLS_MEDIA_ROOTS` doesn't
  hide the app's own files (the media delta).

### Putting the stems in

`stems.put_in(conn, split_id, separator, now)` opens one `undo.step("stems")`. Inside it, it
checks that the set still holds exactly the source row with the same path (otherwise the split
ends with "the track changed"). It then adds the four stems to the set through
`media.add_to_set` (so length and count are checked as for any track), copies the track's
shift onto each, and detaches the track. The group's id doesn't change, so markers and drills
stay attached. The order is bass, drums, vocals, other.

### The studio follows the split by polling

The status strip above the player is a fragment from `GET /studio/{group}/split`. While the
split is `queued` or `running` it carries `hx-get` and `hx-trigger="every 3s"`, and once the
split ends it answers without them, so polling stops on its own. When the stems are in, the
strip shows **load stems**, which reloads the page. `mixer.js` doesn't reload by itself.

Listening to a candidate is `GET /studio/{group}/split/{separator}/player`, the player's JSON
(one of the allowed JSON answers) with that separator's four stems as lanes. The stems are
served by `GET /stems/{split}/{separator}/{stem}`, checked against the stems folder each time.
`mixer.js` swaps the lanes and keeps the markers. Picking is
`POST /studio/{group}/split/{separator}`.

### Models are downloaded beforehand

`make stems-models` runs `stems_cli.py --download` into `<db folder>/models`. The child process
always runs with `HF_HUB_OFFLINE=1` and that folder as its model directory, so a missing model
fails at once instead of downloading. `stems.available()` checks that the interpreter can
import the separator and that both models are on disk. The answer is computed once at start,
and tests override it.

## Risks / Trade-offs

- [MLX or `mlx-audio-separator` has no wheel for Python 3.14] → `MUSIC_TOOLS_SPLITTER_PYTHON`
  points at a separate environment. Task 1.1 finds out before any code is written.
- [A long tune takes many minutes, and two separators double that] → only the first split, or
  a split that asks to compare, runs both. The page stays usable meanwhile.
- [Disk use grows with every split, and the app never deletes stems] → it's stated in the user
  guide, with where the folder is. A cleanup command is #98.
- [A separator's output is a few samples off the source's length] → `add_to_set` allows 0.25 s.
  Anything beyond that fails the split with the reason, rather than being trimmed.
- [The worker writes while the player is editing] → the same `transaction()` and WAL as every
  request. Putting the stems in is one short step.

## Migration Plan

One additive migration. Rolling back means not running the worker: the tables are ignored, and
any stems already put in are ordinary tracks.

## Open Questions

- Which BS-RoFormer checkpoint gives four stems with the best bass: a four-stem MUSDB
  checkpoint, or a six-stem one with guitar and piano folded into other? Task 1.1 decides it by
  ear on two of the player's tunes, with `make split`. The spec, the tables and the tasks don't depend on it.
