#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fail when the public copy or a project document breaks a rule of ASD-STE100 (Simplified Technical English) that a script can test.

    python3 tools/ci/check_ste.py [--root DIR] [--files PAGE ...] [--counts]
    python3 tools/ci/check_ste.py --self-test

Ported from tools/ci/check_ste.py of iainchesworthlabs/virtual-serial-studio. docs/writing-style.md is the writer's
guide: what the rules are, how they apply here, and what a script cannot check.

It reads two groups of text:

  - The public copy: the pages of PAGES, and in docs/store/app-store.md the blocks that go into App Store Connect (the fenced
    block after each `<!-- store-field: NAME -->` comment). All the rules apply.
  - The project documents: each file that DOCUMENTS matches, with the notes of docs/store/app-store.md, but not NOT_CHECKED.
    The rules of PUBLIC_ONLY do not apply, because they are about what the copy says and not about its English.

--files limits the run to the named public pages of docs/. --counts prints the length of each store field.

The check reads the text of a page the way a person does. It leaves out the front matter, comments, headings, code (fenced and inline,
and an inline code span counts as one word) and the targets of links, and it reads the text inside HTML blocks and the alt text of
pictures. It tests these rules:

  - A sentence has at most 25 words, and at most 20 words in a step (an item of a numbered list). Sentence length has no exceptions.
  - A paragraph has at most 6 sentences. Paragraph length has no exceptions.
  - No contractions.
  - No progressive tense (is, are, was or were with a word that ends in -ing) and no perfect tense (has, have or had with a past participle).
  - No would, could, might, should, shall or may. Use must, can, will or an if clause.
  - No Latin abbreviations (e.g., i.e., etc., vs, via) and no "and/or".
  - No semicolon and no long dash.
  - None of the words and phrases of AVOID below, each with what to write instead.

For the App Store it also tests that every field of REQUIRED_FIELDS is there and that each field keeps to its limit
(FIELD_LIMITS).

The word rules have exceptions. An exception of tools/docs/ste_exceptions.json names one file and the words around the
word and says why the text has to stay: a label that the game shows, quoted exactly. An exception that matches nothing
fails the check, so the list stays what the pages need.

STE has a dictionary of approved words and meanings. It is a licensed document and is not in this repository, so the check does not
test words against it, and passing this check is not conformance with STE. A person still reads the text for the rules that a
script cannot test (an article before each noun, the active voice, one instruction in each sentence, one meaning for each word).

Exit status 0 when the copy passes, 1 when it does not, 2 when it cannot be read.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGES = ("index.md", "privacy.md", "support.md", "site/landing.md")
STORE_PAGE = "store/app-store.md"
DOCUMENTS = ("*.md", "docs/**/*.md", "changelog.d/*.md")
NOT_CHECKED = {
    "CHANGELOG.md": "changelog_tool.py assembles it from the fragments of changelog.d, which are checked",
    "docs/writing-style.md": "it quotes the words that the rules forbid",
}
EXCEPTIONS = Path("tools/docs/ste_exceptions.json")

SENTENCE_WORDS = 25
STEP_WORDS = 20
PARAGRAPH_SENTENCES = 6

# App Store Connect limits: (most, unit).
FIELD_LIMITS = {
    "name": (30, "characters"),
    "subtitle": (30, "characters"),
    "promotional-text": (170, "characters"),
    "description": (4000, "characters"),
    "keywords": (100, "bytes"),
    "whats-new": (4000, "characters"),
    "review-notes": (4000, "bytes"),
}
REQUIRED_FIELDS = (*FIELD_LIMITS, "screenshot-captions")
NOT_PROSE_FIELDS = {"keywords"}
FIELD_MARKER = re.compile(r"^<!--\s*store-field:\s*([a-z-]+)\s*-->$")
OPEN_MARKER = re.compile(r"\[OPEN:", re.IGNORECASE)

