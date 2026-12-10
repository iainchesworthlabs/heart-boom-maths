# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the wiring of the site publication: tools/docs/site_paths.json, publish-site.yml, docs.yml and release.yml.

Run with: python3 -m unittest discover -s tools/tests -v

The work itself (plan, build and guard) is scripts/publish_site.py of icl-common-infra, tested there. What breaks here is
the glue: the `paths:` of the push trigger drifting from the list, a new page missing from it, something the game is
built from getting into it, the guard not being waited for, or a release not moving `site`. They read the files as text,
so they need no YAML library and no network.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"
PATHS = json.loads((ROOT / "tools" / "docs" / "site_paths.json").read_text(encoding="utf-8"))["paths"]
# The copy deck is not a page of the site. The build reads it, so it is published with the pages.
BUILD_INPUTS_IN_DOCS = ("docs/site/",)


def pattern_regex(pattern: str) -> re.Pattern[str]:
    """The matching of publish_site.py: `*` stays within a folder name, `**` crosses folders."""
    parts = re.split(r"(\*\*/|\*\*|\*|\?)", pattern)
    wild = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}
    return re.compile("".join(wild.get(part, re.escape(part)) for part in parts) + r"\Z")


def is_site_path(path: str) -> bool:
    return any(pattern_regex(pattern).match(path) for pattern in PATHS)


def files_under(folder: str) -> list[str]:
    """The files under a folder of the repository, relative to its root. Caches that Python leaves behind are not files of it."""
    return sorted(path.relative_to(ROOT).as_posix() for path in (ROOT / folder).rglob("*")
                  if path.is_file() and "__pycache__" not in path.parts)


