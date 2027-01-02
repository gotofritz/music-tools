# Design

## Context

The old name is in four places that matter differently: the repository on GitHub (owned by
Terraform in `infra/main.tf`), the Python package (internal), three `MUSIC_TOOLS_*` settings that
the player may have written into `.env`, and the data folder `~/.local/share/music-tools`, which
holds the database (the only record of the practice history), the render cache and beat-this.
`default_db_path()` in `db/connection.py`, `media.default_roots()` and `beat_detection.home()`
each work out their own default today; the Makefile has a fourth copy for `make beat-this`.

## Goals / Non-Goals

**Goals:**
- An existing install starts after the rename with its history, its cache, its beat-this and
  its `.env`, with nothing to do by hand.
- One place in the code knows the data folder and the setting names.

**Non-Goals:**
- The redesign, and any change to what the pages show beyond the tab title.
- Dropping the old setting names. They cost a fallback each and stay until an issue says
  otherwise.
- Renaming the HCP Terraform workspace or the local clone's folder.

## Decisions

### The package is renamed with `git mv`

`music_tools/` becomes `beemo/`, and every import follows. Keeping the old package name would
leave the rename half done in every traceback and `python -m` line. A `git mv` keeps the history
of each file (`git log --follow`).

### One module for the names: `beemo/paths.py`

It holds `data_dir()`, `setting(name)` and `carry_over()`. `setting("DB")` reads `BEEMO_DB`, then
`MUSIC_TOOLS_DB`; `data_dir()` is `~/.local/share/beemo`. `connection.default_db_path`,
`media.default_roots` and `beat_detection.home` call it instead of their own copies. It does I/O
(the environment, the folder), so it is not one of the pure modules.

### The old folder is moved, with a link left behind

`carry_over()` does nothing unless the new folder is missing and the old one is a real folder.
Then it renames the old folder to the new one (one `rename`, so nothing is copied and it either
happens or does not) and makes `~/.local/share/music-tools` a symlink to it.

Alternatives:
- *Keep reading the old folder when it is the only one.* Touches nothing, but the app would
  print and use the old name for good, and every default would have two answers.
- *Copy the database.* Two copies of the practice history, one of them silently stale.

The link keeps every path stored under the old folder working: the allowed-folder check
resolves links, and the resolved path is inside the new folder, which is allowed by default.

`carry_over()` runs in `web/__main__.py` before the app is made (not in `create_app`, which tests
call with folders of their own), in `db/dump.py`, and in `make beat-this` through
`uv run python -m beemo.paths`, before the Makefile works out `BEAT_THIS_DIR`. Tests point it
at a temporary home.

### Settings fall back to the old names, silently

A note on every start would be noise for one player who can rename their `.env` at leisure, and
`.env.example` and the guides show only the new names. `test_makefile_env.py` checks the
new names.

### The repository is renamed by the merge

`infra/main.tf` sets `name = "beemo"`, and a `moved` block renames the module from
`music-tools` to `beemo` so Terraform updates the repository in place instead of replacing it.
The GitHub provider renames a repository in place when `name` changes. The plan on the PR has to
show one update, no destroy, before it is merged. `infra/imports.tf` goes: the apply of
31 December adopted them, and their ids name the old repository.

Renaming on GitHub by hand first would be undone by the next apply, which still says
`music-tools`, so the name has to change in `main.tf` and the merge does it.

## Risks / Trade-offs

- [The move runs while an old checkout still runs `make serve`] → It runs only when the new
  folder is missing; an old app keeps its open file (a rename does not break it) and reaches the
  folder again through the link.
- [The Terraform plan shows a replace] → Checked on the PR before merging; a replace would
  delete the repository, so the PR is not merged until the plan shows an update.
- [Another thread's open PR (#99) conflicts with the package move] → Git follows renames on
  merge; whichever merges second resolves the imports. The branch itself keeps working through
  GitHub's redirect.
- [The redesign thread edits the same templates] → Only the `{% block title %}` lines change
  here.

## Migration Plan

1. Merge this PR. The Terraform apply renames the repository to `gotofritz/beemo`.
2. By hand: `git remote set-url origin git@github.com:gotofritz/beemo.git` (the old URL keeps
   working through the redirect), `git pull`, `uv sync`, then in the project's settings point
   the repository at `gotofritz/beemo`.
3. The next `make serve` moves the data folder. Optionally rename the `MUSIC_TOOLS_*` lines in
   `.env` to `BEEMO_*`.

Rollback: revert the PR (the apply renames the repository back), and replace the link
`~/.local/share/music-tools` with the folder (`rm` the link, `mv ~/.local/share/beemo
~/.local/share/music-tools`).
