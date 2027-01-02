#!/usr/bin/env python3
"""Unit tests for scripts/ci/check_release_pr_owner_gate.py."""

from __future__ import annotations

import io
import json
import os
import base64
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
import check_release_pr_owner_gate as gate
import release_diff_fingerprint as fp_mod

SHA_1 = "1" * 40
SHA_2 = "2" * 40
SHA_3 = "3" * 40
SHA_MIXED = "aAbBcCdDeEfF0123456789aAbBcCdDeEfF012345"
import trusted_main_sync
from _owner_gate_test_helpers import _commit_file, _git, _init_git_repo

REPO = "oahcom/AiMemoryBrainArchitecture"


def make_event(
    *,
    number: int = 4200,
    base_ref: str = "release/2026-12-13",
    base_sha: str | None = None,
    head_ref: str = "feat/demo",
    head_sha: str = SHA_1,
    base_repo: str = REPO,
    head_repo: str = REPO,
    author: str = "contributor-user",
    draft: bool = False,
) -> dict:
    base_obj: dict = {"ref": base_ref, "repo": {"full_name": base_repo}}
    if base_sha is not None:
        base_obj["sha"] = base_sha
    return {
        "pull_request": {
            "number": number,
            "draft": draft,
            "user": {"login": author},
            "base": base_obj,
            "head": {"ref": head_ref, "sha": head_sha, "repo": {"full_name": head_repo}},
        }
    }


def make_comment(body: str, *, assoc: str = "OWNER", login: str = "oahcom") -> dict:
    return {"body": body, "author_association": assoc, "user": {"login": login}}


def receipt_marker(run: int, head: str, status: str, *, fp: str | None = None, fp_before_status: bool = False) -> str:
    if fp is None:
        return f"<!-- aimba-owner-gate: run={run}/2 head={head} status={status} -->"
    if fp_before_status:
        return f"<!-- aimba-owner-gate: run={run}/2 head={head} fp={fp} status={status} -->"
    return f"<!-- aimba-owner-gate: run={run}/2 head={head} status={status} fp={fp} -->"


def make_commit(author: str | None = "oahcom", committer: str | None = "web-flow") -> dict:
    return {"author": {"login": author} if author is not None else None, "committer": {"login": committer} if committer is not None else None}


class FakeResponse:
    def __init__(self, payload: object, *, headers: dict[str, str] | None = None, status: int = 200) -> None:
        self._raw = json.dumps(payload).encode("utf-8")
        self.headers = headers or {}
        self.status = status

    def read(self) -> bytes: return self._raw
    def __enter__(self) -> FakeResponse: return self
    def __exit__(self, exc_type, exc, tb) -> bool: return False


