# Tasks

## 1. The package

- [ ] 1.1 `git mv music_tools beemo`; rename the project and package in `pyproject.toml`, `uv.lock` (`uv lock`), `Makefile` (`COV`, `python -m`), `ty.toml`, `.ruff.toml`, `.pre-commit-config.yaml` and every import; verify `make qa` passes with no behaviour changed
- [ ] 1.2 Update the tree and names in the Architecture section of `AGENTS.md` and in `docs/developer-guide.md`; verify `grep -rn music_tools` finds only `docs/archive` and archived changes

## 2. Settings and the data folder

- [ ] 2.1 Tests first for `beemo/paths.py`: `setting()` prefers `BEEMO_*`, falls back to `MUSIC_TOOLS_*`; `data_dir()` is `~/.local/share/beemo`; then write it and verify they pass
- [ ] 2.2 Tests first for `carry_over()` on a temporary home, one for each scenario of *Old data folder carried over* (`@openspec practice-database#...`); then write it and verify they pass
- [ ] 2.3 Point `connection.default_db_path`, `media.default_roots` and `beat_detection.home` at `paths`, with tests for each *Old setting* and *New setting wins* scenario; verify the existing default-folder tests pass with the new folder
- [ ] 2.4 Call `carry_over()` from `web/__main__.py` and `db/dump.py`, and from `make beat-this` (`uv run python -m beemo.paths`) before `BEAT_THIS_DIR`; update `test_makefile_env.py` for `BEEMO_*`; verify with `make beat-this` skipped past cargo and a test of `__main__`
- [ ] 2.5 `.env.example`, `docs/user-guide.md` (install, where the data lives, the settings, a note on upgrading from music-tools) and `docs/developer-guide.md` use the new names; verify `grep -rn MUSIC_TOOLS` finds only the fallbacks and their tests

## 3. What the player sees

- [ ] 3.1 The tab titles say beemo where they said practice; update the tests that read them; README title and links name beemo; verify `make test`

## 4. The repository

- [ ] 4.1 `infra/main.tf`: `name = "beemo"`, module `beemo` with a `moved` block from `music-tools`; delete `infra/imports.tf`; verify the PR's Terraform plan shows one in-place update and nothing destroyed
- [ ] 4.2 README badges and links, and the clone commands in both guides, use `gotofritz/beemo`; verify the links by eye

## 5. Integration

- [ ] 5.1 `make qa` passes, including `make scenarios` and coverage
- [ ] 5.2 By hand on a copy of a real data folder in a temporary `HOME`: `make serve` moves it, the log and the studio show the same history, and a second start touches nothing

## Workflow follow-up

- Archive the change in the implementation PR, then mark it ready for review.
- After the merge: the player updates the clone's remote, runs `uv sync`, and points the project's repository setting at `gotofritz/beemo`.
