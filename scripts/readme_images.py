# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools==4.63.0", "uharfbuzz==0.55.0"]
# ///
"""Build the README's SVG images: ``uv run scripts/readme_images.py``.

Text is drawn as paths in the website's fonts, so no installed font is needed.
The demo is a real run of this repository's scanner on the website's broken sample.
It needs the network, for the fonts.
"""

import io
import os
import re
import subprocess
import tempfile
import tomllib
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

import uharfbuzz as hb  # type: ignore[import-not-found]
from fontTools.pens.svgPathPen import SVGPathPen  # type: ignore[import-not-found]
from fontTools.ttLib import TTFont  # type: ignore[import-not-found]
from fontTools.varLib.instancer import (  # type: ignore[import-not-found]
    instantiateVariableFont,
)

ROOT = Path(__file__).parent.parent
OUT = ROOT / ".github" / "readme"
FONTS = (
    "https://raw.githubusercontent.com/google/fonts/"
    "d50d12f162efc7bde4ce60f64b03949c56c9f317/"
)
SANS = "ofl/schibstedgrotesk/SchibstedGrotesk%5Bwght%5D.ttf"
MONO = "ofl/martianmono/MartianMono%5Bwdth,wght%5D.ttf"
HAND = "apache/yellowtail/Yellowtail-Regular.ttf"
# Martian Mono lacks these two characters of the scanner's output (font units).
DRAWN = {
    "│": "M300 -300h90v1500h-90z",
    "✗": "M80 80L170 0L350 200L530 0L620 80L440 290L620 500L530 580L350 380"
    "L170 580L80 500L260 290Z",
}

BG, SURFACE, LINE = "#1A1718", "#252021", "#3F3739"
TEXT, SOFT, MUTED = "#F3ECEC", "#CDC2C4", "#ADA2A4"
ROSE, ORANGE, TEAL = "#FFA8C5", "#FF6A3D", "#7CC7C9"
# The version the demo shows, and the width of its terminal in characters.
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))[
    "project"
]["version"]
COLUMNS = 46


class Face:
    """One weight of a font, drawing text as reusable glyph paths."""

    def __init__(self, key: str, url: str, **axes: float) -> None:
        cache = Path(tempfile.gettempdir()) / "losterror-fonts" / url.split("/")[-1]
        if not cache.exists():
            cache.parent.mkdir(exist_ok=True)
            with urllib.request.urlopen(FONTS + url, timeout=60) as reply:  # noqa: S310
                cache.write_bytes(reply.read())
        font = TTFont(cache)
        if axes:
            instantiateVariableFont(font, axes, inplace=True)
        data = io.BytesIO()
        font.save(data)
        self.key = key
        self.font = TTFont(io.BytesIO(data.getvalue()))
        self.shaper = hb.Font(hb.Face(data.getvalue()))
        self.glyphs = self.font.getGlyphSet()
        self.order = self.font.getGlyphOrder()
        self.em = self.font["head"].unitsPerEm

    def shape(self, text: str) -> list[tuple[int, int, str]]:
        """Glyph ids, their advances (kerned) and the character of each."""
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self.shaper, buffer, {"liga": False, "calt": False})
        pairs = zip(buffer.glyph_infos, buffer.glyph_positions, strict=True)
        return [(i.codepoint, p.x_advance, text[i.cluster]) for i, p in pairs]


