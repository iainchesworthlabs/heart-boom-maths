#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Take the App Store screenshots from the real game.

    python3 tools/store/make_screenshots.py                  write them under private/store-art/
    python3 tools/store/make_screenshots.py --out DIR        write under another folder
    python3 tools/store/make_screenshots.py --skip-build     use the program built last time
    python3 tools/store/make_screenshots.py --captions-only  only draw the captioned set again, from the plain one

    plain/<device>/        what the app shows, and nothing else
    captioned/<device>/    the pictures of the listing, each under its caption, on the game's yellow page

The captions are the "Screenshot captions" of docs/store/app-store.md, read from that file: change them there.

It builds a small program (tools/store/screenshots/) that links the game's own library, plays each scene with a
fixed seed and a clock it controls, and grabs the window. The names and scores in the pictures are made up. Needs what a
desktop build of the game needs (a Qt 6 kit named by ICL_QT_ROOT, CMake, Ninja and a C++23 compiler) and
`pip install pillow resvg-py fonttools`. It is a design tool, not part of the build, and CI does not run it. It has no
--check: the pictures are not committed, and text drawn by Qt differs between machines.

Each picture is drawn at six pixels to the point and scaled down, which smooths the edges that the software renderer leaves
rough. The result is a PNG with no alpha channel, as App Store Connect asks. The safe-area margins are those of the
device, so nothing sits under the Dynamic Island or the home indicator; the pictures show no status bar, because the game
hides it.
"""

from __future__ import annotations

import argparse
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import heart_art as art

ROOT = Path(__file__).resolve().parent.parent.parent
SOURCE = ROOT / "tools" / "store" / "screenshots"
TARGET = "heart_boom_maths_store_screenshots"
RENDER_SCALE = 6  # pixels to a point while drawing; every device scale (2 and 3) divides it

# name: (width and height in points, pixels to a point, safe area at the top and at the bottom in points)
DEVICES = {
    "iphone-6.9": (440, 956, 3, 62, 34),  # 1320 x 2868
    "iphone-6.3": (402, 874, 3, 62, 34),  # 1206 x 2622
    "ipad-13": (1032, 1376, 2, 24, 20),  # 2064 x 2752
    "android-phone": (360, 720, 3, 24, 16),  # 1080 x 2160: Google Play takes no shape taller than 2:1
}

LISTING = ROOT / "docs" / "store" / "app-store.md"
# The pictures of the captioned set, in the order of the captions in the listing. Each must show what its caption says.
SCREENS = ("01-play", "07-new-game", "08-times-tables", "02-streak", "03-alert", "09-look-again", "05-top10",
           "06-players")

PRESETS = {"Windows": "windows-msvc-release", "Linux": "linux-release", "Darwin": "macos-release"}


def vcvars_batch() -> Path:
    """The vcvars64.bat to use: HBM_VCVARS, else the Visual Studio that tools/dev/test.ps1 uses, else any vswhere finds.
    A full Visual Studio comes first, because a newer Build Tools compiler can reject code the project's compiler accepts."""
    if os.environ.get("HBM_VCVARS"):
        return Path(os.environ["HBM_VCVARS"])
    tail = Path("VC") / "Auxiliary" / "Build" / "vcvars64.bat"
    studio = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Microsoft Visual Studio" / "18"
    for edition in ("Community", "Professional", "Enterprise"):
        if (studio / edition / tail).is_file():
            return studio / edition / tail
    vswhere = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft Visual Studio" / "Installer" / "vswhere.exe"
    if vswhere.is_file():
        install = subprocess.run([str(vswhere), "-latest", "-products", "*", "-requires",
                                  "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"],
                                 capture_output=True, text=True, check=True).stdout.strip()
        if install and (Path(install) / tail).is_file():
            return Path(install) / tail
    sys.exit("No Visual Studio C++ toolset found: set HBM_VCVARS or run this from a developer shell")