# Word or phrase, and what to do instead. The first group is the list of the original checker. The others are this
# project's; they are not taken from the STE dictionary.
_WRITE = {
    "ensure": "make sure",
    "utilise": "use",
    "utilize": "use",
    "begin": "start",
    "commence": "start",
    "prior to": "before",
    "in order to": "to",
    "subsequently": "after that",
    "additionally": "also",
    "furthermore": "also",
    "moreover": "also",
    "whilst": "while",
    "amongst": "among",
    "numerous": "many",
    "sufficient": "enough",
    "obtain": "get",
    # Plain words.
    "choose": "select",
    "enable": "turn on",
    "disable": "turn off",
    "allow": "let",
    "perform": "do",
    "rather than": "not",
    "suggest": "recommend",
    # One word for one thing.
    "grown-up": "adult",
    "grown-ups": "adults",
    "kid": "child",
    "kids": "children",
    "arithmetic problem": "sum",
    "number sentence": "sum",
    # Idioms.
    "against the clock": "with a timer",
    "pick up where": "continue",
}
_LEAVE_OUT = ("please", "simply", "just", "actually", "very")
# iCloud sync can copy names off the device, so none of these is true.
_OVERCLAIMS = (
    "never leave the device", "never leaves the device", "never leaves your device", "nothing leaves the device",
    "nothing leaves your device",
)
AVOID = {
    **{word: f"use {instead!r}" for word, instead in _WRITE.items()},
    **{word: "leave it out" for word in _LEAVE_OUT},
    **{phrase: "it is not true with iCloud sync; say what stays on the device and name the exception" for phrase in _OVERCLAIMS},
    "designer": "the copy does not say who designed the game",
    "designed by": "the copy does not say who designed the game",
}
# The words that only the public copy cannot use. A project document can say "Kids Category" or name the designer's work.
PUBLIC_ONLY = {"kid", "kids", "designer", "designed by", *_OVERCLAIMS}
MODALS = ("would", "could", "might", "should", "shall", "may")
BE = r"(?:is|are|was|were|be|been|being|am)"
# Words that end in -ing and are not a verb form.
NOT_PARTICIPLES = {
    "thing", "nothing", "something", "anything", "everything", "string", "king", "ring", "spring", "wing", "sing", "ping", "bing",
    "evening", "morning", "ceiling", "darling", "sibling", "viking",
}
IRREGULAR = (
    "been become begun broken brought built chosen come dealt done drawn driven eaten fallen felt found flown forgotten given gone "
    "gotten grown heard held hidden kept known laid led left lost made meant met paid read run said seen sent shown shut sold spent "
    "spoken stood stolen taken thought thrown told understood woken won worn written"
).split()
# Words that end in -ed after has, have or had and are a noun or an adjective, not a past participle.
NOT_PAST_PARTICIPLES = {
    "need", "speed", "feed", "seed", "deed", "bed", "red", "shed", "hundred", "indeed", "weed", "breed",
    "limited", "unlimited", "advanced", "detailed", "mixed",
}

CONTRACTION = re.compile(
    r"\b(?:\w+n't|\w+'(?:re|ve|ll|d|m)|(?:it|that|there|here|let|what|who|how|where|when|he|she)'s)\b", re.IGNORECASE
)
PROGRESSIVE = re.compile(rf"\b{BE}\s+(?:not\s+)?([a-z]+ing)\b", re.IGNORECASE)
PERFECT = re.compile(
    r"\b(?:has|have|had)\s+(?:not\s+|never\s+|already\s+|also\s+|just\s+|still\s+)?(" + "|".join(IRREGULAR) + r"|[a-z]+ed)\b",
    re.IGNORECASE,
)
MODAL = re.compile(r"\b(" + "|".join(MODALS) + r")\b", re.IGNORECASE)
LATIN = re.compile(r"(?<!\w)(e\.g\.|i\.e\.|etc\.?|and/or|vs\.?|via)(?!\w)", re.IGNORECASE)
AVOID_WORD = re.compile(r"(?<![\w-])(" + "|".join(re.escape(w) for w in AVOID) + r")(?![\w-])", re.IGNORECASE)
PUNCTUATION = re.compile("[;\u2013\u2014]")

BREAK = "\x00"
BLOCK_TAG = re.compile(
    r"</?(?:p|li|ul|ol|div|section|article|figure|figcaption|header|footer|nav|aside|main|br|hr|table|thead|tbody|tr|td|th|"
    r"dl|dt|dd|details|summary|blockquote|pre|form|label|button|select|option|input|textarea|picture|source)\b[^>]*>",
    re.IGNORECASE,
)
HEADING_TAG = re.compile(r"<h[1-6]\b[^>]*>.*?</h[1-6]>", re.IGNORECASE)
ALT = re.compile(r"""<img\b[^>]*?\balt\s*=\s*(?:"([^"]*)"|'([^']*)')[^>]*>""", re.IGNORECASE)
ANY_TAG = re.compile(r"<[^>]+>")
LIST_MARKER = re.compile(r"^(?:([-*+])|(\d+)[.)])\s+")