class Svg:
    def __init__(self, width: int, height: int, title: str) -> None:
        self.width, self.height, self.title = width, height, title
        self.defs: dict[str, str] = {}
        self.parts: list[str] = []

    def add(self, part: str) -> None:
        self.parts.append(part)

    def rect(
        self, x: float, y: float, w: float, h: float, fill: str, extra: str = ""
    ) -> None:
        self.add(
            f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
            f'fill="{fill}" {extra}/>'
        )

    def text(
        self,
        face: Face,
        text: str,
        x: float,
        y: float,
        size: float,
        fill: str,
        spacing: float = 0,
    ) -> float:
        """Draw at a baseline and return where the text ends."""
        scale = size / face.em
        uses, at = [], 0.0
        for glyph, advance, char in face.shape(text):
            name = f"{face.key}{glyph}"
            if glyph == 0:  # the font's "missing" box
                if char not in DRAWN:
                    raise SystemExit(f"no glyph for {char!r}")
                name, advance = f"x{ord(char)}", face.shape("0")[0][1]
                self.defs[name] = DRAWN[char]
            if name not in self.defs:
                pen = SVGPathPen(face.glyphs)
                face.glyphs[face.order[glyph]].draw(pen)
                self.defs[name] = pen.getCommands()
            if self.defs[name]:
                uses.append(f'<use href="#{name}" x="{at:.0f}"/>')
            at += advance + spacing * face.em
        self.add(
            f'<g fill="{fill}" transform="translate({x:g} {y:g}) '
            f'scale({scale:.5f} -{scale:.5f})">{"".join(uses)}</g>'
        )
        return float(x + at * scale)

    def measure(self, face: Face, text: str, size: float) -> float:
        units = sum(advance for _, advance, _ in face.shape(text))
        return float(units * size / face.em)

    def eye(self, x: float, y: float, width: float) -> None:
        """The "Code eye" logo, as in website/components/CodeEye.tsx."""
        self.add(
            f'<g transform="translate({x:g} {y:g}) scale({width / 96:g})">'
            f'<path d="M40 7L11 32L40 57M56 7L85 32L56 57" fill="none" '
            f'stroke="{ROSE}" stroke-width="10"/>'
            f'<rect x="37" y="21" width="22" height="22" fill="{ORANGE}"/></g>'
        )

    def save(self, name: str, extra: str = "") -> None:
        defs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.defs.items() if d)
        out = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" '
            f'height="{self.height}" viewBox="0 0 {self.width} {self.height}" '
            f'role="img">\n<title>{escape(self.title)}</title>\n{extra}'
            f"<defs>{defs}</defs>\n" + "\n".join(self.parts) + "\n</svg>\n"
        )
        (OUT / name).write_text(out, encoding="utf-8", newline="\n")
        print(f"{name}: {len(out.encode()) / 1024:.1f} KiB")


def banner(regular: Face, bold: Face, hand: Face, mono: Face) -> None:
    title = (
        "LostError. Find the LLM errors your users never see. A chat answer stops "
        'mid-sentence; its "length" tag is not shown to the user.'
    )
    svg = Svg(1200, 360, title)
    svg.rect(0, 0, 1200, 360, BG, 'rx="16"')
    svg.eye(64, 48, 84)
    end = svg.text(bold, "Lost", 166, 93, 48, ROSE, -0.02)
    svg.text(bold, "Error", end, 93, 48, TEXT, -0.02)
    svg.text(bold, "Find the LLM errors", 64, 210, 72, TEXT, -0.04)
    end = svg.text(bold, "your users ", 64, 292, 72, TEXT, -0.04)
    svg.text(hand, "never see.", end, 292, 92, ROSE)

    # A chat answer that stops, and under the dashes what the user never gets.
    svg.rect(782, 40, 370, 280, SURFACE, 'rx="14"')
    answer = ("Before you close", "the old account,", "make sure that")
    for row, line in enumerate(answer):
        svg.text(regular, line, 810, 96 + 46 * row, 36, TEXT)
    svg.add(
        f'<path d="M810 222H1124" stroke="{MUTED}" stroke-width="2" '
        'stroke-dasharray="8 8"/>'
    )
    width = svg.measure(mono, "length", 30) + 32
    svg.rect(810, 244, width, 52, ORANGE, 'rx="8"')
    svg.text(mono, "length", 826, 281, 30, BG)
    svg.text(regular, "not shown", 810 + width + 16, 280, 28, MUTED)
    svg.save("banner.svg")


