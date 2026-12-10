#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Makes the Game Center leaderboards in App Store Connect the same as apps/game/ios/game-center/leaderboards.json.

    python3 tools/game-center/sync_app_store_connect.py              says what it would change, and changes nothing
    python3 tools/game-center/sync_app_store_connect.py --apply      makes the changes
    python3 tools/game-center/sync_app_store_connect.py --validate   checks leaderboards.json, off line
    python3 tools/game-center/sync_app_store_connect.py --self-test  runs the tests, off line

Ported from tools/game-center/sync_app_store_connect.py of iainchesworthlabs/snake, without the achievements and images,
which this game does not have.

leaderboards.json is the record. For each leaderboard in it the script creates the one that is missing, with its first
version and its names, and brings one that differs back to the file. It needs nothing but Python 3 and the `openssl`
program, which signs the token.

What it never does:

- delete or archive anything, or change an identifier (Apple never lets an identifier change). A leaderboard that is in
  App Store Connect and not in the file is named and left alone;
- add a leaderboard to a version of the app, submit one for review or release one. Those stay with the owner
  (docs/ios.md);
- touch a version that is with Apple (waiting for review, in review, accepted, pending release). It says so and leaves
  it for the next run.

Apple keeps the names of a leaderboard in numbered versions. A version that is not live yet is changed in place. A
version that is live cannot be changed, so a difference starts the next version, which the owner then sends for review.

The key is an App Store Connect API key, read from the environment and never written to the output:

    APPSTORE_API_KEY_ID, APPSTORE_API_ISSUER_ID, APPSTORE_API_PRIVATE_KEY (the contents of the AuthKey_<id>.p8 file)

It follows version 2 of the Game Center part of the App Store Connect API. Version 1 of that part is deprecated and is
not used.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RECORD = "apps/game/ios/game-center/leaderboards.json"
LEADERBOARDS = ROOT / RECORD
BUNDLE_ID = "com.iainchesworthlabs.heartboommaths"
API = "https://api.appstoreconnect.apple.com"

# The languages of leaderboards.json, as the file names them, and Apple's locale for each.
LOCALES = {"en": "en-US"}

SCORE_FORMATS = (
    "INTEGER", "DECIMAL_POINT_1_PLACE", "DECIMAL_POINT_2_PLACE", "DECIMAL_POINT_3_PLACE", "ELAPSED_TIME_CENTISECOND",
    "ELAPSED_TIME_MINUTE", "ELAPSED_TIME_SECOND", "MONEY_POUND_DECIMAL", "MONEY_POUND", "MONEY_DOLLAR_DECIMAL",
    "MONEY_DOLLAR", "MONEY_EURO_DECIMAL", "MONEY_EURO", "MONEY_FRANC_DECIMAL", "MONEY_FRANC", "MONEY_KRONER_DECIMAL",
    "MONEY_KRONER", "MONEY_YEN",
)  # fmt: skip
SORTS = ("ASC", "DESC")
SUBMISSIONS = ("BEST_SCORE", "MOST_RECENT_SCORE")

MAX_IDENTIFIER = 100  # Apple's limit (App Store Connect help, "Leaderboards").

# The states of a version (GameCenterVersionState). One that is not sent yet is changed in place; one that is with
# Apple is left alone; any other (live, or replaced) cannot be changed, and a difference starts the next version.
EDITABLE = frozenset({"PREPARE_FOR_SUBMISSION", "READY_FOR_REVIEW", "DEVELOPER_REJECTED", "REJECTED"})
WITH_APPLE = frozenset({"WAITING_FOR_REVIEW", "IN_REVIEW", "ACCEPTED", "PENDING_RELEASE"})


# What the file asks for -----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Leaderboard:
    identifier: str
    attributes: dict[str, str]  # as the API names them, without the identifier
    names: dict[str, str]  # Apple's locale, then the name a player sees


class RecordError(Exception):
    """leaderboards.json, or the app it is for, is not as it must be."""


