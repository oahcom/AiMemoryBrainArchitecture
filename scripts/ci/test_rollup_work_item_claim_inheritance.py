#!/usr/bin/env python3
"""TDD tests for Fail-Closed Rollup PR work-item claim inheritance."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

CI_DIR = Path(__file__).resolve().parent
if str(CI_DIR) not in sys.path:
    sys.path.insert(0, str(CI_DIR))

import check_work_item_claims as claim_checker
import check_work_item_uniqueness as uniq_checker

REPO = "oahcom/AiMemoryBrainArchitecture"


def git(cwd: Path, *args: str) -> str:
    res = subprocess.run(
        ["git", *args],
        cwd=cwd,
        text=True,
        capture_output=True,
        check=True,
    )
    return res.stdout.strip()


def write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def manifest_yaml(aid: str) -> str:
    return (
        f"work_item_id: {aid}\n"
        "title: Rollup inheritance fixture\n"
        "status: active\n"
    )


def a_record_yaml(
    aid: str,
    *,
    pr_number: int | None,
    source_branch: str = "docs/source-pr",
    status: str = "CLAIMED",
) -> str:
    data = {
        "schema_version": 1,
        "work_item_id": aid,
        "status": status,
        "claim": {
            "principal": "oahcom",
            "actor": "oahcom",
            "created_at": "2026-12-11T00:00:00Z",
            "expires_at": "2027-12-11T00:00:00Z",
            "nonce": "deadbeef1234",
            "pull_request_number": pr_number,
            "source_branch": source_branch,
        },
        "target": {
            "manifest_path": f"14-ai-development/work-items/{aid}/manifest.yaml",
        },
        "provenance": {
            "claim_commit": "SELF",
        },
    }
    return yaml.safe_dump(data, sort_keys=False)


class RollupInheritanceFixture(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.remote = self.root / "remote.git"
        self.work = self.root / "work"
        git(self.root, "init", "--bare", str(self.remote))
        git(self.root, "clone", str(self.remote), str(self.work))
        git(self.work, "config", "user.name", "Test")
        git(self.work, "config", "user.email", "test@example.com")
        write_file(self.work / "README.md", "base\n")
        git(self.work, "add", "README.md")
        git(self.work, "commit", "-m", "base")
        self.base_sha = git(self.work, "rev-parse", "HEAD")
        git(self.work, "push", "origin", "HEAD:refs/heads/main")
        self._orig_cwd = Path.cwd()

    def tearDown(self) -> None:
        os.chdir(self._orig_cwd)
        self.tmp.cleanup()

    def publish_a_claim(
        self,
        aid: str,
        *,
        pr_number: int | None,
        source_branch: str = "docs/source-pr",
        status: str = "CLAIMED",
    ) -> str:
        git(self.work, "checkout", "--orphan", f"tmp-a-{aid}")
        git(self.work, "rm", "-rf", "--quiet", ".")
        write_file(
            self.work / f"scripts/ci/aid-claims/records/{aid}.yaml",
            a_record_yaml(
                aid,
                pr_number=pr_number,
                source_branch=source_branch,
                status=status,
            ),
        )
        git(self.work, "add", ".")
        git(self.work, "commit", "-m", f"claim {aid}")
        sha = git(self.work, "rev-parse", "HEAD")
        git(self.work, "push", "origin", f"HEAD:refs/heads/aid-claims/{aid}")
        git(self.work, "checkout", "-f", self.base_sha)
        return sha

    def publish_b_ledger(self, rows: list[dict]) -> str:
        git(self.work, "checkout", "--orphan", "tmp-b-ledger")
        git(self.work, "rm", "-rf", "--quiet", ".")
        write_file(
            self.work / "14-ai-development/work-items/registry/work-item-claims.yaml",
            yaml.safe_dump({"schema_version": 1, "claims": rows}, sort_keys=False),
        )
        git(self.work, "add", ".")
        git(self.work, "commit", "-m", "ledger")
        sha = git(self.work, "rev-parse", "HEAD")
        git(self.work, "push", "origin", "HEAD:refs/heads/work-item-claims")
        git(
            self.work,
            "fetch",
            "origin",
            "+refs/heads/work-item-claims:refs/remotes/origin/work-item-claims",
        )
        git(self.work, "checkout", "-f", self.base_sha)
        return sha

    def publish_pr_bound_event(
        self,
        aid: str,
        *,
        event_id: str,
        related_pr: int,
        claim_ref_sha: str,
        created_at: str,
        source_branch: str = "docs/source-pr",
        issue_number: int | None = None,
    ) -> str:
        git(self.work, "checkout", "--orphan", f"tmp-ev-{aid}-{event_id}")
        git(self.work, "rm", "-rf", "--quiet", ".")
        payload = {
            "schema_version": 2,
            "event_type": "PR_BOUND",
            "event_id": event_id,
            "work_item_id": aid,
            "actor": "oahcom",
            "created_at": created_at,
            "reason": f"Bind {aid} to PR #{related_pr}",
            "related_pr": related_pr,
            "claim_ref_sha": claim_ref_sha,
            "issue_number": issue_number,
            "source_branch": source_branch,
            "repository": REPO,
        }
        write_file(
            self.work / f"scripts/ci/aid-claims/events/{aid}/{event_id}.yaml",
            yaml.safe_dump(payload, sort_keys=False),
        )
        git(self.work, "add", ".")
        git(self.work, "commit", "-m", f"event {aid}/{event_id}")
        sha = git(self.work, "rev-parse", "HEAD")
        git(
            self.work,
            "push",
            "origin",
            f"HEAD:refs/heads/aid-claim-events/{aid}/{event_id}",
        )
        git(self.work, "checkout", "-f", self.base_sha)
        return sha

    def make_candidate(self, aids: list[str]) -> str:
        git(self.work, "checkout", "-f", self.base_sha)
        for aid in aids:
            write_file(
                self.work / f"14-ai-development/work-items/{aid}/manifest.yaml",
                manifest_yaml(aid),
            )
        git(self.work, "add", ".")
        git(self.work, "commit", "-m", "candidate")
        return git(self.work, "rev-parse", "HEAD")

    def run_both(
        self,
        head_sha: str,
        *,
        pr_number: int,
        head_ref: str,
        pr_states: dict[int, str],
        branch_prs: dict[str, int] | None = None,
        open_pr_work_items: dict[int, set[str]] | None = None,
    ) -> tuple[int, int]:
        os.chdir(self.work)
        rc_claim = claim_checker.check(
            base_ref=self.base_sha,
            head_ref=head_sha,
            remote="origin",
            pull_request=pr_number,
            pull_request_head_ref=head_ref,
            verify_all=False,
            repo=str(self.work),
            repository=REPO,
            pr_states=pr_states,
            branch_prs=branch_prs or {},
            open_pr_work_items=(
                open_pr_work_items if open_pr_work_items is not None else {}
            ),
        )
        rc_uniq = uniq_checker.check(
            base_ref=self.base_sha,
            head_ref=head_sha,
            pull_request=pr_number,
            repository=REPO,
            registry_ref="refs/remotes/origin/work-item-claims",
            remote="origin",
            pull_request_head_ref=head_ref,
            pr_states=pr_states,
            branch_prs=branch_prs or {},
            open_pr_work_items=(
                open_pr_work_items if open_pr_work_items is not None else {}
            ),
        )
        return rc_claim, rc_uniq

    def test_rollup_inherits_closed_source_pr_passes(self) -> None:
        aid = "AID-2027-951"
        a_sha = self.publish_a_claim(aid, pr_number=3100)
        self.publish_b_ledger([{
            "work_item_id": aid,
            "status": "CLAIMED",
            "pull_request": 3100,
            "repository": REPO,
            "reservation": {
                "ref": f"refs/heads/aid-claims/{aid}",
                "ref_commit_sha": a_sha,
            },
        }])
        head = self.make_candidate([aid])
        rc_c, rc_u = self.run_both(
            head,
            pr_number=3900,
            head_ref="rollup/domain-20261211",
            pr_states={3100: "CLOSED"},
            open_pr_work_items={3900: {aid}},
        )
        self.assertEqual(rc_c, 0)
        self.assertEqual(rc_u, 0)

    def test_rollup_inherits_legacy_a_only_and_null_pr_closed_passes(self) -> None:
        aid_a_only = "AID-2027-952"
        aid_null_b = "AID-2027-953"
        self.publish_a_claim(
            aid_a_only, pr_number=None, source_branch="docs/legacy-a-only"
        )
        a_sha2 = self.publish_a_claim(
            aid_null_b, pr_number=None, source_branch="docs/legacy-null-b"
        )
        self.publish_b_ledger([{
            "work_item_id": aid_null_b,
            "status": "CLAIMED",
            "pull_request": None,
            "repository": REPO,
            "reservation": {
                "ref": f"refs/heads/aid-claims/{aid_null_b}",
                "ref_commit_sha": a_sha2,
            },
        }])
        head = self.make_candidate([aid_a_only, aid_null_b])
        rc_c, rc_u = self.run_both(
            head,
            pr_number=3900,
            head_ref="rollup/domain-20261211",
            pr_states={3101: "CLOSED", 3102: "CLOSED"},
            branch_prs={
                "docs/legacy-a-only": 3101,
                "docs/legacy-null-b": 3102,
            },
            open_pr_work_items={3900: {aid_a_only, aid_null_b}},
        )
        self.assertEqual(rc_c, 0)
        self.assertEqual(rc_u, 0)

    def test_rollup_rejects_when_source_pr_is_still_open(self) -> None:
        aid = "AID-2027-954"
        a_sha = self.publish_a_claim(aid, pr_number=3103)
        self.publish_b_ledger([{
            "work_item_id": aid,
            "status": "CLAIMED",
            "pull_request": 3103,
            "repository": REPO,
            "reservation": {
                "ref": f"refs/heads/aid-claims/{aid}",
                "ref_commit_sha": a_sha,
            },
        }])
        head = self.make_candidate([aid])
        rc_c, rc_u = self.run_both(
            head,
            pr_number=3900,
            head_ref="rollup/domain-20261211",
            pr_states={3103: "OPEN"},
            open_pr_work_items={3900: {aid}},
        )
        self.assertEqual(rc_c, 1)
        self.assertEqual(rc_u, 1)

    def test_rollup_rejects_when_source_pr_is_merged(self) -> None:
        aid = "AID-2027-959"
        a_sha = self.publish_a_claim(aid, pr_number=3107)
        self.publish_b_ledger([{
            "work_item_id": aid,
            "status": "CLAIMED",
            "pull_request": 3107,
            "repository": REPO,
            "reservation": {
                "ref": f"refs/heads/aid-claims/{aid}",
                "ref_commit_sha": a_sha,
            },
        }])
        head = self.make_candidate([aid])
        rc_c, rc_u = self.run_both(
            head,
            pr_number=3900,
            head_ref="rollup/domain-20261211",
            pr_states={3107: "MERGED"},
            open_pr_work_items={3900: {aid}},
        )
        self.assertEqual(rc_c, 1)
        self.assertEqual(rc_u, 1)

    def test_rollup_rejects_unclaimed_aid(self) -> None:
        aid = "AID-2027-955"
        self.publish_b_ledger([])
        head = self.make_candidate([aid])
        rc_c, rc_u = self.run_both(
            head,
            pr_number=3900,
            head_ref="rollup/domain-20261211",
            pr_states={},
            open_pr_work_items={3900: {aid}},
        )
        self.assertEqual(rc_c, 1)
        self.assertEqual(rc_u, 1)

    def test_rollup_rejects_when_two_open_prs_collide_on_same_aid(self) -> None:
        aid = "AID-2027-956"
        a_sha = self.publish_a_claim(aid, pr_number=3104)
        self.publish_b_ledger([{
            "work_item_id": aid,
            "status": "CLAIMED",
            "pull_request": 3104,
            "repository": REPO,
            "reservation": {
                "ref": f"refs/heads/aid-claims/{aid}",
                "ref_commit_sha": a_sha,
            },
        }])
        head = self.make_candidate([aid])
        rc_c, rc_u = self.run_both(
            head,
            pr_number=3900,
            head_ref="rollup/domain-a-20261211",
            pr_states={3104: "CLOSED"},
            open_pr_work_items={3900: {aid}, 3901: {aid}},
        )
        self.assertEqual(rc_c, 1)
        self.assertEqual(rc_u, 1)

    def test_non_rollup_pr_cannot_inherit_closed_source_pr(self) -> None:
        aid = "AID-2027-957"
        a_sha = self.publish_a_claim(aid, pr_number=3105)
        self.publish_b_ledger([{
            "work_item_id": aid,
            "status": "CLAIMED",
            "pull_request": 3105,
            "repository": REPO,
            "reservation": {
                "ref": f"refs/heads/aid-claims/{aid}",
                "ref_commit_sha": a_sha,
            },
        }])
        head = self.make_candidate([aid])
        rc_c, rc_u = self.run_both(
            head,
            pr_number=3902,
            head_ref="feat/not-a-rollup",
            pr_states={3105: "CLOSED"},
            open_pr_work_items={3902: {aid}},
        )
        self.assertEqual(rc_c, 1)
        self.assertEqual(rc_u, 1)

    def test_rollup_rejects_abandoned_tombstone(self) -> None:
        aid = "AID-2027-958"
        a_sha = self.publish_a_claim(aid, pr_number=3106, status="ABANDONED")
        self.publish_b_ledger([{
            "work_item_id": aid,
            "status": "ABANDONED",
            "pull_request": 3106,
            "repository": REPO,
            "reservation": {
                "ref": f"refs/heads/aid-claims/{aid}",
                "ref_commit_sha": a_sha,
            },
        }])
        head = self.make_candidate([aid])
        rc_c, rc_u = self.run_both(
            head,
            pr_number=3900,
            head_ref="rollup/domain-20261211",
            pr_states={3106: "CLOSED"},
            open_pr_work_items={3900: {aid}},
        )
        self.assertEqual(rc_c, 1)
        self.assertEqual(rc_u, 1)

    def _setup_duplicate_pr_bound_fixture(self, aid: str) -> str:
        a_sha = self.publish_a_claim(
            aid, pr_number=3796, source_branch="docs/source-pr"
        )
        self.publish_b_ledger([{
            "work_item_id": aid,
            "status": "CLAIMED",
            "pull_request": 3796,
            "repository": REPO,
            "reservation": {
                "ref": f"refs/heads/aid-claims/{aid}",
                "ref_commit_sha": a_sha,
            },
        }])
        # Earlier PR_BOUND targets the OPEN rollup PR (#3918).
        self.publish_pr_bound_event(
            aid,
            event_id="20261211T084756Z-pr3918-aaaa1111",
            related_pr=3918,
            claim_ref_sha=a_sha,
            created_at="2026-12-11T08:47:56Z",
        )
        # Later PR_BOUND targets the closed unmerged predecessor PR (#3796).
        self.publish_pr_bound_event(
            aid,
            event_id="20261211T093206Z-bbbb2222",
            related_pr=3796,
            claim_ref_sha=a_sha,
            created_at="2026-12-11T09:32:06Z",
        )
        return self.make_candidate([aid])

    def test_duplicate_pr_bound_rollup_open_plus_later_closed_predecessor_passes(
        self,
    ) -> None:
        aid = "AID-2027-961"
        head = self._setup_duplicate_pr_bound_fixture(aid)
        rc_c, rc_u = self.run_both(
            head,
            pr_number=3918,
            head_ref="rollup/03-memory-brain-20261211",
            pr_states={3918: "OPEN", 3796: "CLOSED"},
            open_pr_work_items={3918: {aid}},
        )
        self.assertEqual(rc_c, 0)
        self.assertEqual(rc_u, 0)

    def test_duplicate_pr_bound_rejects_open_plus_open(self) -> None:
        aid = "AID-2027-962"
        head = self._setup_duplicate_pr_bound_fixture(aid)
        rc_c, rc_u = self.run_both(
            head,
            pr_number=3918,
            head_ref="rollup/03-memory-brain-20261211",
            pr_states={3918: "OPEN", 3796: "OPEN"},
            open_pr_work_items={3918: {aid}},
        )
        self.assertEqual(rc_c, 1)
        self.assertEqual(rc_u, 1)

    def test_duplicate_pr_bound_rejects_open_plus_merged(self) -> None:
        aid = "AID-2027-963"
        head = self._setup_duplicate_pr_bound_fixture(aid)
        rc_c, rc_u = self.run_both(
            head,
            pr_number=3918,
            head_ref="rollup/03-memory-brain-20261211",
            pr_states={3918: "OPEN", 3796: "MERGED"},
            open_pr_work_items={3918: {aid}},
        )
        self.assertEqual(rc_c, 1)
        self.assertEqual(rc_u, 1)

    def test_duplicate_pr_bound_rejects_unknown_pr_state(self) -> None:
        aid = "AID-2027-964"
        head = self._setup_duplicate_pr_bound_fixture(aid)
        rc_c, rc_u = self.run_both(
            head,
            pr_number=3918,
            head_ref="rollup/03-memory-brain-20261211",
            pr_states={3918: "OPEN", 3796: "UNKNOWN"},
            open_pr_work_items={3918: {aid}},
        )
        self.assertEqual(rc_c, 1)
        self.assertEqual(rc_u, 1)

        # Missing PR state with no API token must fail closed as INCOMPLETE (2).
        saved_gh = os.environ.pop("GH_TOKEN", None)
        saved_github = os.environ.pop("GITHUB_TOKEN", None)
        try:
            rc_c_inc, rc_u_inc = self.run_both(
                head,
                pr_number=3918,
                head_ref="rollup/03-memory-brain-20261211",
                pr_states={3918: "OPEN"},
                open_pr_work_items={3918: {aid}},
            )
        finally:
            if saved_gh is not None:
                os.environ["GH_TOKEN"] = saved_gh
            if saved_github is not None:
                os.environ["GITHUB_TOKEN"] = saved_github
        self.assertEqual(rc_c_inc, 2)
        self.assertEqual(rc_u_inc, 2)

    def test_duplicate_pr_bound_rejects_non_rollup_pr(self) -> None:
        aid = "AID-2027-965"
        head = self._setup_duplicate_pr_bound_fixture(aid)
        rc_c, rc_u = self.run_both(
            head,
            pr_number=3918,
            head_ref="feat/not-a-rollup",
            pr_states={3918: "OPEN", 3796: "CLOSED"},
            open_pr_work_items={3918: {aid}},
        )
        self.assertEqual(rc_c, 1)
        self.assertEqual(rc_u, 1)

    def test_a_only_rollup_malformed_event_evidence_fails_closed(self) -> None:
        import contextlib
        import io

        aid = "AID-2027-969"
        self.publish_a_claim(
            aid, pr_number=3797, source_branch="docs/source-a-only-malformed"
        )
        # Keep B ledger present (so registry_ref branch runs) but WITHOUT aid -> in_a and not in_b.
        self.publish_b_ledger([])
        # Publish a malformed event record under refs/heads/aid-claim-events/<aid>/<event_id>.
        event_id = "20261211T100000Z-malformed"
        git(self.work, "checkout", "--orphan", f"tmp-bad-event-{aid}")
        git(self.work, "rm", "-rf", ".")
        write_file(
            self.work / f"scripts/ci/aid-claims/events/{aid}/{event_id}.yaml",
            "schema_version: 2\nevent_type: INVALID_EVENT_TYPE\n",
        )
        git(self.work, "add", ".")
        git(self.work, "commit", "-m", f"malformed event {aid}/{event_id}")
        git(
            self.work,
            "push",
            "origin",
            f"HEAD:refs/heads/aid-claim-events/{aid}/{event_id}",
        )
        git(self.work, "checkout", "-f", self.base_sha)

        head = self.make_candidate([aid])
        os.chdir(self.work)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc_uniq = uniq_checker.check(
                base_ref=self.base_sha,
                head_ref=head,
                pull_request=3919,
                repository=REPO,
                registry_ref="refs/remotes/origin/work-item-claims",
                remote="origin",
                pull_request_head_ref="rollup/03-memory-brain-20261211",
                pr_states={3797: "CLOSED", 3919: "OPEN"},
                branch_prs={},
                open_pr_work_items={3919: {aid}},
            )
        output = buf.getvalue()
        self.assertEqual(rc_uniq, 1, msg=output)
        self.assertIn("CLAIM_EVENT_EVIDENCE_INVALID", output)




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

        for idx, file_status in enumerate(("added", "renamed", "copied"), start=1):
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
            b_row={"work_item_id": "AID-2027-251", "status": "CLAIMED", "pull_request": 3002},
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


    def test_fetch_pr_for_branch_fails_closed_for_reused_branch(self) -> None:
        import work_item_rollup_inheritance as rollup

        with self.assertRaisesRegex(RuntimeError, "ambiguous source branch"):
            rollup.fetch_pr_for_branch(
                "docs/reused",
                REPO,
                incomplete_cls=RuntimeError,
                api_fn=lambda _path, _token: [
                    {"number": 3100, "state": "closed"},
                    {"number": 3101, "state": "closed"},
                ],
                token_fn=lambda: "test-token",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
