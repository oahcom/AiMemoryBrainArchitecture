from __future__ import annotations

import json
import os
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_pr_base_release_guard as guard


def event(
    base="main", head="feat/example", labels=None, number=42,
    base_repo="oahcom/AiMemoryBrainArchitecture",
    head_repo="oahcom/AiMemoryBrainArchitecture",
):
    return {
        "number": number,
        "pull_request": {
            "number": number,
            "base": {"ref": base, "repo": {"full_name": base_repo}},
            "head": {
                "ref": head,
                "repo": {"full_name": head_repo} if head_repo is not None else None,
            },
            "labels": [{"name": name} for name in (labels or [])],
        },
    }


class ReleaseBranchTests(unittest.TestCase):
    def test_accepts_only_real_iso_calendar_release_names(self):
        self.assertEqual(guard.release_date("release/2026-12-08"), date(2026, 12, 8))
        for name in (
            "release/2026-02-30", "release/2026-2-03", "release/2026-12-08-extra",
            "release/2026-12-08/patch", "main", "release/not-a-date",
        ):
            with self.subTest(name=name):
                self.assertIsNone(guard.release_date(name))

    def test_latest_release_uses_calendar_date_and_ignores_invalid_names(self):
        self.assertEqual(
            guard.latest_release([
                "release/2026-12-07", "release/2026-12-08",
                "release/2026-02-30", "release/2026-11-30", "main",
            ]),
            "release/2026-12-08",
        )

    def test_no_valid_release_returns_none(self):
        self.assertIsNone(guard.latest_release(["main", "release/2026-02-30"]))


class DecisionTests(unittest.TestCase):
    def test_ordinary_pr_to_main_is_blocked_with_one_click_rebase_command(self):
        allowed, message = guard.evaluate(
            event(number=2917), ["main", "release/2026-12-07", "release/2026-12-08"]
        )
        self.assertFalse(allowed)
        self.assertIn("gh pr edit 2917 --base release/2026-12-08", message)

    def test_non_main_base_is_allowed(self):
        self.assertTrue(guard.evaluate(
            event(base="release/2026-12-08"),
            ["release/2026-12-08"],
        )[0])

    def test_empty_or_whitespace_base_and_head_refs_fail_closed(self):
        for field in ("base", "head"):
            for value in ("", "   ", "\t"):
                payload = event()
                payload["pull_request"][field]["ref"] = value
                with self.subTest(field=field, value=value):
                    with self.assertRaises(guard.GuardError):
                        guard.evaluate(payload, ["release/2026-12-08"])

    def test_non_string_base_and_head_refs_fail_closed(self):
        for field in ("base", "head"):
            for value in (None, 42, []):
                payload = event()
                payload["pull_request"][field]["ref"] = value
                with self.subTest(field=field, value=value):
                    with self.assertRaises(guard.GuardError):
                        guard.evaluate(payload, ["release/2026-12-08"])

    def test_old_release_base_is_blocked_with_latest_release_command(self):
        allowed, message = guard.evaluate(
            event(base="release/2026-12-07"),
            ["release/2026-12-07", "release/2026-12-08"],
        )
        self.assertFalse(allowed)
        self.assertIn("gh pr edit 42 --base release/2026-12-08", message)

    def test_latest_release_base_is_allowed(self):
        allowed, _ = guard.evaluate(
            event(base="release/2026-12-08"),
            ["release/2026-12-07", "release/2026-12-08"],
        )
        self.assertTrue(allowed)

    def test_allow_main_base_label_is_explicit_exception(self):
        self.assertTrue(guard.evaluate(
            event(labels=["allow-main-base"]),
            ["release/2026-12-08"],
        )[0])

    def test_same_repository_release_source_is_promotion_exception(self):
        self.assertTrue(guard.evaluate(
            event(head="release/2026-12-08"),
            ["release/2026-12-08"],
        )[0])

    def test_same_repository_comparison_ignores_case(self):
        self.assertTrue(guard.evaluate(
            event(
                head="release/2026-12-08",
                base_repo="OAHCOM/AiMemoryBrainArchitecture",
                head_repo="oahcom/aimemorybrainarchitecture",
            ),
            ["release/2026-12-08"],
        )[0])

    def test_fork_release_source_cannot_bypass_main_base_guard(self):
        allowed, message = guard.evaluate(
            event(
                head="release/2099-01-01",
                head_repo="attacker/AiMemoryBrainArchitecture",
            ),
            ["release/2026-12-08"],
        )
        self.assertFalse(allowed)
        self.assertIn("ordinary pull requests must target", message)

    def test_missing_or_null_head_repository_cannot_bypass_main_base_guard(self):
        for missing in (False, True):
            payload = event(head="release/2026-12-08")
            if missing:
                del payload["pull_request"]["head"]["repo"]
            else:
                payload["pull_request"]["head"]["repo"] = None
            with self.subTest(missing=missing):
                allowed, message = guard.evaluate(payload, ["release/2026-12-08"])
                self.assertFalse(allowed)
                self.assertIn("ordinary pull requests must target", message)

    def test_invalid_release_source_is_not_promotion_exception(self):
        self.assertFalse(guard.evaluate(
            event(head="release/2026-02-30"),
            ["release/2026-12-08"],
        )[0])

    def test_no_valid_release_branch_fails_open_as_specified(self):
        allowed, message = guard.evaluate(event(), ["main", "release/2026-02-30"])
        self.assertTrue(allowed)
        self.assertIn("no valid release", message)

    def test_missing_or_malformed_pr_facts_fail_closed(self):
        for payload in ({}, {"pull_request": None},
                        {"pull_request": {"base": {}, "head": {}, "labels": []}},
                        {"pull_request": {
                            "base": {"ref": "main"}, "head": {"ref": "feat/x"},
                            "labels": None,
                        }}):
            with self.subTest(payload=payload):
                with self.assertRaises(guard.GuardError):
                    guard.evaluate(payload, ["release/2026-12-08"])