def read_leaderboards(path: Path = LEADERBOARDS) -> list[Leaderboard]:
    """Reads leaderboards.json into what the API is asked for. Every fault is named at once."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise RecordError(f"{path}: {error}") from error
    entries = document.get("leaderboards") if isinstance(document, dict) else None
    if not isinstance(entries, list) or not entries:
        raise RecordError(f'{path}: "leaderboards" is missing or empty')
    faults: list[str] = []
    leaderboards: list[Leaderboard] = []
    seen: set[str] = set()

    def text(entry: dict[str, Any], key: str, where: str) -> str:
        value = entry.get(key)
        if not isinstance(value, str) or not value.strip():
            faults.append(f'{where}: "{key}" is missing or empty')
            return ""
        return value

    for index, entry in enumerate(entries):
        where = f"leaderboard {index + 1}"
        identifier = text(entry, "id", where)
        if identifier:
            where = f"leaderboard {identifier}"
        if identifier and not identifier.startswith(BUNDLE_ID + "."):
            faults.append(f"{where}: the identifier must start with {BUNDLE_ID}.")
        if len(identifier) > MAX_IDENTIFIER:
            faults.append(f"{where}: the identifier is longer than {MAX_IDENTIFIER} characters")
        if identifier in seen:
            faults.append(f"{where}: the identifier {identifier} is there twice")
        seen.add(identifier)
        attributes = {
            "referenceName": text(entry, "referenceName", where),
            "defaultFormatter": text(entry, "scoreFormat", where),
            "scoreSortType": text(entry, "sort", where),
            "submissionType": text(entry, "submission", where),
        }
        for key, allowed in (
            ("defaultFormatter", SCORE_FORMATS),
            ("scoreSortType", SORTS),
            ("submissionType", SUBMISSIONS),
        ):
            if attributes[key] and attributes[key] not in allowed:
                faults.append(f"{where}: {attributes[key]} is not one of {', '.join(allowed)}")
        names = {
            locale: text(entry[key], "name", f"{where}, {locale}")
            for key, locale in LOCALES.items()
            if isinstance(entry.get(key), dict)
        }
        if "en-US" not in names:
            faults.append(f'{where}: it has no "en", and English is the language every leaderboard must have')
        leaderboards.append(Leaderboard(identifier, attributes, names))

    if faults:
        raise RecordError(f"{path}:\n  " + "\n  ".join(faults))
    return leaderboards


# The API ------------------------------------------------------------------------------------------------------------


class ApiError(Exception):
    """A request that App Store Connect refused."""

    def __init__(self, method: str, where: str, status: int, body: bytes) -> None:
        self.status = status
        details: list[str] = []
        try:
            for error in json.loads(body.decode("utf-8")).get("errors", []):
                details.append(" ".join(str(error[key]) for key in ("code", "title", "detail") if error.get(key)))
        except (ValueError, AttributeError, UnicodeDecodeError):
            pass
        super().__init__(f"{method} {where}: HTTP {status}" + "".join(f"\n    {line}" for line in details))


Send = Callable[[str, str, dict[str, str], "bytes | None"], "tuple[int, bytes]"]


def send_over_http(method: str, url: str, headers: dict[str, str], body: bytes | None) -> tuple[int, bytes]:
    """One request. A refusal is returned as its status and body, not raised."""
    request = urllib.request.Request(url, data=body, method=method, headers=headers)  # noqa: S310 (https only, below)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def der_to_raw(signature: bytes) -> bytes:
    """An ECDSA signature as openssl writes it (DER: a sequence of two integers) as the 64 bytes a token carries."""

    def integer(at: int) -> tuple[int, int]:
        if signature[at] != 0x02:
            raise ValueError("not a DER integer")
        length = signature[at + 1]
        if length & 0x80:
            raise ValueError("an integer too long for a P-256 signature")
        start = at + 2
        return int.from_bytes(signature[start : start + length], "big"), start + length

    if len(signature) < 8 or signature[0] != 0x30:
        raise ValueError("not a DER sequence")
    at = 3 if signature[1] & 0x80 else 2
    r, at = integer(at)
    s, at = integer(at)
    if at != len(signature):
        raise ValueError("bytes after the signature")
    return r.to_bytes(32, "big") + s.to_bytes(32, "big")


def sign_with_openssl(private_key: str, message: bytes) -> bytes:
    """Signs with the key of a .p8 file (ES256). The key is on disk, readable by this user alone, only while openssl
    runs."""
    handle, name = tempfile.mkstemp(prefix="authkey-", suffix=".p8")
    try:
        with os.fdopen(handle, "w", encoding="ascii") as file:
            file.write(private_key.strip() + "\n")
        done = subprocess.run(  # noqa: S603
            ["openssl", "dgst", "-sha256", "-sign", name],  # noqa: S607
            input=message,
            capture_output=True,
            check=False,
        )
    finally:
        os.unlink(name)
    if done.returncode != 0:
        # openssl's own words name the fault and never the key.
        raise RuntimeError(
            "openssl could not sign with APPSTORE_API_PRIVATE_KEY: " + done.stderr.decode(errors="replace").strip()
        )
    return der_to_raw(done.stdout)


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


class Token:
    """The token of an App Store Connect API key, made again before it runs out (Apple allows one 20 minutes)."""

    LIFETIME = 600
    MARGIN = 120

    def __init__(
        self,
        key_id: str,
        issuer_id: str,
        private_key: str,
        sign: Callable[[str, bytes], bytes] = sign_with_openssl,
        now: Callable[[], float] = time.time,
    ) -> None:
        self._key_id = key_id
        self._issuer_id = issuer_id
        self._private_key = private_key
        self._sign = sign
        self._now = now
        self._token = ""
        self._expires = 0.0

    def __call__(self) -> str:
        now = self._now()
        if not self._token or now > self._expires - self.MARGIN:
            header = {"alg": "ES256", "kid": self._key_id, "typ": "JWT"}
            claims = {
                "iss": self._issuer_id,
                "iat": int(now),
                "exp": int(now) + self.LIFETIME,
                "aud": "appstoreconnect-v1",
            }
            signed = (
                b64url(json.dumps(header, separators=(",", ":")).encode())
                + "."
                + b64url(json.dumps(claims, separators=(",", ":")).encode())
            )
            self._token = signed + "." + b64url(self._sign(self._private_key, signed.encode("ascii")))
            self._expires = now + self.LIFETIME
        return self._token


class Api:
    """Requests to App Store Connect. The token goes to Apple's API host and nowhere else."""

    TRIES = 4

    def __init__(
        self, token: Callable[[], str], send: Send = send_over_http, sleep: Callable[[float], None] = time.sleep
    ) -> None:
        self._token = token
        self._send = send
        self._sleep = sleep

    def call(
        self, method: str, path: str, body: dict[str, Any] | None = None, query: dict[str, str] | None = None
    ) -> dict[str, Any]:
        url = path if path.startswith(API + "/") else API + path
        if not url.startswith(API + "/"):
            raise ValueError(f"{url} is not Apple's API")
        if query:
            url += "?" + urllib.parse.urlencode(query)
        data = json.dumps(body).encode("utf-8") if body is not None else None
        for attempt in range(1, self.TRIES + 1):
            headers = {"Authorization": "Bearer " + self._token(), "Accept": "application/json"}
            if data is not None:
                headers["Content-Type"] = "application/json"
            status, answer = self._send(method, url, headers, data)
            # Too many requests was not acted on, so anything may be asked again; a fault of the server is only asked
            # again for a read, since a write may have happened.
            again = status == 429 or (method == "GET" and status >= 500)
            if not again or attempt == self.TRIES:
                break
            self._sleep(2.0**attempt)
        where = urllib.parse.urlsplit(url).path
        if status == 204 or (200 <= status < 300 and not answer):
            return {}
        if not 200 <= status < 300:
            raise ApiError(method, where, status, answer)
        return json.loads(answer.decode("utf-8"))

    def every(self, path: str, query: dict[str, str] | None = None) -> list[dict[str, Any]]:
        """Every page of a list."""
        data: list[dict[str, Any]] = []
        page = self.call("GET", path, query={"limit": "200", **(query or {})})
        while True:
            data += page.get("data") or []
            following = (page.get("links") or {}).get("next")
            if not following:
                return data
            page = self.call("GET", following)