def developer_environment() -> dict[str, str]:
    """The environment to build in. On Windows a plain shell has no compiler, so Visual Studio's variables are loaded."""
    env = dict(os.environ)
    if platform.system() != "Windows" or shutil.which("cl"):
        return env
    dump = subprocess.run(f'cmd /s /c ""{vcvars_batch()}" >nul && set"', capture_output=True, text=True, check=True).stdout
    loaded = {}
    for line in dump.splitlines():
        name, separator, value = line.partition("=")
        if separator and name:
            # Windows names are not case sensitive, and two spellings of PATH in one environment confuse the programs.
            loaded[name.upper()] = value
    return loaded


def build(build_dir: Path, env: dict[str, str]) -> None:
    configure = [
        "cmake", "--preset", PRESETS[platform.system()], "-B", str(build_dir),
        "-DHEART_BOOM_MATHS_BUILD_GAME=ON", "-DHEART_BOOM_MATHS_BUILD_TESTS=OFF",
        # No profiler and so no package from vcpkg: the game needs Qt only.
        "-DICL_ENABLE_TRACY=OFF", "-DVCPKG_MANIFEST_FEATURES=", "-DVCPKG_MANIFEST_MODE=OFF",
        f"-DCMAKE_PROJECT_heart_boom_maths_INCLUDE={(SOURCE / 'inject.cmake').as_posix()}",
    ]
    subprocess.run(configure, cwd=ROOT, env=env, check=True)
    subprocess.run(["cmake", "--build", str(build_dir), "--target", TARGET], cwd=ROOT, env=env, check=True)


def take(build_dir: Path, name: str, out: Path, env: dict[str, str]) -> None:
    width, height, scale, top, bottom = DEVICES[name]
    program = build_dir / (TARGET + (".exe" if platform.system() == "Windows" else ""))
    raw = build_dir / "raw" / name
    shutil.rmtree(raw, ignore_errors=True)
    run_env = dict(env)
    run_env.update({
        "QT_QPA_PLATFORM": "offscreen",
        "QT_QUICK_BACKEND": "software",
        "QSG_RENDER_LOOP": "basic",
        "QT_QPA_FONTDIR": str(ROOT / "apps" / "game" / "fonts"),
        "QT_SCALE_FACTOR": str(RENDER_SCALE),
    })
    qt_root = run_env.get("ICL_QT_ROOT")
    if qt_root:
        run_env["PATH"] = str(Path(qt_root) / "bin") + os.pathsep + run_env.get("PATH", "")
    subprocess.run([str(program), str(raw), str(width), str(height), str(top), str(bottom)], env=run_env, check=True)

    final = (width * scale, height * scale)
    plain = out / "plain" / name
    plain.mkdir(parents=True, exist_ok=True)
    for picture in sorted(raw.glob("*.png")):
        with Image.open(picture) as image:
            if image.size != (width * RENDER_SCALE, height * RENDER_SCALE):
                sys.exit(f"{picture} is {image.size}, not {RENDER_SCALE} pixels to the point")
            image.convert("RGB").resize(final, Image.Resampling.LANCZOS).save(plain / picture.name, optimize=True)
        print(f"wrote {plain / picture.name} ({final[0]} x {final[1]})")


def captions() -> dict[str, str]:
    """The caption of each picture, from the numbered list under "Screenshot captions" in the store listing."""
    block = re.search(r"<!-- store-field: screenshot-captions -->\s*```text\n(.*?)```",
                      LISTING.read_text(encoding="utf-8"), re.DOTALL)
    words = re.findall(r"^\d+\.\s+(.+?)\s*$", block.group(1), re.MULTILINE) if block else []
    if len(words) != len(SCREENS):
        sys.exit(f"{LISTING} has {len(words)} screenshot captions, and there are {len(SCREENS)} pictures")
    return dict(zip(SCREENS, words))


def two_lines(words: str) -> list[str]:
    """The caption broken at the space that leaves the longer line shortest."""
    parts = words.split()
    breaks = [[" ".join(parts[:at]), " ".join(parts[at:])] for at in range(1, len(parts))]
    return min(breaks, key=lambda lines: max(art.text_width(line, 100) for line in lines), default=[words])


