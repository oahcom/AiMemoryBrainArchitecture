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
                session_verifier=lambda _ev, _h: (True, "verified"),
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
                session_verifier=lambda _ev, _h: (True, "verified"),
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
                require_session_provenance=False,
            )
            self.assertIn("REMEDIATION_ADMITTED", audit or "")

    def test_p1_production_sqlite_provenance_author_auth_and_fail_closed_workflow_default(self) -> None:
        # 1. Verify workflow defaults to safe bootstrap ('0') while keeping strict Fail-Closed when required or provisioned
        wf_path = Path(__file__).resolve().parents[2] / ".github/workflows/pr-issue-lifecycle.yml"
        wf_text = wf_path.read_text(encoding="utf-8")
        self.assertIn("vars.AIMBA_REQUIRE_UNVERIFIED_INDEX || '0'", wf_text)
        self.assertIn("Fail-Closed: unable to fetch required unverified index ref", wf_text)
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

    def test_p0_workflow_bootstrap_cliff_safe_default_and_strict_fail_closed(self) -> None:
        import subprocess

        wf_path = Path(__file__).resolve().parents[2] / ".github/workflows/pr-issue-lifecycle.yml"
        wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        validate_job = wf["jobs"]["validate-pr-issue-link"]
        step = next(s for s in validate_job["steps"] if s.get("name") == "Validate PR-Issue linkage with trusted validator")
        self.assertEqual(
            step["env"]["AIMBA_REQUIRE_UNVERIFIED_INDEX"],
            "${{ vars.AIMBA_REQUIRE_UNVERIFIED_INDEX || '0' }}",
        )
        run_script = step["run"]

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            remote = tmp_path / "origin.git"
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
            work = _init_repo(tmp_path)
            _git(work, "remote", "add", "origin", str(remote))
            c0 = _commit_file(work, "pkg/a.py", "v0\n", "init")
            c_pred = _commit_file(work, "pkg/a.py", "v1\n", "feat: pred (#3901)")
            c_head = _commit_file(work, "pkg/a.py", "v2\n", "feat: next (#3920)")
            _git(work, "push", "origin", f"HEAD:refs/heads/{RELEASE_BRANCH}")

            # Copy real validator into .trusted-base so workflow script exercises the exact path
            src_ci = Path(__file__).resolve().parent
            tb_ci = work / ".trusted-base" / "scripts" / "ci"
            tb_ci.mkdir(parents=True, exist_ok=True)
            for fname in (
                "pr_issue_lifecycle.py",
                "remediation_net_diff.py",
                "same_issue_remediation_gate.py",
                "unverified_index.py",
            ):
                (tb_ci / fname).write_text((src_ci / fname).read_text(encoding="utf-8"), encoding="utf-8")

            ev_path = tmp_path / "event.json"
            ev_path.write_text(
                json.dumps(
                    {
                        "action": "synchronize",
                        "pull_request": {
                            "number": 3920,
                            "body": "Closes #4015",
                            "labels": [],
                            "base": {"ref": RELEASE_BRANCH, "sha": c_pred},
                            "head": {"ref": "feat/next", "sha": c_head},
                            "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/3920",
                        },
                    }
                ),
                encoding="utf-8",
            )

            base_env = os.environ.copy()
            base_env.update(
                {
                    "GITHUB_EVENT_PATH": str(ev_path),
                    "GITHUB_REPOSITORY": "",
                    "GITHUB_TOKEN": "",
                    "AIMBA_UNVERIFIED_INDEX_REF": "refs/heads/ci/unverified-index",
                    "AIMBA_SESSION_PROVENANCE_DB": "",
                }
            )

            # (a) Bootstrap default ('0') when ref does not exist on origin -> safe notice, exit 0
            env_boot = dict(base_env, AIMBA_REQUIRE_UNVERIFIED_INDEX="0")
            res_boot = subprocess.run(["bash", "-c", run_script], cwd=work, env=env_boot, capture_output=True, text=True)
            self.assertEqual(res_boot.returncode, 0, res_boot.stderr)
            self.assertIn("Bootstrap mode (AIMBA_REQUIRE_UNVERIFIED_INDEX=0)", res_boot.stdout)

            # (b) Explicit strict mode ('1') when ref does not exist on origin -> Fail-Closed, exit 1
            env_req = dict(base_env, AIMBA_REQUIRE_UNVERIFIED_INDEX="1")
            res_req = subprocess.run(["bash", "-c", run_script], cwd=work, env=env_req, capture_output=True, text=True)
            self.assertNotEqual(res_req.returncode, 0)
            self.assertIn("Fail-Closed: unable to fetch required unverified index ref", res_req.stderr)

            # (c) Once refs/heads/ci/unverified-index IS provisioned on origin, even default ('0') enforces Fail-Closed
            _git(work, "checkout", "--orphan", "ci/unverified-index")
            _git(work, "rm", "-rf", "--quiet", ".")
            (work / "unverified-index.json").write_text(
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
                                "files": ["pkg/a.py"],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            _git(work, "add", "unverified-index.json")
            _git(work, "commit", "-m", "chore: seed unverified-index")
            _git(work, "push", "origin", "HEAD:refs/heads/ci/unverified-index")
            _git(work, "checkout", "-f", c_head)
            res_prov = subprocess.run(["bash", "-c", run_script], cwd=work, env=env_boot, capture_output=True, text=True)
            self.assertNotEqual(res_prov.returncode, 0)
            self.assertIn("Same-Issue Remediation Gate BLOCKED PR #3920", res_prov.stderr)

    def test_p0_workflow_checkout_uses_full_history_fetch_depth_zero(self) -> None:
        wf_path = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "pr-issue-lifecycle.yml"
        wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        steps = wf["jobs"]["validate-pr-issue-link"]["steps"]
        checkout_step = next(
            (s for s in steps if str(s.get("uses", "")).startswith("actions/checkout@") and "path" not in (s.get("with") or {})),
            None,
        )
        self.assertIsNotNone(checkout_step, "validate-pr-issue-link must include primary actions/checkout step")
        self.assertEqual(
            (checkout_step.get("with") or {}).get("fetch-depth"),
            0,
            "validate-pr-issue-link checkout must use fetch-depth: 0 so scan_watermark_delta and compute_net_diff never fail on shallow clones",
        )

    def test_p1_clearance_rejects_untrusted_comment_and_forwards_require_session_verifier(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td))
            c0 = _commit_file(repo, "README.md", "base\n", "chore: base")
            c_pred = _commit_file(repo, "pkg/a.py", "x = 1\n", "fix: pred (#4015)")
            _git(repo, "checkout", "-b", "feat/rem", c_pred)
            c_head = _commit_file(repo, "pkg/a.py", "x = 2\n", "fix: remediate (#4015)")
            net_res = rnd.compute_net_diff(
                repo,
                predecessor_commits=[c_pred],
                pr_base_sha=c_pred,
                pr_head_sha=c_head,
            )
            ev_body = _make_evidence_comment(
                head_sha=c_head,
                remediation_base_sha=net_res.remediation_base_sha,
                net_diff_sha256=net_res.net_diff_sha256,
            )
            pred_entry = uidx.UnverifiedEntry(
                pr=3901,
                commit_sha=c_pred,
                parent_sha=c0,
                issues=(4015,),
                files=("pkg/a.py",),
            )
            # (a) Untrusted author_association=NONE comment MUST NOT clear remediation.
            untrusted_decision = gate.evaluate_remediation_clearance(
                candidate_pr={
                    "number": 3902,
                    "head_sha": c_head,
                    "body": "Closes #4015\nRemediates: #3901",
                    "comments": [{"author_association": "NONE", "user": {"login": "outsider"}, "body": ev_body}],
                },
                unverified_predecessors=[pred_entry],
                sqlite_verifier=lambda _pr, _sha: (True, "ok"),
                issue_parser=lc.parse_issue_references,
                repo_root=repo,
                pr_base_sha=c_pred,
                pr_head_sha=c_head,
            )
            self.assertEqual(untrusted_decision.cleared_prs, ())
            self.assertIn("missing authorized AIMBA_REVIEW_EVIDENCE", untrusted_decision.uncleared_reasons[3901])

            # (b) Trusted comment with require_session_verifier=True and session_verifier=None MUST fail closed.
            trusted_pr = {
                "number": 3902,
                "head_sha": c_head,
                "body": "Closes #4015\nRemediates: #3901",
                "comments": [{"author_association": "COLLABORATOR", "user": {"login": "reviewer"}, "body": ev_body}],
            }
            no_verifier_decision = gate.evaluate_remediation_clearance(
                candidate_pr=trusted_pr,
                unverified_predecessors=[pred_entry],
                sqlite_verifier=lambda _pr, _sha: (True, "ok"),
                issue_parser=lc.parse_issue_references,
                repo_root=repo,
                pr_base_sha=c_pred,
                pr_head_sha=c_head,
                require_session_verifier=True,
            )
            self.assertEqual(no_verifier_decision.cleared_prs, ())
            self.assertIn("session_verifier", no_verifier_decision.uncleared_reasons[3901])

            # (c) Trusted comment with passing session_verifier clears predecessor #3901.
            ok_decision = gate.evaluate_remediation_clearance(
                candidate_pr=trusted_pr,
                unverified_predecessors=[pred_entry],
                sqlite_verifier=lambda _pr, _sha: (True, "ok"),
                issue_parser=lc.parse_issue_references,
                repo_root=repo,
                pr_base_sha=c_pred,
                pr_head_sha=c_head,
                session_verifier=lambda _ev, _sha: (True, "verified"),
                require_session_verifier=True,
            )
            self.assertEqual(ok_decision.cleared_prs, (3901,))


    def test_p1_workflow_legacy_trusted_validator_fail_closed_and_bootstrap_notice(self) -> None:
        import subprocess
        wf_path = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "pr-issue-lifecycle.yml"
        wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        steps = wf["jobs"]["validate-pr-issue-link"]["steps"]
        validate_step = next(s for s in steps if s.get("name") == "Validate PR-Issue linkage with trusted validator")
        run_script = validate_step["run"]
        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "work"
            work.mkdir()
            legacy_dir = work / ".trusted-base" / "scripts" / "ci"
            legacy_dir.mkdir(parents=True)
            (legacy_dir / "pr_issue_lifecycle.py").write_text(
                "import argparse, sys\n"
                "p = argparse.ArgumentParser()\n"
                "p.add_argument('--validate-only', action='store_true')\n"
                "p.add_argument('--repo', default='')\n"
                "p.parse_args()\n"
                "print('PR-Issue validation passed (legacy)')\n",
                encoding="utf-8",
            )
            base_env = os.environ.copy()
            base_env.update({
                "GITHUB_EVENT_PATH": str(work / "event.json"),
                "GITHUB_REPOSITORY": "",
                "GITHUB_TOKEN": "",
                "AIMBA_UNVERIFIED_INDEX_REF": "refs/heads/ci/unverified-index",
                "AIMBA_SESSION_PROVENANCE_DB": "",
            })
            # Strict mode ('1') with legacy trusted validator MUST fail closed (exit 1)
            res_strict = subprocess.run(
                ["bash", "-c", run_script],
                cwd=work,
                env=dict(base_env, AIMBA_REQUIRE_UNVERIFIED_INDEX="1"),
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res_strict.returncode, 0)
            self.assertIn("Fail-Closed: trusted base validator", res_strict.stderr)

            # Bootstrap mode ('0') with legacy trusted validator MUST emit explicit notice and exit 0
            res_boot = subprocess.run(
                ["bash", "-c", run_script],
                cwd=work,
                env=dict(base_env, AIMBA_REQUIRE_UNVERIFIED_INDEX="0"),
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_boot.returncode, 0, res_boot.stderr)
            self.assertIn("Bootstrap mode (AIMBA_REQUIRE_UNVERIFIED_INDEX=0): trusted base validator", res_boot.stdout)



