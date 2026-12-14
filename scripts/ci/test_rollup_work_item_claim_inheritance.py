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




class TestLegacySinglePrBoundSourcePrVerification(unittest.TestCase):
    """P1-1 regression: single PR_BOUND on legacy source_branch claim must verify source PR state."""

    def _legacy_record(self, branch: str = "feat/legacy-owner") -> dict:
        return {
            "work_item_id": "AID-2027-999",
            "status": "CLAIMED",
            "claim": {
                "source_branch": branch,
            },
        }

    def _single_event(self, related_pr: int = 500) -> list[dict]:
        return [
            {
                "event_id": "evt-single-1",
                "event_type": "PR_BOUND",
                "work_item_id": "AID-2027-999",
                "claim_ref_sha": "a" * 40,
                "related_pr": related_pr,
            }
        ]

    def _call_resolve(self, *, pr_state_fn, claim_pr_fn, related_pr: int = 500):
        from work_item_claim_events import resolve_binding

        return resolve_binding(
            self._legacy_record(),
            work_item_id="AID-2027-999",
            claim_ref_sha="a" * 40,
            events=self._single_event(related_pr),
            repository="oahcom/AiMemoryBrainArchitecture",
            pr_state_fn=pr_state_fn,
            claim_pr_fn=claim_pr_fn,
        )

    def test_legacy_single_pr_bound_rejects_open_source_pr(self) -> None:
        effective, problems = self._call_resolve(
            pr_state_fn=lambda pr, _repo: "OPEN" if pr == 400 else "UNKNOWN",
            claim_pr_fn=lambda _claim, _repo: (400, ""),
        )
        self.assertIsNone(effective)
        self.assertTrue(any("not authorised" in p and "OPEN" in p for p in problems), problems)

    def test_legacy_single_pr_bound_rejects_merged_source_pr(self) -> None:
        effective, problems = self._call_resolve(
            pr_state_fn=lambda pr, _repo: "MERGED" if pr == 400 else "UNKNOWN",
            claim_pr_fn=lambda _claim, _repo: (400, ""),
        )
        self.assertIsNone(effective)
        self.assertTrue(any("not authorised" in p and "MERGED" in p for p in problems), problems)

    def test_legacy_single_pr_bound_fails_closed_when_source_branch_unresolvable(self) -> None:
        effective, problems = self._call_resolve(
            pr_state_fn=lambda _pr, _repo: "CLOSED",
            claim_pr_fn=lambda _claim, _repo: (None, "GitHub API unavailable"),
        )
        self.assertIsNone(effective)
        self.assertTrue(any("could not be resolved" in p for p in problems), problems)

    def test_legacy_single_pr_bound_fails_closed_without_claim_pr_fn(self) -> None:
        effective, problems = self._call_resolve(
            pr_state_fn=lambda _pr, _repo: "CLOSED",
            claim_pr_fn=None,
        )
        self.assertIsNone(effective)
        self.assertTrue(any("no claim_pr_fn resolver was supplied" in p for p in problems), problems)

    def test_legacy_single_pr_bound_allows_closed_unmerged_source_pr(self) -> None:
        effective, problems = self._call_resolve(
            pr_state_fn=lambda pr, _repo: "CLOSED" if pr == 400 else "UNKNOWN",
            claim_pr_fn=lambda _claim, _repo: (400, ""),
        )
        self.assertEqual(effective, 500)
        self.assertEqual(problems, [])

    def test_legacy_single_pr_bound_allows_same_pr_initial_binding(self) -> None:
        effective, problems = self._call_resolve(
            pr_state_fn=lambda _pr, _repo: "OPEN",
            claim_pr_fn=lambda _claim, _repo: (500, ""),
        )
        self.assertEqual(effective, 500)
        self.assertEqual(problems, [])

    def test_legacy_single_pr_bound_rejects_unknown_source_pr(self) -> None:
        effective, problems = self._call_resolve(
            pr_state_fn=lambda _pr, _repo: "UNKNOWN",
            claim_pr_fn=lambda _claim, _repo: (400, ""),
        )
        self.assertIsNone(effective)
        self.assertTrue(any("not authorised" in p and "UNKNOWN" in p for p in problems), problems)

    def test_pr_gate_segment8_passes_pr_head_ref_to_check_work_item_claims(self) -> None:
        pr_gate = (Path(__file__).resolve().parents[2] / ".github/workflows/pr-gate.yml").read_text(
            encoding="utf-8"
        )
        seg_start = pr_gate.index("Segment 8 - work-item-id-claim")
        seg_end = pr_gate.index("finish_segment", seg_start)
        seg = pr_gate[seg_start:seg_end]
        self.assertNotRegex(seg, r"(?m)^\s+PR_HEAD_REF:")
        self.assertIn("EVENT_PR_HEAD_REF: ${{ github.event.pull_request.head.ref }}", seg)
        self.assertIn('RESOLVED_PR_HEAD_REF="${PR_HEAD_REF:-${EVENT_PR_HEAD_REF:-}}"', seg)
        self.assertNotIn("github.event.merge_group.head_ref", seg)
        self.assertIn("--pull-request-head-ref", seg)
        self.assertNotIn('${RESOLVED_PR_HEAD_REF:+--pull-request-head-ref', seg)
        self.assertIn('HEAD_REF_ARGS=(--pull-request-head-ref "${RESOLVED_PR_HEAD_REF}")', seg)
        self.assertIn('"${HEAD_REF_ARGS[@]}"', seg)
        self.assertIn("test_rollup_work_item_claim_inheritance.py", seg)
        self.assertIn("test_rollup_fetch_open_pr_work_items.py", seg)
        seg456_start = pr_gate.index("Segments 4, 5, 6")
        seg456_end = pr_gate.index("run: bash scripts/ci/run_pr_gate_segments_456.sh", seg456_start)
        self.assertNotRegex(pr_gate[seg456_start:seg456_end], r"(?m)^\s+PR_HEAD_REF:")
        seg456_sh = (Path(__file__).resolve().parents[2] / "scripts/ci/run_pr_gate_segments_456.sh").read_text(
            encoding="utf-8"
        )
        mg_start = seg456_sh.index('elif [ "$EVENT_NAME" = "merge_group" ]; then')
        mg_end = seg456_sh.index('elif [ "$EVENT_NAME" = "push" ]; then', mg_start)
        mg_block = seg456_sh[mg_start:mg_end]
        self.assertIn('test -n "${PR_HEAD_REF:-}"', mg_block)
        self.assertIn('--pull-request-head-ref "${PR_HEAD_REF}"', mg_block)
        self.assertNotIn('${MG_HEAD_REF#refs/heads/}', mg_block)
        claim_wf = (Path(__file__).resolve().parents[2] / ".github/workflows/work-item-id-claim.yml").read_text(
            encoding="utf-8"
        )
        self.assertNotRegex(claim_wf, r"(?m)^\s+PR_HEAD_REF:")
        self.assertIn(
            "EVENT_PR_HEAD_REF: ${{ github.event.pull_request.head.ref }}", claim_wf
        )
        self.assertIn(
            'RESOLVED_PR_HEAD_REF="${PR_HEAD_REF:-${EVENT_PR_HEAD_REF:-}}"',
            claim_wf,
        )
        self.assertNotIn("github.event.merge_group.head_ref", claim_wf)
        self.assertNotIn('${RESOLVED_PR_HEAD_REF:+--pull-request-head-ref', claim_wf)
        self.assertIn('HEAD_REF_ARGS=(--pull-request-head-ref "${RESOLVED_PR_HEAD_REF}")', claim_wf)
        self.assertIn('"${HEAD_REF_ARGS[@]}"', claim_wf)

        import subprocess
        from work_item_rollup_inheritance import is_rollup_head_ref

        bash_script = (
            'HEAD_REF_ARGS=(); '
            'if [ -n "${RESOLVED_PR_HEAD_REF}" ]; then HEAD_REF_ARGS=(--pull-request-head-ref "${RESOLVED_PR_HEAD_REF}"); fi; '
            'python3 -c "import json,sys; print(json.dumps(sys.argv[1:]))" "${HEAD_REF_ARGS[@]}"'
        )
        for val, expected in [
            ("rollup/real-pr", ["--pull-request-head-ref", "rollup/real-pr"]),
            ("rollup/with space & $special", ["--pull-request-head-ref", "rollup/with space & $special"]),
            ("", []),
        ]:
            proc = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", bash_script],
                env={"PATH": "/usr/bin:/bin", "RESOLVED_PR_HEAD_REF": val},
                check=True, capture_output=True, text=True,
            )
            import json
            argv = json.loads(proc.stdout.strip())
            self.assertEqual(argv, expected)
            if val:
                self.assertTrue(is_rollup_head_ref(argv[1]))


