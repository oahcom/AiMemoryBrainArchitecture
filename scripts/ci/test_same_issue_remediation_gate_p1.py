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
            "reviewer_1_reply": f"R1 review {head_sha}\nFINAL_VERDICT: APPROVE",
            "reviewer_2_reply": f"R2 audit {head_sha}\nFINAL_VERDICT: APPROVE",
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
        wf_path = Path(__file__).resolve().parents[2] / ".github/workflows/pr-gate.yml"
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
        # 1. Verify workflow defaults fail-closed ('1') while still allowing explicit AIMBA_REQUIRE_UNVERIFIED_INDEX=0 override
        wf_path = Path(__file__).resolve().parents[2] / ".github/workflows/pr-gate.yml"
        wf_text = wf_path.read_text(encoding="utf-8")
        self.assertIn("vars.AIMBA_REQUIRE_UNVERIFIED_INDEX || '1'", wf_text)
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
                "request_json TEXT, result_json TEXT, resolved_account TEXT, requested_account TEXT, created_at TEXT)"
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
                "INSERT INTO chatgpt_jobs VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (W_SESSION, "session.send", "succeeded", "{}", "{}", "acct1", "acct1", "2026-12-12T00:00:00Z"),
                    (R1_SESSION, "session.create", "succeeded", "{}", "{}", "acct7", "acct7", "2026-12-12T00:01:00Z"),
                    (
                        R1_SESSION,
                        "session.send",
                        "succeeded",
                        json.dumps({"prompt": f"Review PR #3910 head {c_fix}"}),
                        json.dumps({"receipt_durable": True, "reply_sha256": __import__("hashlib").sha256(f"R1 independent review for {c_fix}\nFINAL_VERDICT: APPROVE".encode("utf-8")).hexdigest()}),
                        "acct7",
                        "acct7",
                        "2026-12-12T00:02:00Z",
                    ),
                    (R2_SESSION, "session.create", "succeeded", "{}", "{}", "acct8", "acct8", "2026-12-12T00:01:00Z"),
                    (
                        R2_SESSION,
                        "session.send",
                        "succeeded",
                        json.dumps({"prompt": f"Audit PR #3910 head {c_fix}"}),
                        json.dumps({"receipt_durable": True, "reply_sha256": __import__("hashlib").sha256(f"R2 independent audit for {c_fix}\nFINAL_VERDICT: APPROVE".encode("utf-8")).hexdigest()}),
                        "acct8",
                        "acct8",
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

        wf_path = Path(__file__).resolve().parents[2] / ".github/workflows/pr-gate.yml"
        wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        validate_job = wf["jobs"]["test-reachability"]
        unit_step = next(s for s in validate_job["steps"] if s.get("name") == "Run PR-Issue linkage and remediation unit tests")
        self.assertIn("python3 -m unittest scripts/ci/test_pr_issue_lifecycle.py", unit_step["run"])
        self.assertNotIn("GITHUB_TOKEN", unit_step.get("env") or {})

        step = next(s for s in validate_job["steps"] if s.get("name") == "Validate PR-Issue linkage")
        self.assertEqual(
            step["env"]["AIMBA_REQUIRE_UNVERIFIED_INDEX"],
            "${{ vars.AIMBA_REQUIRE_UNVERIFIED_INDEX || '1' }}",
        )
        self.assertNotIn("python3 -m unittest", step["run"])
        self.assertIn("refusing to execute untrusted PR head code", step["run"])
        self.assertIn("Fail-Closed: trusted base validator $validator is absent", step["run"])
        agg_step = next(s for s in validate_job["steps"] if s.get("name") == "Aggregate Test reachability verdict (hard-gate vs advisory)")
        self.assertIn("aggregator=_trusted_base/scripts/ci/aggregate_test_reachability_verdict.sh", agg_step["run"])
        self.assertIn("aggregator=scripts/ci/aggregate_test_reachability_verdict.sh", agg_step["run"])
        self.assertIn('if [ ! -f "$aggregator" ]; then', agg_step["run"])
        self.assertIn('bash "$aggregator"', agg_step["run"])
        agg_env = agg_step["env"]
        self.assertEqual(agg_env["OUT_PR_ISSUE_LINKAGE_UNIT_TESTS"], "${{ steps.pr_issue_linkage_unit_tests.outcome }}")
        self.assertEqual(agg_env["OUT_CHECKOUT_BASE"], "${{ steps.checkout_base.outcome }}")
        self.assertEqual(agg_env["AIMBA_REQUIRE_UNVERIFIED_INDEX"], "${{ vars.AIMBA_REQUIRE_UNVERIFIED_INDEX || '1' }}")
        self.assertEqual(agg_env["OUT_PR_ISSUE_LINKAGE_REMEDIATION_ENFORCED"], "${{ steps.pr_issue_linkage.outputs.remediation_enforced || 'false' }}")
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
            tb_ci = work / "_trusted_base" / "scripts" / "ci"
            tb_ci.mkdir(parents=True, exist_ok=True)
            for fname in (
                "markdown_strip.py",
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
        wf_path = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "pr-gate.yml"
        wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        steps = wf["jobs"]["test-reachability"]["steps"]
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
        wf_path = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "pr-gate.yml"
        wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        steps = wf["jobs"]["test-reachability"]["steps"]
        validate_step = next(s for s in steps if s.get("name") == "Validate PR-Issue linkage")
        run_script = "\n".join(ln for ln in validate_step["run"].splitlines() if not ln.strip().startswith("python3 -m unittest "))
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            remote = td_path / "origin.git"
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
            work = _init_repo(td_path)
            _git(work, "remote", "add", "origin", str(remote))
            _commit_file(work, "pkg/a.py", "v0\n", "init")
            _git(work, "push", "origin", f"HEAD:refs/heads/{RELEASE_BRANCH}")
            legacy_dir = work / "_trusted_base" / "scripts" / "ci"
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



    def test_p1_remediation_gate_hard_fails_aggregate_when_enforced(self) -> None:
        wf_path = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "pr-gate.yml"
        wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        steps = wf["jobs"]["test-reachability"]["steps"]
        validate_step = next(s for s in steps if s.get("name") == "Validate PR-Issue linkage")
        agg_step = next(s for s in steps if s.get("name") == "Aggregate Test reachability verdict (hard-gate vs advisory)")
        self.assertIn('echo "remediation_enforced=${remediation_enforced}" >> "$GITHUB_OUTPUT"', validate_step["run"])
        self.assertIn('echo "remediation_enforced=true" >> "$GITHUB_OUTPUT"', validate_step["run"])
        self.assertEqual(agg_step["env"]["OUT_PR_ISSUE_LINKAGE_REMEDIATION_ENFORCED"], "${{ steps.pr_issue_linkage.outputs.remediation_enforced || 'false' }}")
        verdict_script = (Path(__file__).resolve().parents[2] / "scripts/ci/aggregate_test_reachability_verdict.sh").read_text(encoding="utf-8")
        self.assertIn('hard_failed+=("Same-Issue Remediation Gate', verdict_script)

    def test_p1_workflow_missing_trusted_base_fails_closed_when_enforced(self) -> None:
        import subprocess

        wf_path = Path(__file__).resolve().parents[2] / ".github/workflows/pr-gate.yml"
        wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        validate_job = wf["jobs"]["test-reachability"]
        step = next(s for s in validate_job["steps"] if s.get("name") == "Validate PR-Issue linkage")
        run_script = step["run"]

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            remote = tmp_path / "origin.git"
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
            work = _init_repo(tmp_path)
            _git(work, "remote", "add", "origin", str(remote))
            _commit_file(work, "pkg/a.py", "v0\n", "init")
            _git(work, "push", "origin", f"HEAD:refs/heads/{RELEASE_BRANCH}")

            # Plant a malicious PR-head validator that always exits 0, with NO _trusted_base validator
            malicious = work / "scripts" / "ci" / "pr_issue_lifecycle.py"
            malicious.parent.mkdir(parents=True, exist_ok=True)
            malicious.write_text("import sys; sys.exit(0)\n", encoding="utf-8")

            gh_out = tmp_path / "gh_output.txt"
            gh_out.write_text("", encoding="utf-8")

            env = os.environ.copy()
            env.update(
                {
                    "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
                    "GITHUB_OUTPUT": str(gh_out),
                    "AIMBA_UNVERIFIED_INDEX_REF": "refs/heads/ci/unverified-index",
                    "AIMBA_REQUIRE_UNVERIFIED_INDEX": "1",
                    "AIMBA_SESSION_PROVENANCE_DB": "",
                }
            )
            proc = subprocess.run(
                ["bash", "-c", run_script],
                cwd=work,
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc.returncode, 0, "Enforced mode must fail-closed when _trusted_base validator is absent")
            self.assertIn("remediation_enforced=true", gh_out.read_text(encoding="utf-8"))
            self.assertIn("Fail-Closed", proc.stderr)


    def test_p1_workflow_bootstrap_allows_confirmed_absent_index_ref(self) -> None:
        import subprocess

        wf_path = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "pr-gate.yml"
        wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        step = next(s for s in wf["jobs"]["test-reachability"]["steps"] if s.get("name") == "Validate PR-Issue linkage")
        run_script = step["run"]

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            remote = tmp_path / "origin.git"
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
            work = _init_repo(tmp_path)
            _git(work, "remote", "add", "origin", str(remote))
            _commit_file(work, "pkg/a.py", "v0\n", "init")
            _git(work, "push", "origin", f"HEAD:refs/heads/{RELEASE_BRANCH}")

            validator = work / "_trusted_base" / "scripts" / "ci" / "pr_issue_lifecycle.py"
            validator.parent.mkdir(parents=True, exist_ok=True)
            validator.write_text(
                "import argparse\n"
                "p = argparse.ArgumentParser()\n"
                "p.add_argument('--validate-only', action='store_true')\n"
                "p.add_argument('--repo', default='')\n"
                "p.add_argument('--require-unverified-index', action='store_true')\n"
                "p.parse_args()\n"
                "print('ok')\n",
                encoding="utf-8",
            )
            gh_out = tmp_path / "gh_output.txt"
            gh_out.write_text("", encoding="utf-8")
            env = os.environ.copy()
            env.update(
                {
                    "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
                    "GITHUB_OUTPUT": str(gh_out),
                    "AIMBA_UNVERIFIED_INDEX_REF": "refs/heads/ci/unverified-index",
                    "AIMBA_REQUIRE_UNVERIFIED_INDEX": "0",
                    "AIMBA_SESSION_PROVENANCE_DB": "",
                }
            )
            proc = subprocess.run(["bash", "-c", run_script], cwd=work, env=env, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("confirmed absent on origin", proc.stdout)
            self.assertIn("remediation_enforced=false", gh_out.read_text(encoding="utf-8"))

    def test_p1_workflow_present_index_ref_fetch_failure_fails_closed(self) -> None:
        import shutil
        import stat
        import subprocess

        wf_path = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "pr-gate.yml"
        wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        step = next(s for s in wf["jobs"]["test-reachability"]["steps"] if s.get("name") == "Validate PR-Issue linkage")
        run_script = step["run"]

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            remote = tmp_path / "origin.git"
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
            work = _init_repo(tmp_path)
            _git(work, "remote", "add", "origin", str(remote))
            _commit_file(work, "pkg/a.py", "v0\n", "init")
            _git(work, "push", "origin", f"HEAD:refs/heads/{RELEASE_BRANCH}")
            _git(work, "push", "origin", "HEAD:refs/heads/ci/unverified-index")

            validator = work / "_trusted_base" / "scripts" / "ci" / "pr_issue_lifecycle.py"
            validator.parent.mkdir(parents=True, exist_ok=True)
            validator.write_text(
                "import argparse\n"
                "p = argparse.ArgumentParser()\n"
                "p.add_argument('--validate-only', action='store_true')\n"
                "p.add_argument('--repo', default='')\n"
                "p.add_argument('--require-unverified-index', action='store_true')\n"
                "p.parse_args()\n",
                encoding="utf-8",
            )

            real_git = shutil.which("git")
            self.assertIsNotNone(real_git)
            shim_dir = tmp_path / "shim_bin"
            shim_dir.mkdir()
            git_shim = shim_dir / "git"
            git_shim.write_text(
                f"#!/usr/bin/env bash\n"
                f"for arg in \"$@\"; do\n"
                f"  if [ \"$arg\" = \"fetch\" ]; then\n"
                f"    echo 'simulated fetch transport failure' >&2\n"
                f"    exit 128\n"
                f"  fi\n"
                f"done\n"
                f"exec \"{real_git}\" \"$@\"\n",
                encoding="utf-8",
            )
            git_shim.chmod(git_shim.stat().st_mode | stat.S_IXUSR)

            gh_out = tmp_path / "gh_output.txt"
            gh_out.write_text("", encoding="utf-8")
            env = os.environ.copy()
            env.update(
                {
                    "PATH": f"{shim_dir}:{env.get('PATH', '')}",
                    "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
                    "GITHUB_OUTPUT": str(gh_out),
                    "AIMBA_UNVERIFIED_INDEX_REF": "refs/heads/ci/unverified-index",
                    "AIMBA_REQUIRE_UNVERIFIED_INDEX": "0",
                    "AIMBA_SESSION_PROVENANCE_DB": "",
                }
            )
            proc = subprocess.run(["bash", "-c", run_script], cwd=work, env=env, capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0, "Fetch failure when remote index ref exists must fail closed")
            self.assertIn("remediation_enforced=true", gh_out.read_text(encoding="utf-8"))
            self.assertIn("Fail-Closed", proc.stderr)

    def test_p1_workflow_ls_remote_error_fails_closed_even_in_bootstrap(self) -> None:
        import subprocess

        wf_path = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "pr-gate.yml"
        wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        step = next(s for s in wf["jobs"]["test-reachability"]["steps"] if s.get("name") == "Validate PR-Issue linkage")
        run_script = step["run"]

        for has_trusted_base in (True, False):
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                work = _init_repo(tmp_path)
                # Point origin at a nonexistent local path to simulate transport/DNS/query failure (exit 128)
                _git(work, "remote", "add", "origin", str(tmp_path / "unreachable-origin.git"))
                _commit_file(work, "pkg/a.py", "v0\n", "init")

                pr_head_val = work / "scripts" / "ci" / "pr_issue_lifecycle.py"
                pr_head_val.parent.mkdir(parents=True, exist_ok=True)
                pr_head_val.write_text("import sys; sys.exit(0)\n", encoding="utf-8")

                if has_trusted_base:
                    validator = work / "_trusted_base" / "scripts" / "ci" / "pr_issue_lifecycle.py"
                    validator.parent.mkdir(parents=True, exist_ok=True)
                    validator.write_text(
                        "import argparse\n"
                        "p = argparse.ArgumentParser()\n"
                        "p.add_argument('--validate-only', action='store_true')\n"
                        "p.add_argument('--repo', default='')\n"
                        "p.add_argument('--require-unverified-index', action='store_true')\n"
                        "p.parse_args()\n",
                        encoding="utf-8",
                    )

                gh_out = tmp_path / "gh_output.txt"
                gh_out.write_text("", encoding="utf-8")
                env = os.environ.copy()
                env.update(
                    {
                        "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
                        "GITHUB_OUTPUT": str(gh_out),
                        "AIMBA_UNVERIFIED_INDEX_REF": "refs/heads/ci/unverified-index",
                        "AIMBA_REQUIRE_UNVERIFIED_INDEX": "0",
                        "AIMBA_SESSION_PROVENANCE_DB": "",
                    }
                )
                proc = subprocess.run(["bash", "-c", run_script], cwd=work, env=env, capture_output=True, text=True)
                self.assertNotEqual(
                    proc.returncode,
                    0,
                    f"ls-remote error must fail closed even in bootstrap mode (has_trusted_base={has_trusted_base})",
                )
                self.assertIn("remediation_enforced=true", gh_out.read_text(encoding="utf-8"))
                self.assertIn("Fail-Closed", proc.stderr)

    def test_p1_workflow_checkout_base_failure_is_unconditional_hard_gate(self) -> None:
        wf_path = Path(__file__).resolve().parents[2] / ".github/workflows/pr-gate.yml"
        wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        validate_job = wf["jobs"]["test-reachability"]
        agg_step = next(
            s for s in validate_job["steps"]
            if s.get("name") == "Aggregate Test reachability verdict (hard-gate vs advisory)"
        )
        agg_run = agg_step["run"]
        self.assertIn("aggregator=_trusted_base/scripts/ci/aggregate_test_reachability_verdict.sh", agg_run)
        self.assertIn("aggregator=scripts/ci/aggregate_test_reachability_verdict.sh", agg_run)
        self.assertIn('if [ ! -f "$aggregator" ]; then', agg_run)
        self.assertIn('bash "$aggregator"', agg_run)
        self.assertEqual(agg_step["env"]["OUT_CHECKOUT_BASE"], "${{ steps.checkout_base.outcome }}")
        verdict_script = (Path(__file__).resolve().parents[2] / "scripts/ci/aggregate_test_reachability_verdict.sh").read_text(encoding="utf-8")
        self.assertIn('if { [ "$GITHUB_EVENT_NAME" = "pull_request" ] || [ "$GITHUB_EVENT_NAME" = "merge_group" ]; } && [ "${OUT_CHECKOUT_BASE:-}" != "success" ]; then', verdict_script)


if __name__ == "__main__":
    unittest.main()