@dataclass
class Block:
    line: int
    kind: str  # para, item, step, cell
    text: str


def plain(text: str) -> str:
    """The words a reader sees, with an inline code span as the one word X."""
    text = re.sub(r"\{\{.*?\}\}", "X", text)
    text = re.sub(r"\{[:.#][^}]*\}", "", text)
    text = re.sub(r"`[^`]*`", "X", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\[[^\]]*\]", r"\1", text)
    text = re.sub(r"<(https?://[^>]*)>", "X", text)
    text = ANY_TAG.sub("", text)
    text = re.sub(r"(\*\*|__|\*|(?<!\w)_|_(?!\w))", "", text)
    text = text.replace("’", "'").replace("‘", "'")
    text = (
        text.replace("&amp;", "&").replace("&nbsp;", " ").replace("&lt;", "<").replace("&gt;", ">").replace("&middot;", "-")
    )
    return re.sub(r"\s+", " ", text).strip()


def blocks_of(text: str) -> list[Block]:
    """The prose of a page as blocks, each with the line it starts on."""
    lines = text.split("\n")
    start = 0
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                start = i + 1
                break
    pieces: list[tuple[int, str, str]] = []  # (line, text, kind or "" or BREAK)
    fence = ""
    in_comment = False
    in_pre = False
    for number in range(start, len(lines)):
        raw = lines[number]
        line = raw.strip()
        if fence:
            if line.startswith(fence):
                fence = ""
            continue
        if line.startswith("```") or line.startswith("~~~"):
            fence = line[:3]
            pieces.append((number + 1, "", BREAK))
            continue
        if in_comment:
            if "-->" in raw:
                in_comment = False
                raw = raw.split("-->", 1)[1]
            else:
                continue
        while "<!--" in raw:
            before, rest = raw.split("<!--", 1)
            if "-->" in rest:
                raw = before + " " + rest.split("-->", 1)[1]
            else:
                raw = before
                in_comment = True
        # <pre> blocks are code, as a fenced block is.
        if in_pre:
            if "</pre>" not in raw:
                continue
            in_pre = False
            raw = raw.split("</pre>", 1)[1]
        raw = re.sub(r"<pre\b[^>]*>.*?</pre>", " ", raw, flags=re.IGNORECASE)
        if re.search(r"<pre\b", raw, re.IGNORECASE):
            raw = re.split(r"<pre\b", raw, maxsplit=1, flags=re.IGNORECASE)[0]
            in_pre = True
        line = raw.strip()
        if not line:
            pieces.append((number + 1, "", BREAK))
            continue
        if line.startswith("#") or line.startswith("!!!") or line.startswith("???") or re.match(r"^\[[^\]]+\]:\s", line):
            pieces.append((number + 1, "", BREAK))
            continue
        if re.match(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?$", line):
            continue
        if line.startswith("|"):
            for cell in line.strip("|").split("|"):
                pieces.append((number + 1, "", BREAK))
                pieces.append((number + 1, cell, "cell"))
            pieces.append((number + 1, "", BREAK))
            continue
        line = re.sub(r"^>\s?", "", line)
        kind = ""
        marker = LIST_MARKER.match(line)
        if marker:
            kind = "step" if marker.group(2) else "item"
            line = line[marker.end():]
            pieces.append((number + 1, "", BREAK))
        line = HEADING_TAG.sub(BREAK, line)
        alts = [a or b for a, b in ALT.findall(line)]
        line = ALT.sub(BREAK, line)
        line = BLOCK_TAG.sub(BREAK, line)
        parts = line.split(BREAK)
        for i, part in enumerate(parts):
            if i:
                pieces.append((number + 1, "", BREAK))
            pieces.append((number + 1, part, kind if i == 0 else ""))
        for alt in alts:
            pieces.append((number + 1, "", BREAK))
            pieces.append((number + 1, alt, "para"))
            pieces.append((number + 1, "", BREAK))
    blocks: list[Block] = []
    current: list[str] = []
    first = 0
    kind = "para"
    for number, part, piece_kind in pieces + [(0, "", BREAK)]:
        if piece_kind == BREAK:
            joined = plain(" ".join(current))
            if joined:
                blocks.append(Block(first, kind, joined))
            current, first, kind = [], 0, "para"
            continue
        if not part.strip():
            continue
        if not current:
            first = number
            kind = piece_kind or "para"
        current.append(part)
    return blocks


def sentences_of(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[]|i(?:OS|Phone|Pad|Cloud)\b)", text) if s.strip()]


def words_in(sentence: str) -> int:
    return sum(1 for token in sentence.split() if re.search(r"\w", token))


def load(root: Path) -> dict:
    return json.loads((root / EXCEPTIONS).read_text(encoding="utf-8"))


@dataclass
class Field:
    name: str
    line: int  # the line of the first line of the text
    text: str


def fields_of(text: str) -> list[Field]:
    """The fenced blocks that follow a store-field comment."""
    lines = text.replace("\r\n", "\n").split("\n")
    fields: list[Field] = []
    number = 0
    while number < len(lines):
        marker = FIELD_MARKER.match(lines[number].strip())
        number += 1
        if not marker:
            continue
        while number < len(lines) and not lines[number].strip():
            number += 1
        if number >= len(lines) or not lines[number].startswith("```"):
            raise ValueError(f"line {number + 1}: the store field {marker.group(1)!r} has no fenced block after it")
        number += 1
        body: list[str] = []
        while number < len(lines) and not lines[number].startswith("```"):
            body.append(lines[number])
            number += 1
        if number >= len(lines):
            raise ValueError(f"the store field {marker.group(1)!r} has a block that is not closed")
        fields.append(Field(marker.group(1), number - len(body) + 1, "\n".join(body).strip("\n")))
        number += 1
    return fields


def length_of(text: str, unit: str) -> int:
    return len(text.encode("utf-8")) if unit == "bytes" else len(text)


def normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("’", "'")).lower()


