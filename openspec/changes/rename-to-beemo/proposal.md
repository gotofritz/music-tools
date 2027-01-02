# Proposal: rename the app to beemo

Not accepted yet.

## Why

The app is a practice tracker with its own name coming (beemo, with a redesign in a change of
its own), and "music-tools" no longer says what it is. The old name is in the repository, the
Python package, the settings, the data folder and the browser tab, so renaming is one change
that has to keep an existing install, and its practice history, working.

## What Changes

- The repository `gotofritz/music-tools` becomes `gotofritz/beemo`, through `infra/main.tf`:
  the merge to `main` applies it. GitHub redirects the old address.
- The Python package `music_tools` becomes `beemo`, and the project in `pyproject.toml` becomes
  `beemo`. `make serve`, `make db-dump` and `make beat-this` are unchanged to use.
- The settings become `BEEMO_DB`, `BEEMO_MEDIA_ROOTS` and `BEEMO_BEAT_THIS`. The old
  `MUSIC_TOOLS_*` names are still read when the new one is not set, so an existing `.env` keeps
  working.
- The data folder becomes `~/.local/share/beemo`: the database, the render cache and beat-this.
  The first time the app or `make beat-this` runs and finds only `~/.local/share/music-tools`,
  it moves that folder to the new name and leaves a link at the old one. Nothing in it is
  copied, rewritten or deleted.
- The browser tab says beemo where it said practice. The look of the pages is not in this change.
- README, user guide, developer guide, `.env.example` and the Architecture section use the new
  names.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `practice-database`: the default file and its setting are renamed, and an existing install's
  folder is carried over to the new name.
- `bar-detection`: beat-this's default folder and its setting are renamed.
- `media`: the setting for the allowed folders is renamed.
- `browser-app`: `make serve` reads the renamed setting for the database.

## Impact

- Every module and test imports from `beemo`; `Makefile`, `pyproject.toml`, `uv.lock`, `ty.toml`,
  `.ruff.toml` and `.pre-commit-config.yaml` name the package.
- `infra/main.tf` renames the repository; `infra/imports.tf` goes (its imports were applied on
  31 December). The HCP Terraform workspace keeps its name.
- Outside the code, by hand, after the merge: the local clone's remote, this project's
  repository setting, and open branches (PR #99), which keep working through GitHub's redirect.
- No migration: the database's tables and rows do not change.
- Frip-managed files do not name the app, so none of them change.
