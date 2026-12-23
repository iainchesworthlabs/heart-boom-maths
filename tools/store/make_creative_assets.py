#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw the App Store's creative assets and the website's social card from the game's own art.

    python3 tools/store/make_creative_assets.py                 write them under private/store-art/
    python3 tools/store/make_creative_assets.py --out DIR       write under another folder
    python3 tools/store/make_creative_assets.py --check         fail when a file there differs from the drawing

    creative/product-page-header.png    3840 x 1646: the heart bomb and the name
    creative/search-results.png         3840 x 2560: the heart bomb, a question with its four answers, "BEAT THE BOMB!"
    web/social-card.png                 1200 x 630: the OpenGraph card of the website
    play/feature-graphic.png            1024 x 500: the Google Play feature graphic, the card of the website again
    play/icon-512.png                   512 x 512: the Google Play icon, the app icon drawn smaller

Each App Store picture keeps what matters inside Apple's art safe area; what is outside it is the page and loose
decoration that may be cut off on some devices (check the sizes against Apple's templates before an upload). The pictures
are PNG with no alpha channel, and an SVG source is written beside each. The few words in them are the game's own: its name
and the line of its title screen. Needs `pip install resvg-py fonttools pillow` (see tools/store/heart_art.py).
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

import heart_art as art

ROOT = Path(__file__).resolve().parent.parent.parent
APP_ICON = ROOT / "apps" / "game" / "ios" / "Assets.xcassets" / "AppIcon.appiconset" / "AppIcon-1024.png"

# name: (size, art safe area as left, top, width, height)
HEADER = ((3840, 1646), (1097, 493, 1646, 661))
SEARCH = ((3840, 2560), (836, 765, 2168, 1030))
SOCIAL = (1200, 630)
FEATURE = (1024, 500)  # Google Play asks for exactly this


def title_card(cx: float, cy: float, width: float) -> str:
    """The name on its tilted card, as on the title screen (which is drawn 56 point type on a card about 310 wide)."""
    unit = width / 320
    size = 56 * unit
    height = 132 * unit
    body = f'<g transform="rotate(-3 {cx:g} {cy:g})">'
    body += art.card(cx - width / 2, cy - height / 2, width, height, radius=18 * unit, border=5 * unit,
                     shadow=8 * unit)
    body += art.text("HEART BOOM", cx, cy - 7 * unit, size, art.RED, spacing=2 * unit)
    body += art.text("MATHS", cx, cy + 46 * unit, size, art.BLUE, spacing=2 * unit)
    return body + "</g>"


def hero(cx: float, cy: float, width: float) -> str:
    """The heart bomb in its red burst, in the proportions of the title screen."""
    unit = width / 262
    return (art.star_burst(cx, cy, width, width, outline=4 * unit)
            + art.heart_bomb(cx - 74 * unit, cy - 79 * unit, 150 * unit, face=True))


def banner(cx: float, cy: float, width: float, height: float, words: str) -> str:
    """White words on a red tag, as the game's BE FAST line."""
    size = height * 0.62
    spacing = size * 0.04
    size *= min(1.0, (width * 0.86) / art.text_width(words, size, spacing=spacing))
    return (art.card(cx - width / 2, cy - height / 2, width, height, radius=height * 0.22, border=height * 0.09,
                     shadow=height * 0.11, fill=art.RED)
            + art.text(words, cx, cy + size * 0.36, size, art.WHITE, spacing=spacing))


def sentence(parts: list[str], cx: float, baseline: float, size: float) -> str:
    """A number sentence as the question card draws it: blue operators and a red question mark in a dashed box."""
    gap = size * 0.2
    slot = size * 1.24
    widths = [slot if part == "?" else art.text_width(part, size, "body") for part in parts]
    at = cx - (sum(widths) + gap * (len(parts) - 1)) / 2
    body = ""
    for part, width in zip(parts, widths):
        middle = at + width / 2
        if part == "?":
            top = baseline - size * 1.03
            body += (f'<rect x="{at:g}" y="{top:g}" width="{width:g}" height="{size * 1.38:g}" rx="{size * 0.26:g}" '
                     f'fill="none" stroke="{art.RED}" stroke-width="{size * 0.08:g}" '
                     f'stroke-dasharray="{size * 0.2:g} {size * 0.13:g}"/>')
            body += art.text("?", middle, baseline, size, art.RED, font="body")
        else:
            colour = art.BLUE if part in ("+", "=", "−") else art.INK
            body += art.text(part, middle, baseline, size, colour, font="body")
        at += width + gap
    return body


def answer_tile(x: float, y: float, width: float, height: float, words: str) -> str:
    size = height * 0.56
    return (art.card(x, y, width, height, radius=height * 0.2, border=height * 0.065, shadow=height * 0.09)
            + art.text(words, x + width / 2, y + height / 2 + size * 0.36, size, art.INK, font="body"))


def loose_card(cx: float, cy: float, width: float, turn: float, words: str) -> str:
    """A small white card with a few numbers, as decoration outside the safe area."""
    height = width * 0.46
    size = height * 0.55
    return (f'<g transform="rotate({turn:g} {cx:g} {cy:g})">'
            + art.card(cx - width / 2, cy - height / 2, width, height, radius=height * 0.24, border=height * 0.08,
                       shadow=height * 0.1)
            + art.text(words, cx, cy + size * 0.36, size, art.INK, font="body") + "</g>")


def header() -> str:
    (width, height), (left, top, safe_width, safe_height) = HEADER
    cy = top + safe_height / 2
    body = art.halftone(width, height, 48, 6.4)

    # Decoration, all of it outside the safe area.
    body += loose_card(450, 360, 380, -9, "3 + 4")
    body += loose_card(640, 1270, 400, 7, "9 − 5")
    body += loose_card(3350, 330, 400, 8, "6 + 6")
    body += loose_card(3200, 1300, 380, -7, "8 − 2")
    for x, y, size, turn in ((820, 790, 190, -18), (3060, 810, 210, 16), (190, 890, 130, 12), (3650, 900, 140, -14)):
        body += art.small_heart(x, y, size, turn)
    for x, y, size, turn in ((960, 220, 130, 10), (2880, 240, 110, -12), (1480, 1440, 100, -8), (2380, 1420, 120, 14),
                             (220, 1400, 110, 0), (3620, 1420, 100, 6), (170, 150, 90, -6), (3690, 130, 90, 10)):
        body += art.spark(x, y, size, art.ORANGE, turn)

    # The key art.
    burst = safe_height - 8
    body += hero(left + burst / 2 + 4, cy, burst)
    card_width = safe_width - burst - 90
    body += title_card(left + safe_width - card_width / 2 - 38, cy - 6, card_width)
    return art.document(width, height, body)


def search() -> str:
    (width, height), (left, top, safe_width, safe_height) = SEARCH
    body = art.halftone(width, height, 48, 6.4)

    # Decoration, all of it outside the safe area.
    body += loose_card(520, 420, 460, -9, "3 + 4")
    body += loose_card(1750, 330, 440, 5, "12 − 5")
    body += loose_card(3220, 450, 460, 8, "6 + 6")
    body += loose_card(620, 2160, 440, 7, "9 − 5")
    body += loose_card(2050, 2230, 480, -5, "7 + 8")
    body += loose_card(3260, 2120, 440, -8, "20 − 4")
    for x, y, size, turn in ((340, 1240, 220, -18), (3480, 1300, 240, 16), (1160, 2300, 150, 12), (2420, 300, 150, -14)):
        body += art.small_heart(x, y, size, turn)
    for x, y, size, turn in ((1080, 380, 150, 10), (2820, 330, 120, -12), (420, 800, 120, -8), (3440, 840, 140, 14),
                             (300, 1760, 130, 0), (3500, 1790, 120, 6), (1350, 2080, 110, -6), (2780, 2300, 140, 10)):
        body += art.spark(x, y, size, art.ORANGE, turn)

    # The key art: the bomb with its time on the left, the question and its answers on the right.
    column = 800
    body += art.star_burst(left + column / 2, top + 400, column, column, outline=12)
    body += art.heart_bomb(left + column / 2 - 222, top + 400 - 232, 470, seconds="0:42")
    body += banner(left + column / 2, top + 906, column - 30, 176, "BEAT THE BOMB!")

    right = left + column + 110
    span = safe_width - column - 110 - 26  # the shadows stay inside the safe area
    body += art.card(right, top + 14, span, 390, radius=86, border=24, shadow=26)
    body += sentence(["8", "+", "?", "=", "13"], right + span / 2, top + 14 + 268, 182)
    tile_width, tile_height, gap = (span - 56) / 2, 232, 56
    first = top + 14 + 390 + 90
    for index, words in enumerate(("5", "4", "15", "6")):
        column_number, row = index % 2, index // 2
        body += answer_tile(right + column_number * (tile_width + gap), first + row * (tile_height + gap - 8),
                            tile_width, tile_height, words)
    return art.document(width, height, body)


def social() -> str:
    width, height = SOCIAL
    body = art.halftone(width, height, 24, 3.2)
    body += hero(300, 315, 520)
    body += title_card(872, 238, 520)
    body += banner(872, 452, 440, 94, "BEAT THE BOMB!")
    body += art.text("10 sums. 60 seconds.", 872, 566, 44, art.INK, font="body")
    return art.document(width, height, body)


def feature() -> str:
    width, height = FEATURE
    body = art.halftone(width, height, 24, 3.2)
    body += hero(262, 250, 440)
    body += title_card(762, 190, 440)
    body += banner(762, 362, 380, 80, "BEAT THE BOMB!")
    body += art.text("10 sums. 60 seconds.", 762, 456, 38, art.INK, font="body")
    return art.document(width, height, body)


def play_icon() -> Image.Image:
    with Image.open(APP_ICON) as icon:
        return icon.convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)


def main() -> int:
    args = art.arguments(__doc__)
    pictures, sources = {}, {}
    for name, draw in (("creative/product-page-header", header), ("creative/search-results", search),
                       ("web/social-card", social), ("play/feature-graphic", feature)):
        svg = draw()
        pictures[f"{name}.png"] = art.render(svg)
        sources[f"{name}.svg"] = svg
    pictures["play/icon-512.png"] = play_icon()
    return art.finish(pictures, sources, args.out, args.check)


if __name__ == "__main__":
    sys.exit(main())