class TestRollupContextLegacySinglePrBoundVerification(unittest.TestCase):
    """P1 regression: RollupInheritanceContext.try_inherit must verify legacy predecessor PR on single PR_BOUND."""

    def _run_try_inherit(
        self,
        *,
        source_pr: int | None,
        source_state: str,
        target_pr: int = 500,
    ) -> tuple[bool, int | None]:
        from work_item_rollup_inheritance import RollupInheritanceContext

        claim_sha = "b" * 40
        record = {
            "work_item_id": "AID-2027-998",
            "status": "CLAIMED",
            "claim": {"source_branch": "feat/legacy-src"},
        }
        events = {
            "AID-2027-998": [
                {
                    "event_id": "evt-ctx-1",
                    "event_type": "PR_BOUND",
                    "work_item_id": "AID-2027-998",
                    "claim_ref_sha": claim_sha,
                    "related_pr": target_pr,
                }
            ]
        }
        pr_states = {target_pr: "CLOSED", 600: "OPEN"}
        if source_pr is not None:
            pr_states[source_pr] = source_state
        branch_prs = {"feat/legacy-src": source_pr}

        ctx = RollupInheritanceContext(
            repository="oahcom/AiMemoryBrainArchitecture",
            pull_request=600,
            pull_request_head_ref="rollup/batch-legacy",
            event_records=events,
            event_matches_identity_fn=lambda _ev, _claim: True,
            incomplete_cls=RuntimeError,
            pr_states=pr_states,
            branch_prs=branch_prs,
            open_pr_work_items={600: {"AID-2027-998"}},
        )
        eff = ctx.effective_pr_from_events("AID-2027-998", record, claim_sha)
        ok, _ = ctx.try_inherit("AID-2027-998", record, claim_sha)
        return ok, eff

    def test_try_inherit_rejects_open_legacy_source_pr(self) -> None:
        ok, eff = self._run_try_inherit(source_pr=400, source_state="OPEN")
        self.assertIsNone(eff)
        self.assertFalse(ok)

    def test_try_inherit_rejects_merged_legacy_source_pr(self) -> None:
        ok, eff = self._run_try_inherit(source_pr=400, source_state="MERGED")
        self.assertIsNone(eff)
        self.assertFalse(ok)

    def test_try_inherit_rejects_unknown_legacy_source_pr(self) -> None:
        ok, eff = self._run_try_inherit(source_pr=400, source_state="UNKNOWN")
        self.assertIsNone(eff)
        self.assertFalse(ok)

    def test_try_inherit_rejects_unresolvable_legacy_source_branch(self) -> None:
        ok, eff = self._run_try_inherit(source_pr=None, source_state="CLOSED")
        self.assertIsNone(eff)
        self.assertFalse(ok)

    def test_try_inherit_allows_closed_legacy_source_pr(self) -> None:
        ok, eff = self._run_try_inherit(source_pr=400, source_state="CLOSED")
        self.assertEqual(eff, 500)
        self.assertTrue(ok)

    def test_merge_group_payload_resolves_rollup_head_ref_for_inheritance(self) -> None:
        import json
        import os
        import tempfile
        from unittest import mock
        import pr_context
        from work_item_rollup_inheritance import RollupInheritanceContext

        base_sha = "1" * 40
        head_sha = "2" * 40
        queue_ref = "refs/heads/gh-readonly-queue/release/2026-12-14/pr-600-abcdef"
        assoc_pr = {
            "number": 600,
            "body": "Rollup PR body",
            "base": {"sha": base_sha},
            "head": {"sha": head_sha, "ref": "rollup/2026-12-14-batch"},
        }
        with tempfile.TemporaryDirectory() as td:
            ev_path = Path(td) / "event.json"
            ev_path.write_text(
                json.dumps(
                    {
                        "merge_group": {
                            "base_sha": base_sha,
                            "head_sha": head_sha,
                            "head_ref": queue_ref,
                        }
                    }
                ),
                encoding="utf-8",
            )
            env_overrides = {
                "GITHUB_EVENT_NAME": "merge_group",
                "GITHUB_EVENT_PATH": str(ev_path),
                "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
                "GITHUB_TOKEN": "test-token",
            }
            with mock.patch.dict(os.environ, env_overrides, clear=True):
                with mock.patch.object(
                    pr_context,
                    "HTTP_FETCHER",
                    lambda *_a, **_kw: (200, json.dumps([assoc_pr]).encode("utf-8")),
                ):
                    resolved = pr_context.resolve_context()

        self.assertEqual(resolved["PR_HEAD_REF"], "rollup/2026-12-14-batch")

        claim_sha = "b" * 40
        record = {
            "work_item_id": "AID-2027-998",
            "status": "CLAIMED",
            "claim": {"source_branch": "feat/legacy-src"},
        }
        events = {
            "AID-2027-998": [
                {
                    "event_id": "evt-mg-1",
                    "event_type": "PR_BOUND",
                    "work_item_id": "AID-2027-998",
                    "claim_ref_sha": claim_sha,
                    "related_pr": 500,
                }
            ]
        }
        # Raw merge_group queue ref must stay fail-closed.
        ctx_queue = RollupInheritanceContext(
            repository="oahcom/AiMemoryBrainArchitecture",
            pull_request=600,
            pull_request_head_ref=queue_ref,
            event_records=events,
            event_matches_identity_fn=lambda _ev, _claim: True,
            incomplete_cls=RuntimeError,
            pr_states={400: "CLOSED", 500: "CLOSED", 600: "OPEN"},
            branch_prs={"feat/legacy-src": 400},
            open_pr_work_items={600: {"AID-2027-998"}},
        )
        ok_queue, _ = ctx_queue.try_inherit("AID-2027-998", record, claim_sha)
        self.assertFalse(ok_queue)

        # Resolved original PR head.ref from pr_context activates valid inheritance.
        ctx_resolved = RollupInheritanceContext(
            repository="oahcom/AiMemoryBrainArchitecture",
            pull_request=600,
            pull_request_head_ref=resolved["PR_HEAD_REF"],
            event_records=events,
            event_matches_identity_fn=lambda _ev, _claim: True,
            incomplete_cls=RuntimeError,
            pr_states={400: "CLOSED", 500: "CLOSED", 600: "OPEN"},
            branch_prs={"feat/legacy-src": 400},
            open_pr_work_items={600: {"AID-2027-998"}},
        )
        ok_resolved, _ = ctx_resolved.try_inherit("AID-2027-998", record, claim_sha)
        self.assertTrue(ok_resolved)


    def test_historical_b_row_owner_and_repository_identity_fail_closed(self) -> None:
        """Historical B row must match A claim owner PR (CLOSED) and repository."""
        from work_item_rollup_inheritance import RollupInheritanceContext
        claim_sha = "c" * 40
        record = {
            "work_item_id": "AID-2027-998",
            "status": "CLAIMED",
            "claim": {"pull_request_number": 300},
        }
        ctx = RollupInheritanceContext(
            repository="oahcom/AiMemoryBrainArchitecture",
            pull_request=500,
            pull_request_head_ref="rollup/2026-12-14-batch",
            event_records={},
            event_matches_identity_fn=lambda _ev, _claim: True,
            incomplete_cls=RuntimeError,
            pr_states={300: "CLOSED", 400: "MERGED", 401: "CLOSED", 500: "OPEN"},
            open_pr_work_items={500: {"AID-2027-998"}},
        )
        # Historical B row owned by another MERGED PR (#400) must fail closed.
        b_merged_other = {
            "work_item_id": "AID-2027-998",
            "status": "CLAIMED",
            "pull_request": 400,
            "repository": "oahcom/AiMemoryBrainArchitecture",
            "reservation": {"ref": "refs/heads/work-item-registry"},
        }
        self.assertFalse(ctx.try_inherit("AID-2027-998", record, claim_sha, b_row=b_merged_other)[0])
        # Historical B row owned by another CLOSED PR (#401) must fail closed.
        b_closed_other = dict(b_merged_other, pull_request=401)
        self.assertFalse(ctx.try_inherit("AID-2027-998", record, claim_sha, b_row=b_closed_other)[0])
        # Cross-repository historical B row must fail closed.
        b_cross_repo = dict(b_merged_other, pull_request=300, repository="other/repo")
        self.assertFalse(ctx.try_inherit("AID-2027-998", record, claim_sha, b_row=b_cross_repo)[0])
        # Non-projection historical B row with null owner must fail closed.
        b_null_owner = dict(b_merged_other, pull_request=None)
        self.assertFalse(ctx.try_inherit("AID-2027-998", record, claim_sha, b_row=b_null_owner)[0])
        # Matching CLOSED owner (#300) in same repo is authorised.
        b_matching = dict(b_merged_other, pull_request=300)
        self.assertTrue(ctx.try_inherit("AID-2027-998", record, claim_sha, b_row=b_matching)[0])

    def test_historical_b_row_duplicate_pr_bound_fails_closed(self) -> None:
        """Historical B row with conflicting duplicate PR_BOUND events must fail closed."""
        from work_item_rollup_inheritance import RollupInheritanceContext
        claim_sha = "d" * 40
        record = {
            "work_item_id": "AID-2027-998",
            "status": "CLAIMED",
            "claim": {"pull_request_number": 300},
        }
        b_matching = {
            "work_item_id": "AID-2027-998",
            "status": "CLAIMED",
            "pull_request": 300,
            "repository": "oahcom/AiMemoryBrainArchitecture",
            "reservation": {"ref": "refs/heads/work-item-registry"},
        }
        events = {
            "AID-2027-998": [
                {
                    "event_id": "evt-1",
                    "event_type": "PR_BOUND",
                    "work_item_id": "AID-2027-998",
                    "claim_ref_sha": claim_sha,
                    "related_pr": 500,
                },
                {
                    "event_id": "evt-2",
                    "event_type": "PR_BOUND",
                    "work_item_id": "AID-2027-998",
                    "claim_ref_sha": claim_sha,
                    "related_pr": 501,
                },
            ]
        }
        ctx = RollupInheritanceContext(
            repository="oahcom/AiMemoryBrainArchitecture",
            pull_request=500,
            pull_request_head_ref="rollup/2026-12-14-batch",
            event_records=events,
            event_matches_identity_fn=lambda _ev, _claim: True,
            incomplete_cls=RuntimeError,
            pr_states={300: "CLOSED", 500: "OPEN", 501: "OPEN"},
            open_pr_work_items={500: {"AID-2027-998"}},
        )
        ok, reason = ctx.try_inherit("AID-2027-998", record, claim_sha, b_row=b_matching)
        self.assertFalse(ok)
        self.assertIsNotNone(reason)

    def test_try_inherit_memoization_cache_hit(self) -> None:
        """Repeated try_inherit calls with the same key hit the instance memoization cache."""
        from work_item_rollup_inheritance import RollupInheritanceContext
        claim_sha = "e" * 40
        record = {
            "work_item_id": "AID-2027-998",
            "status": "CLAIMED",
            "claim": {"pull_request_number": 300},
        }
        ctx = RollupInheritanceContext(
            repository="oahcom/AiMemoryBrainArchitecture",
            pull_request=500,
            pull_request_head_ref="rollup/2026-12-14-batch",
            event_records={},
            event_matches_identity_fn=lambda _ev, _claim: True,
            incomplete_cls=RuntimeError,
            pr_states={300: "CLOSED", 500: "OPEN"},
            open_pr_work_items={500: {"AID-2027-998"}},
        )
        orig_pr_state = ctx.pr_state
        pr_state_calls = 0

        def counting_pr_state(pr: int, repo: str | None) -> str:
            nonlocal pr_state_calls
            pr_state_calls += 1
            return orig_pr_state(pr, repo)

        ctx.pr_state = counting_pr_state  # type: ignore[method-assign]
        ok1, reason1 = ctx.try_inherit("AID-2027-998", record, claim_sha)
        calls_after_first = pr_state_calls
        ok2, reason2 = ctx.try_inherit("AID-2027-998", record, claim_sha)
        self.assertTrue(ok1)
        self.assertTrue(ok2)
        self.assertEqual(reason1, reason2)
        self.assertGreater(calls_after_first, 0)
        self.assertEqual(pr_state_calls, calls_after_first)
