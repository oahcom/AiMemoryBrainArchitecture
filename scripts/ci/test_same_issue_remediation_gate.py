"""Comprehensive unittest suite for the hardened Same-Issue Remediation Gate.

Covers all 6 hardened specifications plus anti-forgery negative cases:
1. Zero new workflow / zero new CI job (in-process integration into pr_issue_lifecycle.py).
2. Deterministic commit/path-level net diff isolation (path_scoped & commit_replay_isolated)
   and AIMBA_REVIEW_EVIDENCE binding (remediation_base_sha + net_diff_sha256).
3. Watermark incremental scan over watermark_sha..target_ref (pure local Git, zero API).
4. Multi-predecessor chain coverage (#A1 -> #A2 -> #B) with Fail-Closed diagnostics.
5. Multi-Issue / Rollup intersection semantics & downstream anti-laundering clearance.
6. Tamper-resistant SQLite SSOT verdict & ban on GraphQL closingIssuesReferences.
"""
from __future__ import annotations

import json
import sqlite3
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

import scripts.ci.pr_issue_lifecycle as lc
import scripts.ci.remediation_net_diff as rnd
import scripts.ci.same_issue_remediation_gate as gate
import scripts.ci.unverified_index as uidx

REPO = "oahcom/AiMemoryBrainArchitecture"
RELEASE_BRANCH = "release/2026-12-12"
W_SESSION = "11111111-1111-4111-8111-111111111111"
R1_SESSION = "22222222-2222-4222-8222-222222222222"
R2_SESSION = "33333333-3333-4333-8333-333333333333"


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _init_repo(tmp: Path) -> Path:
    repo = tmp / "repo"
    repo.mkdir()
    _git(repo, "init", "-b", RELEASE_BRANCH)
    _git(repo, "config", "user.name", "AIMBA Test")
    _git(repo, "config", "user.email", "aimba-test@example.com")
    return repo