# The comparison and the changes ---------------------------------------------------------------------------------------


def linked(kind_of_resource: str, identifier: str) -> dict[str, Any]:
    return {"data": {"type": kind_of_resource, "id": identifier}}


@dataclass
class Report:
    """What a run found: the lines to show, how many changes, and what was left for a person."""

    apply: bool
    lines: list[str] = field(default_factory=list)
    changes: int = 0
    left: list[str] = field(default_factory=list)

    def say(self, line: str) -> None:
        self.lines.append(line)

    def change(self, line: str) -> None:
        self.changes += 1
        self.lines.append(("changed: " if self.apply else "would change: ") + line)

    def leave(self, line: str) -> None:
        self.left.append(line)
        self.lines.append("left alone: " + line)


class Sync:
    def __init__(self, api: Api, report: Report) -> None:
        self._api = api
        self._report = report

    @property
    def apply(self) -> bool:
        return self._report.apply

    def run(self, leaderboards: list[Leaderboard], bundle_id: str = BUNDLE_ID) -> Report:
        api, report = self._api, self._report
        apps = api.every("/v1/apps", {"filter[bundleId]": bundle_id})
        # The filter also matches a longer identifier that starts the same way.
        apps = [app for app in apps if app.get("attributes", {}).get("bundleId") == bundle_id]
        if not apps:
            raise RecordError(f"App Store Connect has no app with the bundle identifier {bundle_id} that this key can see")
        app_id = apps[0]["id"]

        try:
            detail = api.call("GET", f"/v1/apps/{app_id}/gameCenterDetail").get("data")
        except ApiError as error:
            if error.status != 404:
                raise
            detail = None
        detail_id = detail["id"] if detail else None
        if detail_id is None:
            report.change(f"turn Game Center on for {bundle_id}")
            if self.apply:
                body = {"data": {"type": "gameCenterDetails", "relationships": {"app": linked("apps", app_id)}}}
                detail_id = api.call("POST", "/v1/gameCenterDetails", body)["data"]["id"]

        there: dict[str, dict[str, Any]] = {}
        if detail_id is not None:
            listed = api.every(f"/v1/gameCenterDetails/{detail_id}/gameCenterLeaderboardsV2")
            there = {resource["attributes"]["vendorIdentifier"]: resource for resource in listed}
        for leaderboard in leaderboards:
            self.leaderboard(leaderboard, there.get(leaderboard.identifier), detail_id)
        wanted = {leaderboard.identifier for leaderboard in leaderboards}
        for identifier, resource in there.items():
            if identifier not in wanted and not resource["attributes"].get("archived"):
                report.leave(f"leaderboard {identifier} is in App Store Connect and not in leaderboards.json")
        return report

    def leaderboard(self, wanted: Leaderboard, resource: dict[str, Any] | None, detail_id: str | None) -> None:
        api, report = self._api, self._report
        name = f"leaderboard {wanted.identifier}"
        if resource is None:
            facts = ", ".join(f"{key} {value}" for key, value in wanted.attributes.items() if key != "referenceName")
            report.change(f"create {name} ({facts})")
            if not self.apply:
                self.names(wanted, name, None, {})
                return
            body = {
                "data": {
                    "type": "gameCenterLeaderboards",
                    "attributes": {"vendorIdentifier": wanted.identifier, **wanted.attributes},
                    "relationships": {
                        "gameCenterDetail": linked("gameCenterDetails", str(detail_id)),
                        # Apple makes the first version with the leaderboard: a resource to make in the same request
                        # has an identifier of this form, and is described under "included".
                        "versions": {"data": [{"type": "gameCenterLeaderboardVersions", "id": "${version-1}"}]},
                    },
                },
                "included": [{"type": "gameCenterLeaderboardVersions", "id": "${version-1}"}],
            }
            resource = api.call("POST", "/v2/gameCenterLeaderboards", body)["data"]
        else:
            if resource["attributes"].get("archived"):
                report.leave(f"{name} is archived in App Store Connect")
                return
            differs = {
                key: value for key, value in wanted.attributes.items() if resource["attributes"].get(key) != value
            }
            if differs:
                was = ", ".join(
                    f"{key} {resource['attributes'].get(key)!r} to {value!r}" for key, value in differs.items()
                )
                report.change(f"{name}: {was}")
                if self.apply:
                    api.call(
                        "PATCH",
                        f"/v2/gameCenterLeaderboards/{resource['id']}",
                        {"data": {"type": "gameCenterLeaderboards", "id": resource["id"], "attributes": differs}},
                    )

        versions = api.every(f"/v2/gameCenterLeaderboards/{resource['id']}/versions")
        latest = max(versions, key=lambda version: version["attributes"].get("version") or 0, default=None)
        if latest is None:
            self.new_version(wanted, name, resource["id"], "it has no version", {})
            return
        state = latest["attributes"].get("state") or ""
        number = latest["attributes"].get("version")
        there = self.read_names(latest["id"])
        if all(
            locale in there and there[locale]["attributes"].get("name") == text
            for locale, text in wanted.names.items()
        ):
            return
        if state in WITH_APPLE:
            report.leave(
                f"{name} differs from leaderboards.json, and its version {number} is with Apple ({state}); "
                "run this again when Apple has decided"
            )
        elif state in EDITABLE:
            self.names(wanted, name, latest["id"], there)
        else:
            self.new_version(wanted, name, resource["id"], f"version {number} is {state} and cannot be changed", there)

    def new_version(
        self,
        wanted: Leaderboard,
        name: str,
        resource_id: str,
        reason: str,
        before: dict[str, dict[str, Any]],
    ) -> None:
        api, report = self._api, self._report
        report.change(f"{name}: start a new version ({reason}); the owner sends it for review")
        if not self.apply:
            self.names(wanted, name, None, before)
            return
        body = {
            "data": {
                "type": "gameCenterLeaderboardVersions",
                "relationships": {"leaderboard": linked("gameCenterLeaderboards", resource_id)},
            }
        }
        version_id = api.call("POST", "/v2/gameCenterLeaderboardVersions", body)["data"]["id"]
        # Whether Apple starts a version empty or with the names of the one before is not written down, so it is read.
        self.names(wanted, name, version_id, self.read_names(version_id))

    def read_names(self, version_id: str) -> dict[str, dict[str, Any]]:
        """The localizations of a version, by locale."""
        listed = self._api.every(f"/v2/gameCenterLeaderboardVersions/{version_id}/localizations")
        return {resource["attributes"]["locale"]: resource for resource in listed}

    def names(
        self, wanted: Leaderboard, name: str, version_id: str | None, there: dict[str, dict[str, Any]]
    ) -> None:
        """Brings the names of a version to the file. Without a version (a dry run of one not made yet) it only says."""
        api, report = self._api, self._report
        for locale, text in wanted.names.items():
            localization = there.get(locale)
            if localization is None:
                report.change(f'{name}: add {locale} "{text}"')
                if self.apply:
                    body = {
                        "data": {
                            "type": "gameCenterLeaderboardLocalizations",
                            "attributes": {"locale": locale, "name": text},
                            "relationships": {"version": linked("gameCenterLeaderboardVersions", str(version_id))},
                        }
                    }
                    api.call("POST", "/v2/gameCenterLeaderboardLocalizations", body)
            elif localization["attributes"].get("name") != text:
                report.change(f'{name}: {locale} name to "{text}"')
                if self.apply and version_id is not None:
                    api.call(
                        "PATCH",
                        f"/v2/gameCenterLeaderboardLocalizations/{localization['id']}",
                        {
                            "data": {
                                "type": "gameCenterLeaderboardLocalizations",
                                "id": localization["id"],
                                "attributes": {"name": text},
                            }
                        },
                    )
        for locale in there:
            if locale not in wanted.names:
                report.leave(f"{name} has {locale} in App Store Connect, and leaderboards.json has no such language")