def excluded_from_the_site() -> list[str]:
    """The entries of `exclude_docs` in mkdocs.yml, relative to docs/. A folder ends with a slash."""
    text = (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    match = re.search(r"(?m)^exclude_docs: \|\n((?:  .*\n)+)", text)
    if match is None:
        raise AssertionError("no exclude_docs in mkdocs.yml")
    return [line.strip().lstrip("/") for line in match.group(1).splitlines()]


def is_excluded(path: str, excluded: list[str]) -> bool:
    name = path.removeprefix("docs/")
    return any(name.startswith(entry) if entry.endswith("/") else name == entry for entry in excluded)


def read(name: str) -> str:
    return (WORKFLOWS / name).read_text(encoding="utf-8")


def job(text: str, name: str) -> str:
    """The text of the top-level job `name`, up to the next job."""
    match = re.search(rf"(?ms)^  {re.escape(name)}:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|\Z)", text)
    if match is None:
        raise AssertionError(f"no job {name}")
    return match.group(1)


def quoted_items_under(text: str, key: str, after: str) -> list[str]:
    """The items of the list that follows `key:` after the first line that holds `after`."""
    lines = text.splitlines()
    start = next(n for n, line in enumerate(lines) if after in line)
    for index in range(start, len(lines)):
        if lines[index].strip() == f"{key}:":
            indent = len(lines[index]) - len(lines[index].lstrip())
            items = []
            for line in lines[index + 1 :]:
                match = re.match(r"^(\s*)- (.*?)\s*$", line)
                if not match or len(match.group(1)) <= indent:
                    break
                items.append(match.group(2).strip("\"'"))
            return items
    raise AssertionError(f"no list {key}")


class SitePaths(unittest.TestCase):
    def test_the_list_is_well_formed(self) -> None:
        self.assertTrue(PATHS)
        self.assertEqual(len(PATHS), len(set(PATHS)))
        for pattern in PATHS:
            self.assertFalse(pattern.startswith("/"), pattern)
            self.assertNotIn("\\", pattern)

    def test_the_push_trigger_of_publish_site_is_the_list(self) -> None:
        self.assertEqual(quoted_items_under(read("publish-site.yml"), "paths", "  push:"), PATHS)

    def test_every_file_that_mkdocs_publishes_is_a_site_path(self) -> None:
        excluded = excluded_from_the_site()
        published = [path for path in files_under("docs") if not is_excluded(path, excluded)]
        for page in ("docs/index.md", "docs/privacy.md", "docs/support.md"):
            self.assertIn(page, published)
        for path in published:
            self.assertTrue(is_site_path(path), f"{path} is published: add it to tools/docs/site_paths.json and publish-site.yml")

    def test_only_the_three_pages_are_published(self) -> None:
        excluded = excluded_from_the_site()
        pages = [path for path in files_under("docs") if path.endswith(".md") and not is_excluded(path, excluded)]
        self.assertEqual(pages, ["docs/index.md", "docs/privacy.md", "docs/support.md"],
                         "a developer page goes in exclude_docs of mkdocs.yml; a new page of the site goes in this test too")

    def test_a_page_that_is_not_published_is_not_a_site_path(self) -> None:
        excluded = excluded_from_the_site()
        for path in files_under("docs"):
            if is_excluded(path, excluded) and not path.startswith(BUILD_INPUTS_IN_DOCS):
                self.assertFalse(is_site_path(path), f"{path} is not published, so changing it should publish nothing")

    def test_what_builds_the_pages_is_a_site_path(self) -> None:
        action = (ROOT / ".github" / "actions" / "docs-site" / "action.yml").read_text(encoding="utf-8")
        scripts = re.findall(r"tools/ci/[A-Za-z0-9_]+\.py", action)
        self.assertTrue(scripts)
        for path in ("mkdocs.yml", "requirements/docs.txt", "docs/site/landing.md", *scripts, *files_under("tools/docs")):
            self.assertTrue(is_site_path(path), path)

    def test_the_game_and_its_build_are_not_site_paths(self) -> None:
        built_from = ["CMakeLists.txt", "CMakePresets.json", "vcpkg.json", "CHANGELOG.md", "tools/ci/check_web_site.py"]
        for folder in ("apps", "libs", "cmake", ".github"):
            found = files_under(folder)
            self.assertTrue(found, folder)
            built_from += found
        for path in built_from:
            self.assertFalse(is_site_path(path), f"{path} would be published between releases")


class PublishSite(unittest.TestCase):
    def setUp(self) -> None:
        self.text = read("publish-site.yml")

    def test_it_runs_on_develop_and_by_hand_never_on_a_pull_request(self) -> None:
        self.assertRegex(self.text, r"(?m)^  push:\n    branches: \[develop\]\n")
        self.assertRegex(self.text, r"(?m)^  workflow_dispatch:")
        triggers = self.text.split("\njobs:")[0].split("\non:")[1]
        self.assertNotIn("pull_request", re.sub(r"(?m)^\s*#.*$", "", triggers))

    def test_publishes_go_one_at_a_time_and_a_waiting_one_is_kept(self) -> None:
        self.assertRegex(self.text, r"(?m)^concurrency:\n  group: publish-site\n  cancel-in-progress: false$")

    def test_it_calls_the_shared_workflow_and_passes_the_bot_secrets(self) -> None:
        body = job(self.text, "publish")
        self.assertRegex(body, r"uses: iainchesworthlabs/icl-common-infra/\.github/workflows/publish-site\.yml@[0-9a-f]{40}")
        self.assertIn("RELEASE_BOT_APP_ID: ${{ secrets.RELEASE_BOT_APP_ID }}", body)
        self.assertIn("RELEASE_BOT_PRIVATE_KEY: ${{ secrets.RELEASE_BOT_PRIVATE_KEY }}", body)
        self.assertRegex(self.text, r"(?m)^permissions: \{\}$")


class Docs(unittest.TestCase):
    def setUp(self) -> None:
        self.text = read("docs.yml")

    def test_the_guard_is_the_shared_one(self) -> None:
        self.assertRegex(job(self.text, "guard"), r"uses: iainchesworthlabs/icl-common-infra/\.github/workflows/site-guard\.yml@[0-9a-f]{40}")

    def test_nothing_is_built_for_a_push_that_fails_the_guard(self) -> None:
        self.assertIn("needs: guard", job(self.text, "web"))
        self.assertIn("needs: web", job(self.text, "assemble"))

    def test_the_deploy_waits_for_the_guard_and_runs_only_for_a_push_to_site(self) -> None:
        deploy = job(self.text, "deploy")
        self.assertIn("needs: [assemble, guard]", deploy)
        self.assertIn("needs.guard.result == 'success'", deploy)
        self.assertIn("needs.assemble.result == 'success'", deploy)
        self.assertIn("github.event_name == 'push'", deploy)
        self.assertIn("production-ref: refs/heads/site", deploy)

    def test_every_deploy_goes_to_this_site_in_the_region_of_the_stack(self) -> None:
        for name in ("deploy", "preview", "remove-preview"):
            body = job(self.text, name)
            self.assertIn("prefix: heart-boom-maths", body, name)
            self.assertIn("region: us-east-1", body, name)

    def test_the_workflow_runs_for_a_push_to_site_and_no_other_branch(self) -> None:
        self.assertRegex(self.text, r"(?m)^  push:\n    branches: \[site\]\n")

    def test_the_game_is_built_by_the_action_that_ci_uses_and_goes_under_app(self) -> None:
        self.assertIn("uses: $/.github/actions/web-build", job(self.text, "web"))
        self.assertIn("uses: $/.github/actions/web-build", read("wasm-build.yml"))
        self.assertIn("path: site/app", job(self.text, "assemble"))


class Release(unittest.TestCase):
    def test_a_final_release_moves_the_site_branch_once_it_is_published(self) -> None:
        site = job(read("release.yml"), "site")
        self.assertIn("needs: [publish]", site)
        self.assertIn("needs.publish.result == 'success'", site)
        self.assertIn("github.ref_type == 'tag'", site)
        self.assertIn("!contains(github.ref_name, '-')", site, "a pre-release must not move the site")
        self.assertRegex(site, r"uses: iainchesworthlabs/icl-common-infra/\.github/workflows/site-move\.yml@[0-9a-f]{40}")
        self.assertRegex(site, r"(?m)^    permissions: \{\}$")
        self.assertIn("RELEASE_BOT_PRIVATE_KEY: ${{ secrets.RELEASE_BOT_PRIVATE_KEY }}", site)


class Rulesets(unittest.TestCase):
    def test_only_the_release_bot_moves_the_site_branch_and_it_may_be_created(self) -> None:
        rulesets = ROOT / ".github" / "rulesets"
        only = json.loads((rulesets / "site-publish-only.json").read_text(encoding="utf-8"))
        self.assertEqual(only["conditions"]["ref_name"]["include"], ["refs/heads/site"])
        self.assertEqual([actor["actor_id"] for actor in only["bypass_actors"]], ["__RELEASE_BOT_APP_ID__"])
        names = json.loads((rulesets / "branch-names.json").read_text(encoding="utf-8"))
        self.assertIn("refs/heads/site", names["conditions"]["ref_name"]["exclude"])


class Addresses(unittest.TestCase):
    def test_the_app_opens_the_privacy_page_of_the_site(self) -> None:
        site_url = re.search(r"(?m)^site_url: (\S+)$", (ROOT / "mkdocs.yml").read_text(encoding="utf-8"))
        self.assertIsNotNone(site_url)
        links = (ROOT / "apps" / "game" / "src" / "external_links.hpp").read_text(encoding="utf-8")
        self.assertIn(f'"{site_url.group(1)}privacy/"', links)


class OnePin(unittest.TestCase):
    def test_the_shared_site_workflows_are_pinned_to_the_same_commit(self) -> None:
        pins = set()
        for name, workflow in (("publish-site.yml", "publish-site"), ("docs.yml", "site-guard"),
                               ("docs.yml", "docs-deploy-aws"), ("release.yml", "site-move")):
            found = re.findall(rf"workflows/{workflow}\.yml@([0-9a-f]{{40}})", read(name))
            self.assertTrue(found, name)
            pins.update(found)
        self.assertEqual(len(pins), 1, pins)


if __name__ == "__main__":
    unittest.main()
