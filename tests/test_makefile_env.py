"""`make` reads `.env`, and `.env.example` lists every variable the app reads."""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

SHOW = 'show:\n\t@echo "PORT=$$PORT BROWSER=$$BROWSER"\n'


@pytest.fixture
def project(tmp_path):
    """A copy of the Makefile and `mk/`, with a target that prints what a recipe sees."""
    shutil.copy(ROOT / "Makefile", tmp_path / "Makefile")
    shutil.copytree(ROOT / "mk", tmp_path / "mk")
    (tmp_path / "show.mk").write_text(f"include Makefile\n{SHOW}")
    return tmp_path


def run_make(project: Path, *args: str, **env: str) -> str:
    environment = {k: v for k, v in os.environ.items() if k not in ("PORT", "BROWSER")}
    environment.update(env)
    result = subprocess.run(
        ["make", "-s", "-f", "show.mk", "show", *args],
        cwd=project,
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


# @openspec browser-app#read-from-env
def test_make_env_file_reaches_recipes(project):
    (project / ".env").write_text("# PORT=1\nPORT=9000\nBROWSER=no\n")
    assert run_make(project) == "PORT=9000 BROWSER=no"


# @openspec browser-app#shell-wins
def test_make_shell_variable_wins_over_env_file(project):
    (project / ".env").write_text("PORT=9000\nBROWSER=no\n")
    assert run_make(project, PORT="7000") == "PORT=7000 BROWSER=no"


# @openspec browser-app#command-line-wins
def test_make_command_line_wins_over_env_file(project):
    (project / ".env").write_text("PORT=9000\n")
    assert run_make(project, "PORT=7500", PORT="7000") == "PORT=7500 BROWSER="


# @openspec browser-app#no-env
def test_make_without_env_file_sets_nothing(project):
    assert run_make(project) == "PORT= BROWSER="


def variables_read() -> set[str]:
    """Every environment variable the app or the Makefile reads."""
    read = re.compile(
        r'(?:environ|env)\.get\("([A-Z_]+)"|getenv\("([A-Z_]+)"|\b(MUSIC_TOOLS_[A-Z_]+)\b'
    )
    sources = [*ROOT.joinpath("music_tools").rglob("*.py"), ROOT / "Makefile"]
    found = {
        name
        for path in sources
        for match in read.findall(path.read_text())
        for name in match
        if name
    }
    return found


# @openspec browser-app#every-variable-listed
def test_env_example_lists_every_variable_read():
    listed = set(re.findall(r"^# ([A-Z_]+)=", (ROOT / ".env.example").read_text(), flags=re.M))
    assert {"MUSIC_TOOLS_DB", "MUSIC_TOOLS_MEDIA_ROOTS", "PORT", "BROWSER"} <= variables_read()
    assert variables_read() <= listed
