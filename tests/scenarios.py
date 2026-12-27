"""Match OpenSpec scenarios to the tests that reference them.

Spec scenarios come from `openspec show --json`, so only what OpenSpec itself
parses counts. A test covers one with a comment, the convention proposed in
Fission-AI/OpenSpec#900 and #2029:

    # @openspec <capability>#<scenario>
    # @openspec <capability>#<requirement>#<scenario>

each part slugified, the requirement needed only when two requirements share
the scenario's name. Comments are read with `tokenize`, without running the
tests, so a partial test run cannot hide a missing reference.
"""

import json
import os
import re
import subprocess
import tokenize
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple

INSTALL = "npm install -g @fission-ai/openspec"
REFERENCE = re.compile(r"^#\s*@openspec\s+(\S+)\s*$")
FORM = "<capability>#[<requirement>#]<scenario>"


def slug(text: str) -> str:
    """NFKC, lower case, every run of other characters than letters and digits a `-`."""
    return re.sub(r"[\W_]+", "-", unicodedata.normalize("NFKC", text).lower()).strip(
        "-"
    )


class Scenario(NamedTuple):
    """One scenario of one requirement of one capability."""

    capability: str
    requirement: str
    name: str

    def __str__(self) -> str:
        """`capability: name`, as problems name it."""
        return f"{self.capability}: {self.name}"

    @property
    def full(self) -> str:
        """The reference that names it in full."""
        return f"{self.capability}#{slug(self.requirement)}#{slug(self.name)}"

    @property
    def short(self) -> str:
        """The reference that names it without its requirement."""
        return f"{self.capability}#{slug(self.name)}"


def _openspec(root: Path, openspec: str, *args: str) -> dict:
    """Run `openspec <args> --json` in `root` and parse its answer."""
    env = {**os.environ, "OPENSPEC_TELEMETRY": "0"}
    try:
        done = subprocess.run(
            [openspec, *args, "--json"],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
    except FileNotFoundError:
        raise RuntimeError(f"`{openspec}` was not found: {INSTALL}") from None
    return json.loads(done.stdout)


def spec_scenarios(root: Path, *, openspec: str = "openspec") -> list[Scenario]:
    """Every scenario of every spec in `root/openspec/specs`, in OpenSpec's order."""
    specs = _openspec(root, openspec, "list", "--specs")["specs"]
    return [
        Scenario(spec["id"], requirement["name"], scenario["name"])
        for spec in specs
        for requirement in _openspec(
            root, openspec, "show", spec["id"], "--type", "spec", "--no-interactive"
        )["requirements"]
        for scenario in requirement["scenarios"]
    ]


def references(tests_dir: Path) -> list[tuple[str, str]]:
    """Every `@openspec` comment in a `test_*.py`, with where it is."""
    found = []
    for path in sorted(tests_dir.rglob("test_*.py")):
        where = path.relative_to(tests_dir).as_posix()
        with path.open("rb") as source:
            comments = [
                t
                for t in tokenize.tokenize(source.readline)
                if t.type == tokenize.COMMENT
            ]
        found.extend(
            (match[1], f"{where}:{t.start[0]}")
            for t in comments
            if (match := REFERENCE.match(t.string))
        )
    return found


def check(*, specs: list[Scenario], refs: list[tuple[str, str]]) -> list[str]:
    """Duplicates, references that do not resolve, and scenarios with no test."""
    by_name: defaultdict[str, list[Scenario]] = defaultdict(list)
    for scenario in dict.fromkeys(specs):
        by_name[scenario.full].append(scenario)
        by_name[scenario.short].append(scenario)
    problems = [
        f"{s.full}: scenario named twice in its requirement"
        for s, n in Counter(specs).items()
        if n > 1
    ]
    tested = set()
    for ref, where in refs:
        matches = by_name.get(ref, [])
        if not 2 <= len(ref.split("#")) <= 3:
            problems.append(f"{ref} ({where}): not {FORM}")
        elif not matches:
            problems.append(f"{ref} ({where}): no such scenario")
        elif len(matches) > 1:
            names = " or ".join(s.full for s in matches)
            problems.append(f"{ref} ({where}): ambiguous, add the requirement: {names}")
        else:
            tested.add(matches[0])
    shorts = Counter(s.short for s in dict.fromkeys(specs))
    problems += [
        f"{s}: no test (# @openspec {s.short if shorts[s.short] == 1 else s.full})"
        for s in dict.fromkeys(specs)
        if s not in tested
    ]
    return problems