def word_problems(sentence: str, public: bool = True) -> list[str]:
    found: list[str] = []
    for match in CONTRACTION.finditer(sentence):
        found.append(f"contraction {match.group(0)!r}; write the words out")
    for match in PROGRESSIVE.finditer(sentence):
        if match.group(1).lower() not in NOT_PARTICIPLES:
            found.append(f"progressive tense {match.group(0)!r}; use the simple present, past or future")
    for match in PERFECT.finditer(sentence):
        if match.group(1).lower() not in NOT_PAST_PARTICIPLES:
            found.append(f"perfect tense {match.group(0)!r}; use the simple past or the simple present")
    for match in MODAL.finditer(sentence):
        found.append(f"{match.group(0)!r}; use must, can, will or an if clause")
    for match in LATIN.finditer(sentence):
        found.append(f"{match.group(0)!r}; write it out (for example: 'for example', 'and so on', 'or', 'with', 'against')")
    for match in AVOID_WORD.finditer(sentence):
        if not public and match.group(0).lower() in PUBLIC_ONLY:
            continue
        found.append(f"{match.group(0)!r} is on the project's list; {AVOID[match.group(0).lower()]}")
    for match in PUNCTUATION.finditer(sentence):
        found.append(f"{match.group(0)!r}; write two sentences or a list")
    return found


def check_prose(
    name: str, text: str, offset: int, exceptions: list[dict], used: set[int], public: bool = True
) -> list[str]:
    """The writing rules over one page or one store field. `name` is the path, `offset` the lines before the text."""
    problems: list[str] = []
    for block in blocks_of(text):
        where = f"{name}:{block.line + offset}"
        sentences = sentences_of(block.text)
        if block.kind == "para" and len(sentences) > PARAGRAPH_SENTENCES:
            problems.append(
                f"{where}: a paragraph of {len(sentences)} sentences; the limit is {PARAGRAPH_SENTENCES}. Split it or make a list"
            )
        limit = STEP_WORDS if block.kind == "step" else SENTENCE_WORDS
        for sentence in sentences:
            count = words_in(sentence)
            if count > limit:
                what = "a step" if block.kind == "step" else "a sentence"
                problems.append(f"{where}: {what} of {count} words; the limit is {limit}: {sentence[:90]}...")
            lowered = normalise(sentence)
            for index, entry in enumerate(exceptions):
                if entry["file"] == name:
                    phrase = normalise(entry["phrase"])
                    if phrase in lowered:
                        lowered = lowered.replace(phrase, " " * len(phrase))
                        used.add(index)
            for problem in word_problems(lowered, public):
                problems.append(f"{where}: {problem}: {sentence[:90]}")
    return problems


