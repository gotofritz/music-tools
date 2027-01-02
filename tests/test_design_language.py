"""The look every page shares: one stylesheet of tokens, fonts shipped with the app."""

import re
from pathlib import Path

import pytest

from beemo.web import app as web_app

pytestmark = pytest.mark.usefixtures("cache_home")

STATIC = Path(web_app.__file__).parent / "static"
TOKENS = STATIC / "beemo" / "tokens.css"
COLOUR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(")


def tokens() -> dict[str, str]:
    """The custom properties `tokens.css` sets, by name."""
    return dict(re.findall(r"(--bm-[\w-]+):\s*([^;]+);", TOKENS.read_text()))


def luminance(hex_colour: str) -> float:
    """WCAG relative luminance of a #rrggbb colour."""
    channels = [int(hex_colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    light, dark = sorted((luminance(a), luminance(b)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def pages(client, stems) -> dict[str, str]:
    return {
        "today": client.get("/").text,
        "catalogue": client.get("/catalogue").text,
        "studio": client.get(f"/studio/{stems}").text,
    }


# scenario (tag as @openspec on archive): design-language#loaded-everywhere
def test_design_language_every_page_loads_the_tokens(client, stems):
    for name, page in pages(client, stems).items():
        assert '<link rel="stylesheet" href="/static/beemo/tokens.css">' in page, name


def styled_files() -> list[Path]:
    """Every stylesheet of the app's own, and the studio's components."""
    own = [f for f in STATIC.rglob("*.css") if "vendor" not in f.parts]
    return sorted([*own, *(STATIC / "beemo").glob("*.js")])


# scenario (tag as @openspec on archive): design-language#no-stray-colours
def test_design_language_only_the_tokens_write_a_colour():
    files = styled_files()
    assert STATIC / "app.css" in files
    for path in files:
        if path == TOKENS:
            continue
        stray = COLOUR.findall(path.read_text())
        assert not stray, (path.name, stray[:5])


def test_design_language_every_token_used_is_defined():
    defined = set(tokens())
    for path in styled_files():
        used = set(re.findall(r"var\((--bm-[\w-]+)", path.read_text()))
        assert used <= defined, (path.name, sorted(used - defined))


# scenario (tag as @openspec on archive): design-language#text-on-its-grounds
def test_design_language_text_on_every_ground_passes_4_5_to_1():
    found = tokens()
    texts = {k: v for k, v in found.items() if k.startswith("--bm-text")}
    grounds = {k: v for k, v in found.items() if k.startswith("--bm-ground")}
    assert texts and grounds
    for text, colour in texts.items():
        for ground, under in grounds.items():
            assert contrast(colour, under) >= 4.5, (text, ground, round(contrast(colour, under), 2))
    # text on a filled button
    for fill in (k for k in found if k.startswith("--bm-fill")):
        assert contrast(found["--bm-on-fill"], found[fill]) >= 4.5, fill


def test_design_language_signals_differ_in_lightness():
    found = tokens()
    signals = [luminance(v) for k, v in found.items() if k.startswith("--bm-signal")]
    assert len(signals) == 4
    gaps = [abs(a - b) for i, a in enumerate(signals) for b in signals[i + 1 :]]
    assert min(gaps) >= 0.05


# scenario (tag as @openspec on archive): design-language#served-locally
def test_design_language_fonts_are_served_with_their_licences(client):
    faces = re.findall(r"url\(\"?(/static/vendor/fonts/[^\")]+)\"?\)", TOKENS.read_text())
    assert any("chakra-petch" in face for face in faces)
    assert any("jetbrains-mono" in face for face in faces)
    for face in faces:
        assert client.get(face).status_code == 200, face
        family = "ChakraPetch" if "chakra" in face else "JetBrainsMono"
        assert (STATIC / "vendor" / "fonts" / f"{family}-OFL.txt").exists()


# scenario (tag as @openspec on archive): design-language#nothing-from-elsewhere
def test_design_language_no_page_loads_from_another_host(client, stems):
    remote = re.compile(r"""<(?:link|script)[^>]+(?:href|src)=["'](?:https?:)?//""")
    for name, page in pages(client, stems).items():
        assert not remote.search(page), name
    for sheet in STATIC.rglob("*.css"):
        assert not re.search(r"url\(\s*[\"']?(?:https?:)?//", sheet.read_text()), sheet


def header(page: str) -> str:
    found = re.findall(r"<header class=\"bm-header\">.*?</header>", page, flags=re.S)
    assert len(found) == 1
    return found[0]


def current(header_html: str) -> list[str]:
    """The text of every link the header marks as the open screen."""
    return [
        re.sub(r"<[^>]+>|\s+", " ", text).strip()
        for text in re.findall(
            r'<a\b[^>]*aria-current="page"[^>]*>(.*?)</a>', header_html, flags=re.S
        )
    ]


# scenario (tag as @openspec on archive): design-language#screen-marked
def test_design_language_header_marks_the_catalogue_as_current(client):
    top = header(client.get("/catalogue").text)
    assert 'aria-label="beemo"' in top
    assert 'href="/"' in top
    assert 'href="/catalogue"' in top
    assert current(top) == ["catalogue"]
    assert 'id="undo"' in top


def test_design_language_header_marks_today_as_current(client):
    assert current(header(client.get("/").text)) == ["today"]


# scenario (tag as @openspec on archive): design-language#studio-shown
def test_design_language_header_shows_the_studio_as_current(client, stems):
    top = header(client.get(f"/studio/{stems}").text)
    assert current(top) == ["studio"]
    assert f'href="/studio/{stems}"' in top
