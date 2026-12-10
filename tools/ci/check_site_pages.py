#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check the built site: the pages are plain HTML, load nothing from other sites, and link to files that exist.

    python3 tools/ci/check_site_pages.py [--site site] [--app] [--root .]

Without --site it builds the site with `mkdocs build --strict` into a temporary folder (it needs the packages of
requirements/docs.txt) and checks that. With --site it checks a folder that is already built. --app also requires the
web version of the game under app/, which docs.yml puts there after the build; the files of app/ are the game's and are
checked by tools/ci/check_web_site.py, not here.

Every page except 404.html

- has a <title>, exactly one <h1>, lang="en-AU" and a canonical address;
- links to a file that exists, with an anchor that exists in it. Links that start with "/" are the company shell's
  (/, /support/, /games/theme.css ...) and are not followed, but none of them may start with /heart-boom-maths/ (the
  pages must work under a preview address, so they use relative links). An absolute link is allowed to the hosts of
  ALLOWED_HOSTS only. A link to app/ is not followed without --app;
- has no <script> except a JSON-LD data block, no <style> and no style= attribute (a preview blocks every script);
- loads nothing from another host, in its HTML or its style sheets, and has no mailto: link except to the company's
  support address;
- gives every <img> an alt attribute (alt="" for a picture that only decorates; any other alt is a description of at
  least 10 characters, not a file name), and a width and a height in pixels, of the same shape as the file for a PNG or
  a WebP, so the page does not shift as the picture loads. Whether the alt text is true of the picture is for a person
  to check: look at each picture before writing its alt.

The addresses that the store listing and the app print exist: /, privacy/ and support/. They never move.