def check_store(name: str, text: str, exceptions: list[dict], used: set[int]) -> list[str]:
    fields = fields_of(text)
    problems: list[str] = []
    by_name = {field.name: field for field in fields}
    if len(by_name) != len(fields):
        problems.append(f"{name}: a store field is there twice")
    for missing in (f for f in REQUIRED_FIELDS if f not in by_name):
        problems.append(f"{name}: the store field {missing!r} is missing")
    for field in fields:
        where = f"{name}:{field.line}: {field.name}"
        if not field.text.strip():
            problems.append(f"{where} is empty")
        if field.name in FIELD_LIMITS:
            most, unit = FIELD_LIMITS[field.name]
            length = length_of(field.text, unit)
            if length > most:
                problems.append(f"{where} has {length} {unit}; the limit is {most}")
        if field.name not in NOT_PROSE_FIELDS:
            problems.extend(check_prose(name, field.text, field.line - 1, exceptions, used))
    return problems


def documents(root: Path) -> list[str]:
    """The project documents, as paths from the root. The public pages have their own, stricter check."""
    public = {f"docs/{page}" for page in PAGES}
    found = {path.relative_to(root).as_posix() for pattern in DOCUMENTS for path in root.glob(pattern)}
    return sorted(found - public - set(NOT_CHECKED))


def check(root: Path, only: list[str] | None = None) -> tuple[list[str], list[str]]:
    """(problems, exceptions that matched nothing)"""
    exceptions = load(root)["exceptions"]
    used: set[int] = set()
    problems: list[str] = []
    for page in only if only else [*PAGES, STORE_PAGE]:
        name = f"docs/{page}"
        text = (root / name).read_text(encoding="utf-8")
        if page == STORE_PAGE:
            problems.extend(check_store(name, text, exceptions, used))
        else:
            problems.extend(check_prose(name, text, 0, exceptions, used))
    for name in [] if only else documents(root):
        text = (root / name).read_text(encoding="utf-8")
        problems.extend(check_prose(name, text, 0, exceptions, used, public=False))
    unused = [] if only else [f"{e['file']}: {e['phrase']!r}" for i, e in enumerate(exceptions) if i not in used]
    return problems, unused


def counts(root: Path) -> list[str]:
    lines = []
    for field in fields_of((root / "docs" / STORE_PAGE).read_text(encoding="utf-8")):
        most, unit = FIELD_LIMITS.get(field.name, (None, "characters"))
        limit = f" of {most}" if most else ""
        pending = "  (has an [OPEN: ...] marker)" if OPEN_MARKER.search(field.text) else ""
        lines.append(f"{field.name:24} {length_of(field.text, unit):5}{limit} {unit}{pending}")
    return lines


def self_test() -> int:
    """Runs tools/ci/test_check_ste.py, which holds the cases."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import unittest

    import test_check_ste

    suite = unittest.defaultTestLoader.loadTestsFromModule(test_check_ste)
    return 0 if unittest.TextTestRunner(stream=sys.stderr).run(suite).wasSuccessful() else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root (default: the one that holds this script)")
    parser.add_argument("--files", nargs="+", metavar="PAGE", help="pages of docs/ to check, for example support.md")
    parser.add_argument("--counts", action="store_true", help="print the length of each App Store field and exit")
    parser.add_argument("--self-test", action="store_true", help="run the checker's own tests and exit")
    args = parser.parse_args(argv)
    # A page quotes characters (curly quotes, dashes) that a Windows console cannot encode.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    if args.self_test:
        return self_test()
    try:
        if args.counts:
            print("\n".join(counts(args.root)))
            return 0
        problems, unused = check(args.root, args.files)
    except (OSError, ValueError, KeyError) as error:
        print(f"check_ste: cannot check: {error}", file=sys.stderr)
        return 2
    for problem in problems:
        print(problem, file=sys.stderr)
    for entry in unused:
        print(f"the exception for {entry} matches nothing: remove it, so the list stays what the pages need", file=sys.stderr)
    if problems or unused:
        return 1
    print("The public copy and the project documents keep to the rules of docs/writing-style.md that a script can test.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
