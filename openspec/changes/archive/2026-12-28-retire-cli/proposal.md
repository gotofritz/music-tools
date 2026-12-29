## Why

The browser app now does everything the `practice` command does: the catalogue sets things up,
today runs the session and corrects the log, and the drills page renders a drill. Keeping two
front ends over one domain doubles every change and its tests. The server and the backup are the
only things still needed from a terminal, and those can be make targets.

## What Changes

- **Every `practice` command goes** (**BREAKING**): `next`, `start` (with `--ad-hoc`), `done`,
  `discard`, `log`, `day new`, `module …`, `add`, `edit`, `move`, `archive`, `restore`,
  `delete`, `speed`, `drill`, `serve` and `db dump`. So do the `practice` script, `cli.py` and
  `tests/test_cli.py`. `tests/test_cli_parity.py` stays: it holds loop scripts to the old
  `loop` command's recorded output, and never ran `practice`.
- **The retired `loop` stub goes too.** It only printed a message pointing at `practice drill`.
- **`make serve`** starts the app: `PORT` (8567) and `BROWSER=no` to stay closed, with the
  database from `MUSIC_TOOLS_DB` or the default path. It prints the address and the database and
  logs every request, as `practice serve` did.
- **`make db-dump`** writes the backup without the CLI, to `backups/practice.sql` or `DUMP_TO`.
- **Lost with the CLI**, with nothing in the app to replace them. None of them was used:
  - a line for something that is not an exercise (`start --ad-hoc warm-up`)
  - rendering a drill without the database (`practice drill SCRIPT --audio … --markers …`)
  - `--now`, for logging a session late. Correcting the log in place covers that.
- `rearrange` is left as it is.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `command-line`: retired. Every requirement is removed.
- `browser-app`: the local server starts with `make serve`.
- `practice-database`: the database is the one in `MUSIC_TOOLS_DB` or the default path, with no
  `--db`. The backup is `make db-dump`.
- `drills`: "Drills from the terminal" is removed.

## Impact

- `music_tools/cli.py` and `tests/test_cli.py` are deleted, along with the `practice` and
  `loop` entries in `pyproject.toml`'s scripts, and `domain/drills.render_files`, which only
  `practice drill` called.
- New: `music_tools/web/__main__.py` (serve) and `music_tools/db/dump.py` (dump), each a few
  lines over code that already exists (`web.app.serve`, `conn.iterdump()`). `Makefile` gains
  `serve` and changes `db-dump`.
- `loop.retired` goes. `loop.py` and its click exceptions stay, because `rearrange` and
  `domain/drills.py` use them.
- Scenario references in the CLI tests move to route or domain tests where the scenario stays.
- AGENTS.md (no CLI in the architecture, the clock injected by `web/deps.py` only), README and
  `docs/user-guide.md` (Part 1 is mostly commands) are rewritten for the app alone.
