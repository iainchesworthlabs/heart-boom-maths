#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The game's own art as SVG, for the icon candidates and the store pictures. Not run by itself.

The heart bomb is drawn with the path data of apps/game/qml/HeartBomb.qml, the star burst with the same sum as
StarBurst.qml, and the colours are read from Theme.qml. `game_art_drift()` says when a path here is no longer in the game,
so that a change to the character cannot leave the store art showing the old one. Words are drawn with the game's bundled
fonts (SIL Open Font License) and turned into paths, so an SVG file from here needs no font installed.

Needs `pip install resvg-py fonttools pillow`. Design tools, not part of the build: CI does not run them.
"""

from __future__ import annotations

import argparse
import io
import math
import re
import sys
from pathlib import Path

import resvg_py
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
QML = ROOT / "apps" / "game" / "qml"
FONTS = ROOT / "apps" / "game" / "fonts"
DEFAULT_OUTPUT = ROOT / "private" / "store-art"


def _theme_colours() -> dict[str, str]:
    text = (QML / "Theme.qml").read_text(encoding="utf-8")
    return dict(re.findall(r'readonly property color (\w+): "(#[0-9A-Fa-f]{6})"', text))


COLOUR = _theme_colours()
INK = COLOUR["ink"]
WHITE = COLOUR["white"]
YELLOW = COLOUR["background"]
DOTS = COLOUR["halftone"]
RED = COLOUR["red"]
BLUE = COLOUR["blue"]
GREEN = COLOUR["green"]
ORANGE = COLOUR["orange"]
PINK = COLOUR["heartPink"]
METAL = COLOUR["metal"]
ROPE = COLOUR["rope"]

# ---- The heart bomb, on the 120 by 120 grid of HeartBomb.qml ---------------------------------------------------------

SPEED_LINES = "M2 40 l-12 -4 M0 62 l-14 0 M4 84 l-12 6"
CAP = "M49 9 H63 A5 5 0 0 1 68 14 V42 A5 5 0 0 1 63 47 H49 A5 5 0 0 1 44 42 V14 A5 5 0 0 1 49 9 Z"
CAP_BAND = "M46 20 h20"
HEART = "M56 112 C18 84 4 60 8 42 C12 22 38 14 56 38 C74 14 100 22 104 42 C108 60 94 84 56 112 Z"
FUSE = "M60 12 q16 -14 30 -3"
SHINE = "M19.1 51.8 A9 5.5 -40 1 0 32.9 40.2 A9 5.5 -40 1 0 19.1 51.8 Z"
SPARK_CALM = "M94 -5 L97.2 3.6 L106.4 4 L99.2 9.7 L101.6 18.5 L94 13.5 L86.4 18.5 L88.8 9.7 L81.6 4 L90.8 3.6 Z"
SPARK_ALERT = "M96 -11 L100.1 0.3 L112.2 0.7 L102.7 8.2 L106 19.8 L96 13 L86 19.8 L89.3 8.2 L79.8 0.7 L91.9 0.3 Z"
EYES = "M35.5 62 A6.5 8.5 0 1 0 48.5 62 A6.5 8.5 0 1 0 35.5 62 Z M63.5 62 A6.5 8.5 0 1 0 76.5 62 A6.5 8.5 0 1 0 63.5 62 Z"
GLINTS = "M41.6 59 A2.4 2.4 0 1 0 46.4 59 A2.4 2.4 0 1 0 41.6 59 Z M69.6 59 A2.4 2.4 0 1 0 74.4 59 A2.4 2.4 0 1 0 69.6 59 Z"
SMILE = "M43 80 q13 11 26 0"

GAME_PATHS = (SPEED_LINES, CAP, CAP_BAND, HEART, FUSE, SHINE, SPARK_CALM, SPARK_ALERT, EYES, GLINTS, SMILE)


def game_art_drift() -> list[str]:
    """The paths of this file that HeartBomb.qml no longer holds."""
    text = (QML / "HeartBomb.qml").read_text(encoding="utf-8")
    return [path for path in GAME_PATHS if f'"{path}"' not in text]


def _path(d: str, fill: str = "none", stroke: str = "none", width: float = 0, extra: str = "") -> str:
    line = f' stroke="{stroke}" stroke-width="{width:g}" stroke-linejoin="round" stroke-linecap="round"' if width else ""
    return f'<path d="{d}" fill="{fill}"{line}{extra}/>'


def heart_bomb(x: float, y: float, size: float, *, face: bool = False, alert: bool = False,
               seconds: str | None = None, outline: float = 1.0) -> str:
    """The heart bomb with the top left of its 120 grid at (x, y), `size` wide. The drawing reaches a little above the
    grid: its spark starts at -5 of 120 (-11 in the alert). `outline` thickens the lines, for a very small picture."""
    parts = [f'<g transform="translate({x:g} {y:g}) scale({size / 120:g})">']
    if alert:
        parts.append(_path(SPEED_LINES, stroke=INK, width=4 * outline))
        parts.append('<g transform="rotate(-6 60 60)">')
    parts.append(_path(CAP, METAL, INK, 4 * outline))
    parts.append(_path(CAP_BAND, stroke=INK, width=3 * outline))
    parts.append(_path(HEART, RED if alert else PINK, INK, 5 * outline))
    parts.append(_path(FUSE, stroke=INK, width=9 * outline))
    parts.append(_path(FUSE, stroke=ROPE, width=5 * outline))
    parts.append(_path(SHINE, WHITE, extra=f' fill-opacity="{0.32 if alert else 0.6}"'))
    parts.append(_path(SPARK_ALERT if alert else SPARK_CALM, YELLOW if alert else ORANGE, RED if alert else INK,
                       (3 if alert else 2.5) * outline))
    if face:
        parts.append(_path(EYES, INK))
        parts.append(_path(GLINTS, WHITE))
        parts.append(_path(SMILE, stroke=INK, width=4 * outline))
    if seconds is not None:
        parts.append(text(seconds, 56, 80, 36, WHITE if alert else INK, spacing=1))
    if alert:
        parts.append("</g>")
    parts.append("</g>")
    return "".join(parts)


def small_heart(cx: float, cy: float, width: float, turn: float = 0, fill: str = PINK) -> str:
    """The little hearts that fly off when the bomb pops."""
    scale = width / 100
    return (f'<g transform="translate({cx:g} {cy:g}) rotate({turn:g}) scale({scale:g}) translate(-56 -66)">'
            + _path(HEART, fill, INK, 9) + "</g>")


def spark(cx: float, cy: float, width: float, fill: str = ORANGE, turn: float = 0) -> str:
    """The star that burns at the end of the fuse (the calm spark of HeartBomb.qml), on its own."""
    scale = width / 24.8
    return (f'<g transform="translate({cx:g} {cy:g}) rotate({turn:g}) scale({scale:g}) translate(-94 -7.5)">'
            + _path(SPARK_CALM, fill, INK, 2.5) + "</g>")


# ---- The star burst, as StarBurst.qml draws it ------------------------------------------------------------------------

def burst_points(cx: float, cy: float, rx: float, ry: float, spikes: int, valley: float, share: float) -> str:
    points = []
    for i in range(spikes * 2):
        angle = -math.pi / 2 + i * math.pi / spikes
        reach = (1 if i % 2 == 0 else valley) * share
        points.append(f"{cx + math.cos(angle) * rx * reach:.2f} {cy + math.sin(angle) * ry * reach:.2f}")
    return "M " + " L ".join(points) + " Z"


def star_burst(cx: float, cy: float, width: float, height: float, *, outer: str = RED, inner: str = WHITE,
               spikes: int = 12, valley: float = 0.74, share: float = 0.8, outline: float = 4) -> str:
    rx, ry = width / 2 - outline, height / 2 - outline
    return (_path(burst_points(cx, cy, rx, ry, spikes, valley, 1), outer, INK, outline)
            + _path(burst_points(cx, cy, rx, ry, spikes, valley, share), inner, INK, outline * 0.75))


# ---- Words -------------------------------------------------------------------------------------------------------------

FONT_FILES = {"display": "HBMDisplay-Regular.ttf", "body": "HBMBody-Regular.ttf"}
_fonts: dict[str, TTFont] = {}


def _font(name: str) -> TTFont:
    if name not in _fonts:
        _fonts[name] = TTFont(FONTS / FONT_FILES[name])
    return _fonts[name]


def text_width(words: str, size: float, font: str = "display", spacing: float = 0) -> float:
    face = _font(font)
    cmap, metrics = face.getBestCmap(), face["hmtx"]
    units = size / face["head"].unitsPerEm
    return sum(metrics[cmap[ord(c)]][0] * units for c in words) + spacing * max(0, len(words) - 1)


def text(words: str, x: float, baseline: float, size: float, fill: str = INK, *, font: str = "display",
         spacing: float = 0, anchor: str = "middle") -> str:
    """The words as outlines. `x` is their middle, or their left edge with anchor="start"."""
    face = _font(font)
    cmap, glyphs, metrics = face.getBestCmap(), face.getGlyphSet(), face["hmtx"]
    units = size / face["head"].unitsPerEm
    at = x - text_width(words, size, font, spacing) / 2 if anchor == "middle" else x
    parts = []
    for character in words:
        name = cmap[ord(character)]
        pen = SVGPathPen(glyphs)
        glyphs[name].draw(pen)
        if pen.getCommands():
            parts.append(f'<path transform="translate({at:.2f} {baseline:.2f}) scale({units:.6f} {-units:.6f})" '
                         f'd="{pen.getCommands()}" fill="{fill}"/>')
        at += metrics[name][0] * units + spacing
    return "".join(parts)


# ---- The page and the cards -------------------------------------------------------------------------------------------

def halftone(width: float, height: float, grid: float, radius: float, fill: str = YELLOW, dot: str = DOTS) -> str:
    """The yellow page with its dots. `radius` is the dot's, in the same units as the grid."""
    return (f'<defs><pattern id="dots" width="{grid:g}" height="{grid:g}" patternUnits="userSpaceOnUse">'
            f'<circle cx="{grid / 2:g}" cy="{grid / 2:g}" r="{radius:g}" fill="{dot}"/></pattern></defs>'
            f'<rect width="{width:g}" height="{height:g}" fill="{fill}"/>'
            f'<rect width="{width:g}" height="{height:g}" fill="url(#dots)"/>')


