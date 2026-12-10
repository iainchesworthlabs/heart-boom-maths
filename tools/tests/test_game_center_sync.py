# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of tools/game-center/sync_app_store_connect.py against a stand-in for App Store Connect.

Run with: python3 tools/game-center/sync_app_store_connect.py --self-test

Nothing here reaches Apple and no key is used. The stand-in keeps leaderboards, their versions and their localizations
in memory, answers the requests the script makes in the shape of version 2 of the Game Center part of the App Store
Connect API, and writes down every request, so a test can say what was asked.
"""

from __future__ import annotations

import base64
import contextlib
import importlib.util
import io
import json
import os
import re
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools/game-center/sync_app_store_connect.py"

spec = importlib.util.spec_from_file_location("sync_app_store_connect", SCRIPT)
assert spec is not None and spec.loader is not None
sync = importlib.util.module_from_spec(spec)
sys.modules["sync_app_store_connect"] = sync
spec.loader.exec_module(sync)

IDENTIFIER = sync.BUNDLE_ID + ".leaderboard.highscore"
KEY_NAMES = ("APPSTORE_API_KEY_ID", "APPSTORE_API_ISSUER_ID", "APPSTORE_API_PRIVATE_KEY")


class FakeAppStoreConnect:
    """App Store Connect, as far as the script uses it."""

    def __init__(self, game_center: bool = True) -> None:
        self.requests: list[tuple[str, str]] = []
        self.detail: str | None = "detail-1" if game_center else None
        self.leaderboards: dict[str, dict[str, Any]] = {}  # id -> {attributes, versions}
        self.versions: dict[str, dict[str, Any]] = {}  # id -> {version, state}
        self.words: dict[str, dict[str, Any]] = {}  # id -> {version, attributes}
        self.next = 0

    def new_id(self, prefix: str) -> str:
        self.next += 1
        return f"{prefix}-{self.next}"

    def writes(self) -> list[tuple[str, str]]:
        return [(method, path) for method, path in self.requests if method != "GET"]

    def only(self) -> dict[str, Any]:
        (leaderboard,) = self.leaderboards.values()
        return leaderboard

    def names_of(self, version_id: str) -> dict[str, str]:
        return {
            w["attributes"]["locale"]: w["attributes"]["name"]
            for w in self.words.values()
            if w["version"] == version_id
        }

    def set_state(self, state: str) -> None:
        for version in self.versions.values():
            version["state"] = state

    def add_version(self, leaderboard_id: str) -> str:
        identifier = self.new_id("version")
        number = len(self.leaderboards[leaderboard_id]["versions"]) + 1
        self.versions[identifier] = {"version": number, "state": "PREPARE_FOR_SUBMISSION"}
        self.leaderboards[leaderboard_id]["versions"].append(identifier)
        return identifier

    @staticmethod
    def refusal(status: int, detail: str) -> tuple[int, Any]:
        return status, {"errors": [{"code": "STATE_ERROR", "title": "Refused", "detail": detail}]}

    def send(self, method: str, url: str, headers: dict[str, str], body: bytes | None) -> tuple[int, bytes]:
        assert url.startswith(sync.API + "/"), url
        assert headers.get("Authorization") == "Bearer token", "a request to the API must carry the token"
        parts = urllib.parse.urlsplit(url)
        self.requests.append((method, parts.path))
        document = json.loads(body.decode("utf-8")) if body else {}
        status, answer = self.route(method, parts.path, urllib.parse.parse_qs(parts.query), document)
        return status, json.dumps(answer).encode("utf-8")

    def route(self, method: str, path: str, query: dict[str, list[str]], document: dict[str, Any]) -> tuple[int, Any]:
        data = document.get("data", {})
        if method == "GET" and path == "/v1/apps":
            assert query["filter[bundleId]"] == [sync.BUNDLE_ID]
            # A longer identifier comes back from the filter too, and must not be taken for the game.
            return 200, {
                "data": [
                    {"id": "app-2", "attributes": {"bundleId": sync.BUNDLE_ID + ".beta"}},
                    {"id": "app-1", "attributes": {"bundleId": sync.BUNDLE_ID}},
                ]
            }
        if method == "GET" and path == "/v1/apps/app-1/gameCenterDetail":
            return 200, {"data": {"id": self.detail} if self.detail else None}
        if method == "POST" and path == "/v1/gameCenterDetails":
            assert data["relationships"]["app"]["data"] == {"type": "apps", "id": "app-1"}
            self.detail = "detail-1"
            return 201, {"data": {"id": self.detail}}
        if method == "GET" and path == "/v1/gameCenterDetails/detail-1/gameCenterLeaderboardsV2":
            return 200, {"data": [{"id": i, "attributes": dict(b["attributes"])} for i, b in self.leaderboards.items()]}
        if method == "POST" and path == "/v2/gameCenterLeaderboards":
            assert data["relationships"]["gameCenterDetail"]["data"]["id"] == "detail-1"
            (first,) = data["relationships"]["versions"]["data"]
            assert re.fullmatch(r"\$\{[\w-]+\}", first["id"])
            assert document["included"] == [first]
            identifier = self.new_id("leaderboard")
            self.leaderboards[identifier] = {
                "attributes": {**data["attributes"], "archived": False},
                "versions": [],
            }
            self.add_version(identifier)
            return 201, {"data": {"id": identifier, "attributes": self.leaderboards[identifier]["attributes"]}}
        match = re.fullmatch(r"/v2/gameCenterLeaderboards/([^/]+)", path)
        if method == "PATCH" and match:
            self.leaderboards[match.group(1)]["attributes"].update(data["attributes"])
            return 200, {"data": {"id": match.group(1)}}
        match = re.fullmatch(r"/v2/gameCenterLeaderboards/([^/]+)/versions", path)
        if method == "GET" and match:
            ids = self.leaderboards[match.group(1)]["versions"]
            return 200, {"data": [{"id": i, "attributes": dict(self.versions[i])} for i in ids]}
        if method == "POST" and path == "/v2/gameCenterLeaderboardVersions":
            identifier = self.add_version(data["relationships"]["leaderboard"]["data"]["id"])
            return 201, {"data": {"id": identifier}}
        match = re.fullmatch(r"/v2/gameCenterLeaderboardVersions/([^/]+)/localizations", path)
        if method == "GET" and match:
            found = [(i, w) for i, w in self.words.items() if w["version"] == match.group(1)]
            return 200, {"data": [{"id": i, "attributes": dict(w["attributes"])} for i, w in found]}
        if method == "POST" and path == "/v2/gameCenterLeaderboardLocalizations":
            version_id = data["relationships"]["version"]["data"]["id"]
            if self.versions[version_id]["state"] not in sync.EDITABLE:
                return self.refusal(409, "The version cannot be changed in its state.")
            identifier = self.new_id("words")
            self.words[identifier] = {"version": version_id, "attributes": dict(data["attributes"])}
            return 201, {"data": {"id": identifier}}
        match = re.fullmatch(r"/v2/gameCenterLeaderboardLocalizations/([^/]+)", path)
        if method == "PATCH" and match:
            words = self.words[match.group(1)]
            if self.versions[words["version"]]["state"] not in sync.EDITABLE:
                return self.refusal(409, "The version cannot be changed in its state.")
            words["attributes"].update(data["attributes"])
            return 200, {"data": {"id": match.group(1)}}
        return self.refusal(404, f"{method} {path} is not a thing the stand-in knows")


def record_in(folder: Path, change: Any = None) -> Path:
    document = json.loads(sync.LEADERBOARDS.read_text(encoding="utf-8"))
    if change is not None:
        change(document)
    path = folder / "leaderboards.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def renamed(document: dict[str, Any]) -> None:
    document["leaderboards"][0]["en"]["name"] = "Top score"


class SyncTest(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name)
        self.store = FakeAppStoreConnect()

    def run_sync(self, apply: bool, change: Any = None) -> Any:
        leaderboards = sync.read_leaderboards(record_in(self.path, change))
        api = sync.Api(lambda: "token", self.store.send, sleep=lambda seconds: None)
        self.store.requests.clear()
        return sync.Sync(api, sync.Report(apply=apply)).run(leaderboards)

    def test_a_dry_run_says_what_is_missing_and_writes_nothing(self) -> None:
        report = self.run_sync(apply=False)
        self.assertEqual(self.store.writes(), [])
        self.assertEqual(self.store.leaderboards, {})
        self.assertIn(f"would change: create leaderboard {IDENTIFIER}", "\n".join(report.lines))
        self.assertEqual(report.changes, 2, report.lines)  # the leaderboard and its English name

    def test_apply_makes_an_integer_leaderboard_that_keeps_the_best_score(self) -> None:
        self.run_sync(apply=True)
        attributes = self.store.only()["attributes"]
        self.assertEqual(attributes["vendorIdentifier"], IDENTIFIER)
        self.assertEqual(
            (attributes["defaultFormatter"], attributes["scoreSortType"], attributes["submissionType"]),
            ("INTEGER", "DESC", "BEST_SCORE"),
        )
        self.assertEqual(self.store.names_of(self.store.only()["versions"][0]), {"en-US": "Best score"})

    def test_a_second_run_finds_nothing_to_change(self) -> None:
        self.run_sync(apply=True)
        again = self.run_sync(apply=True)
        self.assertEqual(again.changes, 0, again.lines)
        self.assertEqual(self.store.writes(), [])

    def test_a_leaderboard_that_is_not_in_the_file_is_left_alone(self) -> None:
        self.run_sync(apply=True)
        self.store.leaderboards["old"] = {
            "attributes": {"vendorIdentifier": sync.BUNDLE_ID + ".leaderboard.old", "archived": False},
            "versions": [],
        }
        report = self.run_sync(apply=True)
        self.assertEqual(self.store.writes(), [])
        self.assertIn("leaderboard.old is in App Store Connect and not in leaderboards.json", "\n".join(report.left))

    def test_a_setting_and_a_name_that_differ_are_changed_in_a_version_not_sent_yet(self) -> None:
        self.run_sync(apply=True)
        self.store.only()["attributes"]["scoreSortType"] = "ASC"
        report = self.run_sync(apply=True, change=renamed)
        self.assertEqual(report.changes, 2, report.lines)
        self.assertEqual([method for method, _ in self.store.writes()], ["PATCH", "PATCH"])
        self.assertEqual(self.store.only()["attributes"]["scoreSortType"], "DESC")
        self.assertEqual(self.store.names_of(self.store.only()["versions"][0]), {"en-US": "Top score"})

    def test_a_live_version_is_not_changed_and_a_difference_starts_the_next(self) -> None:
        self.run_sync(apply=True)
        self.store.set_state("LIVE")
        self.assertEqual(self.run_sync(apply=True).changes, 0)
        dry = self.run_sync(apply=False, change=renamed)
        self.assertEqual(self.store.writes(), [])
        self.assertIn("start a new version (version 1 is LIVE and cannot be changed)", "\n".join(dry.lines))
        self.run_sync(apply=True, change=renamed)
        first, second = self.store.only()["versions"]
        self.assertEqual(self.store.names_of(first), {"en-US": "Best score"})
        self.assertEqual(self.store.names_of(second), {"en-US": "Top score"})

    def test_a_version_that_is_with_apple_is_left_alone(self) -> None:
        self.run_sync(apply=True)
        self.store.set_state("IN_REVIEW")
        report = self.run_sync(apply=True, change=renamed)
        self.assertEqual(self.store.writes(), [])
        self.assertEqual(report.changes, 0)
        self.assertIn("its version 1 is with Apple (IN_REVIEW)", "\n".join(report.left))

    def test_game_center_is_turned_on_for_an_app_that_has_it_off(self) -> None:
        self.store = FakeAppStoreConnect(game_center=False)
        dry = self.run_sync(apply=False)
        self.assertEqual(self.store.writes(), [])
        self.assertIn("would change: turn Game Center on", dry.lines[0])
        self.run_sync(apply=True)
        self.assertEqual(self.store.detail, "detail-1")
        self.assertEqual(len(self.store.leaderboards), 1)

    def test_an_app_the_key_cannot_see_stops_the_run(self) -> None:
        api = sync.Api(lambda: "token", lambda *request: (200, b'{"data": []}'))
        with self.assertRaises(sync.RecordError):
            sync.Sync(api, sync.Report(apply=True)).run(sync.read_leaderboards())

    def test_a_refusal_by_apple_is_shown_with_its_reason(self) -> None:
        self.run_sync(apply=True)
        self.store.set_state("LIVE")
        words_id = next(iter(self.store.words))
        api = sync.Api(lambda: "token", self.store.send)
        with self.assertRaises(sync.ApiError) as raised:
            api.call("PATCH", f"/v2/gameCenterLeaderboardLocalizations/{words_id}", {"data": {"attributes": {}}})
        self.assertIn("HTTP 409", str(raised.exception))
        self.assertIn("The version cannot be changed in its state.", str(raised.exception))


class RecordTest(unittest.TestCase):
    def test_the_file_of_the_game_has_the_one_leaderboard(self) -> None:
        (leaderboard,) = sync.read_leaderboards()
        self.assertEqual(leaderboard.identifier, IDENTIFIER)
        self.assertEqual(
            leaderboard.attributes,
            {
                "referenceName": "Best score",
                "defaultFormatter": "INTEGER",
                "scoreSortType": "DESC",
                "submissionType": "BEST_SCORE",
            },
        )

    def test_the_game_sends_its_score_to_the_leaderboard_of_the_file(self) -> None:
        header = (ROOT / "apps/game/src/services/game_center_score_service.hpp").read_text(encoding="utf-8")
        found = re.search(r'GAME_CENTER_LEADERBOARD_ID\s*=\s*"([^"]+)"', header)
        self.assertIsNotNone(found)
        self.assertEqual(found.group(1), IDENTIFIER)

    def test_the_public_pages_use_the_name_of_the_file(self) -> None:
        (leaderboard,) = sync.read_leaderboards()
        for page in ("docs/privacy.md", "docs/support.md", "docs/store/app-store.md"):
            self.assertIn(leaderboard.names["en-US"], (ROOT / page).read_text(encoding="utf-8"), page)

    def test_every_fault_is_named_at_once(self) -> None:
        def broken(document: dict[str, Any]) -> None:
            one = document["leaderboards"][0]
            one["sort"] = "UP"
            del one["en"]
            document["leaderboards"].append({**one, "referenceName": ""})
            document["leaderboards"].append({**one, "id": "com.example.other"})

        with tempfile.TemporaryDirectory() as folder, self.assertRaises(sync.RecordError) as raised:
            sync.read_leaderboards(record_in(Path(folder), broken))
        text = str(raised.exception)
        self.assertIn("UP is not one of ASC, DESC", text)
        self.assertIn('it has no "en"', text)
        self.assertIn("is there twice", text)
        self.assertIn('"referenceName" is missing or empty', text)
        self.assertIn("must start with " + sync.BUNDLE_ID, text)


class TokenTest(unittest.TestCase):
    def test_a_der_signature_becomes_the_64_bytes_of_a_token(self) -> None:
        r = int.from_bytes(bytes(range(1, 33)), "big")
        s = 0x80 << 248  # the top bit set, so DER writes a zero before it
        der_r = b"\x02\x20" + r.to_bytes(32, "big")
        der_s = b"\x02\x21\x00" + s.to_bytes(32, "big")
        der = b"\x30" + bytes([len(der_r) + len(der_s)]) + der_r + der_s
        self.assertEqual(sync.der_to_raw(der), r.to_bytes(32, "big") + s.to_bytes(32, "big"))
        with self.assertRaises(ValueError):
            sync.der_to_raw(b"not a signature")

    def test_the_token_names_the_key_and_is_made_again_before_it_runs_out(self) -> None:
        clock = [1_000_000.0]
        token = sync.Token("KEY123", "issuer-1", "the key", sign=lambda key, message: b"\x01" * 64, now=lambda: clock[0])
        first = token()
        header, claims = (json.loads(base64.urlsafe_b64decode(part + "==")) for part in first.split(".")[:2])
        self.assertEqual(header, {"alg": "ES256", "kid": "KEY123", "typ": "JWT"})
        self.assertEqual((claims["iss"], claims["aud"]), ("issuer-1", "appstoreconnect-v1"))
        self.assertLessEqual(claims["exp"] - claims["iat"], 1200)
        self.assertNotIn("the key", first)
        clock[0] += 60
        self.assertEqual(token(), first)
        clock[0] += 600
        self.assertNotEqual(token(), first)


class ApiTest(unittest.TestCase):
    def test_a_token_is_never_sent_outside_the_api(self) -> None:
        api = sync.Api(lambda: "token", lambda *request: (200, b"{}"))
        with self.assertRaises(ValueError):
            api.call("GET", "https://example.test/v1/apps")

    def test_too_many_requests_is_asked_again_and_a_failed_write_is_not(self) -> None:
        answers = [(429, b""), (200, b'{"data": []}')]
        asked: list[str] = []

        def send(method: str, url: str, headers: dict[str, str], body: bytes | None) -> tuple[int, bytes]:
            asked.append(method)
            return answers.pop(0)

        api = sync.Api(lambda: "token", send, sleep=lambda seconds: None)
        self.assertEqual(api.call("POST", "/v2/gameCenterLeaderboards", {"data": {}}), {"data": []})
        self.assertEqual(asked, ["POST", "POST"])
        answers[:] = [(500, b""), (200, b"{}")]
        asked.clear()
        with self.assertRaises(sync.ApiError):
            api.call("POST", "/v2/gameCenterLeaderboards", {"data": {}})
        self.assertEqual(asked, ["POST"])

    def test_every_page_of_a_list_is_read(self) -> None:
        pages = {
            sync.API + "/v1/things?limit=200": {"data": [{"id": "1"}], "links": {"next": sync.API + "/v1/things?c=2"}},
            sync.API + "/v1/things?c=2": {"data": [{"id": "2"}], "links": {}},
        }
        api = sync.Api(lambda: "token", lambda method, url, headers, body: (200, json.dumps(pages[url]).encode()))
        self.assertEqual([resource["id"] for resource in api.every("/v1/things")], ["1", "2"])


class ProgramTest(unittest.TestCase):
    def run_program(self, arguments: list[str], key: str, send: Any = None) -> tuple[int, str]:
        output = io.StringIO()
        with (
            mock.patch.dict(os.environ, {name: key for name in KEY_NAMES}),
            mock.patch.object(sync, "Token", lambda *parts: lambda: "token"),
            contextlib.redirect_stdout(output),
            contextlib.redirect_stderr(output),
        ):
            status = sync.main(arguments, send) if send else sync.main(arguments)
        return status, output.getvalue()

    def test_validate_needs_no_key(self) -> None:
        status, text = self.run_program(["--validate"], "")
        self.assertEqual(status, 0, text)

    def test_without_the_key_the_program_says_which_secrets_are_not_set(self) -> None:
        status, text = self.run_program([], "")
        self.assertEqual(status, 1)
        for name in KEY_NAMES:
            self.assertIn(name, text)

    def test_without_apply_the_program_changes_nothing(self) -> None:
        store = FakeAppStoreConnect()
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "output"
            status, text = self.run_program(["--output", str(output)], "set", store.send)
            self.assertEqual(status, 0, text)
            self.assertEqual(output.read_text(encoding="utf-8"), "changes=2\n")
        self.assertEqual(store.writes(), [])
        self.assertIn("Run with --apply", text)


if __name__ == "__main__":
    unittest.main()
