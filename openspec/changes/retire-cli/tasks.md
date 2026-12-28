# Tasks

Tests first in each: a failing test, then the code. Each test names its scenario with
`# @openspec`.

## 1. The server and the backup without the CLI

- [ ] 1.1 `music_tools/db/dump.py` with `dump(conn, path)` and a `__main__`; a test for `practice-database#dumped` in `tests/test_dump.py`
- [ ] 1.2 `music_tools/web/__main__.py` reading `PORT` and `BROWSER`; tests for `browser-app#served` and `#requests-logged` in `tests/test_web_main.py`
- [ ] 1.3 `Makefile`: `serve`, and `db-dump` over the module with `DUMP_TO`; verify both by running them against a temporary database

## 2. Moving the scenarios

- [ ] 2.1 A route test for `practice-database#closed` (a request closes its connection, refused or not)
- [ ] 2.2 Move any `loop-scripts` scenario only covered by `tests/test_cli.py` into `tests/test_loopscript.py`

## 3. Removing the CLI

- [ ] 3.1 Delete `cli.py`, `tests/test_cli.py`, `tests/test_cli_parity.py`, `loop.retired`, and the `practice` and `loop` scripts; verify `grep -rn "practice \|cli" music_tools tests` finds no caller
- [ ] 3.2 AGENTS.md, README and `docs/user-guide.md` for the app alone; verify `grep -rn "uv run practice" .` finds nothing outside `openspec/changes/archive` and `docs/archive`

## Workflow follow-up

- Archive the change in the same PR, with every scenario referenced, so `make scenarios` passes, then mark the PR ready for review.
