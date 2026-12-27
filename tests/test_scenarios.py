"""Every OpenSpec scenario has a test, and every test's reference resolves.

A test names the scenario it covers with an `@openspec` comment, the
convention proposed in Fission-AI/OpenSpec#900:
`@openspec <capability>#<scenario>`, or `<capability>#<requirement>#<scenario>`
when two requirements share the scenario's name, each part slugified.
`make scenarios` runs this file; it needs the `openspec` command. Only
`openspec/specs/` counts: a change's scenarios join it when the change is
archived.
"""

from pathlib import Path

import pytest
from scenarios import Scenario, check, references, slug, spec_scenarios

ROOT = Path(__file__).parent.parent

SPEC = """# practice-log

## Purpose
Keeps the log.

## Requirements

### Requirement: Log
The log SHALL hold every run.

#### Scenario: Run logged
- **WHEN** a run ends
- **THEN** it is logged

#### Scenario: Empty
- **WHEN** nothing ran
- **THEN** the log says so
"""


def test_spec_scenarios_come_from_openspec(tmp_path: Path) -> None:
    """Scenarios are read with their requirement, as `openspec show` parses them."""
    spec = tmp_path / "openspec/specs/practice-log/spec.md"
    spec.parent.mkdir(parents=True)
    spec.write_text(SPEC)

    assert spec_scenarios(tmp_path) == [
        Scenario("practice-log", "Log", "Run logged"),
        Scenario("practice-log", "Log", "Empty"),
    ]


def test_without_openspec_says_how_to_get_it(tmp_path: Path) -> None:
    """A missing `openspec` command is a clear failure, not a traceback."""
    with pytest.raises(RuntimeError, match="npm install -g @fission-ai/openspec"):
        spec_scenarios(tmp_path, openspec="no-such-openspec")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Run logged", "run-logged"),
        ("Start in CLI, finish in browser", "start-in-cli-finish-in-browser"),
        ("A test command of the author's own", "a-test-command-of-the-author-s-own"),
        ("Café  crème", "café-crème"),
        ("ﬁle", "file"),
    ],
)
def test_slug_keeps_letters_and_digits(text: str, expected: str) -> None:
    """Lower case, NFKC, other characters one hyphen; non-ASCII letters stay."""
    assert slug(text) == expected


def test_references_are_read_from_comments_only(tmp_path: Path) -> None:
    """`@openspec` comments in test files count; strings and other files do not."""
    (tmp_path / "web").mkdir()
    (tmp_path / "web/test_pages.py").write_text(
        "# @openspec web-ui#serve\n"
        "#   @openspec web-ui#port-taken  \n"
        "def test_serve() -> None:\n"
        '    text = "# @openspec not#a-comment"\n'
        "    x = 1  # @openspec web-ui#local-server#serve\n"
    )
    (tmp_path / "helpers.py").write_text("# @openspec not#a-test-file\n")

    assert references(tmp_path) == [
        ("web-ui#serve", "web/test_pages.py:1"),
        ("web-ui#port-taken", "web/test_pages.py:2"),
        ("web-ui#local-server#serve", "web/test_pages.py:5"),
    ]


SERVE = Scenario("web-ui", "Local server", "Serve")
PORT = Scenario("web-ui", "Local server", "Port taken")
KATA = Scenario("web-ui", "Pages", "Kata page")
KATA_AGAIN = Scenario("web-ui", "Never shows reference", "Kata page")


def test_check_passes_when_all_resolve() -> None:
    """Short and full forms both resolve; one scenario may have many tests."""
    refs = [
        ("web-ui#serve", "a.py:1"),
        ("web-ui#local-server#serve", "b.py:1"),
        ("web-ui#port-taken", "a.py:2"),
    ]

    assert check(specs=[SERVE, PORT], refs=refs) == []


def test_check_names_every_problem() -> None:
    """Untested, unknown, ambiguous, malformed and duplicate are all reported."""
    refs = [
        ("web-ui#serve", "a.py:1"),
        ("web-ui#gone", "a.py:2"),
        ("web-ui#kata-page", "a.py:3"),
        ("web-ui", "a.py:4"),
        ("web-ui#pages#kata-page", "a.py:5"),
    ]

    problems = check(specs=[SERVE, PORT, KATA, KATA_AGAIN, SERVE], refs=refs)

    assert problems == [
        "web-ui#local-server#serve: scenario named twice in its requirement",
        "web-ui#gone (a.py:2): no such scenario",
        (
            "web-ui#kata-page (a.py:3): ambiguous, add the requirement: "
            "web-ui#pages#kata-page or web-ui#never-shows-reference#kata-page"
        ),
        "web-ui (a.py:4): not <capability>#[<requirement>#]<scenario>",
        "web-ui: Port taken: no test (# @openspec web-ui#port-taken)",
        "web-ui: Kata page: no test"
        " (# @openspec web-ui#never-shows-reference#kata-page)",
    ]


def test_every_scenario_has_a_test() -> None:
    """Every scenario in openspec/specs has a test, and every reference resolves."""
    problems = check(specs=spec_scenarios(ROOT), refs=references(ROOT / "tests"))

    assert not problems, "\n".join(problems)
