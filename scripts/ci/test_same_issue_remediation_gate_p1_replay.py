"""P1 replay, watermark-delta, and pathspec-hardening unittest suite for Same-Issue Remediation Gate.

Split from scripts/ci/test_same_issue_remediation_gate_p1.py to keep each module < 1000 lines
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
            con.execute("CREATE TABLE chatgpt_jobs (conversation_id TEXT, operation TEXT, status TEXT, request_json TEXT, result_json TEXT, resolved_account TEXT, requested_account TEXT, created_at TEXT)")
            w_id = "00000000-0000-4000-8000-000000000000"
            r1_id = "11111111-1111-4111-8111-111111111111"
            r2_id = "22222222-2222-4222-8222-222222222222"
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?, 'acct1', 'acct1', '2026-12-13T00:00:00Z')", (w_id, "{}", "{}"))
            r1_txt = f"R1 replay audit for {pr_head}\nFINAL_VERDICT: APPROVE"
            r2_txt = f"R2 replay verification for {pr_head}\nFINAL_VERDICT: APPROVE"
            import hashlib as _hl
            r1_sha = _hl.sha256(r1_txt.encode("utf-8")).hexdigest()
            r2_sha = _hl.sha256(r2_txt.encode("utf-8")).hexdigest()
            for cid, rsha, acct in ((r1_id, r1_sha, "acct7"), (r2_id, r2_sha, "acct8")):
                con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}', ?, ?, '2026-12-13T00:00:00Z')", (cid, acct, acct))
                con.execute(
                    "INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?, ?, ?, '2026-12-13T00:00:01Z')",
                    (cid, json.dumps({"prompt": f"review {pr_head}"}), json.dumps({"reply_sha256": rsha, "receipt_durable": True}), acct, acct),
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
                "reviewer_1_reply": r1_txt,
                "reviewer_2_reply": r2_txt,
                "reviewer_1_reply_sha256": r1_sha,
                "reviewer_2_reply_sha256": r2_sha,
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
                    "head": {"ref": "fix/rem-3920", "sha": pr_head, "repo": {"full_name": REPO}},
                    "comments": [ev_comment],
                },
            }), encoding="utf-8")

            clean_env = {
                k: v
                for k, v in os.environ.items()
                if not k.startswith(("GITHUB_", "GH_", "AIMBA_", "LIFECYCLE_"))
            }

            buf_fail = io.StringIO()
            with mock.patch.dict(os.environ, clean_env, clear=True):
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
            with mock.patch.dict(os.environ, clean_env, clear=True):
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

    def test_explicit_revert_requires_git_history_and_review_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._init_repo(root)
            _commit_file(root, "pkg/core.py", "v0\n", "init")
            c_pred = _commit_file(root, "pkg/core.py", "v1_bug\n", "feat: pr (#3920)\n\nRefs #4015")
            c_parent = _git(root, "rev-parse", f"{c_pred}^1")

            entry = uidx.UnverifiedEntry(
                pr=3920, commit_sha=c_pred, parent_sha=c_parent,
                issues=(4015,), files=("pkg/core.py",),
            )
            # Case 1: Forged revert (does NOT restore pkg/core.py to v0)
            _git(root, "checkout", "-b", "fix/fake-revert", "release/2026-12-13")
            c_fake = _commit_file(root, "pkg/core.py", "v1_bug_still_here\n", "fake revert")
            net_fake = rnd.compute_net_diff(root, predecessor_commits=[c_pred], pr_base_sha=c_pred, pr_head_sha=c_fake)
            ev_fake = _make_evidence_comment(head_sha=c_fake, remediation_base_sha=net_fake.remediation_base_sha, net_diff_sha256=net_fake.net_diff_sha256)
            dec_fake = gate.evaluate_remediation_clearance(
                candidate_pr={"number": 3930, "head_sha": c_fake, "body": "Refs #4015", "comments": [ev_fake]},
                unverified_predecessors=[entry],
                sqlite_verifier=lambda _pr, _sha: (True, "ok"),
                issue_parser=lc.parse_issue_references,
                strip_code_fn=lc._without_code,
                repo_root=root,
                pr_base_sha=c_pred,
                pr_head_sha=c_fake,
                is_explicit_revert_of={3920: c_pred},
                require_session_verifier=False,
            )
            self.assertEqual(dec_fake.cleared_prs, ())
            self.assertIn("explicit_revert_unverified_in_git", dec_fake.uncleared_reasons[3920])

            # Case 2: Genuine revert WITHOUT AIMBA_REVIEW_EVIDENCE -> rejected
            _git(root, "checkout", "-b", "fix/real-revert", "release/2026-12-13")
            c_real = _commit_file(root, "pkg/core.py", "v0\n", "Revert #3920")
            dec_no_ev = gate.evaluate_remediation_clearance(
                candidate_pr={"number": 3931, "head_sha": c_real, "body": "Refs #4015", "comments": []},
                unverified_predecessors=[entry],
                sqlite_verifier=lambda _pr, _sha: (True, "ok"),
                issue_parser=lc.parse_issue_references,
                strip_code_fn=lc._without_code,
                repo_root=root,
                pr_base_sha=c_pred,
                pr_head_sha=c_real,
                is_explicit_revert_of={3920: c_pred},
                require_session_verifier=False,
            )
            self.assertEqual(dec_no_ev.cleared_prs, ())
            self.assertIn("AIMBA_REVIEW_EVIDENCE", dec_no_ev.uncleared_reasons[3920])

            # Case 3: Genuine revert WITH valid AIMBA_REVIEW_EVIDENCE -> cleared
            net_real = rnd.compute_net_diff(root, predecessor_commits=[c_pred], pr_base_sha=c_pred, pr_head_sha=c_real)
            ev_real = _make_evidence_comment(head_sha=c_real, remediation_base_sha=net_real.remediation_base_sha, net_diff_sha256=net_real.net_diff_sha256)
            dec_ok = gate.evaluate_remediation_clearance(
                candidate_pr={"number": 3931, "head_sha": c_real, "body": "Refs #4015", "comments": [ev_real]},
                unverified_predecessors=[entry],
                sqlite_verifier=lambda _pr, _sha: (True, "ok"),
                issue_parser=lc.parse_issue_references,
                strip_code_fn=lc._without_code,
                repo_root=root,
                pr_base_sha=c_pred,
                pr_head_sha=c_real,
                is_explicit_revert_of={3920: c_pred},
                require_session_verifier=False,
            )
            self.assertEqual(dec_ok.cleared_prs, (3920,))
            self.assertEqual(dec_ok.uncleared_reasons, {})



    def test_p1_reply_content_and_sqlite_digest_binding_fail_closed(self) -> None:
        """P1-01: Reviewer replies must be SHA-bound, distinct FINAL_VERDICT: APPROVE and match SQLite reply_sha256."""
        import hashlib as _hl
        head = "d" * 40
        base = "e" * 40
        net_sha = "f" * 64
        w_id = "00000000-0000-4000-8000-000000000010"
        r1_id = "11111111-1111-4111-8111-111111111011"
        r2_id = "22222222-2222-4222-8222-222222222012"
        r1_ok = f"Independent R1 audit for {head}\nFINAL_VERDICT: APPROVE"
        r2_ok = f"Independent R2 check for {head}\nFINAL_VERDICT: APPROVE"
        r1_bad_verdict = f"Independent R1 audit for {head}\nFINAL_VERDICT: REQUEST_CHANGES"
        r1_sha = _hl.sha256(r1_ok.encode("utf-8")).hexdigest()
        r2_sha = _hl.sha256(r2_ok.encode("utf-8")).hexdigest()

        def _ev(rep1, rep2, sha1=None, sha2=None):
            d = {
                "head_sha": head,
                "worker_session": w_id,
                "reviewer_1": r1_id,
                "reviewer_2": r2_id,
                "verdict": "APPROVE_2X",
                "remediation_base_sha": base,
                "net_diff_sha256": net_sha,
            }
            if rep1 is not None:
                d["reviewer_1_reply"] = rep1
            if rep2 is not None:
                d["reviewer_2_reply"] = rep2
            if sha1 is not None:
                d["reviewer_1_reply_sha256"] = sha1
            if sha2 is not None:
                d["reviewer_2_reply_sha256"] = sha2
            return d

        # Missing reply fails closed
        with self.assertRaisesRegex(rnd.RemediationEvidenceError, "missing or empty reviewer_1_reply"):
            rnd.validate_remediation_review_evidence(
                _ev(None, r2_ok), expected_head_sha=head, expected_remediation_base_sha=base,
                expected_net_diff_sha256=net_sha, require_session_verifier=False,
            )
        # Negative verdict fails closed
        with self.assertRaisesRegex(rnd.RemediationEvidenceError, "must end with exact"):
            rnd.validate_remediation_review_evidence(
                _ev(r1_bad_verdict, r2_ok), expected_head_sha=head, expected_remediation_base_sha=base,
                expected_net_diff_sha256=net_sha, require_session_verifier=False,
            )
        # Unbound head_sha fails closed
        with self.assertRaisesRegex(rnd.RemediationEvidenceError, "not bound to expected head_sha"):
            rnd.validate_remediation_review_evidence(
                _ev("No sha here\nFINAL_VERDICT: APPROVE", r2_ok), expected_head_sha=head,
                expected_remediation_base_sha=base, expected_net_diff_sha256=net_sha, require_session_verifier=False,
            )
        # Duplicate reply content fails closed
        with self.assertRaisesRegex(rnd.RemediationEvidenceError, "distinct independent reviews"):
            rnd.validate_remediation_review_evidence(
                _ev(r1_ok, r1_ok), expected_head_sha=head, expected_remediation_base_sha=base,
                expected_net_diff_sha256=net_sha, require_session_verifier=False,
            )
        # SQLite digest mismatch vs real reply fails closed, and exact match + distinct accounts passes
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "ssot.sqlite3"
            con = sqlite3.connect(str(db))
            con.execute(
                "CREATE TABLE chatgpt_jobs (conversation_id TEXT, operation TEXT, status TEXT, "
                "arguments_json TEXT, result_json TEXT, resolved_account TEXT, requested_account TEXT, created_at TEXT)"
            )
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', '{}', '{}', 'acct1', 'acct1', '2026-12-13T00:00:00Z')", (w_id,))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}', 'acct7', 'acct7', '2026-12-13T00:00:01Z')", (r1_id,))
            con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}', 'acct8', 'acct8', '2026-12-13T00:00:01Z')", (r2_id,))
            # Store mismatched digest for r1 first
            con.execute(
                "INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?, 'acct7', 'acct7', '2026-12-13T00:00:02Z')",
                (r1_id, json.dumps({"prompt": f"review {head}"}), json.dumps({"receipt_durable": True, "reply_sha256": "0" * 64})),
            )
            con.execute(
                "INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?, 'acct8', 'acct8', '2026-12-13T00:00:02Z')",
                (r2_id, json.dumps({"prompt": f"review {head}"}), json.dumps({"receipt_durable": True, "reply_sha256": r2_sha})),
            )
            con.commit()
            con.close()
            sv = rnd.build_sqlite_session_verifier(db)
            with self.assertRaisesRegex(rnd.RemediationEvidenceError, "matching reviewer_1_reply digest"):
                rnd.validate_remediation_review_evidence(
                    _ev(r1_ok, r2_ok, r1_sha, r2_sha), expected_head_sha=head,
                    expected_remediation_base_sha=base, expected_net_diff_sha256=net_sha, session_verifier=sv,
                )
            # Now insert matching digest for r1 -> PASS
            con = sqlite3.connect(str(db))
            con.execute(
                "INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?, 'acct7', 'acct7', '2026-12-13T00:00:03Z')",
                (r1_id, json.dumps({"prompt": f"review {head}"}), json.dumps({"receipt_durable": True, "reply_sha256": r1_sha})),
            )
            con.commit()
            con.close()
            rnd.validate_remediation_review_evidence(
                _ev(r1_ok, r2_ok, r1_sha, r2_sha), expected_head_sha=head,
                expected_remediation_base_sha=base, expected_net_diff_sha256=net_sha, session_verifier=sv,
            )


    def test_p1_r2_sqlite_reviewer_account_independence_fail_closed(self) -> None:
        import hashlib as _hl
        head = "a" * 40
        base = "b" * 40
        net_sha = "c" * 64
        w_id = "00000000-0000-4000-8000-000000000010"
        r1_id = "11111111-1111-4111-8111-111111111110"
        r2_id = "22222222-2222-4222-8222-222222222210"
        r1_ok = f"R1 acct audit for {head}\nFINAL_VERDICT: APPROVE"
        r2_ok = f"R2 acct audit for {head}\nFINAL_VERDICT: APPROVE"
        r1_sha = _hl.sha256(r1_ok.encode("utf-8")).hexdigest()
        r2_sha = _hl.sha256(r2_ok.encode("utf-8")).hexdigest()
        ev = {
            "schema_version": "2",
            "head_sha": head,
            "worker_session": w_id,
            "reviewer_1": r1_id,
            "reviewer_2": r2_id,
            "verdict": "APPROVE_2X",
            "remediation_base_sha": base,
            "net_diff_sha256": net_sha,
            "reviewer_1_reply": r1_ok,
            "reviewer_2_reply": r2_ok,
            "reviewer_1_reply_sha256": r1_sha,
            "reviewer_2_reply_sha256": r2_sha,
        }

        def _check(schema_sql: str, r1_accts, r2_accts):
            with tempfile.TemporaryDirectory() as tmp:
                db = Path(tmp) / "ssot.sqlite3"
                con = sqlite3.connect(str(db))
                con.execute(schema_sql)
                if r1_accts is None:
                    con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', '{}', '{}', '2026-12-13T00:00:00Z')", (w_id,))
                    con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}', '2026-12-13T00:00:01Z')", (r1_id,))
                    con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}', '2026-12-13T00:00:01Z')", (r2_id,))
                    con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?, '2026-12-13T00:00:02Z')", (r1_id, json.dumps({"prompt": f"review {head}"}), json.dumps({"receipt_durable": True, "reply_sha256": r1_sha})))
                    con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?, '2026-12-13T00:00:02Z')", (r2_id, json.dumps({"prompt": f"review {head}"}), json.dumps({"receipt_durable": True, "reply_sha256": r2_sha})))
                else:
                    con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', '{}', '{}', 'acct1', 'acct1', '2026-12-13T00:00:00Z')", (w_id,))
                    con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}', ?, ?, '2026-12-13T00:00:01Z')", (r1_id, r1_accts[0], r1_accts[1]))
                    con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.create', 'succeeded', '{}', '{}', ?, ?, '2026-12-13T00:00:01Z')", (r2_id, r2_accts[0], r2_accts[1]))
                    con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?, ?, ?, '2026-12-13T00:00:02Z')", (r1_id, json.dumps({"prompt": f"review {head}"}), json.dumps({"receipt_durable": True, "reply_sha256": r1_sha}), r1_accts[0], r1_accts[1]))
                    con.execute("INSERT INTO chatgpt_jobs VALUES (?, 'session.send', 'succeeded', ?, ?, ?, ?, '2026-12-13T00:00:02Z')", (r2_id, json.dumps({"prompt": f"review {head}"}), json.dumps({"receipt_durable": True, "reply_sha256": r2_sha}), r2_accts[0], r2_accts[1]))
                con.commit()
                con.close()
                return rnd.build_sqlite_session_verifier(db)(ev, head)

        full_schema = (
            "CREATE TABLE chatgpt_jobs (conversation_id TEXT, operation TEXT, status TEXT, "
            "arguments_json TEXT, result_json TEXT, resolved_account TEXT, requested_account TEXT, created_at TEXT)"
        )
        no_acct_schema = (
            "CREATE TABLE chatgpt_jobs (conversation_id TEXT, operation TEXT, status TEXT, "
            "arguments_json TEXT, result_json TEXT, created_at TEXT)"
        )
        # 1. Same reviewer account (case-insensitive) -> FAIL
        ok, msg = _check(full_schema, ("acct7", "acct7"), ("ACCT7 ", "acct7"))
        self.assertFalse(ok)
        self.assertIn("distinct reviewer accounts", msg)
        # 2. Both reviewer accounts NULL -> FAIL
        ok, msg = _check(full_schema, (None, None), (None, None))
        self.assertFalse(ok)
        self.assertIn("non-empty reviewer account", msg)
        # 3. Only one reviewer account non-empty -> FAIL
        ok, msg = _check(full_schema, ("acct7", "acct7"), (None, "  "))
        self.assertFalse(ok)
        self.assertIn("non-empty reviewer account", msg)
        # 4. Schema missing both account columns -> FAIL
        ok, msg = _check(no_acct_schema, None, None)
        self.assertFalse(ok)
        self.assertIn("resolved_account and requested_account", msg)
        # 4a. Schema missing ONLY resolved_account -> FAIL
        only_req_schema = (
            "CREATE TABLE chatgpt_jobs ("
            "conversation_id TEXT, operation TEXT, status TEXT, "
            "arguments_json TEXT, result_json TEXT, requested_account TEXT)"
        )
        ok, msg = _check(only_req_schema, None, None)
        self.assertFalse(ok)
        self.assertIn("resolved_account and requested_account", msg)
        # 4b. Schema missing ONLY requested_account -> FAIL
        only_res_schema = (
            "CREATE TABLE chatgpt_jobs ("
            "conversation_id TEXT, operation TEXT, status TEXT, "
            "arguments_json TEXT, result_json TEXT, resolved_account TEXT)"
        )
        ok, msg = _check(only_res_schema, None, None)
        self.assertFalse(ok)
        self.assertIn("resolved_account and requested_account", msg)
        # 5. Distinct accounts with matching digests (whitespace/case normalized) -> PASS
        ok, msg = _check(full_schema, ("  acct7 ", "acct7"), (" ACCT8", "acct8"))
        self.assertTrue(ok, msg)

    def test_p1_reply_allows_technical_fail_closed_body_and_blocks_negative_verdict_lines(self) -> None:
        """P1-1: Technical prose discussing Fail-Closed rejection/blocking passes; negative verdict lines still fail."""
        head = "a" * 40
        prose_ok = (
            f"审查 HEAD {head}：\n"
            "1. Fail-Closed 拒绝越界输入、0 阻塞，未认证请求会被 REJECTED/BLOCKED 并拒绝放行。\n"
            "2. 所有边界检查均按预期禁止绕过，无阻断缺陷。\n"
            "FINAL_VERDICT: APPROVE"
        )
        digest = rnd.validate_reviewer_reply_approval("r1", prose_ok, expected_head_sha=head)
        self.assertEqual(len(digest), 64)

        for bad_line in (
            "FINAL_VERDICT: REQUEST_CHANGES",
            "VERDICT: REJECTED",
            "裁决: 拒绝",
            "**最终裁决**: 阻塞",
        ):
            bad_reply = f"审查 HEAD {head}\n{bad_line}\nFINAL_VERDICT: APPROVE"
            with self.assertRaises(rnd.RemediationEvidenceError):
                rnd.validate_reviewer_reply_approval("r1", bad_reply, expected_head_sha=head)


    def test_p1_clearance_handles_integer_comments_count_and_comment_lists(self) -> None:
        """P1-01: GitHub PR REST/webhook integer `comments` count must not raise TypeError; uses comments_fetcher."""
        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td))
            base0 = _commit_file(repo, "a.py", "v0\n", "base")
            pred_sha = _commit_file(repo, "a.py", "v1\n", "feat: pred (#4015)")
            rem_sha = _commit_file(repo, "a.py", "v2\n", "fix: rem (#4015)")

            net = rnd.compute_net_diff(
                repo, predecessor_commits=[pred_sha], pr_base_sha=pred_sha, pr_head_sha=rem_sha
            )
            ev_comment = _make_evidence_comment(
                head_sha=rem_sha, remediation_base_sha=net.remediation_base_sha, net_diff_sha256=net.net_diff_sha256
            )
            idx_path = Path(td) / "unverified-index.json"
            idx_path.write_text(json.dumps({
                "schema_version": 1,
                "release_branch": "release/2026-12-14",
                "watermark_sha": pred_sha,
                "entries": [{
                    "pr": 3901, "commit_sha": pred_sha, "parent_sha": base0,
                    "issues": [4015], "files": ["a.py"],
                }],
            }), encoding="utf-8")

            auth_rec = {"body": ev_comment, "author_association": "OWNER", "user": {"login": "oahcom"}}

            for comments_val, expect_fetch in ((0, True), (1, True), ([auth_rec], False)):
                fetched: list[int] = []
                def _fetcher(n: int) -> list[dict[str, object]]:
                    fetched.append(n)
                    return [auth_rec]

                payload = {
                    "pull_request": {
                        "number": 3940,
                        "body": "Closes #4015\nRemediates: #3901",
                        "comments": comments_val,
                        "base": {"ref": "release/2026-12-14", "sha": pred_sha},
                        "head": {"sha": rem_sha},
                    }
                }
                with mock.patch.object(
                    rnd, "build_sqlite_session_verifier",
                    return_value=lambda _ev, _h: (True, "ok"),
                ):
                    res = lc._run_remediation_clearance_in_process(
                        payload,
                        (4015,),
                        index_path=str(idx_path),
                        repo_root=str(repo),
                        comments_fetcher=_fetcher,
                        session_provenance_db=str(Path(td) / "fake.sqlite3"),
                        require_session_provenance=True,
                    )
                self.assertEqual(res["cleared_prs"], [3901], f"comments={comments_val} failed: {res}")
                self.assertEqual(bool(fetched), expect_fetch, f"comments={comments_val} fetch mismatch")

    def test_p1_anti_laundering_uses_final_effective_net_diff_paths(self) -> None:
        """P1-02: Touch-and-revert commits cannot satisfy full-file remediation clearance; real final edits do."""
        def _run_case(edits: list[list[tuple[str, str]]]) -> tuple[tuple[int, ...], dict[int, str]]:
            with tempfile.TemporaryDirectory() as td:
                repo = _init_repo(Path(td))
                _commit_file(repo, "a.py", "a0\n", "init a")
                base0 = _commit_file(repo, "b.py", "b0\n", "init b")
                (repo / "a.py").write_text("a1\n", encoding="utf-8")
                (repo / "b.py").write_text("b1\n", encoding="utf-8")
                _git(repo, "add", "a.py", "b.py")
                _git(repo, "commit", "-m", "feat: pred (#4015)")
                pred_sha = _git(repo, "rev-parse", "HEAD").strip()

                for idx_c, pairs in enumerate(edits):
                    for fname, content in pairs:
                        (repo / fname).write_text(content, encoding="utf-8")
                        _git(repo, "add", fname)
                    _git(repo, "commit", "-m", f"rem commit {idx_c + 1}")
                rem_sha = _git(repo, "rev-parse", "HEAD").strip()

                net = rnd.compute_net_diff(
                    repo, predecessor_commits=[pred_sha], pr_base_sha=pred_sha, pr_head_sha=rem_sha
                )
                ev_comment = _make_evidence_comment(
                    head_sha=rem_sha, remediation_base_sha=net.remediation_base_sha, net_diff_sha256=net.net_diff_sha256
                )
                entry = uidx.UnverifiedEntry(
                    pr=3901, commit_sha=pred_sha, parent_sha=base0,
                    issues=(4015,), files=("a.py", "b.py"),
                )
                dec = gate.evaluate_remediation_clearance(
                    candidate_pr={
                        "number": 3940,
                        "body": "Closes #4015\nRemediates: #3901",
                        "head_sha": rem_sha,
                        "comments": ({"body": ev_comment, "author_association": "OWNER"},),
                    },
                    unverified_predecessors=(entry,),
                    sqlite_verifier=lambda _p, _h: (True, "ok"),
                    issue_parser=lc.parse_issue_references,
                    repo_root=repo,
                    pr_base_sha=pred_sha,
                    pr_head_sha=rem_sha,
                    session_verifier=lambda _ev, _h: (True, "ok"),
                    require_session_verifier=True,
                )
                return dec.cleared_prs, dec.uncleared_reasons

        # 1. Modify a.py & b.py then revert both + edit unrelated c.py -> NOT cleared
        cleared, reasons = _run_case([
            [("a.py", "a2\n"), ("b.py", "b2\n")],
            [("a.py", "a1\n"), ("b.py", "b1\n")],
            [("c.py", "c1\n")],
        ])
        self.assertEqual(cleared, ())
        self.assertIn("a.py", reasons[3901])
        self.assertIn("b.py", reasons[3901])

        # 2. Keep a.py fix, revert b.py -> NOT cleared (b.py uncovered)
        cleared, reasons = _run_case([
            [("a.py", "a2\n"), ("b.py", "b2\n")],
            [("b.py", "b1\n")],
        ])
        self.assertEqual(cleared, ())
        self.assertIn("b.py", reasons[3901])
        self.assertNotIn("a.py", reasons[3901])

        # 3. Multi-commit repeated edits on a.py + real edit on b.py -> cleared
        cleared, reasons = _run_case([
            [("a.py", "a2\n")],
            [("a.py", "a3\n"), ("b.py", "b2\n")],
        ])
        self.assertEqual(cleared, (3901,))
        self.assertEqual(reasons, {})

        # 4. Single-commit full effective fix -> cleared
        cleared, reasons = _run_case([
            [("a.py", "a_fixed\n"), ("b.py", "b_fixed\n")],
        ])
        self.assertEqual(cleared, (3901,))
        self.assertEqual(reasons, {})

if __name__ == "__main__":
    unittest.main()
