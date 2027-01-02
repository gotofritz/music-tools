# Proposal

## Why

The app's settings are environment variables spread over the specs and the user guide (`MUSIC_TOOLS_DB`, `MUSIC_TOOLS_MEDIA_ROOTS`, `PORT`, `BROWSER`, and `MUSIC_TOOLS_BEAT_THIS` from #141). There is no one place that lists them, and nothing keeps them between terminal sessions: each has to be typed or exported every time.

## What Changes

- A commented `.env.example` at the root lists every variable the app and `make` read, with its default and an example value, all commented out.
- `make` reads `.env` at the root, if there is one, and passes its variables on to every recipe (`make serve`, `make db-dump`, and `make beat-this` once #141 is in).
- A variable set in the shell, or on the `make` command line, wins over `.env`.
- `.env` stays out of git (it already is, through the shared `.gitignore`).
- No new Python dependency: the app itself still reads only its environment.

## Capabilities

### New Capabilities

### Modified Capabilities
- `browser-app`: a new requirement, "Local settings file", for `.env` and the order in which settings win.

## Impact

- `.env.example` (new), `mk/common.mk` (shared through frip, so every repository gets `.env` loading).
- A test that runs `make` in a temporary copy of the Makefile, with and without `.env`.
- `docs/user-guide.md`: a short section on `.env`.
- `MUSIC_TOOLS_BEAT_THIS` is listed now but does nothing until #141 merges.