# The program ----------------------------------------------------------------------------------------------------------


def summary_of(report: Report, bundle_id: str) -> str:
    """The run as Markdown, for the summary of a workflow run."""
    title = "Game Center changes made" if report.apply else "Game Center changes that would be made (dry run)"
    lines = [f"## {title}", "", f"App: `{bundle_id}`. Record: `{RECORD}`.", ""]
    if not report.lines:
        lines.append("None. App Store Connect matches the file.")
    lines += [f"- {line}" for line in report.lines]
    return "\n".join(lines) + "\n"


def self_test() -> int:
    """Runs tools/tests/test_game_center_sync.py, which holds the cases and a stand-in for App Store Connect."""
    import unittest

    suite = unittest.defaultTestLoader.discover(str(ROOT / "tools" / "tests"), pattern="test_game_center_sync.py")
    result = unittest.TextTestRunner(stream=sys.stderr).run(suite)
    return 0 if result.wasSuccessful() and result.testsRun else 1


def main(argv: list[str] | None = None, send: Send = send_over_http) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--apply", action="store_true", help="make the changes (without it nothing is changed)")
    parser.add_argument("--validate", action="store_true", help="check leaderboards.json, and ask Apple nothing")
    parser.add_argument("--self-test", action="store_true", help="run the script's own tests, and ask Apple nothing")
    parser.add_argument("--leaderboards", type=Path, default=LEADERBOARDS, help="the file that is the record")
    parser.add_argument("--summary", type=Path, default=None, help="append the run as Markdown to this file")
    parser.add_argument(
        "--output", type=Path, default=None, help="append changes=<number> to this file (GITHUB_OUTPUT)"
    )
    arguments = parser.parse_args(argv)
    if arguments.self_test:
        return self_test()

    try:
        leaderboards = read_leaderboards(arguments.leaderboards)
    except RecordError as error:
        print(error, file=sys.stderr)
        return 1
    if arguments.validate:
        print(f"{arguments.leaderboards.name} is in order: {len(leaderboards)} leaderboard(s).")
        return 0

    missing = [
        name
        for name in ("APPSTORE_API_KEY_ID", "APPSTORE_API_ISSUER_ID", "APPSTORE_API_PRIVATE_KEY")
        if not os.environ.get(name)
    ]
    if missing:
        print("Not set: " + ", ".join(missing) + ". They are the App Store Connect API key.", file=sys.stderr)
        return 1
    token = Token(
        os.environ["APPSTORE_API_KEY_ID"], os.environ["APPSTORE_API_ISSUER_ID"], os.environ["APPSTORE_API_PRIVATE_KEY"]
    )
    report = Report(apply=arguments.apply)
    failed = False
    try:
        Sync(Api(token, send), report).run(leaderboards)
    except (ApiError, RecordError, RuntimeError, ValueError) as error:
        failed = True
        report.say(f"stopped: {error}")

    for line in report.lines:
        print(line)
    if failed:
        print(
            "\nStopped at the fault above. What is marked as changed before it was changed; "
            "run again once it is put right.",
            file=sys.stderr,
        )
    elif report.changes == 0:
        print(
            "No changes: App Store Connect matches leaderboards.json."
            + (f" {len(report.left)} left alone, above." if report.left else "")
        )
    elif report.apply:
        print(
            f"\n{report.changes} changes made. "
            "Nothing was added to a version of the app or sent for review: that is the owner's."
        )
    else:
        print(f"\n{report.changes} changes would be made. Run with --apply to make them.")
    if arguments.summary is not None:
        with arguments.summary.open("a", encoding="utf-8") as file:
            file.write(summary_of(report, BUNDLE_ID))
    if arguments.output is not None:
        with arguments.output.open("a", encoding="utf-8") as file:
            file.write(f"changes={report.changes}\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