And the home page has the words of the copy deck, docs/site/landing.md: each heading, paragraph, caption and button
label of the deck is on the page as it is written there, except the parts named in DECK_OPTIONAL.
"""

from __future__ import annotations

import argparse
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[2]
SLUG = "heart-boom-maths"
FIXED = ["index.html", "privacy/index.html", "support/index.html", "theme.css", "icl-app.json", "assets/icl.css",
         "assets/heart-boom-maths.css", "assets/img/icon.png", "assets/img/social-card.png"]
STYLE_SHEETS = ("theme.css", "assets/heart-boom-maths.css", "assets/icl.css")
ALLOWED_HOSTS = {"github.com", "www.gnu.org", "www.apple.com"}
# The one address the owner publishes. No other address, and nobody's own, goes on a page.
SUPPORT_MAILTO = "mailto:support@iainchesworthlabs.com"
APP_PREFIX = "app/"  # the web version of the game, added by docs.yml after the build
DECK = Path("docs/site/landing.md")
# Parts of the deck that the page may leave out: the deck says when they are true (docs/index.md says why).
DECK_OPTIONAL = {"iCloud sync, if you want it"}
MIN_ALT = 10
FILE_NAME = re.compile(r"[.](png|jpe?g|gif|svg|webp|avif)", re.IGNORECASE)
PNG_SIGNATURE = bytes([0x89]) + b"PNG" + bytes([0x0D, 0x0A, 0x1A, 0x0A])


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self._in_script = False
        self.h1 = 0
        self.lang = ""
        self.canonical = ""
        self.ids: set[str] = set()
        self.refs: list[tuple[str, str, str]] = []  # (tag, attribute, value)
        self.scripts: list[str] = []  # the type of each <script>
        self.styles = 0
        self.style_attrs = 0
        self.images: list[dict[str, str | None]] = []  # src, alt (None when absent), width, height of each <img>
        self.text: list[str] = []

    def handle_starttag(self, tag, attrs):  # noqa: ANN001, ANN201
        a = {k: (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang", "")
        if tag == "title":
            self._in_title = True
        if tag == "h1":
            self.h1 += 1
        if tag == "script":
            self._in_script = True
            self.scripts.append(a.get("type", ""))
        if tag == "style":
            self.styles += 1
        if tag == "img":
            self.images.append({"src": a.get("src", ""), "alt": a["alt"] if "alt" in a else None,
                                "width": a.get("width"), "height": a.get("height")})
        if "style" in a:
            self.style_attrs += 1
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "a" and a.get("name"):
            self.ids.add(a["name"])
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href", "")
            return
        for attribute in ("href", "src"):
            if attribute in a:
                self.refs.append((tag, attribute, a[attribute]))
        if "srcset" in a:
            for part in a["srcset"].split(","):
                if part.strip():
                    self.refs.append((tag, "srcset", part.split()[0]))

    def handle_endtag(self, tag):  # noqa: ANN001, ANN201
        if tag == "title":
            self._in_title = False
        if tag == "script":
            self._in_script = False

    def handle_data(self, data):  # noqa: ANN001, ANN201
        if self._in_title:
            self.title += data
        elif not self._in_script:
            self.text.append(data)


def parse(path: Path) -> Page:
    page = Page()
    page.feed(path.read_text(encoding="utf-8"))
    return page


def target_file(site: Path, page_file: Path, link: str) -> Path | None:
    """The file a relative link names, or None when it leaves the site."""
    path = unquote(urlparse(link).path)
    page_file = page_file.resolve()
    target = (page_file.parent / path).resolve() if path else page_file
    try:
        target.relative_to(site.resolve())
    except ValueError:
        return None
    if target.is_dir():
        target = target / "index.html"
    return target


def is_app_path(site: Path, page_file: Path, link: str) -> bool:
    path = unquote(urlparse(link).path)
    target = (page_file.resolve().parent / path).resolve()
    app = (site / APP_PREFIX).resolve()
    return target == app or app in target.parents


def png_size(head: bytes) -> tuple[int, int] | None:
    if len(head) < 24 or not head.startswith(PNG_SIGNATURE) or head[12:16] != b"IHDR":
        return None
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def webp_size(head: bytes) -> tuple[int, int] | None:
    """The size in the header of a WebP file, in each of its three forms (lossy, lossless, extended)."""
    if len(head) < 30 or head[:4] != b"RIFF" or head[8:12] != b"WEBP":
        return None
    form = head[12:16]
    if form == b"VP8 ":
        width, height = struct.unpack("<HH", head[26:30])
        return width & 0x3FFF, height & 0x3FFF
    if form == b"VP8L":
        bits = int.from_bytes(head[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if form == b"VP8X":
        return int.from_bytes(head[24:27], "little") + 1, int.from_bytes(head[27:30], "little") + 1
    return None


def picture_size(path: Path) -> tuple[int, int] | None:
    try:
        with path.open("rb") as handle:
            head = handle.read(32)
    except OSError:
        return None
    return png_size(head) or webp_size(head)


def check_images(site: Path, path: Path, page: Page) -> list[str]:
    where = path.relative_to(site).as_posix()
    problems: list[str] = []
    for image in page.images:
        src = image["src"] or "(no src)"
        alt = image["alt"]
        if alt is None:
            problems.append(f'{where}: {src}: <img> has no alt attribute (alt="" if it only decorates)')
        elif alt.strip():
            if FILE_NAME.search(alt):
                problems.append(f"{where}: {src}: the alt text looks like a file name; describe what the picture shows")
            elif len(alt.strip()) < MIN_ALT:
                problems.append(f"{where}: {src}: the alt text is shorter than {MIN_ALT} characters; describe what the picture shows")
        elif alt != "":
            problems.append(f'{where}: {src}: write alt="" for a decorative picture, not a space')
        sizes = []
        for name in ("width", "height"):
            value = image[name]
            if value is None or not value.isdigit() or int(value) <= 0:
                problems.append(f"{where}: {src}: <img> needs a {name} in pixels, so the page does not shift as it loads")
            else:
                sizes.append(int(value))
        if len(sizes) == 2 and image["src"] and not urlparse(image["src"]).scheme and not image["src"].startswith("/"):
            target = target_file(site, path, image["src"])
            real = picture_size(target) if target is not None and target.is_file() else None
            if real and abs(sizes[0] / sizes[1] - real[0] / real[1]) > 0.02 * real[0] / real[1]:
                problems.append(f"{where}: {src}: width {sizes[0]} and height {sizes[1]} are not the shape of the picture ({real[0]} by {real[1]})")
    return problems


def plain_text(text: str) -> str:
    return " ".join(text.split())


def deck_strings(deck: str) -> list[str]:
    """The words of the copy deck that go on the home page: headings of features and platforms, paragraphs, captions
    and button labels. Comments are for the person who builds the page, and the "##" headings name parts of the page."""
    text = re.sub(r"<!--.*?-->", "", deck, flags=re.S)
    found: list[str] = []
    section = ""
    skipping = False
    for block in re.split(r"\n\s*\n", text):
        lines = [line.strip() for line in block.strip().splitlines() if line.strip()]
        if not lines:
            continue
        if lines[0].startswith("## "):
            section = lines[0][3:]
            skipping = False
            lines = lines[1:]
            if not lines:
                continue
        elif lines[0].startswith("### "):
            heading = lines[0][4:]
            skipping = heading in DECK_OPTIONAL
            if not skipping:
                found.append(heading)
            lines = lines[1:]
            if not lines:
                continue
        if skipping or section in ("", "Landing page copy"):
            continue
        if section == "Buttons":
            rows = [line.strip("|").split("|") for line in lines if line.startswith("|")]
            found += [row[1].strip() for row in rows[2:] if len(row) > 1]
        elif section == "Screenshot captions":
            found += [re.sub(r"^\d+\.\s*", "", line) for line in lines]
        else:
            found.append(" ".join(lines))
    return [plain_text(item) for item in found]


def check_deck(site: Path, root: Path) -> list[str]:
    deck = root / DECK
    home = site / "index.html"
    if not deck.is_file() or not home.is_file():
        return [f"{DECK.as_posix()} or the home page is missing"]
    strings = deck_strings(deck.read_text(encoding="utf-8"))
    if not strings:
        return [f"{DECK.as_posix()}: no copy found in it"]
    text = plain_text(" ".join(parse(home).text))
    return [f"index.html: the copy deck's words are not on the page: {item!r} (change {DECK.as_posix()} and docs/index.md together)"
            for item in strings if item not in text]


def check_site(site: Path, root: Path, with_app: bool = False) -> list[str]:
    problems: list[str] = []
    for name in FIXED:
        if not (site / name).is_file():
            problems.append(f"{name}: is not in the built site (the store listing or the app prints it, or a page needs it)")
    if with_app and not (site / APP_PREFIX / "index.html").is_file():
        problems.append(f"{APP_PREFIX}index.html: the web version of the game is not in the site")
    pages = {p: parse(p) for p in sorted(site.rglob("*.html")) if p.relative_to(site).parts[0] != APP_PREFIX.rstrip("/")}
    for path, page in pages.items():
        where = path.relative_to(site).as_posix()
        if where == "404.html":
            continue
        if not page.title.strip():
            problems.append(f"{where}: no <title>")
        if page.h1 != 1:
            problems.append(f"{where}: has {page.h1} <h1>, not one")
        if not page.canonical:
            problems.append(f"{where}: no canonical address")
        if page.lang != "en-AU":
            problems.append(f'{where}: <html> needs lang="en-AU"')
        for kind in page.scripts:
            if kind != "application/ld+json":
                problems.append(f"{where}: has a <script>; the pages are script-free (a preview blocks scripts)")
        if page.styles or page.style_attrs:
            problems.append(f"{where}: has <style> or a style= attribute; put it in docs/assets/heart-boom-maths.css")
        problems.extend(check_images(site, path, page))
        for tag, attribute, value in page.refs:
            value = value.strip()
            if not value or value.startswith(("data:", "javascript:")):
                continue
            if value.startswith("mailto:"):
                if value != SUPPORT_MAILTO:
                    problems.append(f"{where}: {value}: the only email address a page gives is the support address")
                continue
            parts = urlparse(value)
            if parts.scheme in ("http", "https") or value.startswith("//"):
                if parts.scheme not in ("http", "https") or parts.netloc not in ALLOWED_HOSTS:
                    problems.append(f"{where}: {value}: not a link to a host this site may name ({', '.join(sorted(ALLOWED_HOSTS))})")
                elif tag != "a":
                    problems.append(f"{where}: {value}: loads something from another host")
                continue
            if value.startswith("/"):
                if value.startswith(f"/{SLUG}/"):
                    problems.append(f"{where}: {value}: write a relative link, so the page works under a preview address")
                continue
            if parts.scheme:
                problems.append(f"{where}: {value}: unknown link type")
                continue
            if not with_app and is_app_path(site, path, value):
                continue
            target = target_file(site, path, value)
            if target is None or not target.exists():
                problems.append(f"{where}: {value}: no such file in the built site")
                continue
            if parts.fragment and target.suffix == ".html":
                other = pages.get(target) or parse(target)
                if unquote(parts.fragment) not in other.ids:
                    problems.append(f"{where}: {value}: no anchor #{parts.fragment} in {target.name}")
    for name in STYLE_SHEETS:
        css = site / name
        if css.is_file():
            text = re.sub(r"/\*.*?\*/", "", css.read_text(encoding="utf-8"), flags=re.S)
            if re.search(r"@import|url\(\s*['\"]?(https?:)?//", text):
                problems.append(f"{name}: loads something with @import or an address; the site loads nothing from other sites")
    return problems + check_deck(site, root)


def build(root: Path, out: Path) -> int:
    result = subprocess.run([sys.executable, "-m", "mkdocs", "build", "--strict", "--quiet", "--site-dir", str(out)],
                            cwd=root, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        sys.stderr.write(result.stdout + result.stderr)
    return result.returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--site", type=Path, help="a site that is already built")
    parser.add_argument("--app", action="store_true", help="require the web version of the game under app/")
    args = parser.parse_args(argv)
    tmp = None
    site = args.site
    if site is None:
        if subprocess.run([sys.executable, "-c", "import mkdocs, material"], capture_output=True, check=False).returncode != 0:
            print("check_site_pages: mkdocs-material is not installed (pip install -r requirements/docs.txt): cannot build the site", file=sys.stderr)
            return 2
        tmp = tempfile.mkdtemp(prefix="hbm-site-")
        site = Path(tmp)
        if build(args.root, site) != 0:
            shutil.rmtree(tmp, ignore_errors=True)
            return 1
    try:
        problems = check_site(site, args.root, args.app)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    for problem in problems:
        print(f"::error::{problem}")
    if problems:
        return 1
    print("Site pages: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