class ReleasePrOwnerGateTests(unittest.TestCase):
    def run_main(
        self,
        event: dict | None,
        comments: list[dict] | None = None,
        *,
        commits: list[dict] | None = None,
        commits_overflow: bool = False,
        commits_side_effect: Exception | None = None,
        token: str = "test-token",
        fetch_side_effect: Exception | None = None,
        extra_env: dict[str, str] | None = None,
        argv: list[str] | None = None,
    ) -> tuple[int, str, str]:
        with tempfile.TemporaryDirectory() as tmp:
            env = {
                "GITHUB_TOKEN": token,
                "GITHUB_API_URL": "https://api.github.test",
                "GITHUB_REPOSITORY": REPO,
                gate.TRUSTED_LOGINS_ENV: "",
                gate.SIGNING_PUBKEY_ENV: "",
                gate.REQUIRE_SIG_ENV: "",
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
                    comments_patcher = mock.patch.object(gate, "fetch_pr_comments", side_effect=fetch_side_effect)
                elif comments is not None:
                    comments_patcher = mock.patch.object(gate, "fetch_pr_comments", return_value=comments)
                else:
                    comments_patcher = mock.patch.object(
                        gate, "fetch_pr_comments", side_effect=AssertionError("API must not be called")
                    )
                if not hasattr(gate, "fetch_pr_commits"):
                    commits_patcher = mock.MagicMock()
                elif commits_side_effect is not None:
                    commits_patcher = mock.patch.object(gate, "fetch_pr_commits", side_effect=commits_side_effect)
                elif commits_overflow:
                    commits_patcher = mock.patch.object(gate, "fetch_pr_commits", return_value=None)
                elif commits is not None:
                    commits_patcher = mock.patch.object(gate, "fetch_pr_commits", return_value=commits)
                else:
                    commits_patcher = mock.patch.object(
                        gate, "fetch_pr_commits", side_effect=AssertionError("commits API must not be called")
                    )
                with comments_patcher, commits_patcher, redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = gate.main([] if argv is None else argv)
            return rc, out_buf.getvalue(), err_buf.getvalue()

    def _build_clean_sync_merge_repo(self, repo: Path) -> tuple[str, str, str]:
        _init_git_repo(repo, base_branch="main")
        root_sha = _commit_file(repo, "README.md", "root\n", "root")
        _git(repo, "checkout", "-b", "release/2026-12-13")
        rel_sha = _commit_file(repo, "rel.txt", "r\n", "release")
        _git(repo, "checkout", "-b", "main-tip", root_sha)
        main_sha = _commit_file(repo, "main.txt", "m\n", "main")
        _git(repo, "update-ref", "refs/remotes/origin/main", main_sha)
        _git(repo, "checkout", "-b", "sync/main-to-release-2026-12-13", rel_sha)
        _git(repo, "merge", "--no-ff", "-m", "sync main into release", main_sha)
        merge_sha = _git(repo, "rev-parse", "HEAD")
        return rel_sha, main_sha, merge_sha

    def _assert_sync_denied(self, repo: Path, rel_sha: str, head_sha: str, *, fetcher, expected_code: str) -> tuple[dict, trusted_main_sync.TrustedMainSyncDecision]:
        raw = make_event(base_ref="release/2026-12-13", head_ref="sync/main-to-release-2026-12-13", author="oahcom", head_sha=head_sha)
        raw["pull_request"]["base"]["sha"] = rel_sha
        ev_file = repo / "ev.json"
        ev_file.write_text(json.dumps(raw), encoding="utf-8")
        parsed = gate.parse_event(str(ev_file))
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            raw, event_name="pull_request", repository=REPO, repo_root=str(repo), trusted_logins=gate.DEFAULT_TRUSTED_LOGINS, commit_fetcher=fetcher
        )
        self.assertFalse(dec.exempt)
        self.assertEqual(dec.proof_code, expected_code)
        self.assertIsNone(gate.check_skip(parsed, gate.DEFAULT_TRUSTED_LOGINS, repo_root=repo, commit_fetcher=fetcher))
        return raw, dec

    def test_skip_non_release_bases_without_api(self) -> None:
        for base in ("main", "hotfix/2026-12-13", "develop"):
            with self.subTest(base=base):
                rc, out, err = self.run_main(make_event(base_ref=base))
                self.assertEqual(rc, 0)
                self.assertIn("Skipped:", out)
                self.assertEqual(err, "")

    def test_skip_draft_pr_without_api(self) -> None:
        rc, out, err = self.run_main(make_event(draft=True))
        self.assertEqual(rc, 0)
        self.assertIn("draft", out)
        self.assertEqual(err, "")

    def test_skip_trusted_same_repo_valid_sync_branch_requires_all_trusted_commits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_git_repo(repo)
            root_sha = _commit_file(repo, "README.md", "root\n", "root")
            _git(repo, "checkout", "-b", "release/2026-12-13")
            rel_sha = _commit_file(repo, "rel.txt", "r\n", "release")
            _git(repo, "checkout", "-b", "main-sync-base", root_sha)
            main_sha = _commit_file(repo, "main.txt", "m\n", "main")
            _git(repo, "update-ref", "refs/remotes/origin/main", main_sha)
            for author in ("oahcom", "aimba-release-train", "github-actions[bot]"):
                with self.subTest(author=author):
                    ev = make_event(base_ref="release/2026-12-13", head_ref="sync/main-to-release-2026-12-13", author=author, head_sha=main_sha)
                    ev["pull_request"]["base"]["sha"] = rel_sha
                    rc, out, err = self.run_main(ev, extra_env={"AIMBA_GIT_REPO_ROOT": str(repo)})
                    self.assertEqual(rc, 0, err)
                    self.assertIn("trusted same-repo sync PR", out)
                    self.assertEqual(err, "")
            # Smuggling gate-wiring.txt must NOT be exempted even with trusted author.
            _git(repo, "checkout", "-b", "sync/main-to-release-2026-12-13", main_sha)
            extra_sha = _commit_file(repo, "scripts/ci/baselines/gate-wiring.txt", "smuggled\n", "extra")
            ev_bad = make_event(base_ref="release/2026-12-13", head_ref="sync/main-to-release-2026-12-13", author="oahcom", head_sha=extra_sha)
            ev_bad["pull_request"]["base"]["sha"] = rel_sha
            rc_bad, _, err_bad = self.run_main(ev_bad, comments=[], extra_env={"AIMBA_GIT_REPO_ROOT": str(repo)})
            self.assertEqual(rc_bad, 1)
            self.assertIn("0/2", err_bad)

    def test_trusted_sync_pr_with_untrusted_commit_author_is_not_exempt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            rel_sha, _main_sha, merge_sha = self._build_clean_sync_merge_repo(repo)
            raw = make_event(base_ref="release/2026-12-13", head_ref="sync/main-to-release-2026-12-13", author="oahcom", head_sha=merge_sha)
            raw["pull_request"]["base"]["sha"] = rel_sha
            ev_file = repo / "ev.json"
            ev_file.write_text(json.dumps(raw), encoding="utf-8")
            ok_skip = gate.check_skip(gate.parse_event(str(ev_file)), gate.DEFAULT_TRUSTED_LOGINS, repo_root=repo, commit_fetcher=lambda _sha: make_commit("oahcom", "web-flow"))
            self.assertIsNotNone(ok_skip)
            assert ok_skip is not None
            self.assertEqual(ok_skip[0], 0)
            self.assertIn("EXEMPT_CLEAN_MAIN_MERGE", ok_skip[1])
            raw, dec = self._assert_sync_denied(repo, rel_sha, merge_sha, fetcher=lambda _sha: make_commit("regular-collaborator", "web-flow"), expected_code="DENY_UNTRUSTED_COMMIT_IDENTITY")
            self.assertIn("regular-collaborator", dec.reason)
            with mock.patch.object(trusted_main_sync, "_fetch_github_commit", return_value=make_commit("regular-collaborator", "web-flow")):
                rc, _, err = self.run_main(raw, comments=[], extra_env={"AIMBA_GIT_REPO_ROOT": str(repo)})
            self.assertEqual(rc, 1)
            self.assertIn("0/2", err)

    def test_trusted_sync_pr_rejects_missing_author_untrusted_committer_and_overflow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            rel_sha, _main_sha, merge_sha = self._build_clean_sync_merge_repo(repo)
            for label, payload in (
                ("missing_author", make_commit(author=None, committer="web-flow")),
                ("untrusted_committer", make_commit(author="oahcom", committer="regular-collaborator")),
                ("missing_committer", make_commit(author="oahcom", committer=None)),
            ):
                with self.subTest(case=label):
                    self._assert_sync_denied(repo, rel_sha, merge_sha, fetcher=lambda _sha, p=payload: p, expected_code="DENY_UNTRUSTED_COMMIT_IDENTITY")

            raw, _ = self._assert_sync_denied(repo, rel_sha, merge_sha, fetcher=lambda _sha: (_ for _ in ()).throw(urllib.error.URLError("network down")), expected_code="DENY_COMMIT_API_ERROR")
            with mock.patch.object(trusted_main_sync, "_fetch_github_commit", side_effect=urllib.error.URLError("network down")):
                rc_api, _, err_api = self.run_main(raw, comments=[], extra_env={"AIMBA_GIT_REPO_ROOT": str(repo)})
            self.assertEqual(rc_api, 1)
            self.assertIn("0/2", err_api)

            for idx in range(trusted_main_sync.MAX_NON_MAIN_COMMITS):
                _git(repo, "commit", "--allow-empty", "-m", f"extra empty {idx}")
            overflow_sha = _git(repo, "rev-parse", "HEAD")
            no_call = lambda _sha: (_ for _ in ()).throw(AssertionError("commit_fetcher must not be called on overflow"))
            raw_ov, _ = self._assert_sync_denied(repo, rel_sha, overflow_sha, fetcher=no_call, expected_code="DENY_TOO_MANY_NON_MAIN_COMMITS")
            rc_ov, _, err_ov = self.run_main(raw_ov, comments=[], extra_env={"AIMBA_GIT_REPO_ROOT": str(repo)})
            self.assertEqual(rc_ov, 1)
            self.assertIn("0/2", err_ov)

    def test_untrusted_author_sync_branch_is_not_exempt(self) -> None:
        rc, _, err = self.run_main(
            make_event(head_ref="sync/main-to-release-2026-12-13", author="regular-collaborator"),
            comments=[],
        )
        self.assertEqual(rc, 1)
        self.assertIn("0/2", err)

    def test_invalid_date_or_fork_sync_branch_is_not_exempt(self) -> None:
        cases = (
            make_event(head_ref="sync/main-to-release-2026-02-30", author="oahcom"),
            make_event(head_ref="sync/main-to-release-2026-12-13-extra", author="oahcom"),
            make_event(
                head_ref="sync/main-to-release-2026-12-13",
                author="oahcom",
                head_repo="attacker/AiMemoryBrainArchitecture",
            ),
        )
        for ev in cases:
            with self.subTest(head_ref=ev["pull_request"]["head"]["ref"]):
                rc, _, err = self.run_main(ev, comments=[])
                self.assertEqual(rc, 1)
                self.assertIn("0/2", err)

    def test_zero_receipts_blocks(self) -> None:
        rc, _, err = self.run_main(make_event(), comments=[])
        self.assertEqual(rc, 1)
        self.assertIn("0/2", err)

    def test_passed_receipt_matching_head_allows(self) -> None:
        comments = [make_comment(f"LGTM\n{receipt_marker(1, SHA_1, 'passed')}", login="oahcom")]
        rc, out, err = self.run_main(make_event(head_sha=SHA_1), comments=comments)
        self.assertEqual(rc, 0)
        self.assertIn("PASSED:", out)
        self.assertEqual(err, "")

    def test_passed_receipt_stale_head_without_matching_fp_blocks(self) -> None:
        comments = [make_comment(f"LGTM\n{receipt_marker(1, SHA_1, 'passed')}", login="oahcom")]
        rc, out, err = self.run_main(make_event(head_sha=SHA_2), comments=comments)
        self.assertEqual(rc, 1)
        self.assertEqual(out, "")
        self.assertIn("stale", err)
        self.assertIn(SHA_1[:12], err)
        self.assertIn(SHA_2[:12], err)

    def test_passed_receipt_stale_head_with_matching_fp_allows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_git_repo(repo)
            base_1 = _commit_file(repo, "base.txt", "v1\n", "base init")
            _git(repo, "checkout", "-b", "feat/demo")
            feat_1 = _commit_file(repo, "app.py", "VALUE = 1\n", "add app")
            fp_hex = fp_mod.compute_pr_diff_fingerprint(repo, base_1, feat_1)
            self.assertIsNotNone(fp_hex)
            assert fp_hex is not None

            # Pure update-branch merge from advanced base
            _git(repo, "checkout", "release/2026-12-14")
            base_2 = _commit_file(repo, "release_notes.txt", "updated\n", "advance base")
            _git(repo, "checkout", "feat/demo")
            _git(repo, "merge", "--no-ff", "release/2026-12-14", "-m", "Update branch")
            feat_merged = _git(repo, "rev-parse", "HEAD")

            for fp_before in (False, True):
                with self.subTest(fp_before=fp_before):
                    comments = [
                        make_comment(
                            receipt_marker(1, feat_1, "passed", fp=fp_hex.upper(), fp_before_status=fp_before),
                            login="oahcom",
                        )
                    ]
                    # Works without AIMBA_OWNER_GATE_DIFF_FP by live Git calculation
                    rc, out, err = self.run_main(
                        make_event(base_ref="release/2026-12-14", base_sha=base_2, head_sha=feat_merged),
                        comments=comments,
                        extra_env={
                            gate.GIT_REPO_ROOT_ENV: str(repo),
                            gate.BASE_REF_ENV: base_2,
                            gate.DIFF_FP_ENV: "",
                        },
                    )
                    self.assertEqual(rc, 0)
                    self.assertIn("matching diff fingerprint", out)
                    self.assertEqual(err, "")

    def test_real_git_substantive_push_and_non_ancestor_replay_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_git_repo(repo)
            base_1 = _commit_file(repo, "base.txt", "v1\n", "base init")
            _git(repo, "checkout", "-b", "feat/demo")
            feat_1 = _commit_file(repo, "app.py", "VALUE = 1\n", "add app")
            fp_1 = fp_mod.compute_pr_diff_fingerprint(repo, base_1, feat_1)
            assert fp_1 is not None
            comments = [make_comment(receipt_marker(1, feat_1, "passed", fp=fp_1), login="oahcom")]

            # Case 1: Substantive code change on descendant -> blocked
            feat_2 = _commit_file(repo, "app.py", "VALUE = 2\n", "substantive change")
            rc_change, _, err_change = self.run_main(
                make_event(base_ref="release/2026-12-14", base_sha=base_1, head_sha=feat_2),
                comments=comments,
                extra_env={gate.GIT_REPO_ROOT_ENV: str(repo), gate.BASE_REF_ENV: base_1, gate.DIFF_FP_ENV: ""},
            )
            self.assertEqual(rc_change, 1)
            self.assertIn("stale", err_change)

            # Case 2: Non-ancestor force-push replay with identical diff -> blocked even if DIFF_FP_ENV matches
            _git(repo, "checkout", "-b", "feat/replay", base_1)
            replay_sha = _commit_file(repo, "app.py", "VALUE = 1\n", "force-push replay")
            rc_replay, _, err_replay = self.run_main(
                make_event(base_ref="release/2026-12-14", base_sha=base_1, head_sha=replay_sha),
                comments=comments,
                extra_env={
                    gate.GIT_REPO_ROOT_ENV: str(repo),
                    gate.BASE_REF_ENV: base_1,
                    gate.DIFF_FP_ENV: fp_1,
                },
            )
            self.assertEqual(rc_replay, 1)
            self.assertIn("not a verified Git ancestor", err_replay)

    def test_passed_receipt_stale_head_with_mismatched_fp_blocks(self) -> None:
        fp_a = "deadbeef1234567890abcdef12345678"
        fp_b = "cafebabe5678901234567890abcdef12"
        comments = [make_comment(receipt_marker(1, SHA_1, "passed", fp=fp_a), login="oahcom")]
        rc, _, err = self.run_main(
            make_event(head_sha=SHA_2),
            comments=comments,
            extra_env={gate.DIFF_FP_ENV: fp_b},
        )
        self.assertEqual(rc, 1)
        self.assertIn("stale", err)
        self.assertIn(fp_a[:12], err)

    def test_evaluate_receipts_accepts_diff_fingerprint_argument_and_event_field(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_git_repo(repo)
            base_1 = _commit_file(repo, "base.txt", "v1\n", "base init")
            _git(repo, "checkout", "-b", "feat/demo")
            feat_1 = _commit_file(repo, "app.py", "x = 1\n", "feat 1")
            _git(repo, "commit", "--allow-empty", "-m", "descendant commit")
            feat_2 = _git(repo, "rev-parse", "HEAD")

            receipt = gate.OwnerReceipt(1, feat_1, "passed", fp="abcdef0123456789")
            event = {
                "number": 4200,
                "base_ref": "release/2026-12-14",
                "base_sha": base_1,
                "head_sha": feat_2,
            }
            rc_arg, msg_arg = gate.evaluate_receipts(
                event, [receipt], diff_fingerprint="ABCDEF0123456789", repo_root=repo, base_ref=base_1
            )
            self.assertEqual(rc_arg, 0)
            self.assertIn("matching diff fingerprint", msg_arg)

            event_with_fp = {**event, "diff_fingerprint": "abcdef0123456789"}
            rc_ev, msg_ev = gate.evaluate_receipts(event_with_fp, [receipt], repo_root=repo, base_ref=base_1)
            self.assertEqual(rc_ev, 0)
            self.assertIn("matching diff fingerprint", msg_ev)

            # Without repo_root, ancestry cannot be verified -> fails closed
            rc_no_repo, msg_no_repo = gate.evaluate_receipts(event_with_fp, [receipt])
            self.assertEqual(rc_no_repo, 1)
            self.assertIn("not a verified Git ancestor", msg_no_repo)

            # Short/invalid fp rejected
            self.assertIsNone(gate.FP_RE.fullmatch("deadbeef1234"))
            self.assertIsNone(gate.FP_RE.fullmatch("a" * 65))
            self.assertIsNotNone(gate.FP_RE.fullmatch("a" * 16))
            self.assertIsNotNone(gate.FP_RE.fullmatch("a" * 64))

    def test_duplicate_fp_in_receipt_line_is_ignored(self) -> None:
        bad_line = f"<!-- aimba-owner-gate: run=1/2 head={SHA_1} fp={'a' * 16} status=passed fp={'a' * 16} -->"
        receipts = gate.extract_trusted_receipts([make_comment(bad_line, login="oahcom")])
        self.assertEqual(receipts, [])
        short_fp_line = f"<!-- aimba-owner-gate: run=1/2 head={SHA_1} status=passed fp=deadbeef1234 -->"
        self.assertEqual(gate.extract_trusted_receipts([make_comment(short_fp_line, login="oahcom")]), [])

    def test_explicit_owner_reject_receipt_status_blocks_even_after_passed(self) -> None:
        for status in ("rejected", "owner_reject", "owner_rejected"):
            with self.subTest(status=status):
                comments = [
                    make_comment(receipt_marker(1, SHA_1, "passed"), login="oahcom"),
                    make_comment(receipt_marker(2, SHA_1, status), login="oahcom"),
                ]
                rc, out, err = self.run_main(make_event(head_sha=SHA_1), comments=comments)
                self.assertEqual(rc, 1)
                self.assertEqual(out, "")
                self.assertIn("BLOCKED:", err)
                self.assertIn(status, err)

    def test_auto_bypassed_receipt_allows(self) -> None:
        comments = [make_comment(receipt_marker(2, SHA_2, "auto_bypassed"), login="aimba-release-train")]
        rc, out, _ = self.run_main(make_event(head_sha=SHA_2), comments=comments)
        self.assertEqual(rc, 0)
        self.assertIn("status=auto_bypassed", out)

        rc_stale, _, err_stale = self.run_main(make_event(head_sha=SHA_3), comments=comments)
        self.assertEqual(rc_stale, 1)
        self.assertIn("stale HEAD", err_stale)

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def _event(
        self,
        *,
        number: int = 4445,
        head_sha: str = SHA_1,
        base_ref: str = "release/2027-01-02",
        draft: bool = False,
    ) -> dict:
        return {
            "pull_request": {
                "number": number,
                "draft": draft,
                "user": {"login": "contributor-user"},
                "base": {
                    "ref": base_ref,
                    "sha": "b" * 40,
                    "repo": {"full_name": REPO},
                },
                "head": {
                    "ref": "feat/shared-gate-test",
                    "sha": head_sha,
                    "repo": {"full_name": REPO},
                },
            }
        }

    def _run(
        self,
        event: dict,
        comments: list[dict],
        *,
        extra_env: dict[str, str] | None = None,
        argv: list[str] | None = None,
        drop_signature_env: bool = False,
        step_summary: Path | None = None,
    ) -> tuple[int, str, str]:
        event_path = self.tmp / "event.json"
        event_path.write_text(json.dumps(event), encoding="utf-8")
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "GITHUB_TOKEN": "test-token",
            "GITHUB_API_URL": "https://api.github.test",
            "GITHUB_REPOSITORY": REPO,
            "GITHUB_EVENT_PATH": str(event_path),
            "AIMBA_OWNER_GATE_TRUSTED_LOGINS": "",
            "AIMBA_OWNER_GATE_TRIGGER_URL": "",
            gate.SIGNING_PUBKEY_ENV: "",
            gate.REQUIRE_SIG_ENV: "",
        }
        if extra_env:
            env.update(extra_env)
        if drop_signature_env:
            env.pop(gate.SIGNING_PUBKEY_ENV, None)
            env.pop(gate.REQUIRE_SIG_ENV, None)
        if step_summary is not None:
            env["GITHUB_STEP_SUMMARY"] = str(step_summary)
        out_buf, err_buf = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(
            gate, "fetch_pr_comments", return_value=comments
        ), redirect_stdout(out_buf), redirect_stderr(err_buf):
            rc = gate._enforced_main(argv if argv is not None else [])
        return rc, out_buf.getvalue(), err_buf.getvalue()

    def _keypair(self, label: str) -> tuple[str, str, Path]:
        import subprocess

        priv = self.tmp / f"{label}.key"
        pub = self.tmp / f"{label}.pub"
        subprocess.run(
            ["openssl", "genpkey", "-algorithm", "ED25519", "-out", str(priv)],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["openssl", "pkey", "-in", str(priv), "-pubout", "-out", str(pub)],
            check=True,
            capture_output=True,
        )
        pub_text = pub.read_text(encoding="utf-8")
        import base64

        pub_b64 = base64.b64encode(pub_text.encode("utf-8")).decode("ascii")
        return pub_text, pub_b64, priv

    def _signed_comment(
        self, label: str, number: int, head_sha: str
    ) -> tuple[list[dict], str, str, str, Path]:
        import subprocess

        pub_text, pub_b64, priv = self._keypair(label)
        payload = gate.canonical_receipt_payload(
            {"repo": REPO, "number": number},
            gate.SignedReceipt(1, head_sha, "passed"),
        )
        msg_file = self.tmp / f"{label}.msg"
        sig_file = self.tmp / f"{label}.sig"
        msg_file.write_bytes(payload)
        subprocess.run(
            [
                "openssl", "pkeyutl", "-sign", "-inkey", str(priv),
                "-rawin", "-in", str(msg_file), "-out", str(sig_file),
            ],
            check=True,
            capture_output=True,
        )
        sig_hex = sig_file.read_bytes().hex()
        line = f"<!-- aimba-owner-gate: run=1/2 head={head_sha} status=passed sig={sig_hex} -->"
        return [{"body": line, "user": {"login": "oahcom"}}], sig_hex, pub_text, pub_b64, priv

    def test_production_entrypoint_verifies_ed25519_and_blocks_unsigned_or_forged(self) -> None:
        event = self._event()
        signed, sig_hex, pub_text, pub_b64, _ = self._signed_comment("real", 4445, SHA_1)
        for key_val in (pub_text, pub_b64):
            with self.subTest(key_format=key_val[:24]):
                rc, out, err = self._run(
                    event,
                    signed,
                    extra_env={gate.SIGNING_PUBKEY_ENV: key_val, gate.REQUIRE_SIG_ENV: "1"},
                )
                self.assertEqual(rc, 0)
                self.assertIn("PASSED:", out)
                self.assertEqual(err, "")

        unsigned = [{"body": receipt_marker(1, SHA_1, "passed"), "user": {"login": "oahcom"}}]
        rc_unsigned, _, err_unsigned = self._run(
            event, unsigned, extra_env={gate.SIGNING_PUBKEY_ENV: pub_text}
        )
        self.assertEqual(rc_unsigned, 1)
        self.assertIn("0/2", err_unsigned)

        forged = "0" if sig_hex[0] != "0" else "1"
        forged_line = f"<!-- aimba-owner-gate: run=1/2 head={SHA_1} status=passed sig={forged}{sig_hex[1:]} -->"
        rc_forged, _, err_forged = self._run(
            event,
            [{"body": forged_line, "user": {"login": "oahcom"}}],
            extra_env={gate.SIGNING_PUBKEY_ENV: pub_text},
        )
        self.assertEqual(rc_forged, 1)
        self.assertIn("0/2", err_forged)

        rc_replay, _, err_replay = self._run(
            self._event(number=4446),
            signed,
            extra_env={gate.SIGNING_PUBKEY_ENV: pub_text},
        )
        self.assertEqual(rc_replay, 1)
        self.assertIn("0/2", err_replay)

        rc_no_key, _, err_no_key = self._run(
            event,
            signed,
            extra_env={gate.SIGNING_PUBKEY_ENV: "", gate.REQUIRE_SIG_ENV: "1"},
        )
        self.assertEqual(rc_no_key, 1)
        self.assertIn("failed closed", err_no_key)
        self.assertIn("requires", err_no_key)

    def test_production_trigger_only_blocks_without_receipts_and_warns_when_unset(self) -> None:
        summary = self.tmp / "summary.md"
        rc, out, err = self._run(
            self._event(),
            [],
            argv=["--trigger-only"],
            step_summary=summary,
        )
        self.assertEqual(rc, 0)
        self.assertIn("trigger-only complete", out)
        self.assertIn("trigger_url_unset", err)
        text = summary.read_text(encoding="utf-8")
        self.assertIn("OIDC Trigger: WARNING", text)
        self.assertIn("trigger_url_unset", text)

        passed = gate.SignedReceipt(1, SHA_1, "passed")
        changed = gate.SignedReceipt(1, SHA_1, "changes_requested")
        self.assertEqual(gate.should_trigger_owner_review([], 1), (True, "missing_receipt"))
        self.assertEqual(gate.should_trigger_owner_review([passed], 0), (False, "gate_passed"))
        self.assertEqual(
            gate.should_trigger_owner_review([passed], 1),
            (True, "stale_passed"),
        )
        self.assertEqual(
            gate.should_trigger_owner_review([changed], 1),
            (False, "awaiting_human_action:changes_requested"),
        )

    def test_shared_oidc_transport_uses_oidc_token_for_trigger_post(self) -> None:
        import urllib.request
        import urllib.parse

        class LocalResponse:
            def __init__(self, payload: dict, status: int = 200) -> None:
                self._raw = json.dumps(payload).encode("utf-8")
                self.status = status

            def read(self) -> bytes:
                return self._raw

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb) -> bool:
                return False

        seen = []

        def fake_opener(req, timeout=8):
            seen.append(req)
            if "oidc.test/token" in req.full_url:
                return LocalResponse({"value": "short-lived-jwt"})
            return LocalResponse({}, status=202)

        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            gate.TRIGGER_URL_ENV: "https://trigger.test/owner-gate",
            "ACTIONS_ID_TOKEN_REQUEST_URL": "https://oidc.test/token?x=1",
            "ACTIONS_ID_TOKEN_REQUEST_TOKEN": "request-secret",
        }
        with mock.patch.dict(os.environ, env, clear=True):
            ok, detail = gate.trigger_owner_gate_if_configured(
                {"repo": REPO, "number": 4445, "head_sha": SHA_1},
                opener=fake_opener,
            )
        self.assertEqual((ok, detail), (True, "http_202"))
        self.assertEqual(len(seen), 2)
        self.assertEqual(seen[0].get_method(), "GET")
        self.assertEqual(
            urllib.parse.unquote(seen[0].full_url),
            "https://oidc.test/token?x=1&audience=https://so-mcp.oachom0831.xyz/v1/owner-gate/trigger",
        )
        self.assertEqual(seen[0].get_header("Authorization"), "Bearer request-secret")
        self.assertEqual(seen[1].get_method(), "POST")
        self.assertEqual(seen[1].get_header("Authorization"), "Bearer short-lived-jwt")
        self.assertEqual(
            json.loads(seen[1].data.decode("utf-8")),
            {"repo": REPO, "pr_number": 4445, "head_sha": SHA_1},
        )

    def test_runner_falls_back_to_repository_actions_variables(self) -> None:
        import urllib.error
        import urllib.request

        class VariableResponse:
            def __init__(self, payload: dict) -> None:
                self._raw = json.dumps(payload).encode("utf-8")

            def read(self) -> bytes:
                return self._raw

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb) -> bool:
                return False

        event = self._event()
        signed, _, pub_text, pub_b64, _ = self._signed_comment("fallback", 4445, SHA_1)
        calls = []
        base_env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "GITHUB_TOKEN": "test-token",
            "GITHUB_API_URL": "https://api.github.test",
            "GITHUB_REPOSITORY": REPO,
        }

        def fake_urlopen(req, timeout=10):
            calls.append(req)
            suffix = req.full_url.rsplit("/", 1)[-1]
            if suffix == gate.SIGNING_PUBKEY_ENV:
                return VariableResponse({"name": suffix, "value": pub_b64})
            if suffix == gate.REQUIRE_SIG_ENV:
                return VariableResponse({"name": suffix, "value": "1"})
            raise AssertionError(req.full_url)

        with mock.patch.dict(os.environ, base_env, clear=True), mock.patch.object(
            gate.urllib.request, "urlopen", side_effect=fake_urlopen
        ):
            pubkey, require_sig = gate.signing_policy_for_runner()
        self.assertEqual(pubkey, pub_text.encode("utf-8"))
        self.assertTrue(require_sig)
        self.assertEqual(len(calls), 2)
        self.assertEqual(
            calls[0].full_url,
            f"https://api.github.test/repos/{REPO}/actions/variables/{gate.SIGNING_PUBKEY_ENV}",
        )
        self.assertEqual(calls[1].full_url.rsplit("/", 1)[-1], gate.REQUIRE_SIG_ENV)
        self.assertEqual(calls[0].get_header("Authorization"), "Bearer test-token")

        def not_found(req, timeout=10):
            calls.append(req)
            raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, None)

        calls.clear()
        with mock.patch.dict(os.environ, base_env, clear=True), mock.patch.object(
            gate.urllib.request, "urlopen", side_effect=not_found
        ):
            self.assertEqual(gate.signing_policy_for_runner(), (None, False))
        self.assertEqual(len(calls), 2)

        def forbidden(req, timeout=10):
            calls.append(req)
            raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)

        calls.clear()
        with mock.patch.dict(os.environ, base_env, clear=True), mock.patch.object(
            gate.urllib.request, "urlopen", side_effect=forbidden
        ):
            with self.assertRaises(gate.GateError) as ctx:
                gate.signing_policy_for_runner()
        self.assertIn("HTTP 403", str(ctx.exception))
        self.assertEqual(len(calls), 1)

        if "evaluate_trusted_main_sync" not in vars(gate):
            # The legacy main workflow has no signing variables; verify its real runner uses the fallback.
            calls.clear()
            with mock.patch.object(
                gate.urllib.request, "urlopen", side_effect=fake_urlopen
            ):
                rc, out, err = self._run(event, signed, drop_signature_env=True)
            self.assertEqual(rc, 0)
            self.assertIn("PASSED:", out)
            self.assertEqual(err, "")
            self.assertEqual(len(calls), 2)

    def test_workflow_entrypoint_and_tests_use_production_shared_runner(self) -> None:
        root = Path(__file__).resolve().parents[2]
        source = (root / "scripts/ci/check_release_pr_owner_gate.py").read_text(encoding="utf-8")
        self.assertEqual(source.count('if __name__ == "__main__":'), 1)
        self.assertIn("sys.exit(_enforced_main())", source[source.index('if __name__ == "__main__":'):])
        self.assertIn("def main(", source)
        self.assertIn("def _enforced_main(", source)
        workflow = (root / ".github/workflows/owner-gate-oidc-review.yml").read_text(encoding="utf-8")
        self.assertIn("id-token: write", workflow)
        self.assertIn("startsWith(github.base_ref, 'release/')", workflow)
        self.assertIn("check_release_pr_owner_gate.py --trigger-only", workflow)
        self.assertIn("def _enforced_main", workflow)
        self.assertNotIn("owner_gate_runner.py", workflow)
        self.assertIn("owner-gate-oidc-trigger.yml", workflow)

    def test_run_1_changes_requested_blocks_with_retry_hint(self) -> None:
        comments = [make_comment(receipt_marker(1, SHA_1, "changes_requested"), login="oahcom")]
        rc, _, err = self.run_main(make_event(head_sha=SHA_2), comments=comments)
        self.assertEqual(rc, 1)
        self.assertIn("/owner-review", err)
        self.assertIn("owner-review-retry", err)

    def test_run_2_changes_requested_same_head_blocks_case_insensitive_sha(self) -> None:
        comments = [
            make_comment(receipt_marker(1, SHA_1, "changes_requested"), login="oahcom"),
            make_comment(receipt_marker(2, SHA_MIXED.upper(), "changes_requested"), login="oahcom"),
        ]
        rc, _, err = self.run_main(make_event(head_sha=SHA_MIXED.lower()), comments=comments)
        self.assertEqual(rc, 1)
        self.assertIn("Push a new fix commit", err)

    def test_run_2_changes_requested_new_head_still_blocks_until_fresh_receipt(self) -> None:
        comments = [
            make_comment(receipt_marker(1, SHA_1, "changes_requested"), login="oahcom"),
            make_comment(receipt_marker(2, SHA_MIXED.lower(), "changes_requested"), login="oahcom"),
        ]
        rc, out, err = self.run_main(make_event(head_sha=SHA_3), comments=comments)
        self.assertEqual(rc, 1)
        self.assertEqual(out, "")
        self.assertIn("does not auto-pass", err)
        self.assertIn(SHA_3[:12], err)

        comments_with_fresh = comments + [
            make_comment(receipt_marker(2, SHA_3, "passed"), login="oahcom"),
        ]
        rc_ok, out_ok, err_ok = self.run_main(make_event(head_sha=SHA_3), comments=comments_with_fresh)
        self.assertEqual(rc_ok, 0)
        self.assertIn("PASSED:", out_ok)
        self.assertEqual(err_ok, "")

    def test_single_comment_multiple_receipts_uses_last(self) -> None:
        body = "\n".join([
            "Run 1:",
            receipt_marker(1, SHA_1, "changes_requested"),
            "Run 2:",
            receipt_marker(2, SHA_2, "passed"),
        ])
        rc, out, err = self.run_main(make_event(head_sha=SHA_2), comments=[make_comment(body, login="oahcom")])
        self.assertEqual(rc, 0)
        self.assertIn("run=2/2", out)
        self.assertEqual(err, "")

    def test_untrusted_member_collaborator_and_external_forgeries_ignored(self) -> None:
        comments = [
            make_comment(receipt_marker(1, SHA_1, "passed"), assoc="MEMBER", login="some-member"),
            make_comment(receipt_marker(1, SHA_1, "passed"), assoc="COLLABORATOR", login="some-collab"),
            make_comment(receipt_marker(1, SHA_1, "passed"), assoc="NONE", login="random-attacker"),
            make_comment(receipt_marker(2, SHA_1, "auto_bypassed"), assoc="FIRST_TIME_CONTRIBUTOR", login="ext2"),
        ]
        rc, _, err = self.run_main(make_event(head_sha=SHA_1), comments=comments)
        self.assertEqual(rc, 1)
        self.assertIn("0/2", err)

    def test_markdown_code_blocks_blockquotes_inline_and_run_3_ignored(self) -> None:
        forged_body = "\n".join([
            "```markdown",
            receipt_marker(1, SHA_1, "passed"),
            "```",
            "~~~",
            receipt_marker(1, SHA_1, "passed"),
            "~~~",
            f"> {receipt_marker(1, SHA_1, 'passed')}",
            "> quoted intro",
            receipt_marker(1, SHA_1, "passed"),
            "",
            f"    {receipt_marker(1, SHA_1, 'passed')}",
            f"inline text {receipt_marker(1, SHA_1, 'passed')}",
            f"<!-- aimba-owner-gate: run=3/2 head={SHA_1} status=passed -->",
        ])
        rc, _, err = self.run_main(make_event(head_sha=SHA_1), comments=[make_comment(forged_body, login="oahcom")])
        self.assertEqual(rc, 1)
        self.assertIn("0/2", err)

    def test_trusted_bot_and_env_override_logins_accepted(self) -> None:
        comments_bot = [make_comment(receipt_marker(1, SHA_1, "passed"), assoc="NONE", login="github-actions[bot]")]
        rc1, out1, _ = self.run_main(make_event(head_sha=SHA_1), comments=comments_bot)
        self.assertEqual(rc1, 0)
        self.assertIn("PASSED:", out1)

        comments_extra = [make_comment(receipt_marker(1, SHA_1, "passed"), assoc="NONE", login="Aimba-Bot[bot]")]
        rc2, out2, _ = self.run_main(
            make_event(head_sha=SHA_1),
            comments=comments_extra,
            extra_env={gate.TRUSTED_LOGINS_ENV: "aimba-bot[bot]"},
        )
        self.assertEqual(rc2, 0)
        self.assertIn("PASSED:", out2)

    def test_fetch_pr_comments_pagination_and_overflow_fails_closed(self) -> None:
        page1 = [make_comment(f"noise {i}", assoc="NONE", login="u") for i in range(100)]
        page2 = [make_comment(receipt_marker(1, SHA_1, "passed"), login="oahcom")]
        requested_urls: list[str] = []

        def fake_opener(req, timeout=20):
            requested_urls.append(req.full_url)
            if req.full_url.endswith("&page=1"):
                return FakeResponse(page1)
            if req.full_url.endswith("&page=2"):
                return FakeResponse(page2)
            raise AssertionError(f"Unexpected page URL: {req.full_url}")

        fetched = gate.fetch_pr_comments(REPO, 4200, "tok", api_url="https://api.github.test", opener=fake_opener)
        self.assertEqual(len(requested_urls), 2)
        self.assertEqual(len(fetched), 101)
        receipts = gate.extract_trusted_receipts(fetched)
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0].status, "passed")

        def endless_opener(req, timeout=20):
            return FakeResponse(page1)

        with self.assertRaises(gate.GateError) as ctx:
            gate.fetch_pr_comments(REPO, 4200, "tok", api_url="https://api.github.test", opener=endless_opener)
        self.assertIn("exceeded 50 pages", str(ctx.exception))

    def test_api_failure_and_missing_event_or_token_fail_closed(self) -> None:
        def failing_opener(req, timeout=20):
            raise urllib.error.URLError("network down")

        with self.assertRaises(gate.GateError):
            gate.fetch_pr_comments(REPO, 4200, "tok", opener=failing_opener)

        rc, _, err = self.run_main(make_event(), fetch_side_effect=gate.GateError("HTTP 500"))
        self.assertEqual(rc, 1)
        self.assertIn("failed closed", err)

        rc_empty, _, err_empty = self.run_main(None)
        self.assertEqual(rc_empty, 1)
        self.assertIn("GITHUB_EVENT_PATH", err_empty)

        with tempfile.TemporaryDirectory() as tmp:
            missing = str(Path(tmp) / "does-not-exist.json")
            out_buf, err_buf = io.StringIO(), io.StringIO()
            with mock.patch.dict(os.environ, {"GITHUB_EVENT_PATH": missing, "GITHUB_TOKEN": "tok"}, clear=False):
                with redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc_missing = gate.main([])
            self.assertEqual(rc_missing, 1)
            self.assertIn("Cannot read event JSON", err_buf.getvalue())

        with self.assertRaises(gate.GateError):
            gate.fetch_pr_comments(REPO, 4200, "")

    def test_pr_gate_workflow_wires_trusted_base_hard_gate(self) -> None:
        pr_gate = (Path(__file__).resolve().parents[2] / ".github" / "workflows" / "pr-gate.yml").read_text(
            encoding="utf-8"
        )
        parsed = yaml.safe_load(pr_gate)
        self.assertIsInstance(parsed, dict)
        steps = parsed["jobs"]["test-reachability"]["steps"]
        owner_gate_step = next(s for s in steps if s.get("id") == "release_pr_owner_gate")
        self.assertEqual(owner_gate_step["env"]["AIMBA_GIT_REPO_ROOT"], "${{ github.workspace }}")
        self.assertEqual(owner_gate_step["env"]["AIMBA_BASE_REF"], "${{ github.event.pull_request.base.sha }}")
        self.assertIsNone(parsed["jobs"]["test-reachability"]["permissions"].get("id-token"))
        self.assertIn("AIMBA_OWNER_GATE_SIGNING_PUBKEY", owner_gate_step["env"])
        self.assertNotIn("AIMBA_OWNER_GATE_TRIGGER_URL", owner_gate_step["env"])
        trig_wf = yaml.safe_load(
            (Path(__file__).resolve().parents[2] / ".github" / "workflows" / "owner-gate-oidc-trigger.yml").read_text(
                encoding="utf-8"
            )
        )
        trig_job = trig_wf["jobs"]["owner-gate-oidc-trigger"]
        self.assertEqual(trig_job["permissions"].get("id-token"), "write")
        trig_step = next(s for s in trig_job["steps"] if "check_release_pr_owner_gate.py" in str(s.get("run", "")))
        self.assertIn("AIMBA_OWNER_GATE_TRIGGER_URL", trig_step["env"])
        self.assertEqual(trig_step["env"].get("AIMBA_GIT_REPO_ROOT"), "${{ github.workspace }}/_owner_gate_repo")
        self.assertEqual(trig_step["env"].get("PR_BASE_REF"), "${{ github.event.pull_request.base.ref }}")
        self.assertEqual(trig_step["env"].get("PR_HEAD_SHA"), "${{ github.event.pull_request.head.sha }}")
        self.assertIn("--trigger-only", trig_step["run"])
        self.assertIn("--filter=blob:none", trig_step["run"])
        self.assertIn("_owner_gate_repo", trig_step["run"])
        self.assertIn("env -u PYTHONPATH python3 _trusted_base/scripts/ci/check_release_pr_owner_gate.py --trigger-only", trig_step["run"])
        self.assertNotIn("git checkout", trig_step["run"])

        step_index = {s.get("id"): idx for idx, s in enumerate(steps) if s.get("id")}
        unit_step_obj = next(s for s in steps if s.get("id") == "release_pr_owner_gate_tests")
        base_guard_step_obj = next(s for s in steps if s.get("id") == "pr_base_release_guard")
        agg_step_obj = next(s for s in steps if str(s.get("name", "")).startswith("Aggregate Test reachability verdict"))

        unit_run = str(unit_step_obj.get("run", ""))
        gate_run = str(owner_gate_step.get("run", ""))
        base_guard_run = str(base_guard_step_obj.get("run", ""))
        agg_step = str(agg_step_obj.get("run", ""))

        self.assertIn("_trusted_base/scripts/ci/test_check_release_pr_owner_gate.py", unit_run)
        self.assertIn("python3 scripts/ci/test_check_release_pr_owner_gate.py", unit_run)
        self.assertNotEqual(unit_step_obj.get("continue-on-error"), True)

        self.assertIn("python3 _trusted_base/scripts/ci/check_release_pr_owner_gate.py", gate_run)
        self.assertIn("env -u PYTHONPATH python3 _trusted_base/scripts/ci/check_release_pr_owner_gate.py", gate_run)
        self.assertIn("scripts/ci/release_diff_fingerprint.py", gate_run)
        self.assertIn('grep -q "release_diff_fingerprint" "_trusted_base/scripts/ci/check_release_pr_owner_gate.py"', gate_run)
        self.assertIn("origin/main:${rel}", gate_run)
        self.assertNotIn("python3 scripts/ci/check_release_pr_owner_gate.py", gate_run)
        self.assertIn("AIMBA_OWNER_GATE_TRUSTED_LOGINS", owner_gate_step.get("env", {}))
        self.assertNotEqual(owner_gate_step.get("continue-on-error"), True)

        # Workspace isolation: trusted-base gates must execute BEFORE any untrusted PR-head test steps,
        # and pr_base_release_guard must not run untrusted PR-head unit tests before invoking _trusted_base.
        self.assertNotIn("scripts/ci/test_check_pr_base_release_guard.py", base_guard_run)
        trusted_gate_ids = (
            "pr_base_release_guard",
            "release_boarding_preflight",
            "release_pr_owner_gate",
            "pr_issue_linkage",
        )
        untrusted_test_ids = (
            "test_reachability",
            "clean_merge_base_tests",
            "pr_context",
            "required_context_execution_tests",
            "se_selftest",
            "issue_closure_unit_tests",
            "pr_issue_linkage_unit_tests",
            "fast_track_workflow_tests",
            "release_boarding_preflight_tests",
            "release_pr_owner_gate_tests",
        )
        for gate_id in trusted_gate_ids:
            self.assertGreater(step_index[gate_id], step_index["checkout_base"])
            for untrusted_id in untrusted_test_ids:
                self.assertLess(
                    step_index[gate_id],
                    step_index[untrusted_id],
                    msg=f"trusted gate {gate_id} must run before untrusted PR-head step {untrusted_id}",
                )
        step_by_id = {s.get("id"): s for s in steps if s.get("id")}
        for untrusted_id in untrusted_test_ids:
            cond = str(step_by_id[untrusted_id].get("if", ""))
            self.assertIn(
                "always()",
                cond,
                msg=f"step {untrusted_id} after non-continue-on-error trusted gates must include always()",
            )
            self.assertIn(
                "!cancelled()",
                cond,
                msg=f"step {untrusted_id} after non-continue-on-error trusted gates must include !cancelled()",
            )

        self.assertIn("aggregator=_trusted_base/scripts/ci/aggregate_test_reachability_verdict.sh", agg_step)
        self.assertIn("aggregator=scripts/ci/aggregate_test_reachability_verdict.sh", agg_step)
        self.assertIn('if [ ! -f "$aggregator" ]; then', agg_step)
        self.assertIn('bash "$aggregator"', agg_step)
        agg_env = agg_step_obj.get("env", {})
        self.assertEqual(agg_env.get("OUT_RELEASE_PR_OWNER_GATE_TESTS"), "${{ steps.release_pr_owner_gate_tests.outcome }}")
        self.assertEqual(agg_env.get("OUT_RELEASE_PR_OWNER_GATE"), "${{ steps.release_pr_owner_gate.outcome }}")
        verdict_script = (
            Path(__file__).resolve().parents[2] / "scripts" / "ci" / "aggregate_test_reachability_verdict.sh"
        ).read_text(encoding="utf-8")
        self.assertIn("release_pr_owner_gate_tests=${OUT_RELEASE_PR_OWNER_GATE_TESTS:-}", verdict_script)
        self.assertIn("release_pr_owner_gate=${OUT_RELEASE_PR_OWNER_GATE:-}", verdict_script)


    def test_duplicate_run_1_receipts_with_new_head_still_blocks_for_run_2(self) -> None:
        comments = [
            make_comment(receipt_marker(1, SHA_1, "changes_requested"), login="oahcom"),
            make_comment(receipt_marker(1, SHA_1, "changes_requested"), login="oahcom"),
        ]
        rc, _, err = self.run_main(make_event(head_sha=SHA_2), comments=comments)
        self.assertEqual(rc, 1)
        self.assertIn("1/2", err)
        self.assertIn("/owner-review", err)

    def test_unicode_line_separators_cannot_bypass_blockquote_or_code(self) -> None:
        marker = receipt_marker(1, SHA_1, "passed")
        for sep in ("\u2028", "\u2029", "\u0085", "\x0b", "\x0c"):
            with self.subTest(sep=repr(sep)):
                body = f"> quoted{sep}{marker}\n    code{sep}{marker}\n```\n```{sep}{marker}"
                rc, _, err = self.run_main(make_event(head_sha=SHA_1), comments=[make_comment(body, login="oahcom")])
                self.assertEqual(rc, 1)
                self.assertIn("0/2", err)

    def test_ed25519_signed_receipt_verification_and_forgery_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            priv = Path(tmp) / "signing.key"
            pub = Path(tmp) / "signing.pub"
            subprocess.run(["openssl", "genpkey", "-algorithm", "ED25519", "-out", str(priv)], check=True, capture_output=True)
            subprocess.run(["openssl", "pkey", "-in", str(priv), "-pubout", "-out", str(pub)], check=True, capture_output=True)
            pub_pem = pub.read_text(encoding="utf-8")
            pub_b64 = base64.b64encode(pub_pem.encode("utf-8")).decode("ascii")

            ev = make_event(number=4445, head_sha=SHA_1)
            payload = gate.canonical_receipt_payload(
                {"repo": REPO, "number": 4445},
                gate.OwnerReceipt(1, SHA_1, "passed", fp=None),
            )
            msg_file = Path(tmp) / "msg.bin"
            sig_file = Path(tmp) / "sig.bin"
            msg_file.write_bytes(payload)
            subprocess.run(
                ["openssl", "pkeyutl", "-sign", "-inkey", str(priv), "-rawin", "-in", str(msg_file), "-out", str(sig_file)],
                check=True,
                capture_output=True,
            )
            sig_hex = sig_file.read_bytes().hex()
            signed_line = f"<!-- aimba-owner-gate: run=1/2 head={SHA_1} status=passed sig={sig_hex} -->"
            unsigned_line = receipt_marker(1, SHA_1, "passed")

            # 1. Valid signed receipt passes with raw PEM and base64 PEM
            for key_val in (pub_pem, pub_b64):
                rc, out, err = self.run_main(
                    ev,
                    comments=[make_comment(signed_line, login="oahcom")],
                    extra_env={gate.SIGNING_PUBKEY_ENV: key_val, gate.REQUIRE_SIG_ENV: "1"},
                )
                self.assertEqual(rc, 0)
                self.assertIn("PASSED:", out)
                self.assertEqual(err, "")

            # 2. Unsigned receipt from oahcom is rejected when pubkey is configured
            rc_u, _, err_u = self.run_main(
                ev,
                comments=[make_comment(unsigned_line, login="oahcom")],
                extra_env={gate.SIGNING_PUBKEY_ENV: pub_pem},
            )
            self.assertEqual(rc_u, 1)
            self.assertIn("0/2", err_u)

            # 3. Replaying signed receipt onto another PR number is rejected
            rc_replay, _, err_replay = self.run_main(
                make_event(number=4446, head_sha=SHA_1),
                comments=[make_comment(signed_line, login="oahcom")],
                extra_env={gate.SIGNING_PUBKEY_ENV: pub_pem},
            )
            self.assertEqual(rc_replay, 1)
            self.assertIn("0/2", err_replay)

            # 4. REQUIRE_SIG=1 without pubkey fails closed
            rc_fail, _, err_fail = self.run_main(
                ev,
                comments=[make_comment(signed_line, login="oahcom")],
                extra_env={gate.SIGNING_PUBKEY_ENV: "", gate.REQUIRE_SIG_ENV: "1"},
            )
            self.assertEqual(rc_fail, 1)
            self.assertIn("failed closed", err_fail)

    def test_oidc_immediate_trigger_called_only_when_blocked(self) -> None:
        requests_seen: list[tuple[str, str, dict[str, str], bytes | None]] = []

        def fake_opener(req, timeout=8):
            hdrs = {k.lower(): v for k, v in req.header_items()}
            requests_seen.append((req.get_method(), req.full_url, hdrs, req.data))
            if "oidc.test" in req.full_url:
                return FakeResponse({"value": "fake-oidc-jwt"}, status=200)
            return FakeResponse({"accepted": True, "deduped": False}, status=202)

        env = {
            gate.TRIGGER_URL_ENV: "https://so-mcp.oachom0831.xyz/v1/owner-gate/trigger",
            "ACTIONS_ID_TOKEN_REQUEST_URL": "https://oidc.test/token?foo=1",
            "ACTIONS_ID_TOKEN_REQUEST_TOKEN": "req-secret",
        }
        # 1. Direct helper: verifies HTTP method, headers, JSON body, and explicit status=202
        with mock.patch.dict(os.environ, env, clear=False):
            ok, detail = gate.trigger_owner_gate_if_configured(
                {"repo": REPO, "number": 4445, "head_sha": SHA_1},
                opener=fake_opener,
            )
        self.assertTrue(ok)
        self.assertEqual(detail, "http_202")
        self.assertEqual(len(requests_seen), 2)
        self.assertEqual(requests_seen[0][0], "GET")
        self.assertIn("audience=", requests_seen[0][1])
        self.assertEqual(requests_seen[0][2].get("authorization"), "Bearer req-secret")
        self.assertEqual(requests_seen[1][0], "POST")
        self.assertEqual(requests_seen[1][1], "https://so-mcp.oachom0831.xyz/v1/owner-gate/trigger")
        self.assertEqual(requests_seen[1][2].get("authorization"), "Bearer fake-oidc-jwt")
        self.assertEqual(requests_seen[1][2].get("content-type"), "application/json")
        self.assertEqual(
            json.loads(requests_seen[1][3].decode("utf-8")),
            {"repo": REPO, "pr_number": 4445, "head_sha": SHA_1},
        )

        # 2. Fail-closed when response has non-2xx status or missing status
        with mock.patch.dict(os.environ, env, clear=False):
            ok_500, detail_500 = gate.trigger_owner_gate_if_configured(
                {"repo": REPO, "number": 4445, "head_sha": SHA_1},
                opener=lambda req, timeout=8: FakeResponse(
                    {"value": "jwt"} if "oidc.test" in req.full_url else {"error": "down"},
                    status=200 if "oidc.test" in req.full_url else 500,
                ),
            )
        self.assertFalse(ok_500)
        self.assertEqual(detail_500, "http_500")

        # 3. End-to-end gate.main(): code==0 skips trigger; code!=0 invokes trigger
        ev = make_event(number=4445, head_sha=SHA_1)
        pass_line = (
            f"<!-- aimba-owner-gate: run=1/2 head={SHA_1} status=passed fp=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa -->"
        )
        with mock.patch.object(gate, "trigger_owner_gate_if_configured", return_value=(True, "http_202")) as m_trig:
            rc_pass, _, _ = self.run_main(
                ev,
                comments=[make_comment(pass_line, login="oahcom")],
                extra_env={**env, gate.DIFF_FP_ENV: "a" * 32},
            )
            self.assertEqual(rc_pass, 0)
            m_trig.assert_not_called()

            rc_block, _, _ = self.run_main(
                ev,
                comments=[],
                extra_env={**env, gate.DIFF_FP_ENV: "a" * 32},
            )
            self.assertEqual(rc_block, 1)
            m_trig.assert_called_once()

    def test_changes_requested_and_owner_rejected_suppress_oidc_trigger(self) -> None:
        env = {
            gate.TRIGGER_URL_ENV: "https://so-mcp.oachom0831.xyz/v1/owner-gate/trigger",
            "ACTIONS_ID_TOKEN_REQUEST_URL": "https://oidc.test/token",
            "ACTIONS_ID_TOKEN_REQUEST_TOKEN": "req-secret",
        }
        for status in ("changes_requested", "rejected", "owner_reject", "owner_rejected"):
            for head_sha in (SHA_1, SHA_2):
                for argv in ([], ["--trigger-only"]):
                    with self.subTest(status=status, head_sha=head_sha[:6], argv=argv):
                        comments = [make_comment(receipt_marker(1, SHA_1, status), login="oahcom")]
                        with mock.patch.object(
                            gate, "trigger_owner_gate_if_configured", return_value=(True, "http_202")
                        ) as m_trig:
                            rc, out, _ = self.run_main(
                                make_event(number=4445, head_sha=head_sha),
                                comments=comments,
                                extra_env=env,
                                argv=argv,
                            )
                            m_trig.assert_not_called()
                            if "--trigger-only" in argv:
                                self.assertEqual(rc, 0)
                                self.assertIn("OIDC trigger suppressed", out)
                            else:
                                self.assertEqual(rc, 1)

        # Stale passed receipt (HEAD changed without matching fp) still triggers OIDC review
        stale_comments = [make_comment(receipt_marker(1, SHA_1, "passed", fp="a" * 32), login="oahcom")]
        with mock.patch.object(gate, "trigger_owner_gate_if_configured", return_value=(True, "http_202")) as m_trig:
            rc_stale, out_stale, _ = self.run_main(
                make_event(number=4445, head_sha=SHA_2),
                comments=stale_comments,
                extra_env={**env, gate.DIFF_FP_ENV: "b" * 32},
                argv=["--trigger-only"],
            )
            self.assertEqual(rc_stale, 0)
            m_trig.assert_called_once()
            self.assertIn("reason=stale_passed", out_stale)

    def test_trigger_only_warns_and_writes_summary_when_url_or_oidc_missing(self) -> None:
        cases = (
            (
                "trigger_url_unset", 0, "::warning::", "WARNING",
                {
                    gate.TRIGGER_URL_ENV: "",
                    "ACTIONS_ID_TOKEN_REQUEST_URL": "https://oidc.test/token",
                    "ACTIONS_ID_TOKEN_REQUEST_TOKEN": "req-secret",
                },
            ),
            (
                "oidc_env_unavailable", 1, "::error::", "FAILED",
                {
                    gate.TRIGGER_URL_ENV: "https://so-mcp.oachom0831.xyz/v1/owner-gate/trigger",
                    "ACTIONS_ID_TOKEN_REQUEST_URL": "",
                    "ACTIONS_ID_TOKEN_REQUEST_TOKEN": "",
                },
            ),
        )
        for expected_detail, expected_rc, expected_level, expected_summary, env_vars in cases:
            with self.subTest(detail=expected_detail), tempfile.TemporaryDirectory() as tmp:
                summary_file = Path(tmp) / "step_summary.md"
                rc, out, err = self.run_main(
                    make_event(number=4445, head_sha=SHA_1),
                    comments=[],
                    extra_env={**env_vars, "GITHUB_STEP_SUMMARY": str(summary_file)},
                    argv=["--trigger-only"],
                )
                self.assertEqual(rc, expected_rc)
                self.assertIn(expected_level, err)
                self.assertIn(expected_detail, err)
                self.assertIn(gate.TRIGGER_URL_ENV, err)
                if expected_rc == 0:
                    self.assertIn("trigger-only complete", out)
                summary_text = summary_file.read_text(encoding="utf-8")
                self.assertIn(expected_summary, summary_text)
                self.assertIn(expected_detail, summary_text)

    def test_ed25519_openssl_fallback_when_cryptography_import_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            priv = Path(tmp) / "signing.key"
            pub = Path(tmp) / "signing.pub"
            subprocess.run(["openssl", "genpkey", "-algorithm", "ED25519", "-out", str(priv)], check=True, capture_output=True)
            subprocess.run(["openssl", "pkey", "-in", str(priv), "-pubout", "-out", str(pub)], check=True, capture_output=True)
            pub_pem = pub.read_bytes()

            event = {"repo": REPO, "number": 4445}
            valid_receipt = gate.OwnerReceipt(1, SHA_1, "passed", fp="a" * 32)
            payload = gate.canonical_receipt_payload(event, valid_receipt)
            msg_file = Path(tmp) / "msg.bin"
            sig_file = Path(tmp) / "sig.bin"
            msg_file.write_bytes(payload)
            subprocess.run(
                ["openssl", "pkeyutl", "-sign", "-inkey", str(priv), "-rawin", "-in", str(msg_file), "-out", str(sig_file)],
                check=True,
                capture_output=True,
            )
            sig_hex = sig_file.read_bytes().hex()
            signed_receipt = gate.OwnerReceipt(1, SHA_1, "passed", fp="a" * 32, sig=sig_hex)
            forged_sig = ("0" if sig_hex[0] != "0" else "1") + sig_hex[1:]
            forged_receipt = gate.OwnerReceipt(1, SHA_1, "passed", fp="a" * 32, sig=forged_sig)
            tampered_event = {"repo": REPO, "number": 4446}

            blocked_crypto = {
                "cryptography": None,
                "cryptography.exceptions": None,
                "cryptography.hazmat": None,
                "cryptography.hazmat.primitives": None,
                "cryptography.hazmat.primitives.asymmetric": None,
                "cryptography.hazmat.primitives.asymmetric.ed25519": None,
                "cryptography.hazmat.primitives.serialization": None,
            }
            real_run = subprocess.run
            with mock.patch.dict(sys.modules, blocked_crypto), mock.patch.object(
                gate.subprocess, "run", wraps=real_run
            ) as spy_run:
                self.assertTrue(gate.verify_receipt_signature(event, signed_receipt, pub_pem))
                self.assertFalse(gate.verify_receipt_signature(event, forged_receipt, pub_pem))
                self.assertFalse(gate.verify_receipt_signature(tampered_event, signed_receipt, pub_pem))
                self.assertEqual(spy_run.call_count, 3)
                for call in spy_run.call_args_list:
                    cmd = call.args[0]
                    self.assertEqual(cmd[:3], ["openssl", "pkeyutl", "-verify"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
