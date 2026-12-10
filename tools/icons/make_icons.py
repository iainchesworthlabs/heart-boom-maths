#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw three candidates for the app icon from the heart bomb, and a sheet that shows them side by side.

    python3 tools/icons/make_icons.py                 write them to private/store-art/icons/
    python3 tools/icons/make_icons.py --out DIR       write under another folder
    python3 tools/icons/make_icons.py --check         fail when a file there differs from the drawing

These are candidates: the look of the icon is the owner's decision, and nothing here touches the icon in the app
(apps/game/ios/Assets.xcassets still holds the placeholder). Each candidate is a 1024 x 1024 PNG with no alpha channel,
with its SVG beside it. The square is full: the device rounds the corners. The contact sheet rounds them the way an iPhone
does, to show what is left, at 1024, 180 and 60 pixels.

    a-heart-on-yellow    the heart bomb with its face on the yellow page: the character and nothing else
    b-heart-in-burst     the heart bomb in its red star burst, as on the title screen
    c-tilted-on-blue     the heart bomb tipped over on blue rays: more movement, the strongest contrast

Needs `pip install resvg-py fonttools pillow` (see tools/store/heart_art.py).
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "store"))
import heart_art as art  # noqa: E402

SIZE = 1024
SHEET_SIZES = (1024, 180, 60)


def bomb_centred(cx: float, cy: float, size: float, outline: float = 1.0) -> str:
    """The heart bomb with the middle of what is drawn at (cx, cy). On its 120 grid the drawing, spark and outlines
    included, runs from 5.5 to 108 across and from -6 to 114.5 down; the heart itself is centred on 56."""
    unit = size / 120
    return art.heart_bomb(cx - 56.5 * unit, cy - 54.5 * unit, size, face=True, outline=outline)


def heart_on_yellow() -> str:
    body = art.halftone(SIZE, SIZE, 64, 9)
    body += bomb_centred(512, 524, 880, outline=1.08)
    return art.document(SIZE, SIZE, body)


def heart_in_burst() -> str:
    body = art.halftone(SIZE, SIZE, 64, 9)
    body += art.star_burst(512, 512, 1004, 1004, spikes=12, valley=0.76, share=0.82, outline=18)
    body += bomb_centred(512, 520, 610, outline=1.15)
    return art.document(SIZE, SIZE, body)


def tilted_on_blue() -> str:
    body = f'<rect width="{SIZE}" height="{SIZE}" fill="{art.BLUE}"/>'
    # Rays behind the heart, in a lighter blue: comic motion that fades to nothing at a small size.
    body += (f'<path d="{art.burst_points(512, 560, 900, 900, 14, 0.12, 1)}" fill="{art.WHITE}" '
             f'fill-opacity="0.2"/>')
    body += f'<g transform="rotate(-13 512 512)">{bomb_centred(512, 520, 870, outline=1.1)}</g>'
    return art.document(SIZE, SIZE, body)


CANDIDATES = {
    "a-heart-on-yellow": ("A", heart_on_yellow),
    "b-heart-in-burst": ("B", heart_in_burst),
    "c-tilted-on-blue": ("C", tilted_on_blue),
}


def rounded(picture: Image.Image, size: int) -> tuple[Image.Image, Image.Image]:
    """The icon at `size`, and the mask of an iPhone's rounded corners (about 22 percent of the width)."""
    shown = picture.resize((size, size), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size * 4 - 1, size * 4 - 1], radius=round(size * 4 * 0.2237), fill=255)
    return shown, mask.resize((size, size), Image.Resampling.LANCZOS)


def contact_sheet(pictures: list[tuple[str, Image.Image]]) -> Image.Image:
    gap, label = 80, 110
    column = SHEET_SIZES[0]
    width = gap + len(pictures) * (column + gap)
    top_of = [gap + label]
    for size in SHEET_SIZES[:-1]:
        top_of.append(top_of[-1] + size + gap)
    # A last row on a dark page, as on a home screen at night.
    dark_top = top_of[-1] + SHEET_SIZES[-1] + gap
    height = dark_top + 180 + 2 * gap
    sheet = Image.new("RGB", (width, height), "#ECECEF")
    draw = ImageDraw.Draw(sheet)
    draw.rectangle([0, dark_top, width, height], fill="#1C1C1E")
    font = ImageFont.truetype(str(art.FONTS / art.FONT_FILES["body"]), 64)
    for index, (name, picture) in enumerate(pictures):
        left = gap + index * (column + gap)
        draw.text((left + column / 2, gap + 30), name, font=font, fill=art.INK, anchor="mm")
        for size, top in zip(SHEET_SIZES, top_of):
            shown, mask = rounded(picture, size)
            sheet.paste(shown, (left + (column - size) // 2, top), mask)
        x = left + column // 2 - 180
        for size, offset in ((180, 0), (60, 300)):
            shown, mask = rounded(picture, size)
            sheet.paste(shown, (x + offset, dark_top + gap + (180 - size) // 2), mask)
    return sheet


def main() -> int:
    args = art.arguments(__doc__)
    pictures, sources, for_sheet = {}, {}, []
    for name, (letter, draw) in CANDIDATES.items():
        svg = draw()
        image = art.render(svg)
        pictures[f"icons/{name}.png"] = image
        sources[f"icons/{name}.svg"] = svg
        for_sheet.append((f"{letter}  ·  {name[2:].replace('-', ' ')}", image))
    pictures["icons/contact-sheet.png"] = contact_sheet(for_sheet)
    return art.finish(pictures, sources, args.out, args.check)


if __name__ == "__main__":
    sys.exit(main())