def cut_off(regular: Face, bold: Face, mono: Face) -> None:
    svg = Svg(720, 410, "A cut-off answer: what the user sees and what happened.")
    svg.rect(0, 0, 720, 410, BG, 'rx="12"')
    svg.text(bold, "What your user sees", 24, 44, 24, TEXT, -0.02)
    svg.text(bold, "What really happened", 380, 44, 24, TEXT, -0.02)
    for x in (16, 368):
        svg.rect(x, 64, 336, 330, SURFACE, 'rx="8"')

    question = "How do I move my data?"
    width = svg.measure(regular, question, 20) + 32
    svg.rect(336 - width, 84, width, 46, ROSE, 'rx="8"')
    svg.text(regular, question, 352 - width, 114, 20, BG)
    answer = (
        "First, export it from the old",
        "account. Open Settings and",
        "choose Export. Before you",
        "close the old account, make",
        "sure that",
    )
    for row, line in enumerate(answer):
        svg.text(regular, line, 34, 170 + 30 * row, 21, TEXT)
    svg.text(regular, "No error. It looks finished.", 34, 370, 19, MUTED)

    happened = (
        ("HTTP status", "200 OK", TEAL),
        ("finish_reason", '"length"', ORANGE),
        ("Your code", "never read it", ORANGE),
        ("Error shown", "none", TEXT),
    )
    for row, (label, value, color) in enumerate(happened):
        y = 98 + 62 * row
        svg.text(regular, label, 388, y, 18, MUTED)
        svg.text(mono, value, 388, y + 28, 19, color)
    svg.rect(388, 338, 296, 1, LINE)
    svg.text(regular, "The token limit was reached.", 388, 370, 19, SOFT)
    svg.save("cut-off.svg")


