#!/usr/bin/env python3
"""Regression tests for fetch_open_pr_work_items fail-closed edge cases."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

CI_DIR = Path(__file__).resolve().parent
if str(CI_DIR) not in sys.path:
    sys.path.insert(0, str(CI_DIR))

REPO = "oahcom/AiMemoryBrainArchitecture"


class FetchOpenPrWorkItemsTests(unittest.TestCase):
    """Regression tests for fetch_open_pr_work_items fail-closed edge cases."""

    def test_3000_file_ceiling_fails_closed(self) -> None:
        import work_item_rollup_inheritance as rollup
        from unittest import mock

        class TestIncomplete(RuntimeError):
            pass

        def fake_api(api_path: str, *, incomplete_cls: type[Exception], **_kwargs):
            if api_path.startswith(f"/repos/{REPO}/pulls?"):
                return [
                    {
                        "number": 4001,
                        "base": {"sha": "a" * 40},
                        "head": {"sha": "b" * 40},
                    }
                ]
            if api_path.startswith(f"/repos/{REPO}/pulls/4001/files?"):
                return [
                    {"filename": f"docs/file_{i}.md", "status": "modified"}
                    for i in range(100)
                ]
            raise AssertionError(f"unexpected API path: {api_path}")

        with mock.patch.object(rollup, "github_api_json", side_effect=fake_api):
            with self.assertRaises(TestIncomplete) as ctx:
                rollup.fetch_open_pr_work_items(
                    REPO, incomplete_cls=TestIncomplete
                )
        self.assertIn("3,000-file", str(ctx.exception))

    def test_2999_files_under_ceiling_passes(self) -> None:
        import work_item_rollup_inheritance as rollup
        from unittest import mock

        class TestIncomplete(RuntimeError):
            pass

        def fake_api(api_path: str, *, incomplete_cls: type[Exception], **_kwargs):
            if api_path.startswith(f"/repos/{REPO}/pulls?"):
                return [
                    {
                        "number": 4002,
                        "base": {"sha": "a" * 40},
                        "head": {"sha": "b" * 40},
                    }
                ]
            if api_path.startswith(f"/repos/{REPO}/pulls/4002/files?"):
                if "page=30" in api_path:
                    return [
                        {"filename": f"docs/last_{i}.md", "status": "modified"}
                        for i in range(99)
                    ]
                return [
                    {"filename": f"docs/file_{i}.md", "status": "modified"}
                    for i in range(100)
                ]
            raise AssertionError(f"unexpected API path: {api_path}")

        with mock.patch.object(rollup, "github_api_json", side_effect=fake_api):
            result = rollup.fetch_open_pr_work_items(
                REPO, incomplete_cls=TestIncomplete
            )
        self.assertEqual(result, {4002: set()})

    def test_modified_manifest_introducing_aid_is_detected(self) -> None:
        import base64
        import work_item_rollup_inheritance as rollup
        from unittest import mock

        class TestIncomplete(RuntimeError):
            pass

        base_sha = "1" * 40
        head_sha = "2" * 40
        manifest_path = "14-ai-development/work-items/AID-2027-966/manifest.yaml"

        def b64(content: str) -> dict:
            return {
                "encoding": "base64",
                "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
            }

        def fake_api(api_path: str, *, incomplete_cls: type[Exception], **_kwargs):
            if api_path.startswith(f"/repos/{REPO}/pulls?"):
                return [
                    {
                        "number": 4003,
                        "base": {"sha": base_sha},
                        "head": {"sha": head_sha},
                    }
                ]
            if api_path.startswith(f"/repos/{REPO}/pulls/4003/files?"):
                return [{"filename": manifest_path, "status": "modified"}]
            if f"/contents/{manifest_path}?ref={base_sha}" in api_path:
                return b64("title: stub without work_item_id\n")
            if f"/contents/{manifest_path}?ref={head_sha}" in api_path:
                return b64("work_item_id: AID-2027-966\ntitle: introduced\n")
            raise AssertionError(f"unexpected API path: {api_path}")

        with mock.patch.object(rollup, "github_api_json", side_effect=fake_api):
            result = rollup.fetch_open_pr_work_items(
                REPO, incomplete_cls=TestIncomplete
            )
        self.assertEqual(result, {4003: {"AID-2027-966"}})

    def test_modified_manifest_without_new_aid_is_ignored(self) -> None:
        import base64
        import work_item_rollup_inheritance as rollup
        from unittest import mock

        class TestIncomplete(RuntimeError):
            pass

        base_sha = "3" * 40
        head_sha = "4" * 40
        manifest_path = "14-ai-development/work-items/AID-2027-967/manifest.yaml"

        def b64(content: str) -> dict:
            return {
                "encoding": "base64",
                "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
            }

        def fake_api(api_path: str, *, incomplete_cls: type[Exception], **_kwargs):
            if api_path.startswith(f"/repos/{REPO}/pulls?"):
                return [
                    {
                        "number": 4004,
                        "base": {"sha": base_sha},
                        "head": {"sha": head_sha},
                    }
                ]
            if api_path.startswith(f"/repos/{REPO}/pulls/4004/files?"):
                return [{"filename": manifest_path, "status": "modified"}]
            if f"/contents/{manifest_path}?ref={base_sha}" in api_path:
                return b64("work_item_id: AID-2027-967\nstatus: IN_PROGRESS\n")
            if f"/contents/{manifest_path}?ref={head_sha}" in api_path:
                return b64("work_item_id: AID-2027-967\nstatus: COMPLETED\n")
            raise AssertionError(f"unexpected API path: {api_path}")

        with mock.patch.object(rollup, "github_api_json", side_effect=fake_api):
            result = rollup.fetch_open_pr_work_items(
                REPO, incomplete_cls=TestIncomplete
            )
        self.assertEqual(result, {4004: set()})

    def test_modified_manifest_missing_sha_fails_closed(self) -> None:
        import work_item_rollup_inheritance as rollup
        from unittest import mock

        class TestIncomplete(RuntimeError):
            pass

        manifest_path = "14-ai-development/work-items/AID-2027-968/manifest.yaml"

        def fake_api(api_path: str, *, incomplete_cls: type[Exception], **_kwargs):
            if api_path.startswith(f"/repos/{REPO}/pulls?"):
                return [{"number": 4005}]
            if api_path.startswith(f"/repos/{REPO}/pulls/4005/files?"):
                return [{"filename": manifest_path, "status": "modified"}]
            raise AssertionError(f"unexpected API path: {api_path}")

        with mock.patch.object(rollup, "github_api_json", side_effect=fake_api):
            with self.assertRaises(TestIncomplete):
                rollup.fetch_open_pr_work_items(
                    REPO, incomplete_cls=TestIncomplete
                )

    def test_added_renamed_copied_manifest_uses_content_id_not_directory(
        self,
    ) -> None:
        import base64
        import work_item_rollup_inheritance as rollup
        from unittest import mock

        class TestIncomplete(RuntimeError):
            pass

        def b64(content: str) -> dict:
            return {
                "encoding": "base64",
                "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
            }

        for idx, file_status in enumerate(("added", "renamed", "copied", "changed"), start=1):
            head_sha = f"{idx}" * 40
            manifest_path = "14-ai-development/work-items/AID-2027-100/manifest.yaml"

            def fake_api(
                api_path: str,
                *,
                incomplete_cls: type[Exception],
                _status: str = file_status,
                _head: str = head_sha,
                _path: str = manifest_path,
                **_kwargs,
            ):
                if api_path.startswith(f"/repos/{REPO}/pulls?"):
                    return [
                        {
                            "number": 4010,
                            "base": {"sha": "0" * 40},
                            "head": {"sha": _head},
                        }
                    ]
                if api_path.startswith(f"/repos/{REPO}/pulls/4010/files?"):
                    return [{"filename": _path, "status": _status}]
                if f"/contents/{_path}?ref={_head}" in api_path:
                    return b64("work_item_id: AID-2027-200\ntitle: mismatched dir\n")
                raise AssertionError(f"unexpected API path: {api_path}")

            with self.subTest(status=file_status):
                with mock.patch.object(
                    rollup, "github_api_json", side_effect=fake_api
                ):
                    result = rollup.fetch_open_pr_work_items(
                        REPO, incomplete_cls=TestIncomplete
                    )
                self.assertEqual(result, {4010: {"AID-2027-200"}})
                authorized, _reason = rollup.rollup_inheritance_authorises(
                    work_item_id="AID-2027-200",
                    record={
                        "work_item_id": "AID-2027-200",
                        "status": "CLAIMED",
                        "claim": {"pull_request_number": 3001},
                    },
                    effective_pull_request=3001,
                    current_pull_request=3999,
                    pull_request_head_ref="rollup/test-r1",
                    repository=REPO,
                    pr_state_fn=lambda _pr, _repo: "CLOSED",
                    claim_pr_fn=lambda _claim, _repo: (3001, "recorded"),
                    open_pr_work_items_fn=lambda: result,
                )
                self.assertFalse(authorized)

    def test_added_manifest_conflicting_identities_fails_closed(self) -> None:
        import base64
        import work_item_rollup_inheritance as rollup
        from unittest import mock

        class TestIncomplete(RuntimeError):
            pass

        head_sha = "9" * 40
        manifest_path = "14-ai-development/work-items/AID-2027-100/manifest.yaml"
        encoded = base64.b64encode(
            b"work_item_id: AID-2027-100\naid: AID-2027-200\n"
        ).decode("ascii")

        def fake_api(api_path: str, *, incomplete_cls: type[Exception], **_kwargs):
            if api_path.startswith(f"/repos/{REPO}/pulls?"):
                return [{"number": 4011, "base": {"sha": "8" * 40}, "head": {"sha": head_sha}}]
            if api_path.startswith(f"/repos/{REPO}/pulls/4011/files?"):
                return [{"filename": manifest_path, "status": "added"}]
            if f"/contents/{manifest_path}?ref={head_sha}" in api_path:
                return {"encoding": "base64", "content": encoded}
            raise AssertionError(f"unexpected API path: {api_path}")

        with mock.patch.object(rollup, "github_api_json", side_effect=fake_api):
            with self.assertRaises(TestIncomplete) as ctx:
                rollup.fetch_open_pr_work_items(
                    REPO, incomplete_cls=TestIncomplete
                )
        self.assertIn("conflicting work-item identity", str(ctx.exception))

    def test_added_manifest_missing_head_sha_fails_closed(self) -> None:
        import work_item_rollup_inheritance as rollup
        from unittest import mock

        class TestIncomplete(RuntimeError):
            pass

        manifest_path = "14-ai-development/work-items/AID-2027-100/manifest.yaml"

        def fake_api(api_path: str, *, incomplete_cls: type[Exception], **_kwargs):
            if api_path.startswith(f"/repos/{REPO}/pulls?"):
                return [{"number": 4012}]
            if api_path.startswith(f"/repos/{REPO}/pulls/4012/files?"):
                return [{"filename": manifest_path, "status": "added"}]
            raise AssertionError(f"unexpected API path: {api_path}")

        with mock.patch.object(rollup, "github_api_json", side_effect=fake_api):
            with self.assertRaises(TestIncomplete):
                rollup.fetch_open_pr_work_items(
                    REPO, incomplete_cls=TestIncomplete
                )

    def test_duplicate_pr_bound_unbound_claim_with_open_source_branch_pr_rejected(
        self,
    ) -> None:
        import work_item_rollup_inheritance as rollup

        record = {
            "work_item_id": "AID-2027-250",
            "status": "CLAIMED",
            "claim": {"source_branch": "feat/original-open-pr"},
        }
        events = [
            {"event_type": "PR_BOUND", "related_pr": 3999},
            {"event_type": "PR_BOUND", "related_pr": 3002},
        ]
        states = {3999: "OPEN", 3002: "CLOSED", 3001: "OPEN"}
        chosen, reason = rollup.disambiguate_rollup_pr_bound_events(
            work_item_id="AID-2027-250",
            record=record,
            matching_events=events,
            current_pull_request=3999,
            pull_request_head_ref="rollup/test-r2",
            repository=REPO,
            pr_state_fn=lambda pr, _repo: states[pr],
            claim_pr_fn=lambda _claim, _repo: (3001, "from source_branch"),
            open_pr_work_items_fn=lambda: {3999: {"AID-2027-250"}},
        )
        self.assertIsNone(chosen)
        self.assertIn("3001", reason)
        self.assertIn("OPEN", reason)


    def test_current_rollup_pr_bound_with_colliding_open_pr_fails_closed(
        self,
    ) -> None:
        import work_item_rollup_inheritance as rollup

        record = {
            "work_item_id": "AID-2027-251",
            "status": "CLAIMED",
            "claim": {"pull_request_number": 3002},
        }
        events = [
            {"event_type": "PR_BOUND", "related_pr": 3999},
            {"event_type": "PR_BOUND", "related_pr": 3002},
        ]
        states = {3999: "OPEN", 3002: "CLOSED", 4005: "OPEN"}
        open_map = {
            3999: {"AID-2027-251"},
            4005: {"AID-2027-251"},
        }
        # Disambiguation picks current rollup PR #3999 (prior PR #3002 is CLOSED),
        # and verify_rollup_inheritance MUST NOT early-return before checking open_map collision (#4005).
        chosen, d_reason = rollup.disambiguate_rollup_pr_bound_events(
            work_item_id="AID-2027-251",
            record=record,
            matching_events=events,
            current_pull_request=3999,
            pull_request_head_ref="rollup/test-r2-collision",
            repository=REPO,
            pr_state_fn=lambda pr, _repo: states[pr],
            claim_pr_fn=lambda _claim, _repo: (3002, "from claim"),
            open_pr_work_items_fn=lambda: open_map,
        )
        self.assertIsNone(chosen)
        self.assertIn("#4005", d_reason)

        ok, reason = getattr(rollup, "rollup_inheritance_authorises")(
            work_item_id="AID-2027-251",
            record=record,
            b_row={"work_item_id": "AID-2027-251", "status": "CLAIMED", "pull_request": 3002, "repository": REPO},
            current_pull_request=3999,
            pull_request_head_ref="rollup/test-r2-collision",
            repository=REPO,
            effective_pull_request=3999,
            pr_state_fn=lambda pr, _repo: states[pr],
            claim_pr_fn=lambda _claim, _repo: (3002, "from claim"),
            open_pr_work_items_fn=lambda: open_map,
        )
        self.assertFalse(ok)
        self.assertIn("#4005", reason)
        self.assertIn("AID-2027-251", reason)


    def test_evaluate_claim_rollup_enforces_open_pr_collision_when_bound_to_current(
        self,
    ) -> None:
        import work_item_rollup_inheritance as rollup

        record = {
            "work_item_id": "AID-2027-252",
            "status": "CLAIMED",
            "claim": {"pull_request_number": 3999},
        }
        # Colliding OPEN PR #4006 MUST fail closed via evaluate_claim_rollup()
        allow, reject = rollup.evaluate_claim_rollup(
            work_item_id="AID-2027-252",
            record=record,
            effective=3999,
            pull_request=3999,
            pull_request_head_ref="rollup/test-p1-01-e2e",
            repository=REPO,
            pr_state_fn=lambda pr, _repo: "OPEN",
            claim_pr_fn=lambda _claim, _repo: (3999, "from claim"),
            open_pr_work_items_fn=lambda: {
                3999: {"AID-2027-252"},
                4006: {"AID-2027-252"},
            },
        )
        self.assertFalse(allow)
        self.assertIsNotNone(reject)
        self.assertIn("#4006", reject)
        self.assertIn("AID-2027-252", reject)

        # Without a colliding OPEN PR, bound_pr == pull_request succeeds cleanly
        allow_ok, reject_ok = rollup.evaluate_claim_rollup(
            work_item_id="AID-2027-252",
            record=record,
            effective=3999,
            pull_request=3999,
            pull_request_head_ref="rollup/test-p1-01-e2e",
            repository=REPO,
            pr_state_fn=lambda pr, _repo: "OPEN",
            claim_pr_fn=lambda _claim, _repo: (3999, "from claim"),
            open_pr_work_items_fn=lambda: {3999: {"AID-2027-252"}},
        )
        self.assertFalse(allow_ok)
        self.assertIsNone(reject_ok)


    def test_select_source_branch_pr_fails_closed_on_multiple_open_or_multiple_closed(self) -> None:
        import work_item_claim_events as events

        class TestIncomplete(RuntimeError):
            pass

        with self.assertRaises(TestIncomplete) as open_ctx:
            events.select_source_branch_pr(
                "feat/ambiguous",
                [
                    {"number": 101, "state": "open"},
                    {"number": 102, "state": "open"},
                ],
                incomplete_cls=TestIncomplete,
            )
        self.assertIn("multiple open pull requests", str(open_ctx.exception))

        # Sole closed PR is allowed.
        self.assertEqual(
            events.select_source_branch_pr(
                "feat/single-closed",
                [{"number": 201, "state": "closed"}],
                incomplete_cls=TestIncomplete,
            ),
            201,
        )

        # Multiple closed PRs (e.g. earlier merged PR + later unmerged closed PR) must fail closed.
        with self.assertRaises(TestIncomplete) as closed_ctx:
            events.select_source_branch_pr(
                "feat/reused-branch",
                [
                    {"number": 201, "state": "closed", "merged_at": "2026-12-10T00:00:00Z"},
                    {"number": 202, "state": "closed", "merged_at": None},
                ],
                incomplete_cls=TestIncomplete,
            )
        self.assertIn("multiple closed pull requests", str(closed_ctx.exception))
        self.assertIn("201, 202", str(closed_ctx.exception))

    def test_fetch_open_pr_work_items_fails_closed_on_malformed_pr_entries(self) -> None:
        import work_item_rollup_inheritance as rollup

        for bad_item, pattern in [
            ("not-a-dict", "non-object entry"),
            ({"number": "3999"}, "invalid number"),
            ({"number": True}, "invalid number"),
            ({"number": 0}, "invalid number"),
        ]:
            with self.subTest(bad_item=bad_item):
                with unittest.mock.patch.object(
                    rollup,
                    "github_api_json",
                    return_value=[bad_item],
                ):
                    with self.assertRaisesRegex(RuntimeError, pattern):
                        rollup.fetch_open_pr_work_items(
                            REPO,
                            incomplete_cls=RuntimeError,
                            cache={},
                        )

    def test_fetch_open_pr_work_items_fails_closed_on_malformed_file_entries(self) -> None:
        import work_item_rollup_inheritance as rollup

        for bad_entry, pattern in [
            ("not-a-dict", "non-object entry"),
            ({"filename": "README.md", "status": None}, "invalid status"),
            ({"filename": "14-ai-development/work-items/AID-2027-999/manifest.yaml", "status": "bogus_status"}, "invalid status"),
            ({"filename": "14-ai-development/work-items/AID-2027-999/manifest.yaml", "status": "unchanged"}, "invalid status"),
            ({"filename": None, "status": "added"}, "invalid filename"),
            ({"filename": "", "status": "added"}, "invalid filename"),
        ]:
            with self.subTest(bad_entry=bad_entry):
                def fake_api(path: str, *, incomplete_cls=RuntimeError):
                    if "/pulls?" in path:
                        return [
                            {
                                "number": 4001,
                                "base": {"sha": "a" * 40},
                                "head": {"sha": "b" * 40},
                            }
                        ]
                    if "/pulls/4001/files?" in path:
                        return [bad_entry]
                    raise AssertionError(f"unexpected path: {path}")

                with unittest.mock.patch.object(
                    rollup,
                    "github_api_json",
                    side_effect=fake_api,
                ):
                    with self.assertRaisesRegex(RuntimeError, pattern):
                        rollup.fetch_open_pr_work_items(
                            REPO,
                            incomplete_cls=RuntimeError,
                            cache={},
                        )

    def test_head_manifest_missing_identity_fails_closed(self) -> None:
        import base64
        import work_item_rollup_inheritance as rollup
        from unittest import mock

        class TestIncomplete(RuntimeError):
            pass

        head_sha = "7" * 40
        manifest_path = "14-ai-development/work-items/AID-2027-970/manifest.yaml"

        def b64(content: str) -> dict:
            return {
                "encoding": "base64",
                "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
            }

        def fake_api(api_path: str, *, incomplete_cls: type[Exception], **_kwargs):
            if api_path.startswith(f"/repos/{REPO}/pulls?"):
                return [{"number": 4010, "base": {"sha": "6" * 40}, "head": {"sha": head_sha}}]
            if api_path.startswith(f"/repos/{REPO}/pulls/4010/files?"):
                return [{"filename": manifest_path, "status": "added"}]
            if f"/contents/{manifest_path}?ref={head_sha}" in api_path:
                return b64("title: missing work item identity\n")
            raise AssertionError(f"unexpected API path: {api_path}")

        with mock.patch.object(rollup, "github_api_json", side_effect=fake_api):
            with self.assertRaises(TestIncomplete) as ctx:
                rollup.fetch_open_pr_work_items(REPO, incomplete_cls=TestIncomplete)
        self.assertIn("no supported work-item identity field", str(ctx.exception))

    def test_open_pr_pagination_ceiling_fails_closed(self) -> None:
        import work_item_rollup_inheritance as rollup
        from unittest import mock

        class TestIncomplete(RuntimeError):
            pass

        def fake_api(api_path: str, *, incomplete_cls: type[Exception], **_kwargs):
            if api_path.startswith(f"/repos/{REPO}/pulls?"):
                return [
                    {"number": i + 1, "base": {"sha": "a" * 40}, "head": {"sha": "b" * 40}}
                    for i in range(100)
                ]
            raise AssertionError(f"unexpected API path: {api_path}")

        with (
            mock.patch.object(rollup, "MAX_OPEN_PR_PAGES", 2),
            mock.patch.object(rollup, "github_api_json", side_effect=fake_api),
        ):
            with self.assertRaises(TestIncomplete) as ctx:
                rollup.fetch_open_pr_work_items(REPO, incomplete_cls=TestIncomplete)
        self.assertIn("pagination ceiling", str(ctx.exception))


    def test_head_manifest_duplicate_work_item_id_key_fails_closed(self) -> None:
        """Competing OPEN PR manifest with duplicate work_item_id keys must fail closed."""
        import base64
        import work_item_rollup_inheritance as rollup
        from unittest import mock

        class TestIncomplete(RuntimeError):
            pass

        head_sha = "8" * 40
        manifest_path = "14-ai-development/work-items/AID-2027-971/manifest.yaml"
        dup_yaml = (
            "work_item_id: AID-2027-971\n"
            "title: duplicate key attack\n"
            "work_item_id: AID-2027-999\n"
        )

        def b64(content: str) -> dict:
            return {
                "encoding": "base64",
                "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
            }

        def fake_api(api_path: str, *, incomplete_cls: type[Exception], **_kwargs):
            if api_path.startswith(f"/repos/{REPO}/pulls?"):
                return [{"number": 4011, "base": {"sha": "6" * 40}, "head": {"sha": head_sha}}]
            if api_path.startswith(f"/repos/{REPO}/pulls/4011/files?"):
                return [{"filename": manifest_path, "status": "added"}]
            if f"/contents/{manifest_path}?ref={head_sha}" in api_path:
                return b64(dup_yaml)
            raise AssertionError(f"unexpected API path: {api_path}")

        with mock.patch.object(rollup, "github_api_json", side_effect=fake_api):
            with self.assertRaises(TestIncomplete) as ctx:
                rollup.fetch_open_pr_work_items(REPO, incomplete_cls=TestIncomplete)
        self.assertIn("ConstructorError", str(ctx.exception))
        self.assertIn("duplicate key", str(ctx.exception))

if __name__ == "__main__":
    unittest.main(verbosity=2)
