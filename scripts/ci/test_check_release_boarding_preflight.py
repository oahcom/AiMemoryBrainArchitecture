#!/usr/bin/env python3
"""Unit tests for scripts/ci/check_release_boarding_preflight.py."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_release_boarding_preflight as preflight

SHA_1 = "1" * 40
SHA_2 = "2" * 40
REPO = "oahcom/AiMemoryBrainArchitecture"


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _init_git_repo(repo: Path, base_branch: str = "release/2026-12-14") -> None:
    _git(repo, "init", "-b", base_branch)
    _git(repo, "config", "user.name", "CI Test")
    _git(repo, "config", "user.email", "ci-test@example.com")
    _git(repo, "config", "commit.gpgsign", "false")


def _commit_file(repo: Path, rel_path: str, content: str, message: str) -> str:
    target = repo / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    _git(repo, "add", rel_path)
    _git(repo, "commit", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def make_event(
    *,
    number: int = 4300,
    base_ref: str = "release/2026-12-14",
    base_sha: str | None = None,
    head_ref: str = "feat/demo",
    head_sha: str = SHA_1,
    base_repo: str = REPO,
    head_repo: str = REPO,
    draft: bool = False,
    labels: list[str] | None = None,
) -> dict:
    base_obj: dict = {"ref": base_ref, "repo": {"full_name": base_repo}}
    if base_sha is not None:
        base_obj["sha"] = base_sha
    return {
        "pull_request": {
            "number": number,
            "draft": draft,
            "base": base_obj,
            "head": {"ref": head_ref, "sha": head_sha, "repo": {"full_name": head_repo}},
            "labels": [{"name": name} for name in (labels or [])],
        }
    }


def make_evidence_comment(
    *,
    head_sha: str = SHA_1,
    worker_session: str = "worker-uuid-1111",
    reviewer_1: str = "reviewer1-uuid-2222",
    reviewer_2: str = "reviewer2-uuid-3333",
    verdict: str = "APPROVE_2X",
    author: str | None = "oahcom0831-design",
    extra: dict | None = None,
) -> dict:
    payload = {
        "head_sha": head_sha,
        "worker_session": worker_session,
        "reviewer_1": reviewer_1,
        "reviewer_2": reviewer_2,
        "verdict": verdict,
    }
    if extra:
        payload.update(extra)
    comment: dict = {"body": f"<!-- AIMBA_REVIEW_EVIDENCE: {json.dumps(payload, separators=(',', ':'))} -->"}
    if author is not None:
        comment["user"] = {"login": author}
    return comment


class ReleaseBoardingPreflightTests(unittest.TestCase):
    def run_main(
        self,
        event: dict | None,
        comments: list[dict] | None = None,
        *,
        token: str = "test-token",
        fetch_side_effect: Exception | None = None,
        extra_env: dict[str, str] | None = None,
    ) -> tuple[int, str, str]:
        with tempfile.TemporaryDirectory() as tmp:
            env = {
                "GITHUB_TOKEN": token,
                "GITHUB_API_URL": "https://api.github.test",
            }
            if extra_env:
                env.update(extra_env)
            if event is not None:
                event_path = Path(tmp) / "event.json"
                event_path.write_text(json.dumps(event), encoding="utf-8")
                env["GITHUB_EVENT_PATH"] = str(event_path)
            else:
                env["GITHUB_EVENT_PATH"] = ""

            out_buf, err_buf = io.StringIO(), io.StringIO()
            with mock.patch.dict(os.environ, env, clear=False):
                if fetch_side_effect is not None:
                    patcher = mock.patch.object(preflight, "fetch_pr_comments", side_effect=fetch_side_effect)
                elif comments is not None:
                    patcher = mock.patch.object(preflight, "fetch_pr_comments", return_value=comments)
                else:
                    patcher = mock.patch.object(
                        preflight, "fetch_pr_comments", side_effect=AssertionError("API must not be called")
                    )
                with patcher, redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = preflight.main([])
            return rc, out_buf.getvalue(), err_buf.getvalue()

    def test_skip_non_release_bases_and_draft_without_api(self) -> None:
        for base in ("main", "hotfix/2026-12-14", "develop"):
            with self.subTest(base=base):
                rc, out, err = self.run_main(make_event(base_ref=base, labels=["release-ejected"]))
                self.assertEqual(rc, 0)
                self.assertIn("Skipped:", out)
                self.assertEqual(err, "")

        rc_d, out_d, err_d = self.run_main(make_event(draft=True, labels=["release-ejected"]))
        self.assertEqual(rc_d, 0)
        self.assertIn("draft", out_d)
        self.assertEqual(err_d, "")

    def test_blocking_labels_fail_closed_without_api(self) -> None:
        for label in sorted(preflight.BLOCKING_LABELS):
            with self.subTest(label=label):
                rc, out, err = self.run_main(make_event(labels=[label, "ready-for-release"]))
                self.assertEqual(rc, 1)
                self.assertEqual(out, "")
                self.assertIn("BLOCKED:", err)
                self.assertIn(label, err)

    def test_wip_pr_without_ready_for_release_passes_with_pending_items(self) -> None:
        rc, out, err = self.run_main(make_event(labels=["enhancement"]))
        self.assertEqual(rc, 0)
        self.assertIn("PASSED (WIP)", out)
        self.assertIn("ready-for-release", out)
        self.assertIn("AIMBA_REVIEW_EVIDENCE", out)
        self.assertEqual(err, "")

    def test_ready_for_release_with_valid_evidence_passes(self) -> None:
        comments = [make_evidence_comment(head_sha=SHA_1)]
        rc, out, err = self.run_main(make_event(head_sha=SHA_1, labels=["ready-for-release"]), comments=comments)
        self.assertEqual(rc, 0)
        self.assertIn("PASSED:", out)
        self.assertIn("APPROVE_2X", out)
        self.assertEqual(err, "")

    def test_ready_for_release_accepts_latest_matching_evidence_after_stale_one(self) -> None:
        comments = [
            make_evidence_comment(head_sha=SHA_1),
            make_evidence_comment(head_sha=SHA_2),
        ]
        rc, out, err = self.run_main(make_event(head_sha=SHA_2, labels=["ready-for-release"]), comments=comments)
        self.assertEqual(rc, 0)
        self.assertIn("PASSED:", out)
        self.assertEqual(err, "")

    def test_ready_for_release_with_stale_head_blocks_and_gives_sync_hint(self) -> None:
        comments = [make_evidence_comment(head_sha=SHA_1)]
        rc, _, err = self.run_main(make_event(head_sha=SHA_2, labels=["ready-for-release"]), comments=comments)
        self.assertEqual(rc, 1)
        self.assertIn(SHA_1[:12], err)
        self.assertIn(SHA_2[:12], err)
        self.assertIn("sync", err.lower())

        rc_sync, _, err_sync = self.run_main(
            make_event(head_ref="sync/main-to-release-2026-12-14", head_sha=SHA_2, labels=["ready-for-release"]),
            comments=comments,
        )
        self.assertEqual(rc_sync, 1)
        self.assertIn("pure sync branch", err_sync)

    def test_real_git_pure_update_branch_inherits_review_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_git_repo(repo)
            base_1 = _commit_file(repo, "base.txt", "v1\n", "base init")
            _git(repo, "checkout", "-b", "feat/demo")
            feat_1 = _commit_file(repo, "service.py", "def run(): return 1\n", "add service")

            # Advance release base on unrelated file and perform pure update-branch merge
            _git(repo, "checkout", "release/2026-12-14")
            base_2 = _commit_file(repo, "changelog.md", "entry 2\n", "advance release")
            _git(repo, "checkout", "feat/demo")
            _git(repo, "merge", "--no-ff", "release/2026-12-14", "-m", "Update branch")
            feat_merged = _git(repo, "rev-parse", "HEAD")

            comments = [make_evidence_comment(head_sha=feat_1)]
            rc, out, err = self.run_main(
                make_event(base_ref="release/2026-12-14", base_sha=base_2, head_sha=feat_merged, labels=["ready-for-release"]),
                comments=comments,
                extra_env={preflight.GIT_REPO_ROOT_ENV: str(repo), preflight.BASE_REF_ENV: base_2},
            )
            self.assertEqual(rc, 0)
            self.assertIn("diff-fingerprint inheritance", out)
            self.assertEqual(err, "")

            # Substantive change after pure sync must block
            feat_modified = _commit_file(repo, "service.py", "def run(): return 2\n", "modify service")
            rc_mod, _, err_mod = self.run_main(
                make_event(base_ref="release/2026-12-14", base_sha=base_2, head_sha=feat_modified, labels=["ready-for-release"]),
                comments=comments,
                extra_env={preflight.GIT_REPO_ROOT_ENV: str(repo), preflight.BASE_REF_ENV: base_2},
            )
            self.assertEqual(rc_mod, 1)
            self.assertIn("BLOCKED:", err_mod)

            # Non-ancestor force-push replay with identical diff must block
            _git(repo, "checkout", "-b", "feat/replay", base_1)
            replay_sha = _commit_file(repo, "service.py", "def run(): return 1\n", "replayed service")
            rc_replay, _, err_replay = self.run_main(
                make_event(base_ref="release/2026-12-14", base_sha=base_1, head_sha=replay_sha, labels=["ready-for-release"]),
                comments=comments,
                extra_env={preflight.GIT_REPO_ROOT_ENV: str(repo), preflight.BASE_REF_ENV: base_1},
            )
            self.assertEqual(rc_replay, 1)
            self.assertIn("BLOCKED:", err_replay)

            # Missing/invalid git repo fails closed
            rc_nogit, _, err_nogit = self.run_main(
                make_event(base_ref="release/2026-12-14", base_sha=base_2, head_sha=feat_merged, labels=["ready-for-release"]),
                comments=comments,
                extra_env={preflight.GIT_REPO_ROOT_ENV: "/nonexistent/repo/path", preflight.BASE_REF_ENV: base_2},
            )
            self.assertEqual(rc_nogit, 1)
            self.assertIn("BLOCKED:", err_nogit)

    def test_ready_for_release_rejects_duplicate_sessions_wrong_verdict_and_placeholders(self) -> None:
        bad_cases = (
            ("same_worker_and_r1", make_evidence_comment(worker_session="s1", reviewer_1="S1", reviewer_2="s3")),
            ("same_r1_and_r2", make_evidence_comment(worker_session="s1", reviewer_1="s2", reviewer_2="s2")),
            ("wrong_verdict", make_evidence_comment(verdict="APPROVE")),
            ("placeholder_session", make_evidence_comment(reviewer_1="<reviewer-1-session-UUID>")),
            ("invalid_sha", make_evidence_comment(head_sha="not-a-sha")),
            ("malformed_json", {"body": "<!-- AIMBA_REVIEW_EVIDENCE: {bad json} -->"}),
        )
        for name, comment in bad_cases:
            with self.subTest(case=name):
                rc, _, err = self.run_main(
                    make_event(head_sha=SHA_1, labels=["ready-for-release"]),
                    comments=[comment],
                )
                self.assertEqual(rc, 1)
                self.assertIn("BLOCKED:", err)

    def test_ready_for_release_rejects_multiline_and_fenced_or_quoted_evidence(self) -> None:
        valid_line = make_evidence_comment(head_sha=SHA_1)["body"]
        multiline = (
            "<!-- AIMBA_REVIEW_EVIDENCE: {\n"
            f'"head_sha":"{SHA_1}","worker_session":"w","reviewer_1":"r1","reviewer_2":"r2","verdict":"APPROVE_2X"'
            "\n} -->"
        )
        forged_body = "\n".join([
            "```markdown",
            valid_line,
            "```",
            f"> {valid_line}",
            f"    {valid_line}",
            multiline,
        ])
        rc, _, err = self.run_main(
            make_event(head_sha=SHA_1, labels=["ready-for-release"]),
            comments=[{"body": forged_body}],
        )
        self.assertEqual(rc, 1)
        self.assertIn("no single-line AIMBA_REVIEW_EVIDENCE", err)

    def test_api_failure_and_missing_event_fail_closed(self) -> None:
        rc, _, err = self.run_main(
            make_event(labels=["ready-for-release"]),
            fetch_side_effect=preflight.PreflightError("HTTP 500"),
        )
        self.assertEqual(rc, 1)
        self.assertIn("failed closed", err)

        rc_empty, _, err_empty = self.run_main(None)
        self.assertEqual(rc_empty, 1)
        self.assertIn("GITHUB_EVENT_PATH", err_empty)

        with self.assertRaises(preflight.PreflightError):
            preflight.fetch_pr_comments(REPO, 4300, "")
        with self.assertRaises(preflight.PreflightError):
            preflight.fetch_pr_comments(
                REPO,
                4300,
                "tok",
                opener=lambda req, timeout=20: (_ for _ in ()).throw(urllib.error.URLError("down")),
            )

    def test_ready_for_release_rejects_untrusted_or_missing_comment_author(self) -> None:
        for bad_author in (None, "", "random-pr-author", "fork-contributor"):
            with self.subTest(author=bad_author):
                comments = [make_evidence_comment(head_sha=SHA_1, author=bad_author)]
                rc, _, err = self.run_main(
                    make_event(head_sha=SHA_1, labels=["ready-for-release"]),
                    comments=comments,
                )
                self.assertEqual(rc, 1)
                self.assertIn("untrusted AIMBA_REVIEW_EVIDENCE author", err)

        # Trusted author after an untrusted forged comment still succeeds
        comments = [
            make_evidence_comment(head_sha=SHA_2, author="attacker"),
            make_evidence_comment(head_sha=SHA_1, author="aimba-release-train"),
        ]
        rc_ok, out_ok, err_ok = self.run_main(
            make_event(head_sha=SHA_1, labels=["ready-for-release"]),
            comments=comments,
        )
        self.assertEqual(rc_ok, 0)
        self.assertIn("PASSED:", out_ok)
        self.assertEqual(err_ok, "")

    def test_ready_for_release_validates_optional_providers_and_replies(self) -> None:
        bad_extras = (
            {"review_provider": None},
            {"reviewer_1_provider": None},
            {"reviewer_1_reply": None},
            {"review_provider": "unknown-llm"},
            {"reviewer_1_provider": ""},
            {"reviewer_2_provider": 123},
            {"reviewer_1_reply": ""},
            {"reviewer_1_reply": "Looks fine without verdict line"},
            {"reviewer_2_reply": "FINAL_VERDICT: REQUEST_CHANGES"},
            {"reviewer_2_reply": "VERDICT: APPROVE\nFINAL_VERDICT: REJECT"},
            {"reviewer_2_reply": "VERDICT: APPROVE\nVERDICT: HOLD"},
            {"reviewer_2_reply": "VERDICT: UNKNOWN"},
        )
        for extra in bad_extras:
            with self.subTest(extra=extra):
                rc, _, err = self.run_main(
                    make_event(head_sha=SHA_1, labels=["ready-for-release"]),
                    comments=[make_evidence_comment(head_sha=SHA_1, extra=extra)],
                )
                self.assertEqual(rc, 1)
                self.assertIn("BLOCKED:", err)

        good_extra = {
            "review_provider": "chatgpt",
            "reviewer_1_provider": "chatgpt",
            "reviewer_2_provider": "gemini",
            "reviewer_1_reply": "Checked.\nFINAL_VERDICT: APPROVE",
            "reviewer_2_reply": "Verified.\nVERDICT: APPROVE",
        }
        rc_ok, out_ok, _ = self.run_main(
            make_event(head_sha=SHA_1, labels=["ready-for-release"]),
            comments=[make_evidence_comment(head_sha=SHA_1, extra=good_extra)],
        )
        self.assertEqual(rc_ok, 0)
        self.assertIn("PASSED:", out_ok)

    def test_env_trusted_logins_override_ignored_against_github_env_injection(self) -> None:
        comments = [make_evidence_comment(head_sha=SHA_1, author="attacker")]
        rc, _, err = self.run_main(
            make_event(head_sha=SHA_1, labels=["ready-for-release"]),
            comments=comments,
            extra_env={
                "AIMBA_BOARDING_TRUSTED_LOGINS": "attacker",
                "AIMBA_OWNER_GATE_TRUSTED_LOGINS": "attacker",
            },
        )
        self.assertEqual(rc, 1)
        self.assertIn("untrusted AIMBA_REVIEW_EVIDENCE author", err)

    def test_fetch_pr_comments_enforces_total_deadline_budget(self) -> None:
        class _Resp:
            def __init__(self, data: list[dict]) -> None:
                self._raw = json.dumps(data).encode("utf-8")

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self) -> bytes:
                return self._raw

        calls = 0

        def _slow_opener(_req, timeout=20):
            nonlocal calls
            calls += 1
            return _Resp([{"id": i} for i in range(100)])

        with mock.patch.object(preflight.time, "monotonic", side_effect=[0.0, 0.1, 61.0]):
            with self.assertRaises(preflight.PreflightError) as ctx:
                preflight.fetch_pr_comments(REPO, 4300, "tok", opener=_slow_opener, max_total_seconds=60.0)
        self.assertIn("total budget", str(ctx.exception))
        self.assertEqual(calls, 1)

    def test_fetch_pr_comments_enforces_deadline_after_last_page(self) -> None:
        class _Resp:
            def __init__(self, data: list[dict]) -> None:
                self._raw = json.dumps(data).encode("utf-8")

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self) -> bytes:
                return self._raw

        def _slow_last_page(_req, timeout=20):
            return _Resp([{"id": 1}])

        with mock.patch.object(preflight.time, "monotonic", side_effect=[0.0, 0.1, 61.0]):
            with self.assertRaises(preflight.PreflightError) as ctx:
                preflight.fetch_pr_comments(REPO, 4300, "tok", opener=_slow_last_page, max_total_seconds=60.0)
        self.assertIn("total budget", str(ctx.exception))

    def test_evaluate_preflight_shares_git_deadline_across_ancestry_and_fingerprints(self) -> None:
        seen_deadlines: list[float | None] = []

        def _fake_ancestor(_repo, _anc, _desc, *, deadline=None):
            seen_deadlines.append(deadline)
            return True

        def _fake_fp(_repo, _base, _head, *, deadline=None):
            seen_deadlines.append(deadline)
            return "a" * 32

        parsed_event = {
            "number": 4300,
            "base_ref": "release/2026-12-14",
            "base_sha": None,
            "head_ref": "feat/demo",
            "head_sha": SHA_2,
            "repo": REPO,
            "is_same_repo": True,
            "draft": False,
            "labels": ["ready-for-release"],
        }
        with (
            mock.patch.object(preflight.time, "monotonic", return_value=100.0),
            mock.patch.object(preflight, "is_git_ancestor", side_effect=_fake_ancestor),
            mock.patch.object(preflight, "compute_pr_diff_fingerprint", side_effect=_fake_fp),
        ):
            rc, out = preflight.evaluate_preflight(
                parsed_event,
                comments_loader=lambda: [make_evidence_comment(head_sha=SHA_1)],
                git_timeout_seconds=12.5,
            )
        self.assertEqual(rc, 0)
        self.assertIn("diff-fingerprint inheritance", out)
        self.assertEqual(seen_deadlines, [112.5, 112.5, 112.5])

    def test_pr_gate_workflow_wires_preflight_and_blocking_base_guard(self) -> None:
        pr_gate = (Path(__file__).resolve().parents[2] / ".github" / "workflows" / "pr-gate.yml").read_text(
            encoding="utf-8"
        )
        parsed = yaml.safe_load(pr_gate)
        self.assertIsInstance(parsed, dict)
        steps = parsed["jobs"]["test-reachability"]["steps"]
        base_guard_step = next(s for s in steps if s.get("id") == "pr_base_release_guard")
        preflight_tests_step = next(s for s in steps if s.get("id") == "release_boarding_preflight_tests")
        preflight_steps = [s for s in steps if s.get("id") == "release_boarding_preflight"]
        agg_step = next(s for s in steps if str(s.get("name", "")).startswith("Aggregate Test reachability verdict"))

        # P1-1: PR Base Release Guard must run after checkout_base from trusted base on all release/* PR events
        checkout_base_idx = next(i for i, s in enumerate(steps) if s.get("id") == "checkout_base")
        base_guard_idx = next(i for i, s in enumerate(steps) if s.get("id") == "pr_base_release_guard")
        self.assertGreater(base_guard_idx, checkout_base_idx)
        self.assertIn("startsWith(github.base_ref, 'release/')", base_guard_step["if"])
        self.assertNotIn("continue-on-error", base_guard_step)
        base_guard_run = base_guard_step["run"]
        self.assertIn('if [ "${{ steps.checkout_base.outcome }}" != "success" ]; then', base_guard_run)
        self.assertIn("python3 _trusted_base/scripts/ci/check_pr_base_release_guard.py", base_guard_run)
        self.assertNotIn("python3 scripts/ci/check_pr_base_release_guard.py", base_guard_run)
        agg_run = agg_step["run"]
        self.assertNotIn('[ "$label" = "PR Base Release Guard" ]', agg_run)
        self.assertEqual(
            agg_step["env"]["PR_BASE_GUARD_OUTCOME"],
            "${{ steps.pr_base_release_guard.outcome }}",
        )
        agg_script = (Path(__file__).resolve().parents[2] / "scripts" / "ci" / "aggregate_test_reachability.sh").read_text(
            encoding="utf-8"
        )
        self.assertIn('hard_pairs+=("PR Base Release Guard=${PR_BASE_GUARD_OUTCOME:-unknown}")', agg_script)

        # Stage 2 hard-gate contract: run Release Boarding Preflight strictly from _trusted_base
        # after checkout_base for non-draft release/* PRs, with no PR HEAD fallback or silent-skip.
        self.assertEqual(len(preflight_steps), 1)
        preflight_step = preflight_steps[0]
        preflight_idx = next(i for i, s in enumerate(steps) if s.get("id") == "release_boarding_preflight")
        self.assertGreater(preflight_idx, checkout_base_idx)
        self.assertNotIn("continue-on-error", preflight_step)
        self.assertIn("startsWith(github.base_ref, 'release/')", preflight_step["if"])
        self.assertIn("!github.event.pull_request.draft", preflight_step["if"])
        preflight_run = preflight_step["run"]
        self.assertIn('if [ "${{ steps.checkout_base.outcome }}" != "success" ]; then', preflight_run)
        self.assertIn("python3 _trusted_base/scripts/ci/check_release_boarding_preflight.py", preflight_run)
        self.assertNotIn("continue-on-error", preflight_tests_step)
        preflight_tests_run = preflight_tests_step["run"]
        self.assertIn("scripts/ci/test_release_diff_fingerprint.py", preflight_tests_run)
        self.assertIn("scripts/ci/test_check_release_boarding_preflight.py", preflight_tests_run)
        self.assertNotIn("python3 scripts/ci/check_release_boarding_preflight.py", pr_gate)
        self.assertNotIn("Bootstrap mode: scripts/ci/check_release_boarding_preflight.py", pr_gate)

        self.assertNotIn("continue-on-error: ${{ !startsWith(github.base_ref, 'release/') }}", pr_gate)
        self.assertIn("release_boarding_preflight_tests=${{ steps.release_boarding_preflight_tests.outcome }}", agg_run)
        self.assertIn("release_boarding_preflight=${{ steps.release_boarding_preflight.outcome }}", agg_run)
        self.assertLess(len(pr_gate.splitlines()), 1000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
