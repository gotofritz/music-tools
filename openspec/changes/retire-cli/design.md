## Context

`music_tools/cli.py` is about 780 lines of click commands over the same domain the browser app
uses, with about 640 lines of tests in `tests/test_cli.py` and a parity test. `practice serve`
calls `web.app.serve`, and `practice db dump` writes `conn.iterdump()` to a file. The `Makefile`
already has `db-dump`, which calls `practice db dump`. `MUSIC_TOOLS_DB` and `default_db_path()`
(`db/connection.py`) already decide where the database is. `practice` also gives `--db` and a
hidden `--now`.

## Goals / Non-Goals

**Goals:**
- No `practice` command. The app, the server and the backup still work.
- Every spec scenario that stays keeps a test.

**Non-Goals:**
- Replacing the ad-hoc line or the database-free drill render in the app. Those are follow-ups
  if they are missed.
- Touching `rearrange`.

## Decisions

- **`python -m music_tools.web`** (`web/__main__.py`) runs `serve(default_db_path(), port=…,
  open_browser=…)`, reading `PORT` and `BROWSER` from the environment. It prints
  `serving <db> on http://127.0.0.1:<port>/` first, as the command did. `make serve` is
  `uv run python -m music_tools.web`, so `make serve PORT=9000 BROWSER=no` works. An argument
  parser would be a CLI again; two variables are enough.
- **`python -m music_tools.db.dump [PATH]`** (`db/dump.py`) opens the default database, migrates
  it, and writes `iterdump()` to PATH (default `backups/practice.sql`), making the folder. It is
  a function `dump(conn, path)` with a `__main__` guard, so the test calls the function.
  `make db-dump` passes `$(DUMP_TO)`.
- **Tests move with their scenarios**:
  - `practice-database#closed` becomes a route test that a request closes its connection.
  - `practice-database#dumped` becomes a test of `dump()`.
  - `browser-app#served` and `#requests-logged` test `web/__main__.py` with `uvicorn.run` and
    `webbrowser.open` patched, as the CLI tests did.
  - `drills#…` go with their requirement. `loop-scripts` references in the CLI tests move to
    `tests/test_loopscript.py` if the scenario has no other test.
- **`loop.retired` and the `loop` script go.** `loop.py`'s click exceptions stay: `rearrange` and
  `domain/drills.py` use them, and AGENTS.md says so.
- **AGENTS.md** loses the CLI from the architecture. "Only `cli.py` and `web/deps.py` make" the
  clock and the rng becomes `web/deps.py` alone. `click` stays in the rules, for `rearrange`.

## Risks / Trade-offs

- [No ad-hoc lines] → A warm-up or a jam has no line any more. An exercise called "warm-up" in a
  module does the job; a proper ad-hoc start on today can be filed if it is missed.
- [No database-free drill render] → The drills page renders the same script over a group's
  files. Rendering one-off files needs them attached first.
- [No way to log a session late with `--now`] → Start and stop it, then correct the times in the
  log in place.
- [A thousand lines of tests go] → Each scenario they covered for a spec that stays is moved
  first, and coverage is checked by `make qa`.
