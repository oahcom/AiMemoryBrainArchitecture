"""P1 hardening unittest suite for the Same-Issue Remediation Gate.

Split from scripts/ci/test_same_issue_remediation_gate.py to keep each module < 1000 lines
without weakening or altering any assertion.
"""
from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

import scripts.ci.pr_issue_lifecycle as lc
import scripts.ci.remediation_net_diff as rnd
import scripts.ci.same_issue_remediation_gate as gate
import scripts.ci.unverified_index as uidx
from scripts.ci.test_same_issue_remediation_gate import (
    R1_SESSION,
    R2_SESSION,
    RELEASE_BRANCH,
    REPO,
    W_SESSION,
    _commit_file,
    _git,
    _init_repo,
    _make_evidence_comment,
)


class SameIssueRemediationGateP1Tests(unittest.TestCase):
    # ------------------------------------------------------------------
    # P1 Hardening: UUID session enforcement, git-backed anti-laundering,
    # and workflow/lifecycle remediation evidence wiring
    # ------------------------------------------------------------------
    def test_p1_fabricated_non_uuid_session_ids_and_provenance_hook(self) -> None:
        head_sha = "a" * 40
        base_sha = "b" * 40
        digest = "c" * 64
        # Non-UUID fabricated session strings MUST be rejected Fail-Closed.
        bad_ev = {
            "head_sha": head_sha,
            "verdict": "APPROVE_2X",
            "worker_session": "worker-1",
            "reviewer_1": "rev-1",
            "reviewer_2": "rev-2",
            "remediation_base_sha": base_sha,
            "net_diff_sha256": digest,
        }
        with self.assertRaisesRegex(rnd.RemediationEvidenceError, "canonical UUID"):
            rnd.validate_remediation_review_evidence(
                bad_ev,
                expected_head_sha=head_sha,
                expected_remediation_base_sha=base_sha,
                expected_net_diff_sha256=digest,
            )

        # Canonical UUIDs pass syntax check, and session_verifier enforces provenance Fail-Closed.
        good_ev = {
            "head_sha": head_sha,
            "verdict": "APPROVE_2X",
            "worker_session": "11111111-1111-4111-8111-111111111111",
            "reviewer_1": "22222222-2222-4222-8222-222222222222",
            "reviewer_2": "33333333-3333-4333-8333-333333333333",
            "remediation_base_sha": base_sha,
            "net_diff_sha256": digest,
        }
        rnd.validate_remediation_review_evidence(
            good_ev,
            expected_head_sha=head_sha,
            expected_remediation_base_sha=base_sha,
            expected_net_diff_sha256=digest,
            session_verifier=lambda _ev, _sha: (True, "ok"),
        )
        with self.assertRaisesRegex(rnd.RemediationEvidenceError, "session provenance failed"):
            rnd.validate_remediation_review_evidence(
                good_ev,
                expected_head_sha=head_sha,
                expected_remediation_base_sha=base_sha,
                expected_net_diff_sha256=digest,
                session_verifier=lambda _ev, _sha: (False, "unverified session receipt"),
            )

    def test_p1_git_backed_anti_laundering_blocks_partial_remediation_without_manual_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_repo(Path(tmp))
            c0 = _commit_file(repo, "pkg/a.py", "a0\n", "base a")
            _commit_file(repo, "pkg/b.py", "b0\n", "base b")
            c_base = _git(repo, "rev-parse", "HEAD")

            # Predecessor #3901 modifies BOTH pkg/a.py and pkg/b.py
            (repo / "pkg/a.py").write_text("a_bug\n", encoding="utf-8")
            (repo / "pkg/b.py").write_text("b_bug\n", encoding="utf-8")
            _git(repo, "add", "pkg/a.py", "pkg/b.py")
            _git(repo, "commit", "-m", "feat: buggy pred (#3901)")
            c_pred = _git(repo, "rev-parse", "HEAD")

            entry_a = uidx.UnverifiedEntry(
                pr=3901,
                commit_sha=c_pred,
                parent_sha=c_base,
                issues=(4015,),
                files=("pkg/a.py", "pkg/b.py"),
            )

            # Partial remediation #3910 modifies ONLY pkg/a.py (omits pkg/b.py)
            c_partial = _commit_file(repo, "pkg/a.py", "a_fixed\n", "fix: partial (#3910)")
            net_partial = rnd.compute_net_diff(
                repo,
                predecessor_commits=[c_pred],
                pr_base_sha=c_pred,
                pr_head_sha=c_partial,
            )
            self.assertEqual(net_partial.remediation_pr_paths, ("pkg/a.py",))
            ev_partial = _make_evidence_comment(
                head_sha=c_partial,
                remediation_base_sha=net_partial.remediation_base_sha,
                net_diff_sha256=net_partial.net_diff_sha256,
            )
            partial_dec = gate.evaluate_remediation_clearance(
                candidate_pr={
                    "number": 3910,
                    "head_sha": c_partial,
                    "body": "Closes #4015\nRemediates: #3901",
                    "comments": [ev_partial],
                },
                unverified_predecessors=[entry_a],
                sqlite_verifier=lambda _pr, _sha: (True, "ok"),
                issue_parser=lc.parse_issue_references,
                strip_code_fn=lc._without_code,
                repo_root=repo,
                pr_base_sha=c_pred,
                pr_head_sha=c_partial,
            )
            self.assertEqual(partial_dec.cleared_prs, ())
            self.assertIn("partial_remediation_cannot_launder_predecessor", partial_dec.uncleared_reasons[3901])
            self.assertIn("pkg/b.py", partial_dec.uncleared_reasons[3901])

            # Full remediation #3911 modifies BOTH pkg/a.py and pkg/b.py -> CLEARS #3901
            _git(repo, "checkout", "-b", "full-fix", c_pred)
            (repo / "pkg/a.py").write_text("a_fixed\n", encoding="utf-8")
            (repo / "pkg/b.py").write_text("b_fixed\n", encoding="utf-8")
            _git(repo, "add", "pkg/a.py", "pkg/b.py")
            _git(repo, "commit", "-m", "fix: full remediation (#3911)")
            c_full = _git(repo, "rev-parse", "HEAD")
            net_full = rnd.compute_net_diff(
                repo,
                predecessor_commits=[c_pred],
                pr_base_sha=c_pred,
                pr_head_sha=c_full,
            )
            self.assertEqual(net_full.remediation_pr_paths, ("pkg/a.py", "pkg/b.py"))
            ev_full = _make_evidence_comment(
                head_sha=c_full,
                remediation_base_sha=net_full.remediation_base_sha,
                net_diff_sha256=net_full.net_diff_sha256,
            )
            full_dec = gate.evaluate_remediation_clearance(
                candidate_pr={
                    "number": 3911,
                    "head_sha": c_full,
                    "body": "Closes #4015\nRemediates: #3901",
                    "comments": [ev_full],
                },
                unverified_predecessors=[entry_a],
                sqlite_verifier=lambda _pr, _sha: (True, "ok"),
                issue_parser=lc.parse_issue_references,
                strip_code_fn=lc._without_code,
                repo_root=repo,
                pr_base_sha=c_pred,
                pr_head_sha=c_full,
            )
            self.assertEqual(full_dec.cleared_prs, (3901,))
            self.assertEqual(full_dec.uncleared_reasons, {})

    def test_p1_workflow_and_lifecycle_remediation_evidence_enforcement(self) -> None:
        wf_path = Path(__file__).resolve().parents[2] / ".github/workflows/pr-issue-lifecycle.yml"
        wf_text = wf_path.read_text(encoding="utf-8")
        self.assertIn("--unverified-index-ref", wf_text)
        self.assertIn("--require-unverified-index", wf_text)
        self.assertIn("--require-remediation-evidence", wf_text)
        self.assertIn("pull-requests: read", wf_text)

        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_repo(Path(tmp))
            c0 = _commit_file(repo, "pkg/x.py", "v0\n", "init")
            c_pred = _commit_file(repo, "pkg/x.py", "v1\n", "feat: pred (#3901)")
            c_fix = _commit_file(repo, "pkg/x.py", "v2\n", "fix: rem (#3910)")
            idx_path = repo / "unverified-index.json"
            idx_path.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "release_branch": RELEASE_BRANCH,
                        "watermark_sha": c_pred,
                        "entries": [
                            {
                                "pr": 3901,
                                "commit_sha": c_pred,
                                "parent_sha": c0,
                                "issues": [4015],
                                "files": ["pkg/x.py"],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            payload = {
                "action": "synchronize",
                "pull_request": {
                    "number": 3910,
                    "body": "Closes #4015\nRemediates: #3901",
                    "labels": [],
                    "base": {"ref": RELEASE_BRANCH, "sha": c_pred},
                    "head": {"ref": "fix/4015", "sha": c_fix},
                },
            }
            # Missing AIMBA_REVIEW_EVIDENCE comment -> Fail-Closed ValidationError
            with self.assertRaisesRegex(lc.ValidationError, "missing authorized AIMBA_REVIEW_EVIDENCE"):
                lc._run_remediation_gate_in_process(
                    payload,
                    (4015,),
                    index_path=str(idx_path),
                    repo_root=str(repo),
                    base_ref=c_pred,
                    require_index=True,
                    require_evidence=True,
                    comments_fetcher=lambda _pr: [],
                )
            # Valid UUID AIMBA_REVIEW_EVIDENCE comment -> passes
            net = rnd.compute_net_diff(
                repo,
                predecessor_commits=[c_pred],
                pr_base_sha=c_pred,
                pr_head_sha=c_fix,
            )
            ev_comment = _make_evidence_comment(
                head_sha=c_fix,
                remediation_base_sha=net.remediation_base_sha,
                net_diff_sha256=net.net_diff_sha256,
            )
            audit = lc._run_remediation_gate_in_process(
                payload,
                (4015,),
                index_path=str(idx_path),
                repo_root=str(repo),
                base_ref=c_pred,
                require_index=True,
                require_evidence=True,
                comments_fetcher=lambda _pr: [ev_comment],
            )
            self.assertIn("REMEDIATION_ADMITTED", audit or "")

    def test_p1_production_sqlite_provenance_author_auth_and_fail_closed_workflow_default(self) -> None:
        # 1. Verify workflow defaults to Fail-Closed (AIMBA_REQUIRE_UNVERIFIED_INDEX || '1')
        wf_path = Path(__file__).resolve().parents[2] / ".github/workflows/pr-issue-lifecycle.yml"
        wf_text = wf_path.read_text(encoding="utf-8")
        self.assertIn("vars.AIMBA_REQUIRE_UNVERIFIED_INDEX || '1'", wf_text)
        self.assertIn("--session-provenance-db", wf_text)
        self.assertIn("--require-session-provenance", wf_text)

        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_repo(Path(tmp))
            c0 = _commit_file(repo, "pkg/z.py", "z0\n", "init")
            c_pred = _commit_file(repo, "pkg/z.py", "z1\n", "feat: pred (#3901)")
            c_fix = _commit_file(repo, "pkg/z.py", "z2\n", "fix: rem (#3910)")
            idx_path = repo / "unverified-index.json"
            idx_path.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "release_branch": RELEASE_BRANCH,
                        "watermark_sha": c_pred,
                        "entries": [
                            {
                                "pr": 3901,
                                "commit_sha": c_pred,
                                "parent_sha": c0,
                                "issues": [4015],
                                "files": ["pkg/z.py"],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            net = rnd.compute_net_diff(
                repo,
                predecessor_commits=[c_pred],
                pr_base_sha=c_pred,
                pr_head_sha=c_fix,
            )
            ev_comment = _make_evidence_comment(
                head_sha=c_fix,
                remediation_base_sha=net.remediation_base_sha,
                net_diff_sha256=net.net_diff_sha256,
            )
            payload = {
                "action": "synchronize",
                "pull_request": {
                    "number": 3910,
                    "body": "Closes #4015\nRemediates: #3901",
                    "labels": [],
                    "base": {"ref": RELEASE_BRANCH, "sha": c_pred},
                    "head": {"ref": "fix/4015", "sha": c_fix},
                },
            }

            # 2. Missing/unavailable index ref fails closed when require_index=True
            with self.assertRaisesRegex(lc.ValidationError, "unverified-index.json is required but unavailable"):
                lc._run_remediation_gate_in_process(
                    payload,
                    (4015,),
                    index_ref="refs/heads/nonexistent-unverified-index:unverified-index.json",
                    repo_root=str(repo),
                    base_ref=c_pred,
                    require_index=True,
                    require_evidence=True,
                )

            # 3. Untrusted comment author (author_association=NONE) rejected Fail-Closed
            with self.assertRaisesRegex(lc.ValidationError, "missing authorized AIMBA_REVIEW_EVIDENCE"):
                lc._run_remediation_gate_in_process(
                    payload,
                    (4015,),
                    index_path=str(idx_path),
                    repo_root=str(repo),
                    base_ref=c_pred,
                    require_index=True,
                    require_evidence=True,
                    comments_fetcher=lambda _pr: [
                        {"body": ev_comment, "author_association": "NONE", "user": {"login": "attacker"}}
                    ],
                )

            # 4. require_session_provenance=True without DB fails closed
            with self.assertRaisesRegex(lc.ValidationError, "session_verifier is required"):
                lc._run_remediation_gate_in_process(
                    payload,
                    (4015,),
                    index_path=str(idx_path),
                    repo_root=str(repo),
                    base_ref=c_pred,
                    require_index=True,
                    require_evidence=True,
                    comments_fetcher=lambda _pr: [
                        {"body": ev_comment, "author_association": "OWNER", "user": {"login": "oahcom"}}
                    ],
                    require_session_provenance=True,
                )

            # 5. Seed real SQLite SSOT DB; fabricated UUIDs rejected, verified UUIDs pass
            db_path = Path(tmp) / "work-items.sqlite3"
            con = sqlite3.connect(str(db_path))
            con.execute(
                "CREATE TABLE chatgpt_jobs ("
                "conversation_id TEXT, operation TEXT, status TEXT, "
                "request_json TEXT, result_json TEXT, created_at TEXT)"
            )
            con.commit()
            con.close()

            # Empty DB -> fabricated UUIDv4s rejected Fail-Closed
            with self.assertRaisesRegex(lc.ValidationError, "session provenance failed"):
                lc._run_remediation_gate_in_process(
                    payload,
                    (4015,),
                    index_path=str(idx_path),
                    repo_root=str(repo),
                    base_ref=c_pred,
                    require_index=True,
                    require_evidence=True,
                    comments_fetcher=lambda _pr: [
                        {"body": ev_comment, "author_association": "OWNER", "user": {"login": "oahcom"}}
                    ],
                    session_provenance_db=str(db_path),
                    require_session_provenance=True,
                )

            # Populate valid worker + 2 cold-start reviewers with distinct durable reply_sha256
            con = sqlite3.connect(str(db_path))
            con.executemany(
                "INSERT INTO chatgpt_jobs VALUES (?, ?, ?, ?, ?, ?)",
                [
                    (W_SESSION, "session.send", "succeeded", "{}", "{}", "2026-12-12T00:00:00Z"),
                    (R1_SESSION, "session.create", "succeeded", "{}", "{}", "2026-12-12T00:01:00Z"),
                    (
                        R1_SESSION,
                        "session.send",
                        "succeeded",
                        json.dumps({"prompt": f"Review PR #3910 head {c_fix}"}),
                        json.dumps({"receipt_durable": True, "reply_sha256": "1" * 64}),
                        "2026-12-12T00:02:00Z",
                    ),
                    (R2_SESSION, "session.create", "succeeded", "{}", "{}", "2026-12-12T00:01:00Z"),
                    (
                        R2_SESSION,
                        "session.send",
                        "succeeded",
                        json.dumps({"prompt": f"Audit PR #3910 head {c_fix}"}),
                        json.dumps({"receipt_durable": True, "reply_sha256": "2" * 64}),
                        "2026-12-12T00:02:00Z",
                    ),
                ],
            )
            con.commit()
            con.close()

            audit = lc._run_remediation_gate_in_process(
                payload,
                (4015,),
                index_path=str(idx_path),
                repo_root=str(repo),
                base_ref=c_pred,
                require_index=True,
                require_evidence=True,
                comments_fetcher=lambda _pr: [
                    {"body": ev_comment, "author_association": "OWNER", "user": {"login": "oahcom"}}
                ],
                session_provenance_db=str(db_path),
                require_session_provenance=True,
            )
            self.assertIn("REMEDIATION_ADMITTED", audit or "")


if __name__ == "__main__":
    unittest.main()