def scan() -> str:
    """This version's coloured output, as a terminal would get it."""
    # On Windows, Rich gives a pipe no colour codes, and never the true colours.
    code = (
        "import rich.console as c; c.WINDOWS = False; "
        "c.detect_legacy_windows = lambda: False; "
        "from losterror.cli.main import app; app(['scan', '.'])"
    )
    env = os.environ | {
        "COLUMNS": str(COLUMNS),
        "FORCE_COLOR": "1",
        "COLORTERM": "truecolor",
        "PYTHONIOENCODING": "utf-8",
    }
    command = ["uv", "run", "--project", str(ROOT), "python", "-c", code]
    done = subprocess.run(  # noqa: S603
        command,
        cwd=ROOT / "website" / "samples" / "broken",
        env=env,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    if done.returncode != 1 or "\x1b[" not in done.stdout:
        raise SystemExit(f"expected a coloured scan with findings:\n{done.stderr}")
    return done.stdout.replace("\r", "")


Span = tuple[str, str, bool, bool]  # text, colour, bold, dim


def spans(line: str) -> list[Span]:
    """Split a line at its colour codes."""
    found: list[Span] = []
    color, bold, dim = TEXT, False, False
    for index, part in enumerate(re.split(r"\x1b\[([\d;]*)m", line)):
        if index % 2 == 0:
            if part:
                found.append((part, color, bold, dim))
            continue
        codes = [int(c or 0) for c in part.split(";")]
        while codes:
            code = codes.pop(0)
            if code == 0:
                color, bold, dim = TEXT, False, False
            elif code == 1:
                bold = True
            elif code == 2:
                dim = True
            elif code == 38 and codes[0] == 2:
                color = "#{:02X}{:02X}{:02X}".format(*codes[1:4])
                del codes[:4]
    return found


def wrap(line: list[Span]) -> list[list[Span]]:
    """Break what is longer than the terminal, as the terminal itself does."""
    rows: list[list[Span]] = [[]]
    used = 0
    for text, color, bold, dim in line:
        while text:
            if used == COLUMNS:
                rows.append([])
                used = 0
            piece, text = text[: COLUMNS - used], text[COLUMNS - used :]
            rows[-1].append((piece, color, bold, dim))
            used += len(piece)
    return rows


def demo(mono: Face, strong: Face) -> None:
    output = scan()
    rows = [row for line in output.rstrip().split("\n") for row in wrap(spans(line))]
    plain = ["".join(span[0] for span in row) for row in rows]
    second = next(i for i, text in enumerate(plain) if text.startswith("error LE001"))

    # The window is as tall as the longer finding, which ends before the summary.
    summary = next(i for i, text in enumerate(plain) if text.startswith("✗"))
    size, step, top, shown = 12.5, 19, 70, max(second, summary - second) - 1
    width = round(COLUMNS * mono.shape("0")[0][1] * size / mono.em) + 32
    height = top + shown * step
    svg = Svg(width, height, f"Terminal: losterror {VERSION} reports two findings.")
    svg.rect(0, 0, width, height, BG, 'rx="10"')
    for i, color in enumerate((ORANGE, ROSE, TEAL)):
        svg.add(f'<circle cx="{20 + 18 * i}" cy="18" r="5" fill="{color}"/>')

    command = f"uvx losterror@{VERSION} scan ."
    end = svg.text(mono, "$ ", 16, 48, size, MUTED)
    end = svg.text(strong, command, end, 48, size, ROSE)
    # A cover that steps off the command types it.
    advance = mono.shape("0")[0][1] * size / mono.em
    start = 16 + 2 * advance
    svg.rect(start, 34, end - start + 2, 20, BG, 'class="cover"')

    clip = (
        f'<clipPath id="c"><rect y="{top - 14}" width="{width}" '
        f'height="{shown * step}"/></clipPath>'
    )
    svg.add(f'{clip}<g clip-path="url(#c)"><g class="out"><g class="scroll">')
    for number, row in enumerate(rows):
        x = 16.0
        for text, color, bold, dim in row:
            face = strong if bold else mono
            if dim and color == TEXT:
                color = MUTED
            x = svg.text(face, text, x, top + number * step, size, color)
    svg.add("</g></g></g>")

    # Seconds: type, first finding, second finding, summary, loop.
    total = 17.0

    def at(seconds: float) -> str:
        return f"{100 * seconds / total:.2f}%"

    middle = -step * second
    last = -step * max(len(rows) - shown, 0)
    chars = len(command)
    css = (
        "<style>\n"
        ".cover{transform:translateX(100%);transform-box:fill-box;opacity:0;"
        f"animation:type {total}s infinite}}\n"
        f".out{{animation:show {total}s infinite}}\n"
        f".scroll{{animation:scroll {total}s infinite}}\n"
        f"@keyframes type{{0%{{transform:translateX(0);opacity:1;"
        f"animation-timing-function:steps({chars})}}"
        f"{at(1.4)}{{transform:translateX(100%);opacity:1}}"
        f"{at(1.5)},100%{{transform:translateX(100%);opacity:0}}}}\n"
        f"@keyframes show{{0%,{at(1.8)}{{opacity:0}}{at(2)},100%{{opacity:1}}}}\n"
        f"@keyframes scroll{{0%,{at(7)}{{transform:translateY(0)}}"
        f"{at(7.8)},{at(12.5)}{{transform:translateY({middle}px)}}"
        f"{at(13.3)},100%{{transform:translateY({last}px)}}}}\n"
        "@media (prefers-reduced-motion:reduce){.cover,.out,.scroll{animation:none}}\n"
        "</style>\n"
    )
    # The words of the run, so a test can hold the picture to the scanner.
    words = re.sub(r"\x1b\[[\d;]*m", "", output)
    words = "\n".join(line.rstrip() for line in words.split("\n"))
    svg.save("demo.svg", f"<desc>{escape(words)}</desc>\n{css}")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    regular = Face("r", SANS, wght=400)
    bold = Face("b", SANS, wght=800)
    hand = Face("h", HAND)
    mono = Face("m", MONO, wdth=87.5, wght=400)
    strong = Face("s", MONO, wdth=87.5, wght=700)
    banner(regular, bold, hand, mono)
    cut_off(regular, bold, mono)
    demo(mono, strong)


if __name__ == "__main__":
    main()