def card(x: float, y: float, width: float, height: float, *, radius: float, border: float, shadow: float,
         fill: str = WHITE) -> str:
    """A white card with a thick outline and a hard offset shadow. (x, y, width, height) is the outside of the outline."""
    half = border / 2
    drop = ""
    if shadow:
        drop = (f'<rect x="{x + shadow:g}" y="{y + shadow:g}" width="{width:g}" height="{height:g}" rx="{radius:g}" '
                f'fill="{INK}"/>')
    return (drop + f'<rect x="{x + half:g}" y="{y + half:g}" width="{width - border:g}" height="{height - border:g}" '
            f'rx="{max(0, radius - half):g}" fill="{fill}" stroke="{INK}" stroke-width="{border:g}"/>')


def document(width: int, height: int, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}">{body}</svg>\n')


# ---- Pictures ----------------------------------------------------------------------------------------------------------

def render(svg: str) -> Image.Image:
    """The SVG as an RGB picture. Refuses one with a see-through pixel, because the store takes no transparency."""
    image = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg)))).convert("RGBA")
    if image.getchannel("A").getextrema()[0] != 255:
        raise ValueError("the drawing leaves part of the picture see-through")
    return image.convert("RGB")


def arguments(description: str) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT, help="the folder to write or check")
    parser.add_argument("--check", action="store_true", help="fail when a file in --out differs from the drawing")
    return parser.parse_args()


