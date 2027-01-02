# Tasks

## 1. make reads .env

- [x] 1.1 Write failing tests in `tests/test_makefile_env.py` for "Read from .env", "Shell wins", "Command line wins" and "No .env", running `make` on a temporary copy of the Makefile; see them fail for the expected reason
- [x] 1.2 Load `.env` in the Makefile, keeping the shell's value for each key; verify the four tests pass
- [x] 1.3 Check `make help`, `make serve` and `make db-dump` still work with and without `.env`, by hand

## 2. .env.example

- [x] 2.1 Write a failing test for "Every variable listed": every `MUSIC_TOOLS_*`, `PORT` and `BROWSER` read in `music_tools/` or the Makefile is named in `.env.example`
- [x] 2.2 Add `.env.example`, each variable commented out with its default and what it does; verify the test passes
- [x] 2.3 Add a short section on `.env` to `docs/user-guide.md`, next to `MUSIC_TOOLS_DB`; verify the commands in it run as written

## 3. Integration

- [x] 3.1 Run `make qa` and verify it passes, scenarios included

## Workflow follow-up

- Archive the change in the implementation PR, then mark it ready for review.
