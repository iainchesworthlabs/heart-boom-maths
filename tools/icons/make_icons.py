#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw the app icon: the heart bomb with its face on the yellow page. This script is the source of every icon file.

    python3 tools/icons/make_icons.py                 write the files into the repository
    python3 tools/icons/make_icons.py --check         fail when a file differs from the drawing
    python3 tools/icons/make_icons.py --out DIR       write or check under another folder

    apps/game/ios/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png          the game on iPhone and iPad
    apps/ios/packaging/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png     the one-screen stub of apps/ios
    apps/game/android/res/drawable/ic_launcher_foreground.xml                  Android adaptive icon, the heart bomb
    apps/game/android/res/drawable/ic_launcher_background.xml                  Android adaptive icon, the page behind it
    docs/assets/img/icon.png                                                   the website

The iOS pictures are full squares with no alpha channel, as the App Store requires: the device rounds the corners. The
script refuses to write a drawing that the rounded corners, or the mask of an Android launcher, would cut.

Needs `pip install resvg-py fonttools pillow` (see tools/store/heart_art.py). CI does not have these and does not run it:
run --check by hand after a change to the character, the colours or this file.
"""

from __future__ import annotations

import argparse
import io
import re
import sys
from pathlib import Path
from xml.etree import ElementTree

import resvg_py
from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "store"))
import heart_art as art  # noqa: E402

IOS_ICONS = (
    "apps/game/ios/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png",
    "apps/ios/packaging/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png",
)
SITE_ICON = "docs/assets/img/icon.png"
SITE_ICON_SIZE = 256
ANDROID_FOREGROUND = "apps/game/android/res/drawable/ic_launcher_foreground.xml"
ANDROID_BACKGROUND = "apps/game/android/res/drawable/ic_launcher_background.xml"

SIZE = 1024
DOT_GRID = 64
DOT_RADIUS = 9
BOMB_SIZE = 880  # the width of the heart bomb's 120 grid on the 1024 square
OUTLINE = 1.08  # a little heavier than in the game, so that the lines hold at a small size

# The corner of an iOS icon is about this share of its width. The drawing keeps this far inside the rounded square.
IOS_CORNER = 0.2237
IOS_MARGIN = 32

# An Android adaptive icon is drawn on 108 dp. A launcher shows the middle 72 dp at most, and may cut that to any shape
# that holds a circle 66 dp across, so the whole drawing, the star of the fuse included, stays inside that circle.
ANDROID_CANVAS = 108
ANDROID_VISIBLE = 72
ANDROID_SAFE_RADIUS = 33
ANDROID_BOMB_SIZE = 58.2
# The point of the 120 grid that goes in the middle. The star reaches far to the top right, so this is a little right of
# and above the middle of the heart: the heart sits 2 dp left of centre and can be drawn larger.
ANDROID_CENTRE = (60, 52)


def ios_bomb() -> str:
    # On its 120 grid the drawing, spark and outlines included, is centred on about (56.5, 54.5).
    unit = BOMB_SIZE / 120
    return art.heart_bomb(SIZE / 2 - 56.5 * unit, 524 - 54.5 * unit, BOMB_SIZE, face=True, outline=OUTLINE)


def android_bomb() -> str:
    unit = ANDROID_BOMB_SIZE / 120
    middle = ANDROID_CANVAS / 2
    return art.heart_bomb(middle - ANDROID_CENTRE[0] * unit, middle - ANDROID_CENTRE[1] * unit, ANDROID_BOMB_SIZE,
                          face=True, outline=OUTLINE)


def icon_svg() -> str:
    return art.document(SIZE, SIZE, art.halftone(SIZE, SIZE, DOT_GRID, DOT_RADIUS) + ios_bomb())


def cut_off(body: str, canvas: int, pixels: int, shown: Image.Image) -> bool:
    """Whether any of the drawing falls outside the white part of `shown`, a mask `pixels` square."""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{pixels}" height="{pixels}" '
           f'viewBox="0 0 {canvas} {canvas}">{body}</svg>')
    drawn = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg)))).convert("RGBA").getchannel("A")
    return ImageChops.multiply(drawn, ImageChops.invert(shown)).point(lambda value: 255 if value > 8 else 0).getbbox() \
        is not None


def check_masks() -> list[str]:
    problems = []
    rounded = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(rounded).rounded_rectangle([IOS_MARGIN, IOS_MARGIN, SIZE - IOS_MARGIN - 1, SIZE - IOS_MARGIN - 1],
                                              radius=round(SIZE * IOS_CORNER) - IOS_MARGIN, fill=255)
    if cut_off(ios_bomb(), SIZE, SIZE, rounded):
        problems.append("the drawing comes too close to the rounded corners of the iOS icon")
    pixels = ANDROID_CANVAS * 10
    circle = Image.new("L", (pixels, pixels), 0)
    low, high = pixels / 2 - ANDROID_SAFE_RADIUS * 10, pixels / 2 + ANDROID_SAFE_RADIUS * 10
    ImageDraw.Draw(circle).ellipse([low, low, high, high], fill=255)
    if cut_off(android_bomb(), ANDROID_CANVAS, pixels, circle):
        problems.append("the drawing leaves the safe circle of the Android adaptive icon")
    return problems


def android_vector(what: str, content: list[str]) -> str:
    return "\n".join([
        '<?xml version="1.0" encoding="utf-8"?>',
        # The licence line of the file being written, not of this script, which REUSE would otherwise read here.
        # REUSE-IgnoreStart
        "<!-- SPDX-License-Identifier: GPL-3.0-or-later -->",
        # REUSE-IgnoreEnd
        f"<!-- {what}",
        "     Written by tools/icons/make_icons.py: change the script and run it, not this file. -->",
        '<vector xmlns:android="http://schemas.android.com/apk/res/android"',
        f'    android:width="{ANDROID_CANVAS}dp"',
        f'    android:height="{ANDROID_CANVAS}dp"',
        f'    android:viewportWidth="{ANDROID_CANVAS}"',
        f'    android:viewportHeight="{ANDROID_CANVAS}">',
        *content,
        "</vector>",
    ]) + "\n"


def android_path(attributes: list[tuple[str, str]], indent: str) -> list[str]:
    lines = [f"{indent}<path"]
    lines += [f'{indent}    android:{name}="{value}"' for name, value in attributes]
    lines[-1] += " />"
    return lines


# SVG attribute: the attribute of an Android vector path that means the same.
ANDROID_NAMES = {
    "fill": "fillColor",
    "fill-opacity": "fillAlpha",
    "stroke": "strokeColor",
    "stroke-width": "strokeWidth",
    "stroke-linejoin": "strokeLineJoin",
    "stroke-linecap": "strokeLineCap",
    "d": "pathData",
}


def foreground_xml() -> str:
    """The heart bomb of heart_art.py as an Android vector: one group of paths."""
    group = ElementTree.fromstring(android_bomb())
    x, y, scale = re.fullmatch(r"translate\((\S+) (\S+)\) scale\((\S+)\)", group.get("transform")).groups()
    content = [
        "    <group",
        f'        android:translateX="{x}"',
        f'        android:translateY="{y}"',
        f'        android:scaleX="{scale}"',
        f'        android:scaleY="{scale}">',
    ]
    for path in group:
        # Anything this does not know how to write must stop the script, not vanish from the Android icon.
        unknown = set(path.attrib) - set(ANDROID_NAMES)
        if path.tag != "path" or unknown:
            raise ValueError(f"cannot write <{path.tag}> {sorted(unknown)} as an Android vector")
        content += android_path([(ANDROID_NAMES[name], path.get(name)) for name in ANDROID_NAMES
                                 if path.get(name) not in (None, "none")], "        ")
    content.append("    </group>")
    return android_vector("The front layer of the launcher icon: the heart bomb, inside the 66 dp safe circle.", content)


def background_xml() -> str:
    """The yellow page and its dots, at the size they have on the iOS icon when 72 dp of this layer are showing."""
    per_unit = ANDROID_VISIBLE / SIZE
    grid, radius = DOT_GRID * per_unit, DOT_RADIUS * per_unit
    first = ((ANDROID_CANVAS - ANDROID_VISIBLE) / 2 + grid / 2) % grid
    centres = []
    while first + len(centres) * grid < ANDROID_CANVAS:
        centres.append(first + len(centres) * grid)
    content = android_path([("fillColor", art.YELLOW),
                            ("pathData", f"M0,0h{ANDROID_CANVAS}v{ANDROID_CANVAS}h-{ANDROID_CANVAS}z")], "    ")
    # One path to a row: a single path of every dot is longer than the resource compiler accepts.
    for cy in centres:
        dots = "".join(f"M{cx - radius:.3f},{cy:g}a{radius:.3f},{radius:.3f} 0 1,0 {2 * radius:.3f},0"
                       f"a{radius:.3f},{radius:.3f} 0 1,0 {-2 * radius:.3f},0z" for cx in centres)
        content += android_path([("fillColor", art.DOTS), ("pathData", dots)], "    ")
    return android_vector("The back layer of the launcher icon: the yellow page with its halftone dots.", content)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=ROOT, help="the folder to write or check (default: the repository)")
    parser.add_argument("--check", action="store_true", help="fail when a file differs from the drawing")
    args = parser.parse_args()

    problems = check_masks()
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1
    icon = art.render(icon_svg())
    pictures = {name: icon for name in IOS_ICONS}
    pictures[SITE_ICON] = icon.resize((SITE_ICON_SIZE, SITE_ICON_SIZE), Image.Resampling.LANCZOS)
    sources = {ANDROID_FOREGROUND: foreground_xml(), ANDROID_BACKGROUND: background_xml()}
    return art.finish(pictures, sources, args.out, args.check)


if __name__ == "__main__":
    sys.exit(main())