class WorkflowTests(unittest.TestCase):
    def test_workflow_recomputes_for_label_changes_and_disables_checkout_credentials(self):
        workflow_path = (
            Path(__file__).resolve().parents[2]
            / ".github" / "workflows" / "pr-base-release-guard.yml"
        )
        lines = workflow_path.read_text(encoding="utf-8").splitlines()

        def section(start: str, indent: int) -> list[str]:
            start_index = next(
                index for index, line in enumerate(lines)
                if line.strip() == start and len(line) - len(line.lstrip()) == indent
            )
            result = []
            for line in lines[start_index + 1:]:
                if line.strip() and len(line) - len(line.lstrip()) <= indent:
                    break
                result.append(line)
            return result

        pull_request = section("pull_request:", 2)
        types_lines = [line.strip() for line in pull_request if line.strip().startswith("types:")]
        self.assertEqual(len(types_lines), 1)
        event_types = {
            item.strip()
            for item in types_lines[0].split("[", 1)[1].split("]", 1)[0].split(",")
        }
        self.assertIn("labeled", event_types)
        self.assertIn("unlabeled", event_types)

        checkout_options = section("with:", 8)
        self.assertIn(
            "persist-credentials: false",
            [line.strip() for line in checkout_options],
        )


class ApiTests(unittest.TestCase):
    def test_missing_token_and_invalid_repository_fail_closed(self):
        with self.assertRaises(guard.GuardError):
            guard.read_release_branches("oahcom/repo", "", "https://api.github.com")
        with self.assertRaises(guard.GuardError):
            guard.read_release_branches("../repo", "token", "https://api.github.com")

    def test_reads_and_validates_branch_api_response(self):
        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def read(self):
                return json.dumps([
                    {"name": "main"},
                    {"name": "release/2026-12-08"},
                    {"name": "release/2026-02-30"},
                ]).encode()

        with patch.object(guard.urllib.request, "urlopen", return_value=Response()) as opener:
            branches = guard.read_release_branches(
                "oahcom/AiMemoryBrainArchitecture", "token", "https://api.github.com"
            )
        self.assertEqual(guard.latest_release(branches), "release/2026-12-08")
        request = opener.call_args.args[0]
        self.assertIn("per_page=100&page=1", request.full_url)
        self.assertEqual(request.get_header("Authorization"), "Bearer token")

    def test_api_failure_is_not_treated_as_no_release_branches(self):
        with patch.object(
            guard.urllib.request, "urlopen", side_effect=OSError("offline")
        ):
            with self.assertRaises(guard.GuardError):
                guard.read_release_branches(
                    "oahcom/AiMemoryBrainArchitecture", "token", "https://api.github.com"
                )


if __name__ == "__main__":
    unittest.main()
