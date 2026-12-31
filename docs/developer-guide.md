# Developer guide

[CONTRIBUTING.md](../CONTRIBUTING.md) says how to report a problem, and what a pull request needs.
[AGENTS.md](../AGENTS.md) has the architecture, the working rules, and what is easy to break. The
[user guide](user-guide.md) is also the reference for the drill language.

## Set up

You need [uv](https://docs.astral.sh/uv/) 0.11 or newer, which brings Python 3.14, `ffmpeg` on the
`PATH`, and [OpenSpec](https://github.com/Fission-AI/OpenSpec) for `make scenarios`:

```bash
pnpm install -g @fission-ai/openspec@2.4.1

git clone https://github.com/gotofritz/music-tools.git
cd music-tools
make setup                          # the dependencies from uv.lock
make serve                          # the app on 127.0.0.1:8567
make serve PORT=9000 BROWSER=no     # another port, and no browser opened
```

To try things without touching your own practice history, give the app another database:

```bash
MUSIC_TOOLS_DB=/tmp/practice.db make serve
```

| Variable | Default | What |
|---|---|---|
| `MUSIC_TOOLS_DB` | `~/.local/share/music-tools/practice.db` | the practice database |
| `MUSIC_TOOLS_MEDIA_ROOTS` | your home directory and the app's data directory | the folders that sound files may be in, with `:` between them |

### Old versions of uv

`pyproject.toml` sets `exclude-newer = "7 days"`: nothing published in the last week is installed.
Only uv 0.11 and newer understand a number of days, so run `uv self update` if yours is older. The
setting also wins over an `exclude-newer` in your own `~/.config/uv/uv.toml`. The `0001-01-01` that
uv writes in `uv.lock` beside it means nothing.

## Layout

```
music_tools/web/        the browser app: routes, templates, static files
music_tools/domain/     the rules: session, catalogue, tempo, scheduling, markers, loops, drills
music_tools/domain/loopscript/  the drill language: tokens, parse, score, compile
music_tools/db/         connection, migrations, repository
tests/                  conftest.py, and one file for each module
openspec/specs/         what the app does, one folder for each area
openspec/changes/       what is planned
infra/                  the repository's settings on GitHub
```

It is FastAPI, Jinja2 and HTMX, with pages rendered on the server and no Node. The boundaries, and
the rules that no single file shows, are in the
[Architecture section of AGENTS.md](../AGENTS.md#architecture).

The database is brought up to date each time it is opened, by the numbered `.sql` files in
`music_tools/db/migrations/`.

### A newer htmx

`htmx.min.js` (2.0.4) is kept in `music_tools/web/static/`. To replace it, fetch the new version
outside the repository, copy it in, and try the pages by hand:

```bash
cd "$(mktemp -d)" && pnpm add htmx.org@2.0.4
cp node_modules/htmx.org/dist/htmx.min.js ~/music-tools/music_tools/web/static/htmx.min.js
```

## Checks

```bash
make qa         # all that must pass: lint, types, scenarios, tests with 95% coverage
make test       # the tests; narrow with ARGS="tests/test_web.py -k name"
make test-cov   # the tests with a coverage report, in htmlcov/
make scenarios  # every scenario in openspec/specs has a test that names it
```

`make help` lists every target. The ones every Python repository shares are in `mk/`, kept in step
by [frip](https://github.com/gotofritz/fripouille).

- A practice day runs until 4am, so no test may ask the clock what day it is. The time comes from
  `web/deps.get_now`, which the tests replace.
- There are no sound files in the tests: they make silence with `AudioSegment.silent(duration=…)`.
- The JavaScript has no tests. Try the player and editing in place by hand after changing them.

## Release

There is no release yet: `make release` needs Commitizen, which is not set up here
([#126](https://github.com/gotofritz/music-tools/issues/126)).
