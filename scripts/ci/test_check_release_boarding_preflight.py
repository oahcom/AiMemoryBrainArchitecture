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
UUID_WORKER = "11111111-1111-4111-8111-111111111111"
UUID_R1 = "22222222-2222-4222-8222-222222222222"
UUID_R2 = "33333333-3333-4333-8333-333333333333"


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
    worker_session: str = UUID_WORKER,
    reviewer_1: str = UUID_R1,
    reviewer_2: str = UUID_R2,
    verdict: str = "APPROVE_2X",
    extra: dict | None = None,
    author_association: str | None = "COLLABORATOR",
    login: str | None = "oahcom0831-design",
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
    comment: dict = {
        "body": f"<!-- AIMBA_REVIEW_EVIDENCE: {json.dumps(payload, separators=(',', ':'))} -->"
    }
    if author_association is not None:
        comment["author_association"] = author_association
    if login is not None:
        comment["user"] = {"login": login}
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

    def test_skip_non_release_bases_without_blocking_labels_and_draft_without_api(self) -> None:
        for base, labels in (
            ("main", []),
            ("hotfix/2026-12-14", []),
            ("develop", ["enhancement"]),
        ):
            with self.subTest(base=base):
                rc, out, err = self.run_main(make_event(base_ref=base, labels=labels))
                self.assertEqual(rc, 0)
                self.assertIn("Skipped:", out)
                self.assertEqual(err, "")

        rc_d, out_d, err_d = self.run_main(make_event(draft=True, labels=["release-ejected", "owner-reject"]))
        self.assertEqual(rc_d, 0)
        self.assertIn("draft", out_d)
        self.assertEqual(err_d, "")

    def test_non_release_bases_block_on_blocking_labels_without_api(self) -> None:
        for base, extra_labels in (
            ("main", []),
            ("hotfix/2026-12-14", []),
            ("develop", []),
        ):
            for label in ("release-ejected", "owner-reject", "owner-rejected", "needs-owner-triage"):
                with self.subTest(base=base, label=label):
                    rc, out, err = self.run_main(make_event(base_ref=base, labels=[*extra_labels, label]))
                    self.assertEqual(rc, 1)
                    self.assertEqual(out, "")
                    self.assertIn("BLOCKED:", err)
                    self.assertIn(label, err)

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

    def test_ready_for_release_blocks_when_latest_head_evidence_is_rejected_after_approve(self) -> None:
        comments = [
            make_evidence_comment(head_sha=SHA_1, verdict="APPROVE_2X"),
            make_evidence_comment(head_sha=SHA_1, verdict="REJECT"),
        ]
        rc, out, err = self.run_main(make_event(head_sha=SHA_1, labels=["ready-for-release"]), comments=comments)
        self.assertEqual(rc, 1)
        self.assertEqual(out, "")
        self.assertIn("BLOCKED:", err)
        self.assertIn("REJECT", err)

    def test_ready_for_release_rejects_duplicate_sessions_wrong_verdict_and_placeholders(self) -> None:
        bad_cases = (
            ("same_worker_and_r1", make_evidence_comment(worker_session=UUID_WORKER, reviewer_1=UUID_WORKER.upper(), reviewer_2=UUID_R2)),
            ("same_r1_and_r2", make_evidence_comment(worker_session=UUID_WORKER, reviewer_1=UUID_R1, reviewer_2=UUID_R1)),
            ("so_mcp_prefix_collision", make_evidence_comment(worker_session=UUID_WORKER, reviewer_1=f"so-mcp:{UUID_R1}", reviewer_2=UUID_R1)),
            ("non_uuid_arbitrary_strings", make_evidence_comment(worker_session="s1", reviewer_1="s2", reviewer_2="s3")),
            ("nil_uuid", make_evidence_comment(reviewer_1="00000000-0000-0000-0000-000000000000")),
            ("so_mcp_nil_uuid", make_evidence_comment(reviewer_1="so-mcp:00000000-0000-0000-0000-000000000000")),
            ("same_reviewer_accounts", make_evidence_comment(extra={"reviewer_1_account": "acct1", "reviewer_2_account": "ACCT1"})),
            ("same_reply_sha256", make_evidence_comment(extra={"reviewer_1_reply_sha256": "a" * 64, "reviewer_2_reply_sha256": "A" * 64})),
            ("wrong_verdict", make_evidence_comment(verdict="APPROVE")),
            ("empty_session", make_evidence_comment(worker_session="")),
            ("whitespace_session", make_evidence_comment(worker_session="   ")),
            ("placeholder_session", make_evidence_comment(reviewer_1="<reviewer-1-session-UUID>")),
            ("placeholder_tbd", make_evidence_comment(worker_session="tbd")),
            ("placeholder_none", make_evidence_comment(reviewer_1="none")),
            ("placeholder_unknown", make_evidence_comment(reviewer_2="unknown")),
            ("placeholder_word", make_evidence_comment(worker_session="placeholder")),
            ("named_placeholder_suffix_opencode", make_evidence_comment(worker_session="opencode-tbd")),
            ("named_placeholder_suffix_gemini", make_evidence_comment(reviewer_1="gemini-unknown")),
            ("named_empty_suffix_opencode", make_evidence_comment(worker_session="opencode-")),
            ("named_empty_suffix_gemini", make_evidence_comment(reviewer_1="gemini-")),
            ("named_illegal_char_space", make_evidence_comment(worker_session="opencode-bad session")),
            ("named_illegal_char_slash", make_evidence_comment(reviewer_1="gemini-subagent/1")),
            ("named_leading_dash_suffix", make_evidence_comment(reviewer_2="gemini--bad")),
            ("named_too_short_worker", make_evidence_comment(worker_session="opencode-1")),
            ("named_too_short_reviewer_1", make_evidence_comment(reviewer_1="gemini-a")),
            ("named_too_short_reviewer_2", make_evidence_comment(reviewer_2="gemini-ab")),
            ("named_too_long_suffix", make_evidence_comment(reviewer_1="gemini-" + ("a" * 65))),
            ("opencode_not_allowed_for_reviewer", make_evidence_comment(reviewer_1="opencode-pr4307-r1")),
            ("invalid_sha", make_evidence_comment(head_sha="not-a-sha")),
            (
                "malformed_json",
                {
                    "body": "<!-- AIMBA_REVIEW_EVIDENCE: {bad json} -->",
                    "author_association": "COLLABORATOR",
                    "user": {"login": "oahcom0831-design"},
                },
            ),
        )
        for name, comment in bad_cases:
            with self.subTest(case=name):
                rc, _, err = self.run_main(
                    make_event(head_sha=SHA_1, labels=["ready-for-release"]),
                    comments=[comment],
                )
                self.assertEqual(rc, 1)
                self.assertIn("BLOCKED:", err)

    def test_ready_for_release_accepts_recognized_session_formats(self) -> None:
        cases = (
            (
                "so_mcp_and_uuids",
                f"so-mcp:{UUID_WORKER}",
                UUID_R1,
                UUID_R2,
            ),
            (
                "gemini_worker_and_coldstart",
                "gemini-worker-pr4294-e87569409cdb",
                "gemini-coldstart-aimba-pr4297-reviewer_1-20261218t133801z",
                "gemini-coldstart-aimba-pr4297-reviewer_2-20261218t133801z",
            ),
            (
                "conv_and_ses_ids",
                "independent-coldstart-track-b-20261218T133801Z",
                "conv_" + ("a" * 32),
                "ses_" + ("B" * 26),
            ),
            (
                "opencode_and_gemini_subagent",
                "opencode-pr4307-worker-1",
                "gemini-subagent-r1",
                "gemini-subagent-r2",
            ),
            (
                "short_valid_suffix_named_sessions",
                "opencode-w01",
                "gemini-r01",
                "independent-coldstart-r02",
            ),
            (
                "max_64_char_suffix_named_sessions",
                "opencode-" + ("w" * 64),
                "gemini-" + ("a" * 64),
                "gemini-" + ("b" * 64),
            ),
        )
        for name, worker, r1, r2 in cases:
            with self.subTest(case=name):
                rc, out, err = self.run_main(
                    make_event(head_sha=SHA_1, labels=["ready-for-release"]),
                    comments=[make_evidence_comment(head_sha=SHA_1, worker_session=worker, reviewer_1=r1, reviewer_2=r2)],
                )
                self.assertEqual(rc, 0, msg=err)
                self.assertIn("PASSED:", out)

    def test_untrusted_comment_authors_are_ignored_and_cannot_approve_or_dos(self) -> None:
        for assoc, login in (
            ("NONE", "random-user"),
            ("CONTRIBUTOR", "external-contrib"),
            ("FIRST_TIME_CONTRIBUTOR", "newcomer"),
            (None, None),
        ):
            with self.subTest(assoc=assoc, login=login):
                forged = make_evidence_comment(head_sha=SHA_1, author_association=assoc, login=login)
                rc, _, err = self.run_main(
                    make_event(head_sha=SHA_1, labels=["ready-for-release"]),
                    comments=[forged],
                )
                self.assertEqual(rc, 1)
                self.assertIn("untrusted comment author", err)

        # Trusted login allowlist (e.g. bot with author_association=NONE) is accepted
        bot_comment = make_evidence_comment(head_sha=SHA_1, author_association="NONE", login="github-actions[bot]")
        rc_bot, out_bot, err_bot = self.run_main(
            make_event(head_sha=SHA_1, labels=["ready-for-release"]),
            comments=[bot_comment],
        )
        self.assertEqual(rc_bot, 0, msg=err_bot)
        self.assertIn("PASSED:", out_bot)

        # Untrusted REJECT/malformed comment after trusted APPROVE_2X must not DoS the PR
        trusted_ok = make_evidence_comment(head_sha=SHA_1, author_association="OWNER", login="oahcom")
        untrusted_reject = make_evidence_comment(
            head_sha=SHA_1, verdict="REJECT", author_association="NONE", login="attacker"
        )
        untrusted_bad = {
            "body": "<!-- AIMBA_REVIEW_EVIDENCE: {not-valid-json} -->",
            "author_association": "NONE",
            "user": {"login": "attacker"},
        }
        rc_dos, out_dos, err_dos = self.run_main(
            make_event(head_sha=SHA_1, labels=["ready-for-release"]),
            comments=[trusted_ok, untrusted_reject, untrusted_bad],
        )
        self.assertEqual(rc_dos, 0, msg=err_dos)
        self.assertIn("PASSED:", out_dos)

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
            comments=[{"body": forged_body, "author_association": "COLLABORATOR", "user": {"login": "oahcom0831-design"}}],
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

    def test_pr_gate_workflow_wires_preflight_and_blocking_base_guard(self) -> None:
        pr_gate = (Path(__file__).resolve().parents[2] / ".github" / "workflows" / "pr-gate.yml").read_text(
            encoding="utf-8"
        )
        parsed = yaml.safe_load(pr_gate)
        self.assertIsInstance(parsed, dict)
        on_block = parsed.get("on", parsed.get(True, {}))
        self.assertEqual(
            on_block["pull_request"]["branches"],
            ["main", "release/**", "hotfix/**"],
        )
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
        self.assertIn("startsWith(github.base_ref, 'hotfix/')", base_guard_step["if"])
        self.assertIn("github.base_ref == 'main'", base_guard_step["if"])
        self.assertNotIn("allow-main-base", base_guard_step["if"])
        expected_continue_on_error = (
            "${{ !(startsWith(github.base_ref, 'release/') || "
            "startsWith(github.base_ref, 'hotfix/') || "
            "github.base_ref == 'main') }}"
        )
        self.assertEqual(
            base_guard_step["continue-on-error"],
            expected_continue_on_error,
        )
        base_guard_run = base_guard_step["run"]
        self.assertNotIn("allow-main-base", base_guard_run)
        self.assertIn('if [ "${{ steps.checkout_base.outcome }}" != "success" ]; then', base_guard_run)
        self.assertIn("python3 _trusted_base/scripts/ci/check_pr_base_release_guard.py", base_guard_run)
        self.assertNotIn("python3 scripts/ci/check_pr_base_release_guard.py", base_guard_run)
        agg_run = agg_step["run"]
        self.assertIn("aggregator=_trusted_base/scripts/ci/aggregate_test_reachability_verdict.sh", agg_run)
        self.assertIn("aggregator=scripts/ci/aggregate_test_reachability_verdict.sh", agg_run)
        self.assertIn('if [ ! -f "$aggregator" ]; then', agg_run)
        self.assertIn('bash "$aggregator"', agg_run)
        self.assertEqual(agg_step["env"]["OUT_PR_BASE_RELEASE_GUARD"], "${{ steps.pr_base_release_guard.outcome }}")
        verdict_script = (
            Path(__file__).resolve().parents[2] / "scripts" / "ci" / "aggregate_test_reachability_verdict.sh"
        ).read_text(encoding="utf-8")
        self.assertNotIn('[ "$label" = "PR Base Release Guard" ]', verdict_script)
        self.assertIn('advisory_pairs+=("PR Base Release Guard=${OUT_PR_BASE_RELEASE_GUARD:-}")', verdict_script)

        # Stage 2 hard-gate contract: run Release Boarding Preflight strictly from _trusted_base
        # after checkout_base for all non-draft PRs (blocking labels apply cross-branch), with no PR HEAD fallback.
        self.assertEqual(len(preflight_steps), 1)
        preflight_step = preflight_steps[0]
        preflight_idx = next(i for i, s in enumerate(steps) if s.get("id") == "release_boarding_preflight")
        self.assertGreater(preflight_idx, checkout_base_idx)
        self.assertNotIn("continue-on-error", preflight_step)
        self.assertIn("github.event_name == 'pull_request'", preflight_step["if"])
        self.assertNotIn("startsWith(github.base_ref, 'release/')", preflight_step["if"])
        self.assertIn("!github.event.pull_request.draft", preflight_step["if"])
        self.assertNotIn("fast_pass", preflight_step["if"])
        preflight_run = preflight_step["run"]
        self.assertIn('if [ "${{ steps.checkout_base.outcome }}" != "success" ]; then', preflight_run)
        self.assertIn("python3 _trusted_base/scripts/ci/check_release_boarding_preflight.py", preflight_run)
        self.assertIn("AIMBA_OWNER_GATE_TRUSTED_LOGINS", preflight_step.get("env", {}))
        self.assertIn("PR_HEAD_REF", preflight_step.get("env", {}))
        self.assertIn("PR_HEAD_REPO", preflight_step.get("env", {}))
        self.assertIn('^release/[0-9]{4}-[0-9]{2}-[0-9]{2}$', preflight_run)
        self.assertIn("Skipped (bootstrap):", preflight_run)
        self.assertNotIn("allow-main-base", preflight_run)
        self.assertNotIn("continue-on-error", preflight_tests_step)
        preflight_tests_run = preflight_tests_step["run"]
        self.assertIn("scripts/ci/test_release_diff_fingerprint.py", preflight_tests_run)
        self.assertIn("scripts/ci/test_check_release_boarding_preflight.py", preflight_tests_run)
        self.assertNotIn("python3 scripts/ci/check_release_boarding_preflight.py", pr_gate)
        self.assertNotIn("Bootstrap mode: scripts/ci/check_release_boarding_preflight.py", pr_gate)

        self.assertIn(f"continue-on-error: {expected_continue_on_error}", pr_gate)
        self.assertEqual(agg_step["env"]["OUT_RELEASE_BOARDING_PREFLIGHT_TESTS"], "${{ steps.release_boarding_preflight_tests.outcome }}")
        self.assertEqual(agg_step["env"]["OUT_RELEASE_BOARDING_PREFLIGHT"], "${{ steps.release_boarding_preflight.outcome }}")
        self.assertIn("release_boarding_preflight_tests=${OUT_RELEASE_BOARDING_PREFLIGHT_TESTS:-}", verdict_script)
        self.assertIn("release_boarding_preflight=${OUT_RELEASE_BOARDING_PREFLIGHT:-}", verdict_script)

    def test_pure_sync_does_not_inherit_ancestor_approve_after_reject(self) -> None:
        approve_sha1 = make_evidence_comment(head_sha=SHA_1, verdict="APPROVE_2X")
        reject_sha1 = make_evidence_comment(head_sha=SHA_1, verdict="REJECT")
        with mock.patch.object(preflight, "is_git_ancestor", return_value=True), mock.patch.object(
            preflight, "compute_pr_diff_fingerprint", return_value="f" * 64
        ), mock.patch.object(preflight, "pr_diff_fingerprint_matches", return_value=True):
            rc, _, err = self.run_main(
                make_event(head_sha=SHA_2, labels=["ready-for-release"]),
                comments=[approve_sha1, reject_sha1],
            )
        self.assertEqual(rc, 1)
        self.assertIn("ancestor HEAD", err)
        self.assertIn(SHA_1[:12], err)

    def test_pure_sync_does_not_inherit_earlier_approve_after_later_ancestor_reject(self) -> None:
        approve_sha1 = make_evidence_comment(head_sha=SHA_1, verdict="APPROVE_2X")
        sha_mid = "3" * 40
        reject_mid = make_evidence_comment(head_sha=sha_mid, verdict="REJECT")
        with mock.patch.object(preflight, "is_git_ancestor", return_value=True), mock.patch.object(
            preflight, "compute_pr_diff_fingerprint", return_value="f" * 64
        ), mock.patch.object(preflight, "pr_diff_fingerprint_matches", return_value=True):
            rc, _, err = self.run_main(
                make_event(head_sha=SHA_2, labels=["ready-for-release"]),
                comments=[approve_sha1, reject_mid],
            )
        self.assertEqual(rc, 1)
        self.assertIn("ancestor HEAD", err)
        self.assertIn(sha_mid[:12], err)


    def test_current_head_approve_blocked_by_later_ancestor_reject_or_malformed_evidence(self) -> None:
        approve_sha2 = make_evidence_comment(head_sha=SHA_2, verdict="APPROVE_2X")
        reject_sha1 = make_evidence_comment(head_sha=SHA_1, verdict="REJECT")
        with mock.patch.object(preflight, "is_git_ancestor", return_value=True):
            rc, _, err = self.run_main(
                make_event(head_sha=SHA_2, labels=["ready-for-release"]),
                comments=[approve_sha2, reject_sha1],
            )
        self.assertEqual(rc, 1)
        self.assertIn("BLOCKED:", err)

        malformed = {
            "body": "<!-- AIMBA_REVIEW_EVIDENCE: {not-valid-json} -->",
            "author_association": "COLLABORATOR",
            "user": {"login": "oahcom0831-design"},
        }
        rc_m, _, err_m = self.run_main(
            make_event(head_sha=SHA_2, labels=["ready-for-release"]),
            comments=[approve_sha2, malformed],
        )
        self.assertEqual(rc_m, 1)
        self.assertIn("BLOCKED:", err_m)

    def test_pure_sync_does_not_inherit_ancestor_approve_after_malformed_evidence(self) -> None:
        approve_sha1 = make_evidence_comment(head_sha=SHA_1, verdict="APPROVE_2X")
        malformed = {
            "body": "<!-- AIMBA_REVIEW_EVIDENCE: {not-valid-json} -->",
            "author_association": "COLLABORATOR",
            "user": {"login": "oahcom0831-design"},
        }
        with mock.patch.object(preflight, "is_git_ancestor", return_value=True), mock.patch.object(
            preflight, "compute_pr_diff_fingerprint", return_value="f" * 64
        ), mock.patch.object(preflight, "pr_diff_fingerprint_matches", return_value=True):
            rc, _, err = self.run_main(
                make_event(head_sha=SHA_2, labels=["ready-for-release"]),
                comments=[approve_sha1, malformed],
            )
        self.assertEqual(rc, 1)
        self.assertIn("BLOCKED:", err)

    def test_verdict_aggregator_hard_gates_all_main_base_prs(self) -> None:
        script_path = (
            Path(__file__).resolve().parents[2]
            / "scripts"
            / "ci"
            / "aggregate_test_reachability_verdict.sh"
        )
        base_env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "GITHUB_EVENT_NAME": "pull_request",
            "FAST_PASS": "false",
            "PR_BASE_REF": "main",
            "PR_IS_DRAFT": "false",
            "OUT_CHECKOUT_HEAD": "success",
            "OUT_CHECKOUT_BASE": "success",
            "OUT_PYTHON_DEPS": "success",
            "OUT_TEST_REACHABILITY": "success",
            "OUT_CLEAN_MERGE_BASE_TESTS": "success",
            "OUT_REQUIRED_CONTEXT_EXECUTION_TESTS": "success",
            "OUT_FAST_TRACK_WORKFLOW_TESTS": "success",
            "OUT_RELEASE_BOARDING_PREFLIGHT_TESTS": "success",
            "OUT_RELEASE_BOARDING_PREFLIGHT": "success",
            "OUT_RELEASE_PR_OWNER_GATE_TESTS": "success",
            "OUT_RELEASE_PR_OWNER_GATE": "skipped",
            "OUT_ISSUE_CLOSURE_UNIT_TESTS": "success",
            "OUT_PR_ISSUE_LINKAGE_UNIT_TESTS": "success",
            "OUT_PR_ISSUE_LINKAGE": "success",
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            summary_fail = Path(tmpdir) / "summary_fail.md"
            env_fail = {
                **base_env,
                "GITHUB_STEP_SUMMARY": str(summary_fail),
                "PR_HEAD_REF": "chore/reconcile-foo",
                "OUT_PR_BASE_RELEASE_GUARD": "failure",
            }
            proc_fail = subprocess.run(
                ["bash", str(script_path)],
                env=env_fail,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_fail.returncode, 1, proc_fail.stdout + proc_fail.stderr)
            self.assertIn("PR Base Release Guard (failure)", proc_fail.stdout + proc_fail.stderr)

            summary_pass = Path(tmpdir) / "summary_pass.md"
            env_pass = {
                **base_env,
                "GITHUB_STEP_SUMMARY": str(summary_pass),
                "PR_HEAD_REF": "release/2026-12-24",
                "OUT_PR_BASE_RELEASE_GUARD": "success",
            }
            proc_pass = subprocess.run(
                ["bash", str(script_path)],
                env=env_pass,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_pass.returncode, 0, proc_pass.stdout + proc_pass.stderr)

if __name__ == "__main__":
    unittest.main(verbosity=2)