def _commit_file(repo: Path, rel_path: str, content: str, message: str) -> str:
    target = repo / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    _git(repo, "add", rel_path)
    _git(repo, "commit", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def _make_evidence_comment(
    *,
    head_sha: str,
    remediation_base_sha: str,
    net_diff_sha256: str,
    worker: str = W_SESSION,
    rev1: str = R1_SESSION,
    rev2: str = R2_SESSION,
    verdict: str = "APPROVE_2X",
    r1_reply: str | None = None,
    r2_reply: str | None = None,
) -> str:
    import hashlib as _hl
    rep1 = r1_reply if r1_reply is not None else f"R1 independent review for {head_sha}\nFINAL_VERDICT: APPROVE"
    rep2 = r2_reply if r2_reply is not None else f"R2 independent audit for {head_sha}\nFINAL_VERDICT: APPROVE"
    payload = {
        "head_sha": head_sha,
        "worker_session": worker,
        "reviewer_1": rev1,
        "reviewer_2": rev2,
        "verdict": verdict,
        "remediation_base_sha": remediation_base_sha,
        "net_diff_sha256": net_diff_sha256,
        "reviewer_1_reply": rep1,
        "reviewer_2_reply": rep2,
        "reviewer_1_reply_sha256": _hl.sha256(rep1.encode("utf-8")).hexdigest(),
        "reviewer_2_reply_sha256": _hl.sha256(rep2.encode("utf-8")).hexdigest(),
    }
    return f"<!-- AIMBA_REVIEW_EVIDENCE: {json.dumps(payload, separators=(',', ':'))} -->"


class SameIssueRemediationGateTests(unittest.TestCase):
    """End-to-end and unit tests across all 6 hardened specifications."""

    # ------------------------------------------------------------------
    # Spec 1: Zero new workflow / zero new CI job & in-process execution
    # ------------------------------------------------------------------
    def test_spec1_zero_new_ci_jobs_and_in_process_cli_gate(self) -> None:
        wf_dir = Path(__file__).resolve().parents[2] / ".github/workflows"
        wf_path = wf_dir / "pr-issue-lifecycle.yml"
        doc = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        self.assertEqual(set(doc["jobs"].keys()), {"sync-issue-lifecycle"})
        pr_gate = yaml.safe_load((wf_dir / "pr-gate.yml").read_text(encoding="utf-8"))
        self.assertEqual(
            set(pr_gate["jobs"].keys()),
            {"fast-pass-gate", "gov-doc-001", "bmcp-conformance", "test-reachability"},
        )
        tr_steps = pr_gate["jobs"]["test-reachability"]["steps"]
        val_step = next((s for s in tr_steps if s.get("id") == "pr_issue_linkage"), None)
        self.assertIsNotNone(val_step, "Validate PR-Issue linkage step must be consolidated in test-reachability")
        assert val_step is not None
        self.assertIn("_trusted_base/scripts/ci/pr_issue_lifecycle.py", val_step["run"])
        self.assertIn("--validate-only", val_step["run"])
        self.assertIn("--require-unverified-index", val_step["run"])
        self.assertIn("--require-remediation-evidence --require-session-provenance", val_step["run"])
        agg_step = next(s for s in tr_steps if str(s.get("name", "")).startswith("Aggregate Test reachability"))
        self.assertIn("aggregator=_trusted_base/scripts/ci/aggregate_test_reachability_verdict.sh", agg_step["run"])
        self.assertIn("aggregator=scripts/ci/aggregate_test_reachability_verdict.sh", agg_step["run"])
        self.assertIn('if [ ! -f "$aggregator" ]; then', agg_step["run"])
        self.assertIn('bash "$aggregator"', agg_step["run"])
        self.assertEqual(agg_step["env"]["OUT_PR_ISSUE_LINKAGE"], "${{ steps.pr_issue_linkage.outcome }}")
        verdict_script = (Path(__file__).resolve().parents[2] / "scripts/ci/aggregate_test_reachability_verdict.sh").read_text(encoding="utf-8")
        self.assertIn("Validate PR-Issue linkage=${OUT_PR_ISSUE_LINKAGE:-}", verdict_script)

        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td))
            c0 = _commit_file(repo, "a.py", "v0\n", "chore: init")
            c_a1 = _commit_file(repo, "a.py", "bad1\n", "fix: bad attempt (#3901)\n\nRefs #4015")
            _git(repo, "checkout", "-b", "feat/fix-4015")
            c_b = _commit_file(repo, "a.py", "good\n", "fix: remediate #4015")
            _git(repo, "checkout", RELEASE_BRANCH)

            idx_file = Path(td) / "unverified-index.json"
            idx_file.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "release_branch": RELEASE_BRANCH,
                        "watermark_sha": c_a1,
                        "entries": [
                            {
                                "pr": 3901,
                                "commit_sha": c_a1,
                                "parent_sha": c0,
                                "issues": [4015],
                                "files": ["a.py"],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            ev_blocked = Path(td) / "event_blocked.json"
            ev_blocked.write_text(
                json.dumps(
                    {
                        "action": "opened",
                        "pull_request": {
                            "number": 3910,
                            "body": "Related issue(s): #4015\n",
                            "labels": [],
                            "base": {"ref": RELEASE_BRANCH, "sha": c_a1},
                            "head": {"ref": "feat/fix-4015", "sha": c_b},
                            "html_url": f"https://github.com/{REPO}/pull/3910",
                        },
                    }
                ),
                encoding="utf-8",
            )

            with mock.patch("scripts.ci.pr_issue_lifecycle.GitHubIssueClient") as cls:
                cls.return_value.get_issue.return_value = {"state": "open"}
                rc_block = lc.main(
                    [
                        "--validate-only",
                        "--event-path",
                        str(ev_blocked),
                        "--repo",
                        REPO,
                        "--unverified-index",
                        str(idx_file),
                        "--repo-root",
                        str(repo),
                        "--base-ref",
                        RELEASE_BRANCH,
                    ]
                )
                self.assertEqual(rc_block, 1)

            ev_pass = Path(td) / "event_pass.json"
            ev_pass.write_text(
                json.dumps(
                    {
                        "action": "opened",
                        "pull_request": {
                            "number": 3910,
                            "body": "Related issue(s): #4015\nRemediates: #3901\n",
                            "labels": [],
                            "base": {"ref": RELEASE_BRANCH, "sha": c_a1},
                            "head": {"ref": "feat/fix-4015", "sha": c_b},
                            "html_url": f"https://github.com/{REPO}/pull/3910",
                        },
                    }
                ),
                encoding="utf-8",
            )
            with mock.patch("scripts.ci.pr_issue_lifecycle.GitHubIssueClient") as cls:
                cls.return_value.get_issue.return_value = {"state": "open"}
                rc_pass = lc.main(
                    [
                        "--validate-only",
                        "--event-path",
                        str(ev_pass),
                        "--repo",
                        REPO,
                        "--unverified-index",
                        str(idx_file),
                        "--repo-root",
                        str(repo),
                        "--base-ref",
                        RELEASE_BRANCH,
                    ]
                )
                self.assertEqual(rc_pass, 0)

    # ------------------------------------------------------------------
    # Spec 2: Net diff isolation (disjoint & overlapping files) + Evidence
    # ------------------------------------------------------------------
    def test_spec2_net_diff_excludes_unrelated_pr_disjoint_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td))
            c0 = _commit_file(repo, "target.py", "x = 1\n", "chore: base")
            c_a = _commit_file(repo, "target.py", "x = 2 # buggy\n", "fix: bad (#3901)")
            c_x = _commit_file(repo, "unrelated.py", "noise = True\n", "feat: unrelated (#3902)")
            _git(repo, "checkout", "-b", "feat/remediate")
            c_b = _commit_file(repo, "target.py", "x = 3 # fixed\n", "fix: remediate #3901")

            res = rnd.compute_net_diff(
                repo,
                predecessor_commits=[c_a],
                pr_base_sha=c_x,
                pr_head_sha=c_b,
            )
            self.assertEqual(res.remediation_base_sha, c0)
            self.assertEqual(res.isolated_mode, "path_scoped")
            self.assertEqual(res.target_paths, ("target.py",))
            diff_text = res.diff_bytes.decode("utf-8")
            self.assertIn("target.py", diff_text)
            self.assertIn("x = 3 # fixed", diff_text)
            self.assertNotIn("unrelated.py", diff_text)
            self.assertNotIn("noise = True", diff_text)

            # Compare against naive linear git diff c0..c_b to prove contamination would occur linearly.
            naive = _git(repo, "diff", f"{c0}..{c_b}")
            self.assertIn("unrelated.py", naive)

            # Recomputing produces identical deterministic digest.
            res2 = rnd.compute_net_diff(
                repo, predecessor_commits=[c_a], pr_base_sha=c_x, pr_head_sha=c_b
            )
            self.assertEqual(res.net_diff_sha256, res2.net_diff_sha256)

    def test_spec2_net_diff_commit_replay_isolated_on_same_file_unrelated_pr(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td))
            lines = [f"line_{i} = {i}" for i in range(1, 41)]
            c0 = _commit_file(repo, "shared.py", "\n".join(lines) + "\n", "chore: base")

            # #A modifies line 1
            lines_a = list(lines)
            lines_a[0] = "line_1 = 'buggy'"
            c_a = _commit_file(repo, "shared.py", "\n".join(lines_a) + "\n", "fix: #A (#3901)")

            # Unrelated #X modifies line 40 of the SAME file
            lines_x = list(lines_a)
            lines_x[-1] = "line_40 = 'unrelated_pr_X_change'"
            c_x = _commit_file(repo, "shared.py", "\n".join(lines_x) + "\n", "feat: #X (#3902)")

            # #B fixes line 1 on top of c_x
            _git(repo, "checkout", "-b", "feat/remediate-shared")
            lines_b = list(lines_x)
            lines_b[0] = "line_1 = 'fixed_by_B'"
            c_b = _commit_file(repo, "shared.py", "\n".join(lines_b) + "\n", "fix: #B")

            res = rnd.compute_net_diff(
                repo, predecessor_commits=[c_a], pr_base_sha=c_x, pr_head_sha=c_b
            )
            self.assertEqual(res.remediation_base_sha, c0)
            self.assertEqual(res.isolated_mode, "commit_replay_isolated")
            diff_text = res.diff_bytes.decode("utf-8")
            self.assertIn("fixed_by_B", diff_text)
            self.assertNotIn("unrelated_pr_X_change", diff_text)

    def test_spec2_evidence_anti_forgery_negative_cases(self) -> None:
        head = "a" * 40
        rem_base = "b" * 40
        digest = "c" * 64

        good_comment = _make_evidence_comment(
            head_sha=head, remediation_base_sha=rem_base, net_diff_sha256=digest
        )
        parsed = rnd.parse_review_evidence(good_comment)
        # P1-01 Fail-Closed default: omitting session_verifier MUST reject forged/unverified UUIDs
        with self.assertRaisesRegex(rnd.RemediationEvidenceError, "authoritative session_verifier is required"):
            rnd.validate_remediation_review_evidence(
                parsed,
                expected_head_sha=head,
                expected_remediation_base_sha=rem_base,
                expected_net_diff_sha256=digest,
            )
        rnd.validate_remediation_review_evidence(
            parsed,
            expected_head_sha=head,
            expected_remediation_base_sha=rem_base,
            expected_net_diff_sha256=digest,
            session_verifier=lambda _ev, _h: (True, "verified"),
        )

        # Forged digest / wrong base / wrong head / duplicate sessions / bad verdict / missing fields
        bad_payloads = [
            {**parsed, "net_diff_sha256": "d" * 64},
            {**parsed, "remediation_base_sha": "e" * 40},
            {**parsed, "head_sha": "f" * 40},
            {**parsed, "verdict": "APPROVE"},
            {**parsed, "reviewer_2": R1_SESSION},
            {k: v for k, v in parsed.items() if k != "net_diff_sha256"},
            {k: v for k, v in parsed.items() if k != "remediation_base_sha"},
        ]
        for bad in bad_payloads:
            with self.assertRaises(rnd.RemediationEvidenceError):
                rnd.validate_remediation_review_evidence(
                    bad,
                    expected_head_sha=head,
                    expected_remediation_base_sha=rem_base,
                    expected_net_diff_sha256=digest,
                )

    # ------------------------------------------------------------------
    # Spec 3: Watermark incremental scan (eliminating 4-hour race blind spot)
    # ------------------------------------------------------------------
    def test_spec3_watermark_delta_scan_catches_race_window_and_skips_unrelated(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td))
            c0 = _commit_file(repo, "base.py", "0\n", "chore: watermark base")
            # Commit after watermark for unrelated issue #9999
            c_unrelated = _commit_file(
                repo, "other.py", "1\n", "feat: unrelated work (#3904)\n\nRefs #9999"
            )
            # Commit after watermark for SAME issue #4015 (inside 4-hour race window!)
            c_race = _commit_file(
                repo, "mod.py", "bad\n", "fix: race window commit (#3905)\n\nRelated issue(s): #4015"
            )

            idx = uidx.load_unverified_index(
                {
                    "schema_version": 1,
                    "release_branch": RELEASE_BRANCH,
                    "watermark_sha": c0,
                    "entries": [],
                }
            )

            verifier_calls: list[str] = []

            def fail_verifier(cand: uidx.DeltaCandidate) -> bool:
                verifier_calls.append(cand.commit_sha)
                return False

            # Same-issue PR #3910 MUST be blocked by c_race; c_unrelated must NOT be inspected.
            with self.assertRaises(gate.RemediationGateError) as ctx:
                gate.evaluate_same_issue_remediation_gate(
                    pr_number=3910,
                    pr_body="Closes #4015",
                    issue_numbers=(4015,),
                    index=idx,
                    repo_root=repo,
                    target_ref=RELEASE_BRANCH,
                    strip_code_fn=lc._without_code,
                    issue_parser=lc.parse_issue_references,
                    on_demand_verifier=fail_verifier,
                )
            self.assertEqual(verifier_calls, [c_race])
            self.assertIn("#3905", str(ctx.exception))
            self.assertIn(c_race, str(ctx.exception))
            self.assertIn(c_unrelated, str(ctx.exception))  # parent_sha of c_race is c_unrelated

            # If on_demand_verifier confirms c_race is verified, PR #3910 passes cleanly.
            res = gate.evaluate_same_issue_remediation_gate(
                pr_number=3910,
                pr_body="Closes #4015",
                issue_numbers=(4015,),
                index=idx,
                repo_root=repo,
                target_ref=RELEASE_BRANCH,
                strip_code_fn=lc._without_code,
                issue_parser=lc.parse_issue_references,
                on_demand_verifier=lambda _cand: True,
            )
            self.assertTrue(res.allowed)

            # Unreachable / forged watermark_sha MUST Fail-Closed.
            bad_idx = uidx.load_unverified_index(
                {
                    "schema_version": 1,
                    "release_branch": RELEASE_BRANCH,
                    "watermark_sha": "deadbeef" * 5,
                    "entries": [],
                }
            )
            with self.assertRaisesRegex(gate.RemediationGateError, "Watermark incremental scan failed"):
                gate.evaluate_same_issue_remediation_gate(
                    pr_number=3910,
                    pr_body="Closes #4015",
                    issue_numbers=(4015,),
                    index=bad_idx,
                    repo_root=repo,
                    target_ref=RELEASE_BRANCH,
                )

    # ------------------------------------------------------------------
    # Spec 4: Multi-predecessor chain (#A1 -> #A2 -> #B) + anti-spoof
    # ------------------------------------------------------------------
    def test_spec4_multi_predecessor_chain_full_coverage_and_anti_spoof(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td))
            c0 = _commit_file(repo, "f1.py", "v0\n", "chore: base")
            c_a1 = _commit_file(repo, "f1.py", "bad1\n", "fix: a1 (#3901)")
            c_a2 = _commit_file(repo, "f2.py", "bad2\n", "fix: a2 (#3902)")
            _git(repo, "checkout", "-b", "feat/b")
            _commit_file(repo, "f1.py", "good1\n", "fix: f1")
            c_b = _commit_file(repo, "f2.py", "good2\n", "fix: f2")
            _git(repo, "checkout", RELEASE_BRANCH)

            idx = uidx.load_unverified_index(
                {
                    "schema_version": 1,
                    "release_branch": RELEASE_BRANCH,
                    "watermark_sha": c_a2,
                    "entries": [
                        {
                            "pr": 3901,
                            "commit_sha": c_a1,
                            "parent_sha": c0,
                            "issues": [4015],
                            "files": ["f1.py"],
                        },
                        {
                            "pr": 3902,
                            "commit_sha": c_a2,
                            "parent_sha": c_a1,
                            "issues": [4015],
                            "files": ["f2.py"],
                        },
                    ],
                }
            )

            # Missing #3902 -> Fail-Closed with both SHAs and guidance
            with self.assertRaises(gate.RemediationGateError) as ctx:
                gate.evaluate_same_issue_remediation_gate(
                    pr_number=3910,
                    pr_body="Closes #4015\nRemediates: #3901\n",
                    issue_numbers=(4015,),
                    index=idx,
                    strip_code_fn=lc._without_code,
                )
            msg = str(ctx.exception)
            self.assertIn("#3902", msg)
            self.assertIn(c_a1, msg)
            self.assertIn(c_a2, msg)
            self.assertIn("Remediates: #3901, #3902", msg)

            # Spoofed Remediates inside code fence or HTML comment -> Fail-Closed
            spoof_body = "Closes #4015\n```\nRemediates: #3901, #3902\n```\n<!-- Remediates: #3901, #3902 -->\n"
            with self.assertRaises(gate.RemediationGateError):
                gate.evaluate_same_issue_remediation_gate(
                    pr_number=3910,
                    pr_body=spoof_body,
                    issue_numbers=(4015,),
                    index=idx,
                    strip_code_fn=lc._without_code,
                )

            # Self-remediation -> Fail-Closed
            with self.assertRaisesRegex(gate.RemediationGateError, "self-remediation"):
                gate.evaluate_same_issue_remediation_gate(
                    pr_number=3910,
                    pr_body="Closes #4015\nRemediates: #3901, #3902, #3910\n",
                    issue_numbers=(4015,),
                    index=idx,
                    strip_code_fn=lc._without_code,
                )

            # Complete Remediates + valid net-diff AIMBA_REVIEW_EVIDENCE -> PASS
            net = rnd.compute_net_diff(
                repo, predecessor_commits=[c_a1, c_a2], pr_base_sha=c_a2, pr_head_sha=c_b
            )
            ev_comment = _make_evidence_comment(
                head_sha=c_b,
                remediation_base_sha=net.remediation_base_sha,
                net_diff_sha256=net.net_diff_sha256,
            )
            res = gate.evaluate_same_issue_remediation_gate(
                pr_number=3910,
                pr_body="Closes #4015\nRemediates: #3901, #3902\n",
                issue_numbers=(4015,),
                index=idx,
                repo_root=repo,
                target_ref=RELEASE_BRANCH,
                pr_base_sha=c_a2,
                pr_head_sha=c_b,
                evidence_comments=[ev_comment],
                strip_code_fn=lc._without_code,
                require_evidence_on_remediation=True,
                session_verifier=lambda _ev, _h: (True, "verified"),
            )
            self.assertTrue(res.allowed)
            self.assertEqual(res.remediation_base_sha, c0)
            self.assertEqual(res.net_diff_sha256, net.net_diff_sha256)

    # ------------------------------------------------------------------
    # Spec 5: Multi-Issue / Rollup intersection & Anti-Laundering clearance
    # ------------------------------------------------------------------
    def test_spec5_rollup_intersection_and_anti_laundering_clearance(self) -> None:
        c0, c_a, c_b = "1" * 40, "2" * 40, "3" * 40
        entry_a = uidx.UnverifiedEntry(
            pr=3901,
            commit_sha=c_a,
            parent_sha=c0,
            issues=(100, 200),
            files=("pkg/a.py", "pkg/b.py"),
        )
        idx = uidx.load_unverified_index(
            {
                "schema_version": 1,
                "release_branch": RELEASE_BRANCH,
                "watermark_sha": c_a,
                "entries": [entry_a.to_dict()],
            }
        )

        # Rollup PR linked to {200, 300} intersects {100, 200} on #200 -> MUST block
        with self.assertRaisesRegex(gate.RemediationGateError, "#200"):
            gate.evaluate_same_issue_remediation_gate(
                pr_number=3920,
                pr_body="Related issue(s): #200, #300",
                issue_numbers=(200, 300),
                index=idx,
                strip_code_fn=lc._without_code,
            )

        # Downstream clearance: partial file coverage MUST NOT launder #3901
        partial = gate.evaluate_remediation_clearance(
            candidate_pr={"number": 3920, "head_sha": c_b, "body": "Refs #200\nRemediates: #3901"},
            unverified_predecessors=[entry_a],
            sqlite_verifier=lambda _pr, _sha: (True, "ok"),
            issue_parser=lc.parse_issue_references,
            strip_code_fn=lc._without_code,
            reviewed_net_files=["pkg/a.py"],  # missing pkg/b.py!
        )
        self.assertEqual(partial.cleared_prs, ())
        self.assertIn("partial_remediation_cannot_launder_predecessor", partial.uncleared_reasons[3901])
        self.assertIn("pkg/b.py", partial.uncleared_reasons[3901])

        # Full file coverage + SQLite verified -> CLEARS #3901
        full = gate.evaluate_remediation_clearance(
            candidate_pr={"number": 3920, "head_sha": c_b, "body": "Refs #200\nRemediates: #3901"},
            unverified_predecessors=[entry_a],
            sqlite_verifier=lambda _pr, _sha: (True, "ok"),
            issue_parser=lc.parse_issue_references,
            strip_code_fn=lc._without_code,
            reviewed_net_files=["pkg/a.py", "pkg/b.py", "pkg/c.py"],
        )
        self.assertEqual(full.cleared_prs, (3901,))
        self.assertEqual(full.uncleared_reasons, {})

        # Explicit revert + SQLite verified -> CLEARS #3901
        reverted = gate.evaluate_remediation_clearance(
            candidate_pr={"number": 3921, "head_sha": c_b, "body": "Refs #200\nRevert #3901"},
            unverified_predecessors=[entry_a],
            sqlite_verifier=lambda _pr, _sha: (True, "ok"),
            issue_parser=lc.parse_issue_references,
            strip_code_fn=lc._without_code,
            is_explicit_revert_of={3901: c_a},
        )
        self.assertEqual(reverted.cleared_prs, (3901,))

    # ------------------------------------------------------------------
    # Spec 6: Tamper-resistant SQLite SSOT & ban on closingIssuesReferences
    # ------------------------------------------------------------------
    def test_spec6_sqlite_ssot_required_and_closing_issues_references_banned(self) -> None:
        c0, c_a, c_b = "1" * 40, "2" * 40, "3" * 40
        entry_a = uidx.UnverifiedEntry(
            pr=3901, commit_sha=c_a, parent_sha=c0, issues=(4015,), files=("a.py",)
        )

        # Even if candidate declares Remediates and full files, SQLite verifier refusal blocks clearance.
        denied = gate.evaluate_remediation_clearance(
            candidate_pr={"number": 3930, "head_sha": c_b, "body": "Closes #4015\nRemediates: #3901"},
            unverified_predecessors=[entry_a],
            sqlite_verifier=lambda _pr, _sha: (False, "missing durable SQLite receipt"),
            issue_parser=lc.parse_issue_references,
            strip_code_fn=lc._without_code,
            reviewed_net_files=["a.py"],
        )
        self.assertFalse(denied.sqlite_verified)
        self.assertEqual(denied.cleared_prs, ())
        self.assertIn("SQLite SSOT", denied.uncleared_reasons[3901])

        # Exception in sqlite_verifier also fails closed.
        errored = gate.evaluate_remediation_clearance(
            candidate_pr={"number": 3930, "head_sha": c_b, "body": "Closes #4015\nRemediates: #3901"},
            unverified_predecessors=[entry_a],
            sqlite_verifier=mock.Mock(side_effect=RuntimeError("db locked")),
            issue_parser=lc.parse_issue_references,
            strip_code_fn=lc._without_code,
            reviewed_net_files=["a.py"],
        )
        self.assertFalse(errored.sqlite_verified)
        self.assertEqual(errored.cleared_prs, ())

        # Unified pr_issue_lifecycle parser supports Related issue(s): #N as non-closing.
        self.assertEqual(
            lc.parse_issue_reference_details("Related issue(s): #10, #20\nCloses #30\nRefs #40"),
            ((10, False), (20, False), (30, True), (40, False)),
        )

        # project_unverified_index MUST reject records relying on GraphQL closingIssuesReferences.
        with self.assertRaisesRegex(uidx.IndexSchemaError, "closingIssuesReferences"):
            uidx.project_unverified_index(
                release_branch=RELEASE_BRANCH,
                watermark_sha=c_a,
                records=[
                    {
                        "pr": 3901,
                        "commit_sha": c_a,
                        "parent_sha": c0,
                        "closingIssuesReferences": [{"number": 4015}],
                        "files": ["a.py"],
                    }
                ],
                issue_parser=lc.parse_issue_references,
            )

        # Valid projection parses strictly from pr_body and ignores closingIssuesReferences.
        projected = uidx.project_unverified_index(
            release_branch=RELEASE_BRANCH,
            watermark_sha=c_a,
            records=[
                {
                    "pr": 3901,
                    "commit_sha": c_a,
                    "parent_sha": c0,
                    "pr_body": "Related issue(s): #4015\n",
                    "closingIssuesReferences": [{"number": 9999}],
                    "files": ["a.py"],
                }
            ],
            issue_parser=lc.parse_issue_references,
        )
        self.assertEqual(projected["entries"][0]["issues"], [4015])

    def test_schema_fail_closed_and_git_ref_loading_and_e2e_clearance(self) -> None:
        c0, c1 = "1" * 40, "2" * 40
        for bad in (
            {"schema_version": 99, "release_branch": RELEASE_BRANCH, "watermark_sha": c1, "entries": []},
            {"schema_version": 1, "release_branch": "release/other", "watermark_sha": c1, "entries": []},
            {"schema_version": 1, "release_branch": RELEASE_BRANCH, "watermark_sha": "short", "entries": []},
            {"schema_version": 1, "release_branch": RELEASE_BRANCH, "watermark_sha": c1, "entries": [
                {"pr": 1, "commit_sha": c1, "parent_sha": c0, "issues": [10], "files": ["../escape.py"]}
            ]},
        ):
            with self.assertRaises(uidx.IndexSchemaError):
                uidx.load_unverified_index(bad, expected_release_branch=RELEASE_BRANCH)

        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td))
            b0 = _commit_file(repo, "mod.py", "v0\n", "chore: base")
            b_a = _commit_file(repo, "mod.py", "bad\n", "fix: bad (#3901)\n\nRefs #4015")
            _git(repo, "checkout", "-b", "feat/clear-4015")
            b_b = _commit_file(repo, "mod.py", "good\n", "fix: remediate #3901")
            _git(repo, "checkout", RELEASE_BRANCH)

            # Missing git ref returns None (day-0 bootstrap)
            self.assertIsNone(uidx.load_unverified_index_from_git_ref(repo, "refs/heads/nonexistent"))

            # Corrupt JSON on a git ref MUST Fail-Closed
            _git(repo, "checkout", "--orphan", "unverified-index-corrupt")
            _git(repo, "rm", "-rf", ".")
            _commit_file(repo, "unverified-index.json", "{not-json", "chore: corrupt")
            _git(repo, "checkout", RELEASE_BRANCH)
            with self.assertRaises(uidx.IndexSchemaError):
                uidx.load_unverified_index_from_git_ref(repo, "unverified-index-corrupt")

            # End-to-end downstream clearance with real git net diff + AIMBA_REVIEW_EVIDENCE
            entry_a = uidx.UnverifiedEntry(pr=3901, commit_sha=b_a, parent_sha=b0, issues=(4015,), files=("mod.py",))
            net = rnd.compute_net_diff(repo, predecessor_commits=[b_a], pr_base_sha=b_a, pr_head_sha=b_b)
            forged_ev = _make_evidence_comment(head_sha=b_b, remediation_base_sha=net.remediation_base_sha, net_diff_sha256="f" * 64)
            denied = gate.evaluate_remediation_clearance(
                candidate_pr={"number": 3940, "head_sha": b_b, "body": "Closes #4015\nRemediates: #3901", "comments": [forged_ev]},
                unverified_predecessors=[entry_a],
                sqlite_verifier=lambda _pr, _sha: (True, "ok"),
                issue_parser=lc.parse_issue_references,
                strip_code_fn=lc._without_code,
                repo_root=repo,
                pr_base_sha=b_a,
                pr_head_sha=b_b,
            )
            self.assertEqual(denied.cleared_prs, ())
            self.assertIn("net_diff_sha256 mismatch", denied.uncleared_reasons[3901])

            valid_ev = _make_evidence_comment(head_sha=b_b, remediation_base_sha=net.remediation_base_sha, net_diff_sha256=net.net_diff_sha256)
            # Without authoritative session_verifier, even matching net_diff_sha256 MUST Fail-Closed
            unverified_denied = gate.evaluate_remediation_clearance(
                candidate_pr={"number": 3940, "head_sha": b_b, "body": "Closes #4015\nRemediates: #3901", "comments": [valid_ev]},
                unverified_predecessors=[entry_a],
                sqlite_verifier=lambda _pr, _sha: (True, "ok"),
                issue_parser=lc.parse_issue_references,
                strip_code_fn=lc._without_code,
                repo_root=repo,
                pr_base_sha=b_a,
                pr_head_sha=b_b,
            )
            self.assertEqual(unverified_denied.cleared_prs, ())
            self.assertIn("authoritative session_verifier is required", unverified_denied.uncleared_reasons[3901])

            cleared = gate.evaluate_remediation_clearance(
                candidate_pr={"number": 3940, "head_sha": b_b, "body": "Closes #4015\nRemediates: #3901", "comments": [valid_ev]},
                unverified_predecessors=[entry_a],
                sqlite_verifier=lambda _pr, _sha: (True, "ok"),
                issue_parser=lc.parse_issue_references,
                strip_code_fn=lc._without_code,
                repo_root=repo,
                pr_base_sha=b_a,
                pr_head_sha=b_b,
                session_verifier=lambda _ev, _h: (True, "verified"),
            )
            self.assertEqual(cleared.cleared_prs, (3901,))
            self.assertEqual(cleared.net_diff_sha256, net.net_diff_sha256)

            # --require-unverified-index fails closed when no index is available
            ev_path = Path(td) / "ev.json"
            ev_path.write_text(json.dumps({"action": "opened", "pull_request": {
                "number": 3940, "body": "Closes #4015", "labels": [],
                "base": {"ref": RELEASE_BRANCH, "sha": b_a},
                "head": {"ref": "feat/clear-4015", "sha": b_b},
                "html_url": f"https://github.com/{REPO}/pull/3940",
            }}), encoding="utf-8")
            with mock.patch("scripts.ci.pr_issue_lifecycle.GitHubIssueClient") as cls:
                cls.return_value.get_issue.return_value = {"state": "open"}
                rc = lc.main(["--validate-only", "--event-path", str(ev_path), "--repo", REPO, "--require-unverified-index"])
                self.assertEqual(rc, 1)



    def test_p1_01_workflow_and_cli_always_require_session_provenance_when_evidence_enabled(self) -> None:
        """P1-01 regression: workflow MUST pass --require-session-provenance whenever --require-remediation-evidence is enabled."""
        wf = Path(__file__).resolve().parents[2] / ".github/workflows/pr-gate.yml"
        text = wf.read_text(encoding="utf-8")
        self.assertIn("--require-remediation-evidence --require-session-provenance", text)
        self.assertNotIn("--session-provenance-db \"$AIMBA_SESSION_PROVENANCE_DB\" --require-session-provenance", text)

    def test_blockquote_remediates_declarations_are_ignored(self) -> None:
        """P1 regression: single-level and nested Markdown blockquotes must not count as Remediates declarations."""
        cases = [
            ("> Remediates: #3901, #3902", ()),
            ("   > Remediates: #3901", ()),
            (">> Remediates: #3901", ()),
            ("> > Remediates: #3901, #3902", ()),
            ("> Remediates: #3901\n>> Remediates: #3902\nRemediates: #3903", ()),
            ("> Remediates: #3901\n>> Remediates: #3902\n\nRemediates: #3903", (3903,)),
            ("Intro\n> Remediates: #3901\n\nRemediates: #3902\n> > Remediates: #3904", (3902,)),
        ]
        for body, expected in cases:
            with self.subTest(body=body, strip="without_code"):
                self.assertEqual(
                    gate.parse_remediates_references(body, strip_code_fn=lc._without_code),
                    expected,
                )
            with self.subTest(body=body, strip="none"):
                self.assertEqual(
                    gate.parse_remediates_references(body, strip_code_fn=None),
                    expected,
                )

        # End-to-end gate must block when predecessor #3901 is only cited in a blockquote
        entry_a = uidx.UnverifiedEntry(
            pr=3901,
            commit_sha="1" * 40,
            parent_sha="0" * 40,
            issues=(4015,),
            files=("a.py",),
        )
        entry_b = uidx.UnverifiedEntry(
            pr=3902,
            commit_sha="2" * 40,
            parent_sha="1" * 40,
            issues=(4015,),
            files=("b.py",),
        )
        idx = uidx.UnverifiedIndex(
            schema_version=1,
            release_branch=RELEASE_BRANCH,
            watermark_sha="2" * 40,
            entries=(entry_a, entry_b),
            by_issue={4015: (entry_a, entry_b)},
        )
        for blocked_body in (
            "Closes #4015\n> Remediates: #3901, #3902",
            "Closes #4015\n>> Remediates: #3901\nRemediates: #3902",
        ):
            with self.subTest(blocked_body=blocked_body):
                with self.assertRaises(gate.RemediationGateError) as ctx:
                    gate.evaluate_same_issue_remediation_gate(
                        pr_number=3950,
                        pr_body=blocked_body,
                        issue_numbers=(4015,),
                        index=idx,
                        strip_code_fn=lc._without_code,
                        issue_parser=lc.parse_issue_references,
                    )
                self.assertIn("#3901", str(ctx.exception))

    def test_blockquote_lazy_continuation_cannot_forge_remediates(self) -> None:
        """P1-01 regression: CommonMark blockquote lazy continuations must not forge Remediates declarations."""
        cases = [
            ("> This is quoted explanatory text\nRemediates: #3901", ()),
            ("> quoted\nstill quoted\nRemediates: #3901", ()),
            (">> nested quote\nRemediates: #3901", ()),
            ("> > spaced nested\n  Remediates: #3901", ()),
            ("> quoted\n    Remediates: #3901", ()),
            ("> quoted\n\nRemediates: #3901", (3901,)),
            ("> quoted\n> \nRemediates: #3901", (3901,)),
            ("> # heading inside quote\nRemediates: #3901", (3901,)),
            ("> quoted\n- Remediates: #3901", (3901,)),
        ]
        for body, expected in cases:
            with self.subTest(body=body, strip="without_code"):
                self.assertEqual(
                    gate.parse_remediates_references(body, strip_code_fn=lc._without_code),
                    expected,
                )
            with self.subTest(body=body, strip="none"):
                self.assertEqual(
                    gate.parse_remediates_references(body, strip_code_fn=None),
                    expected,
                )

        # End-to-end gate must block when Remediates is a blockquote lazy continuation
        entry_a = uidx.UnverifiedEntry(
            pr=3901,
            commit_sha="1" * 40,
            parent_sha="0" * 40,
            issues=(4015,),
            files=("a.py",),
        )
        idx = uidx.UnverifiedIndex(
            schema_version=1,
            release_branch=RELEASE_BRANCH,
            watermark_sha="1" * 40,
            entries=(entry_a,),
            by_issue={4015: (entry_a,)},
        )
        for lazy_body in (
            "Closes #4015\n\n> This is quoted explanatory text\nRemediates: #3901",
            "Closes #4015\n\n> > Nested quote\nstill quoted\nRemediates: #3901",
        ):
            with self.subTest(lazy_body=lazy_body):
                with self.assertRaises(gate.RemediationGateError) as ctx:
                    gate.evaluate_same_issue_remediation_gate(
                        pr_number=3951,
                        pr_body=lazy_body,
                        issue_numbers=(4015,),
                        index=idx,
                        strip_code_fn=lc._without_code,
                        issue_parser=lc.parse_issue_references,
                    )
                self.assertIn("#3901", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
