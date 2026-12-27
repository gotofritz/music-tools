"""Every pattern and drill the retired `loop` CLI had, written as a loop script.

`fixtures/cli_parity.json` is what the CLI itself produced over `d51.txt` before it was
removed — its spans, repeats expanded, as (start, end, silent) — so these tests hold the
scripts to the CLI's own output, not to a re-reading of it. Runs of contiguous spans
with the same silence are merged on both sides before comparing: `[1][2]` and `[1-3]`
are the same audio, cut differently.
"""

import json
from pathlib import Path

import pytest

from music_tools.domain.loopscript import compile_script
from music_tools.loop import Score, parse_markers

FIXTURES = Path(__file__).parent / "fixtures"
EXAMPLE = Path(__file__).parent.parent / "config" / "example.loop"
EXPECTED = json.loads((FIXTURES / "cli_parity.json").read_text())

# The CLI's YAML, then the script that replaces it. Regions of a drill are the
# four bars of d51; region i is BAR{i+1}.
SCRIPTS = {
    # sequence: "11x", repeat 2
    "sequence": "repeat 2:\n    [START:END] * 2\n    [START:END] silent\n",
    # bars: "1x11"
    "bars": "[BAR1]\n[BAR2] silent\n[BAR3:BAR4]\n",
    # beats: "1111 1111 1111 11xx", repeat 2
    "beats": "[BAR1:BAR4] * 2\n    all: [BAR4.B3:BAR4.B4]=0\n",
    # markers: "[1-2][1-2][1-2] [JOHN-3]", repeat 3 — the CLI's ends exclusive
    "markers": "repeat 3:\n    [BAR1] * 3\n    [JOHN:BAR2]\n",
    # markers: "[1.1][JOHN]" — a bare span closed by the next one
    "markers chained": "[START:JOHN]\n[JOHN:END]\n",
    # markers: "[1-3x][3-END]"
    "markers silent": "[BAR1:BAR2] silent\n[BAR3:END]\n",
    # drill "[1][2][3][4-END]", steps [each], repeat 2
    "drill each": (
        "repeat k in 2..4:\n"
        "    [BAR1:BAR4]\n"
        "    [BAR1:BAR4] * 2\n"
        "        all: [BAR{k}]=0\n"
    ),
    # steps [head]: a growing head, after the one region kept
    "drill head": (
        "repeat w in 1..3:\n"
        "    [BAR1:BAR4]\n"
        "    [BAR1:BAR4] * 2\n"
        "        all: [BAR2:BAR{1+w}]=0\n"
    ),
    # steps [tail]: a growing tail
    "drill tail": (
        "repeat w in 1..3:\n"
        "    [BAR1:BAR4]\n"
        "    [BAR1:BAR4] * 2\n"
        "        all: [BAR{5-w}:BAR4]=0\n"
    ),
    # steps [build]: the tail shrinking, so the phrase grows back
    "drill build": (
        "repeat w in 3..1:\n"
        "    [BAR1:BAR4]\n"
        "    [BAR1:BAR4] * 2\n"
        "        all: [BAR{5-w}:BAR4]=0\n"
    ),
    # steps [widen]: a window that slides, widens by one, and slides again
    "drill widen": (
        "repeat w in 1..3:\n"
        "    repeat s in 2..{5-w}:\n"
        "        [BAR1:BAR4]\n"
        "        [BAR1:BAR4] * 2\n"
        "            all: [BAR{s}:BAR{s+w-1}]=0\n"
    ),
    # steps [solo]: each region alone, keep ignored
    "drill solo": (
        "repeat k in 1..4:\n"
        "    [BAR1:BAR4]\n"
        "    [BAR1:BAR4] silent * 2\n"
        "        all: [BAR{k}]=100\n"
    ),
    # the default, [widen, solo], repeat 1: solo's first is widen's last
    "drill default": (
        "repeat w in 1..3:\n"
        "    repeat s in 2..{5-w}:\n"
        "        [BAR1:BAR4]\n"
        "        [BAR1:BAR4]\n"
        "            all: [BAR{s}:BAR{s+w-1}]=0\n"
        "repeat k in 2..4:\n"
        "    [BAR1:BAR4]\n"
        "    [BAR1:BAR4] silent\n"
        "        all: [BAR{k}]=100\n"
    ),
    # steps [tail], keep 0, reference 0: down to nothing
    "drill keep 0 no reference": (
        "repeat w in 1..4:\n    [BAR1:BAR4]\n        all: [BAR{5-w}:BAR4]=0\n"
    ),
    # drill "[1][2][3][4]", steps [each], cycle 2: a hole moving through two
    # turns of the phrase
    "drill cycle 2": (
        "repeat k in 2..4:\n"
        "    [BAR1:BAR4] * 2\n"
        "    [BAR1:BAR4]\n"
        "        all: [BAR{k}]=0\n"
        "    [BAR1:BAR4]\n"
        "repeat k in 1..4:\n"
        "    [BAR1:BAR4] * 3\n"
        "    [BAR1:BAR4]\n"
        "        all: [BAR{k}]=0\n"
    ),
    # the repo's own loop.yml, eleven sections of bars and beats
    "loop.yml": EXAMPLE.read_text(),
}


def merged(spans: list[tuple[float, float, bool]]) -> list[tuple[float, float, bool]]:
    out: list[tuple[float, float, bool]] = []
    for start, end, silent in spans:
        if out and abs(out[-1][1] - start) < 1e-9 and out[-1][2] == silent:
            out[-1] = (out[-1][0], end, silent)
        else:
            out.append((start, end, silent))
    return [(round(a, 6), round(b, 6), s) for a, b, s in out]


@pytest.fixture(scope="module")
def score() -> Score:
    return Score.build(parse_markers(FIXTURES / "d51.txt"), 8.0)


# @openspec loop-scripts#same-spans
def test_every_recorded_case_has_a_script():
    assert set(SCRIPTS) == set(EXPECTED)


# @openspec loop-scripts#same-spans
@pytest.mark.parametrize("case", sorted(SCRIPTS))
def test_the_script_plays_what_the_cli_played(score, case):
    timeline = compile_script(SCRIPTS[case], score=score, tracks=("audio",))
    played = [
        (clip.start, clip.end, all(level == 0.0 for level in clip.levels))
        for clip in timeline.clips
    ]

    assert merged(played) == merged([tuple(span) for span in EXPECTED[case]])
