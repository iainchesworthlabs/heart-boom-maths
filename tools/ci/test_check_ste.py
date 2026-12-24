#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of tools/ci/check_ste.py. `python3 tools/ci/check_ste.py --self-test` runs them.

Ported from tools/ci/test_check_ste.py of iainchesworthlabs/virtual-serial-studio, with cases for the App Store fields.
"""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_ste  # noqa: E402

WORDS_26 = " ".join(["Word"] + ["word"] * 25) + "."
WORDS_25 = " ".join(["Word"] + ["word"] * 24) + "."
WORDS_21 = " ".join(["Word"] + ["word"] * 20) + "."
WORDS_20 = " ".join(["Word"] + ["word"] * 19) + "."


def field(name: str, text: str) -> str:
    return f"<!-- store-field: {name} -->\n```text\n{text}\n```\n"


class Case(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "docs" / "site").mkdir(parents=True)
        (self.root / "docs" / "store").mkdir()
        (self.root / "tools" / "docs").mkdir(parents=True)
        self.config: dict = {"exceptions": []}
        self.write_config()
        for page in check_ste.PAGES:
            self.page(page, "Tap the answer. The level starts.\n")
        self.fields = {name: "Tap the answer." for name in check_ste.REQUIRED_FIELDS}
        self.write_store()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write_config(self) -> None:
        (self.root / check_ste.EXCEPTIONS).write_text(json.dumps(self.config), encoding="utf-8")

    def page(self, name: str, text: str) -> None:
        (self.root / "docs" / name).write_text(text, encoding="utf-8")

    def write_store(self, before: str = "") -> None:
        text = before + "\n".join(field(name, body) for name, body in self.fields.items())
        self.page(check_ste.STORE_PAGE, text)


class Writing(Case):
    def problems(self, text: str | None = None) -> str:
        if text is not None:
            self.page("privacy.md", text)
        return "\n".join(check_ste.check(self.root)[0])

    def exception(self, phrase: str, file: str = "docs/privacy.md") -> None:
        self.config["exceptions"] = [{"file": file, "phrase": phrase, "reason": "x"}]
        self.write_config()

    def test_plain_copy_passes(self) -> None:
        self.assertEqual(check_ste.check(self.root), ([], []))

    def test_a_file_that_is_not_checked_is_not_read(self) -> None:
        for name in check_ste.NOT_CHECKED:
            (self.root / name).write_text("It's a quotation, so it could say anything.\n", encoding="utf-8")
        self.assertEqual(self.problems(), "")

    def test_sentence_length_is_25_words(self) -> None:
        self.assertEqual(self.problems(WORDS_25 + "\n"), "")
        self.assertIn("privacy.md:1: a sentence of 26 words", self.problems(WORDS_26 + "\n"))

    def test_a_step_is_20_words(self) -> None:
        self.assertEqual(self.problems("1. " + WORDS_20 + "\n"), "")
        self.assertIn("a step of 21 words", self.problems("1. " + WORDS_21 + "\n"))
        self.assertEqual(self.problems("- " + WORDS_21 + "\n"), "")

    def test_a_sentence_can_start_with_the_name_of_an_apple_product(self) -> None:
        self.assertEqual(self.problems(f"{WORDS_25} iCloud keeps the scores.\n"), "")

    def test_each_sentence_of_a_paragraph_counts_on_its_own(self) -> None:
        self.assertEqual(self.problems(WORDS_25 + " " + WORDS_25 + "\n"), "")

    def test_a_code_span_is_one_word(self) -> None:
        self.assertEqual(self.problems(" ".join(["`a long span of code`"] * 25) + ".\n"), "")

    def test_a_paragraph_has_6_sentences(self) -> None:
        six = " ".join(["Tap it."] * 6)
        self.assertEqual(self.problems(six + "\n"), "")
        self.assertIn("a paragraph of 7 sentences", self.problems(six + " Go on.\n"))

    def test_a_list_is_not_a_paragraph(self) -> None:
        self.assertEqual(self.problems("\n".join(f"- Item {n}." for n in range(9)) + "\n"), "")

    def test_a_contraction_fails_and_a_possessive_does_not(self) -> None:
        self.assertIn("contraction", self.problems("It's a game.\n"))
        self.assertIn("contraction", self.problems("Don’t close the game.\n"))
        self.assertEqual(self.problems("Apple's rules apply.\n"), "")

    def test_the_progressive_and_the_perfect_tense_fail(self) -> None:
        self.assertIn("progressive tense 'is running'", self.problems("The timer is running.\n"))
        self.assertIn("perfect tense 'has been'", self.problems("The game has been closed.\n"))
        self.assertIn("perfect tense 'have decided'", self.problems("After you have decided, tap.\n"))
        self.assertEqual(self.problems("The timer runs. A game has limited levels. Nothing is something.\n"), "")

    def test_the_modals_fail(self) -> None:
        for word in ("would", "could", "might", "should", "shall", "may"):
            self.assertIn(f"'{word}'", self.problems(f"The game {word} close.\n"))
        self.assertEqual(self.problems("The game can close. An adult must close it.\n"), "")

    def test_latin_abbreviations_fail(self) -> None:
        for text in ("Add numbers, e.g. 2.\n", "Add numbers, i.e. 2.\n", "Numbers, etc.\n", "Add and/or subtract.\n"):
            self.assertIn("write it out", self.problems(text))
        self.assertEqual(self.problems("See the viaduct and the version.\n"), "")

    def test_a_word_of_the_list_fails_with_what_to_do(self) -> None:
        self.assertIn("use 'make sure'", self.problems("Ensure that the sound is on.\n"))
        self.assertIn("use 'select'", self.problems("Choose a player.\n"))
        self.assertIn("leave it out", self.problems("Please tap the answer.\n"))
        self.assertIn("use 'adult'", self.problems("Ask a grown-up.\n"))
        self.assertEqual(self.problems("Select a player. A justice is not on the list.\n"), "")

    def test_the_claim_that_nothing_leaves_the_device_fails(self) -> None:
        self.assertIn("not true with iCloud sync", self.problems("A name never leaves your device.\n"))

    def test_the_copy_does_not_say_who_designed_the_game(self) -> None:
        self.assertIn("who designed the game", self.problems("A designer made the rules.\n"))

    def test_a_semicolon_and_a_long_dash_fail(self) -> None:
        self.assertIn("write two sentences", self.problems("Tap it; then wait.\n"))
        self.assertIn("write two sentences", self.problems("Tap it \u2014 then wait.\n"))
        self.assertEqual(self.problems("Add 8 \u2212 3.\n"), "")

    def test_what_is_not_prose_is_not_read(self) -> None:
        text = (
            "---\ntitle: It's a page\n---\n"
            f"# Heading that could be {WORDS_26}\n\n"
            f"```\n{WORDS_26} it's would\n```\n\n"
            f"<!-- {WORDS_26} -->\n\n"
            f'<pre class="x"><code>{WORDS_26} would\n{WORDS_26} may</code></pre>\n\n'
            f"<h2>Heading {WORDS_26}</h2>\n\n"
            f"[a page](https://example.com/it's/{WORDS_26})\n"
        )
        self.assertEqual(self.problems(text), "")

    def test_html_text_and_alt_text_are_read(self) -> None:
        self.assertIn("contraction", self.problems("<ul><li>It's a game.</li></ul>\n"))
        self.assertIn("privacy.md:2: a sentence of 26 words", self.problems(f"<p>Short.</p>\n<p>{WORDS_26}</p>\n"))
        self.assertIn("contraction", self.problems('<img src="a.png" alt="It\'s a picture.">\n'))

    def test_a_table_cell_is_read_on_its_own(self) -> None:
        self.assertEqual(self.problems(f"| a | b |\n|---|---|\n| {WORDS_25} | {WORDS_25} |\n"), "")
        self.assertIn("a sentence of 26 words", self.problems(f"| a | b |\n|---|---|\n| x | {WORDS_26} |\n"))

    def test_an_exception_covers_a_word_rule_and_not_a_length(self) -> None:
        self.exception("Don't panic")
        self.assertEqual(self.problems("The message says Don't panic when it stops.\n"), "")
        self.assertIn("a sentence of 28 words", self.problems("Don't panic " + WORDS_26 + "\n"))

    def test_an_exception_is_for_one_file(self) -> None:
        self.exception("Don't\npanic")
        self.assertEqual(self.problems("The message says don't PANIC.\n"), "")
        self.exception("Don't panic", file="docs/support.md")
        self.assertIn("contraction", self.problems("The message says don't panic.\n"))

    def test_an_exception_that_matches_nothing_fails(self) -> None:
        self.exception("a phrase that no page has")
        self.assertEqual(check_ste.check(self.root)[1], ["docs/privacy.md: 'a phrase that no page has'"])

    def test_only_limits_the_run_to_the_named_pages(self) -> None:
        self.page("privacy.md", WORDS_26 + "\n")
        self.assertEqual(check_ste.check(self.root, ["support.md"]), ([], []))


class Documents(Case):
    def problems(self, name: str, text: str) -> str:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return "\n".join(check_ste.check(self.root)[0])

    def test_the_project_documents_are_read(self) -> None:
        for name in ("README.md", "docs/other.md", "docs/adr/0001-a.md", "changelog.d/a.fixed.md"):
            with self.subTest(name=name):
                self.assertIn(f"{name}:1: a sentence of 26 words", self.problems(name, WORDS_26 + "\n"))

    def test_a_document_can_use_the_words_that_only_the_copy_cannot(self) -> None:
        text = "The designer selected the Kids Category.\n"
        self.assertEqual(self.problems("docs/other.md", text), "")
        self.assertIn("'kids'", self.problems("docs/support.md", text))

    def test_a_document_keeps_the_other_words_of_the_list(self) -> None:
        self.assertIn("use 'adult'", self.problems("docs/other.md", "Ask a grown-up.\n"))


class Store(Case):
    def problems(self, **fields: str) -> str:
        self.fields.update({name.replace("_", "-"): body for name, body in fields.items()})
        self.write_store()
        return "\n".join(check_ste.check(self.root)[0])

    def test_the_notes_around_the_fields_are_read_as_a_document(self) -> None:
        self.write_store(before="The app goes in the Kids Category.\n\n")
        self.assertEqual(check_ste.check(self.root), ([], []))
        self.write_store(before=WORDS_26 + "\n\n")
        self.assertIn("app-store.md:1: a sentence of 26 words", "\n".join(check_ste.check(self.root)[0]))

    def test_the_text_of_a_field_is_read_with_its_line(self) -> None:
        self.page(check_ste.STORE_PAGE, field("description", "Tap it.\n\nIt's fun."))
        self.assertIn("app-store.md:5: contraction", "\n".join(check_ste.check(self.root)[0]))

    def test_a_limit_in_characters(self) -> None:
        self.assertEqual(self.problems(subtitle="a" * 30), "")
        self.assertIn("subtitle has 31 characters; the limit is 30", self.problems(subtitle="a" * 31))

    def test_keywords_are_counted_in_bytes_and_are_not_prose(self) -> None:
        self.assertEqual(self.problems(keywords="may,would," + "a" * 90), "")
        self.assertIn("keywords has 101 bytes", self.problems(keywords="\u00e9" + "a" * 99))

    def test_a_missing_field_fails(self) -> None:
        del self.fields["subtitle"]
        self.write_store()
        self.assertIn("'subtitle' is missing", "\n".join(check_ste.check(self.root)[0]))

    def test_a_marker_with_no_block_cannot_be_checked(self) -> None:
        self.page(check_ste.STORE_PAGE, "<!-- store-field: subtitle -->\nNo block.\n")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertRaises(ValueError, check_ste.check, self.root)

    def test_the_copy_can_say_that_the_app_is_for_children(self) -> None:
        # The app is in the Kids Category, so Apple permits it (guideline 2.3.8).
        self.assertEqual(self.problems(description="A game for children."), "")


class Repository(unittest.TestCase):
    def test_the_repository_passes(self) -> None:
        self.assertEqual(check_ste.check(check_ste.ROOT), ([], []))


if __name__ == "__main__":
    unittest.main()
