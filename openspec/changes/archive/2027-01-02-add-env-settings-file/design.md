# Design

## Context

The app reads its settings from the environment (`os.environ`) and has no settings loader. `make` starts everything: `make serve`, `make db-dump`, and `make beat-this` after #141. The shared `.gitignore` already ignores `.env`.

## Goals / Non-Goals

**Goals:**
- One file, kept locally, that `make` passes to the app.
- Shell and command line win over it, so a one-off `PORT=7000 make serve` still works.

**Non-Goals:**
- Loading `.env` from Python (`python -m music_tools.web` run by hand sees only the shell).
- Quotes, `export` prefixes, `~` or `$VAR` expansion in `.env`: one `KEY=value` a line, the value taken as written.

## Decisions

- **`make` loads it, not the app.** Every way in goes through `make`, and it needs no dependency (python-dotenv was the alternative). The block is in the shared `mk/common.mk`, since every repository that frip manages can use it; each lists its own variables in its `.env.example`.
- **Keep the shell's value.** A plain `include .env` overrides the environment (make's own precedence: command line > makefile > environment). So before the include, each key of `.env` that came from the environment is saved, and put back after it. The command line needs nothing: it wins over any makefile assignment. The alternatives were `make -e` (it lets the environment override every variable of the shared makefiles too) or rewriting `.env` into `?=` lines in a generated file (one more file to keep).
- **Keys exported by name.** The keys are read from `.env` with `sed` and `export`ed, so only what `.env` names reaches the recipes.
- **Tested with `make` itself.** A pytest copies `Makefile` and `mk/` into a temporary folder, adds a small makefile with a target that prints the variables, and runs `make` with and without `.env`, with the shell and the command line setting `PORT`. `make` is on every machine that builds this project. The "every variable listed" scenario is a test that collects the `MUSIC_TOOLS_*`, `PORT` and `BROWSER` names read in `music_tools/` and the Makefile, and checks each is in `.env.example`.

## Risks / Trade-offs

- [A value with `$` in `.env` is expanded by make] → The example file says values are taken as written and to avoid `$`; paths rarely have one.
- [`MUSIC_TOOLS_BEAT_THIS` is listed before #141 merges] → Its comment says what it is for; setting it early does no harm. If #141 merges first, the list test picks it up either way.
