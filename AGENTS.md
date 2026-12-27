# AGENTS.md

Read these first. They apply here, and frip manages them: don't edit them in this
repository.

@.agents/rules/common.md
@.agents/rules/tdd.md
@.agents/rules/openspec.md
@.agents/rules/python.md

## Read First

- The Architecture section below
- Not by default, because they are long. Read only what your change touches:
  - `docs/initial-context.md` — how each part works, and why. Find the section with
    `grep -n '^#' docs/initial-context.md`
  - `docs/user-guide.md` — the same way
  - `docs/plans/NN-*.md` — only the plan you are working on

## Architecture

Bass practice tooling for one player, on one machine. `practice` is a tracker of
exercises, with a CLI and a local browser app (FastAPI, Jinja2, HTMX) over one
domain, in SQLite. Its loops are built from scripts. `rearrange` is older, and is not
being developed.

```
music_tools/
  cli.py, web/routes/    thin: parse input, call the domain, render
  domain/                the rules: session, catalogue, media, scheduling, loops, render
  db/repository.py       SQL in, models out
  db/migrations/         numbered .sql, applied in order
  main.py, config.py, generator.py, markers.py    rearrange
```

Easy to break, and not obvious from any one file:

- **`domain/tempo.py` and `domain/scheduling.py` are pure**: no I/O, clock or `random`.
- **The clock and the random generator are injected.** Only `cli.py` and `web/deps.py`
  make them. No test reads the wall clock.
- **The domain composes writes**, one transaction for each operation. `db/repository.py`
  never opens one, and never decides anything.
- **The domain raises plain exceptions.** Routes turn them into status codes, and only
  `cli.py` raises click's for them.
- **The database is the only record of the practice history.** Never lose a row of it.
- **Media files are referenced by path, never copied**, and only inside the allowed roots.
- **The browser app binds to `127.0.0.1`** and has no login, by design.
- **No Node and no JavaScript framework.** `htmx.min.js` is vendored.

Before merging a change to the architecture, boundaries or core patterns, update this
section and the one in `docs/initial-context.md` that describes it.

## Plans and OpenSpec

- A new change in behaviour starts in OpenSpec. An area gets its spec the first time it
  changes, so `openspec/specs/` does not describe everything yet.
- The plans in `docs/plans/` came before it, and are finished as they are, without a
  proposal. No new ones.
- When a plan is done, archive it in the same PR, as
  `docs/archive/YYYY-MM-DD-HHMM-<shortsha>-<name>.md`, with the date, time and SHA of the
  commit that archives it.

## Only here

- Coverage must be at least 95% (`make test-cov`, part of `make qa`). `rearrange` is not
  measured.
- `click` for the command line, `pydantic` for models.
- A PR that changes what the player sees or does updates `docs/user-guide.md`.
- frip manages `mk/`, `infra/` except `main.tf` and `imports.tf`, and the workflows
  `audit-python.yml`, `pr-title.yml` and `terraform.yml`: don't edit them here. This
  repository's own make targets go in `Makefile`.
- The repository's settings are in `infra/main.tf` (Terraform): change them there, not on
  GitHub. A PR that touches it gets a plan, and the merge to `main` applies it.