def captioned(picture: Path, lines: list[str], corner_points: float, points_wide: int) -> Image.Image:
    """The screenshot, outlined with a hard shadow like the game's cards, under a card with the words."""
    with Image.open(picture) as image:
        screen = image.convert("RGB")
    width, height = screen.size
    tablet = width / height > 0.6
    margin = round(width * 0.065)
    card_top = round(height * 0.032)
    card_height = round(height * (0.115 if tablet else 0.125))
    card_width = width - 2 * margin
    outline = round(width * (0.008 if tablet else 0.011))
    shadow = round(outline * 1.6)

    # The largest type, at most two fifths of the card's height, at which the widest line fits the card.
    size = card_height * (0.40 if len(lines) > 1 else 0.58)
    widest = max(art.text_width(line, size, spacing=size * 0.03) for line in lines)
    size *= min(1.0, (card_width * 0.88) / widest)

    shot_top = card_top + card_height + round(height * 0.03)
    shot_height = height - shot_top - round(height * 0.028)
    shot_width = round(shot_height * width / height)
    left = (width - shot_width) // 2
    radius = round(corner_points / points_wide * shot_width)

    dot = width / (132 if tablet else 110)
    body = art.halftone(width, height, dot, dot * 0.133)
    body += art.card(margin, card_top, card_width, card_height, radius=card_height * 0.17, border=outline,
                     shadow=shadow)
    line_height = size * 1.02
    first = card_top + card_height / 2 - line_height * (len(lines) - 1) / 2 + size * 0.36
    for index, line in enumerate(lines):
        colour = art.RED if index == 0 else art.BLUE
        body += art.text(line, width / 2, first + index * line_height, size, colour, spacing=size * 0.03)
    # The shadow and the outline round the screenshot, which is pasted inside them.
    body += (f'<rect x="{left - outline + shadow}" y="{shot_top - outline + shadow}" width="{shot_width + 2 * outline}" '
             f'height="{shot_height + 2 * outline}" rx="{radius + outline}" fill="{art.INK}"/>'
             f'<rect x="{left - outline}" y="{shot_top - outline}" width="{shot_width + 2 * outline}" '
             f'height="{shot_height + 2 * outline}" rx="{radius + outline}" fill="{art.INK}"/>')
    page = art.render(art.document(width, height, body))

    shown = screen.resize((shot_width, shot_height), Image.Resampling.LANCZOS)
    mask = Image.new("L", (shot_width * 2, shot_height * 2), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, shot_width * 2 - 1, shot_height * 2 - 1], radius=radius * 2, fill=255)
    page.paste(shown, (left, shot_top), mask.resize(shown.size, Image.Resampling.LANCZOS))
    return page


def caption(name: str, out: Path) -> None:
    points_wide = DEVICES[name][0]
    corner = 24 if name.startswith("ipad") else 52  # the corner of the screen, in points, near enough
    target = out / "captioned" / name
    target.mkdir(parents=True, exist_ok=True)
    for stem, words in captions().items():
        picture = out / "plain" / name / f"{stem}.png"
        if not picture.is_file():
            sys.exit(f"missing: {picture}")
        captioned(picture, two_lines(words), corner, points_wide).save(target / picture.name, optimize=True)
        print(f"wrote {target / picture.name}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=ROOT / "private" / "store-art")
    parser.add_argument("--build-dir", type=Path, default=ROOT / "build" / "store-screenshots")
    parser.add_argument("--device", choices=sorted(DEVICES), action="append", help="one device (default: all)")
    parser.add_argument("--skip-build", action="store_true", help="use the program built last time")
    parser.add_argument("--captions-only", action="store_true", help="caption the plain pictures taken before")
    args = parser.parse_args()

    out = args.out.resolve()
    devices = args.device or list(DEVICES)
    if not args.captions_only:
        env = developer_environment()
        build_dir = args.build_dir.resolve()
        if not args.skip_build:
            build(build_dir, env)
        for name in devices:
            take(build_dir, name, out, env)
    for name in devices:
        caption(name, out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