class TestLiteralPathspecHardening(unittest.TestCase):
    def test_git_runner_enforces_literal_pathspecs(self) -> None:
        import subprocess
        rnd_path = Path(__file__).resolve().parent / "remediation_net_diff.py"
        src = rnd_path.read_text(encoding="utf-8")
        self.assertIn('"--literal-pathspecs"', src)
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "t@t.local"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "t"], cwd=repo, check=True)
            (repo / "a.txt").write_text("v1\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "base"], cwd=repo, check=True)
            base_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
            (repo / "a.txt").write_text("v2\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "head"], cwd=repo, check=True)
            head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
            res = subprocess.run(
                ["git", "--literal-pathspecs", "-C", str(repo), "diff", base_sha, head_sha, "--", ":(glob)*.txt"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res.returncode, 0)
            self.assertEqual(res.stdout.strip(), "")



class TestWatermarkDeltaPrBodyResolution(unittest.TestCase):
    def test_p1_watermark_delta_resolves_pr_body_issues_when_commit_omits_issue(self) -> None:
        """P1: Squash commits whose subject/body omit #issue must still be caught via PR body resolver."""
        from scripts.ci.same_issue_remediation_gate import RemediationGateError, evaluate_same_issue_remediation_gate
        from scripts.ci.unverified_index import UnverifiedIndex
        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td))
            wm_sha = _commit_file(repo, "a.txt", "base\n", "chore: base")
            # Squash commit references only PR (#9099), NOT issue #4015
            delta_sha = _commit_file(repo, "target.py", "buggy = True\n", "fix(ci): hotfix (#9099)")
            head_sha = _commit_file(repo, "other.py", "x = 1\n", "chore: unrelated")

            idx = UnverifiedIndex(
                schema_version=1,
                release_branch="release/2026-12-12",
                watermark_sha=wm_sha,
                entries=(),
                by_issue={},
            )

            # With pr_issue_resolver returning (4015,), gate MUST catch PR #9099 and block PR #9100
            with self.assertRaises(RemediationGateError) as ctx:
                evaluate_same_issue_remediation_gate(
                    pr_number=9100,
                    pr_body="Closes #4015",
                    issue_numbers=(4015,),
                    index=idx,
                    repo_root=repo,
                    target_ref=head_sha,
                    pr_base_sha=wm_sha,
                    pr_head_sha=head_sha,
                    pr_issue_resolver=lambda pr_num: (4015,) if pr_num == 9099 else (),
                )
            self.assertIn("#9099", str(ctx.exception))
            self.assertIn(delta_sha[:12], str(ctx.exception))

            # If pr_issue_resolver raises, scan MUST fail closed (RemediationGateError)
            def _boom(_pr_num: int) -> tuple[int, ...]:
                raise RuntimeError("GitHub API unavailable")

            with self.assertRaises(RemediationGateError) as ctx2:
                evaluate_same_issue_remediation_gate(
                    pr_number=9100,
                    pr_body="Closes #4015",
                    issue_numbers=(4015,),
                    index=idx,
                    repo_root=repo,
                    target_ref=head_sha,
                    pr_base_sha=wm_sha,
                    pr_head_sha=head_sha,
                    pr_issue_resolver=_boom,
                )
            self.assertIn("Watermark incremental scan failed", str(ctx2.exception))



import subprocess


class TestIsolatedReplayMergeCommits(unittest.TestCase):
    def _init_repo(self, root: Path) -> None:
        subprocess.run(["git", "init", "-b", "release/2026-12-13", str(root)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.com"], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.name", "Test Bot"], check=True)

    def _commit(self, root: Path, rel: str, content: str, msg: str) -> str:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        subprocess.run(["git", "-C", str(root), "add", rel], check=True)
        subprocess.run(["git", "-C", str(root), "commit", "-m", msg], check=True, capture_output=True)
        return subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()

    def test_isolated_replay_handles_pr_back_merge_from_release(self) -> None:
        from scripts.ci import remediation_net_diff as rnd
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._init_repo(root)
            base0 = self._commit(root, "target.txt", "line1\nline2\nline3\nline4\nline5\n", "base")
            pred = self._commit(root, "target.txt", "line1_pred\nline2\nline3\nline4\nline5\n", "pred (#4015)")
            # Create remediation branch from pred before unrelated commit lands on release
            subprocess.run(["git", "-C", str(root), "checkout", "-b", "fix/remediation"], check=True, capture_output=True)
            self._commit(root, "target.txt", "line1_fixed\nline2\nline3\nline4\nline5\n", "fix (#4015)")
            # Unrelated intermediate commit on release touches same target.txt (non-overlapping line) and another file
            subprocess.run(["git", "-C", str(root), "checkout", "release/2026-12-13"], check=True, capture_output=True)
            self._commit(root, "other.txt", "unrelated\n", "unrelated other")
            pr_base = self._commit(root, "target.txt", "line1_pred\nline2\nline3\nline4\nline5_unrelated\n", "unrelated target")
            # Back-merge release into remediation branch
            subprocess.run(["git", "-C", str(root), "checkout", "fix/remediation"], check=True, capture_output=True)
            subprocess.run(
                ["git", "-C", str(root), "merge", "--no-ff", "release/2026-12-13", "-m", "Merge release into fix"],
                check=True, capture_output=True,
            )
            pr_head = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()

            res = rnd.compute_net_diff(
                root,
                predecessor_commits=[pred],
                pr_base_sha=pr_base,
                pr_head_sha=pr_head,
            )
            self.assertEqual(res.isolated_mode, "commit_replay_isolated")
            self.assertEqual(res.remediation_base_sha, base0)
            diff_txt = res.diff_bytes.decode("utf-8", "replace")
            self.assertIn("line1_fixed", diff_txt)
            self.assertNotIn("line5_unrelated", diff_txt)
            self.assertNotIn("other.txt", res.target_paths)

    def test_isolated_replay_handles_predecessor_merge_commit(self) -> None:
        from scripts.ci import remediation_net_diff as rnd
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._init_repo(root)
            base0 = self._commit(root, "target.txt", "line1\nline2\nline3\nline4\nline5\n", "base")
            # Predecessor landed via --no-ff merge commit on release
            subprocess.run(["git", "-C", str(root), "checkout", "-b", "feat/pred"], check=True, capture_output=True)
            self._commit(root, "target.txt", "line1_pred\nline2\nline3\nline4\nline5\n", "pred work")
            subprocess.run(["git", "-C", str(root), "checkout", "release/2026-12-13"], check=True, capture_output=True)
            subprocess.run(
                ["git", "-C", str(root), "merge", "--no-ff", "feat/pred", "-m", "Merge pred (#4015)"],
                check=True, capture_output=True,
            )
            pred_merge = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
            # Unrelated intermediate commit touches target.txt
            pr_base = self._commit(root, "target.txt", "line1_pred\nline2\nline3\nline4\nline5_unrelated\n", "unrelated")
            # Remediation commit on top
            subprocess.run(["git", "-C", str(root), "checkout", "-b", "fix/rem2"], check=True, capture_output=True)
            pr_head = self._commit(root, "target.txt", "line1_fixed2\nline2\nline3\nline4\nline5_unrelated\n", "fix2 (#4015)")

            res = rnd.compute_net_diff(
                root,
                predecessor_commits=[pred_merge],
                pr_base_sha=pr_base,
                pr_head_sha=pr_head,
            )
            self.assertEqual(res.isolated_mode, "commit_replay_isolated")
            self.assertEqual(res.remediation_base_sha, base0)
            diff_txt = res.diff_bytes.decode("utf-8", "replace")
            self.assertIn("line1_fixed2", diff_txt)
            self.assertNotIn("line5_unrelated", diff_txt)

    def test_watermark_delta_resolves_standard_merge_commit_pr_body_issue(self) -> None:
        from scripts.ci import unverified_index as ui

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._init_repo(root)
            watermark = self._commit(root, "target.txt", "base\n", "base")
            subprocess.run(["git", "-C", str(root), "checkout", "-b", "feat/merge-pr"], check=True, capture_output=True)
            self._commit(root, "target.txt", "merged_change\n", "work without issue ref")
            subprocess.run(["git", "-C", str(root), "checkout", "release/2026-12-13"], check=True, capture_output=True)
            subprocess.run(
                [
                    "git", "-C", str(root), "merge", "--no-ff", "feat/merge-pr",
                    "-m", "Merge pull request #3901 from owner/feat-merge-pr",
                ],
                check=True,
                capture_output=True,
            )
            merge_sha = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()

            resolved_prs: list[int] = []
            def resolver(pr_num: int) -> tuple[int, ...]:
                resolved_prs.append(pr_num)
                return (4015,) if pr_num == 3901 else ()

            entries = ui.scan_watermark_delta(
                root,
                watermark,
                merge_sha,
                target_issues=(4015,),
                pr_issue_resolver=resolver,
            )
            self.assertEqual(resolved_prs, [3901])
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0].commit_sha, merge_sha)
            self.assertEqual(entries[0].pr, 3901)
            self.assertIn(4015, entries[0].issues)
            self.assertNotIn(3901, entries[0].issues)


    def test_rename_preserves_old_and_new_paths_in_net_diff_and_watermark(self) -> None:
        from scripts.ci import remediation_net_diff as rnd
        from scripts.ci import unverified_index as ui

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._init_repo(root)
            base0 = self._commit(root, "src/legacy.py", "def keep():\n    return 1\n", "base")
            # Rename src/legacy.py -> src/current.py (100% similarity triggers git rename detection)
            subprocess.run(["git", "-C", str(root), "mv", "src/legacy.py", "src/current.py"], check=True)
            subprocess.run(["git", "-C", str(root), "commit", "-m", "rename legacy #4015 (#3902)"], check=True, capture_output=True)
            pred = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()

            entries = ui.scan_watermark_delta(root, base0, pred, target_issues=(4015,))
            self.assertEqual(len(entries), 1)
            self.assertIn("src/legacy.py", entries[0].files)
            self.assertIn("src/current.py", entries[0].files)

            subprocess.run(["git", "-C", str(root), "checkout", "-b", "fix/rename-cleanup"], check=True, capture_output=True)
            pr_head = self._commit(root, "src/current.py", "def keep():\n    return 2\n", "fix renamed (#4015)")

            res = rnd.compute_net_diff(
                root,
                predecessor_commits=[pred],
                pr_base_sha=pred,
                pr_head_sha=pr_head,
            )
            self.assertIn("src/legacy.py", res.target_paths)
            self.assertIn("src/current.py", res.target_paths)
            diff_txt = res.diff_bytes.decode("utf-8", "replace")
            self.assertIn("src/legacy.py", diff_txt)
            self.assertIn("src/current.py", diff_txt)

    def test_watermark_scan_blocks_rs_us_injection_and_raises_on_malformed_record(self) -> None:
        from unittest import mock
        from scripts.ci import unverified_index as ui

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._init_repo(root)
            base0 = self._commit(root, "src/a.py", "x = 1\n", "base")
            injected_msg = "feat: normal subject (#3910)\n\nfoo\x1ebar\x1fbaz Refs #4015\n"
            pred = self._commit(root, "src/a.py", "x = 2\n", injected_msg)

            entries = ui.scan_watermark_delta(root, base0, pred, target_issues=(4015,))
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0].commit_sha, pred)
            self.assertIn(4015, entries[0].issues)

            for bad_stdout in (
                f"{pred}\x00{base0}\x00subj\x00body",
                f"{pred}\x00{base0}\x00only_three_fields\x00",
                f"not-a-sha\x00{base0}\x00subj\x00body\x00",
            ):
                real_run = ui._run_git

                def _fake_run(r, args, _bad=bad_stdout, _real=real_run):
                    if args and args[0] == "log":
                        return subprocess.CompletedProcess(args, 0, stdout=_bad, stderr="")
                    return _real(r, args)

                with mock.patch.object(ui, "_run_git", side_effect=_fake_run):
                    with self.assertRaises(ui.WatermarkScanError):
                        ui.scan_watermark_delta(root, base0, pred, target_issues=(4015,))

    def test_cli_evaluate_remediation_clearance_entrypoint(self) -> None:
        import io, sqlite3
        from contextlib import redirect_stdout
        from scripts.ci import remediation_net_diff as rnd

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._init_repo(root)
            base0 = self._commit(root, "src/target.py", "v = 0\n", "base")
            pred = self._commit(root, "src/target.py", "v = 1\n", "unverified change (#3920) Refs #4015")
            subprocess.run(["git", "-C", str(root), "checkout", "-b", "fix/rem-3920"], check=True, capture_output=True)
            pr_head = self._commit(root, "src/target.py", "v = 2\n", "fix target (#4015)")

            net = rnd.compute_net_diff(root, predecessor_commits=[pred], pr_base_sha=pred, pr_head_sha=pr_head)
            idx_path = root / "unverified-index.json"
            idx_path.write_text(json.dumps({
                "schema_version": 1,
                "release_branch": "release/2026-12-13",
                "watermark_sha": pred,
                "entries": [{
                    "pr": 3920,
                    "commit_sha": pred,
                    "parent_sha": base0,
                    "issues": [4015],
                    "files": ["src/target.py"],
                }],
            }), encoding="utf-8")

            db_path = root / "provenance.sqlite3"
            con = sqlite3.connect(str(db_path))
            con.execute("CREATE TABLE chatgpt_jobs (conversation_id TEXT, operation TEXT, status TEXT, request_json TEXT, result_json TEXT, created_at TEXT)")
            w_id = "00000000-0000-4000-8000-000000000000"
            r1_id = "11111111-1111-4111-8111-111111111111"
            r2_id = "22222222-2222-4222-8222-222222222222"
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?, '2026-12-13T00:00:00Z')", (w_id, "{}", "{}"))
            for cid, rsha in ((r1_id, "a" * 64), (r2_id, "b" * 64)):
                con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}', '2026-12-13T00:00:00Z')", (cid,))
                con.execute(
                    "INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?, '2026-12-13T00:00:01Z')",
                    (cid, json.dumps({"prompt": f"review {pr_head}"}), json.dumps({"reply_sha256": rsha, "receipt_durable": True})),
                )
            con.commit()
            con.close()

            ev_payload = {
                "schema_version": 2,
                "head_sha": pr_head,
                "worker_session": w_id,
                "reviewer_1": r1_id,
                "reviewer_2": r2_id,
                "verdict": "APPROVE_2X",
                "remediation_base_sha": net.remediation_base_sha,
                "net_diff_sha256": net.net_diff_sha256,
                "reviewer_1_reply": "FINAL_VERDICT: APPROVE",
                "reviewer_2_reply": "FINAL_VERDICT: APPROVE",
            }
            ev_comment = {
                "author_association": "OWNER",
                "body": f"<!-- AIMBA_REVIEW_EVIDENCE: {json.dumps(ev_payload)} -->",
            }
            event_path = root / "event.json"
            event_path.write_text(json.dumps({
                "action": "synchronize",
                "pull_request": {
                    "number": 3921,
                    "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/3921",
                    "body": "Fixes #4015\nRemediates: #3920\n",
                    "base": {"ref": "release/2026-12-13", "sha": pred},
                    "head": {"ref": "fix/rem-3920", "sha": pr_head},
                    "comments": [ev_comment],
                },
            }), encoding="utf-8")

            buf_fail = io.StringIO()
            with redirect_stdout(buf_fail):
                rc_fail = lc.main([
                    "--event-path", str(event_path),
                    "--evaluate-remediation-clearance",
                    "--unverified-index", str(idx_path),
                    "--repo-root", str(root),
                ])
            self.assertEqual(rc_fail, 1)
            self.assertFalse(json.loads(buf_fail.getvalue())["sqlite_verified"])

            buf_ok = io.StringIO()
            with redirect_stdout(buf_ok):
                rc_ok = lc.main([
                    "--event-path", str(event_path),
                    "--evaluate-remediation-clearance",
                    "--unverified-index", str(idx_path),
                    "--repo-root", str(root),
                    "--session-provenance-db", str(db_path),
                    "--require-session-provenance",
                ])
            self.assertEqual(rc_ok, 0)
            out = json.loads(buf_ok.getvalue())
            self.assertTrue(out["sqlite_verified"])
            self.assertEqual(out["cleared_prs"], [3920])
            self.assertEqual(out["uncleared_reasons"], {})


if __name__ == "__main__":
    unittest.main()