def finish(pictures: dict[str, Image.Image], sources: dict[str, str], out: Path, check: bool) -> int:
    """Writes the pictures (PNG) and the sources (SVG text), by path under `out`; or, with check, compares them."""
    drift = game_art_drift()
    if drift:
        print("apps/game/qml/HeartBomb.qml no longer holds these paths of tools/store/heart_art.py:", file=sys.stderr)
        for path in drift:
            print(f"  {path}", file=sys.stderr)
        return 1
    failed = False
    for name, image in pictures.items():
        target = out / name
        if check:
            same = False
            if target.is_file():
                with Image.open(target) as old:
                    same = old.mode == image.mode and old.size == image.size and old.tobytes() == image.tobytes()
            if not same:
                print(f"differs from the drawing: {target}", file=sys.stderr)
                failed = True
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            image.save(target, "PNG", optimize=True)
            print(f"wrote {target} ({image.width} x {image.height})")
    for name, source in sources.items():
        target = out / name
        if check:
            if not target.is_file() or target.read_text(encoding="utf-8") != source:
                print(f"differs from the drawing: {target}", file=sys.stderr)
                failed = True
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(source, encoding="utf-8", newline="\n")
            print(f"wrote {target}")
    if check and not failed:
        print(f"{out} matches the drawing")
    return 1 if failed else 0
