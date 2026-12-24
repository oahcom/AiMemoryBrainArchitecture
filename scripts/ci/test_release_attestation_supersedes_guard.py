#!/usr/bin/env python3
"""Unit and real-Git integration tests for Issue #4432 PR Gate rules."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_pr_base_release_guard as guard

SHA_A = "a" * 40
SHA_B = "b" * 40
SHA_C = "c" * 40
ACTIVE_RELEASE = "release/2026-12-21"
TODAY = date(2026, 12, 21)


def _make_event(
    *,
    number: int = 4450,
    base_ref: str = ACTIVE_RELEASE,
    head_ref: str = "fix/sample",
    title: str = "fix(ci): sample change",
    body: str = "",
    labels: list[str] | None = None,
) -> dict:
    return {
        "number": number,
        "base_ref": base_ref,
        "head_ref": head_ref,
        "base_sha": None,
        "head_sha": None,
        "labels": [l.casefold() for l in (labels or [])],
        "title": title,
        "body": body,
        "is_same_repo": True,
    }


def _attest_block(commits: list[str], reason: str = "converge history") -> str:
    payload = json.dumps({"version": 1, "attested_commits": commits, "reason": reason})
    return f"<!-- aimba-retroactive-attestation: {payload} -->"


def _git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _init_temp_git_repo(root: Path) -> None:
    _git(root, "init", "-b", "main")
    _git(root, "config", "user.name", "Test Bot")
    _git(root, "config", "user.email", "test@example.com")


def _commit(root: Path, filename: str, content: str, message: str) -> str:
    (root / filename).write_text(content, encoding="utf-8")
    _git(root, "add", filename)
    _git(root, "commit", "-m", message)
    return _git(root, "rev-parse", "HEAD")


class TestReleaseAttestationAndSupersedesGuard(unittest.TestCase):
    # --- Normal non-attestation PRs ---
    def test_ordinary_multi_issue_patch_pr_allowed(self) -> None:
        ev = _make_event(
            title="fix(ci): shared workflow fix (Refs #101, #202)",
            body="Closes #101\nFixes #202\nNo retroactive attestation here.",
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 0, msg)

    def test_ordinary_zero_issue_pr_allowed(self) -> None:
        ev = _make_event(body="Routine maintenance without attestation.", labels=["no-issue-required"])
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 0, msg)

    # --- Rule A: Allowed retroactive attestation cases ---
    def test_single_commit_attestation_across_multiple_issues_allowed(self) -> None:
        ev = _make_event(
            title="chore: attest single legacy commit",
            body=f"Refs #101, #202\n{_attest_block([SHA_A])}",
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 0, msg)

    def test_single_commit_attestation_with_zero_issues_allowed(self) -> None:
        ev = _make_event(
            title="chore: attest single legacy commit",
            body=_attest_block([SHA_A]),
            labels=["no-issue-required"],
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 0, msg)

    def test_multi_commit_attestation_within_single_issue_allowed(self) -> None:
        ev = _make_event(
            title="chore: attest single-issue chain",
            body=f"Refs #4432\n{_attest_block([SHA_A, SHA_B, SHA_C])}",
        )
        code, msg = guard.evaluate(
            ev,
            ACTIVE_RELEASE,
            today=TODAY,
            commit_messages=["fix: part 1 (Refs #4432)", "fix: part 2 (Closes #4432)"],
            attested_commit_reader=lambda sha: "fix: earlier step (Refs #4432)",
        )
        self.assertEqual(code, 0, msg)

    # --- Rule A: Blocked retroactive attestation cases ---
    def test_multi_commit_attestation_across_multiple_issues_blocked(self) -> None:
        ev = _make_event(
            title="chore: omnibus attestation",
            body=f"Refs #101, #202\n{_attest_block([SHA_A, SHA_B])}",
            labels=["allow-omnibus-attestation", "no-issue-required"],
        )
        code, msg = guard.evaluate(
            ev,
            ACTIVE_RELEASE,
            today=TODAY,
            attested_commit_reader=lambda sha: "fix: step",
        )
        self.assertEqual(code, 1)
        self.assertIn("2 retroactively attested commits", msg)
        self.assertIn("#101", msg)
        self.assertIn("#202", msg)

    def test_multi_commit_attestation_with_zero_issues_blocked_even_with_labels(self) -> None:
        ev = _make_event(
            title="chore: unbound omnibus attestation",
            body=_attest_block([SHA_A, SHA_B]),
            labels=["no-issue-required", "allow-main-base"],  # retired allow-main-base label cannot bypass
        )
        code, msg = guard.evaluate(
            ev,
            ACTIVE_RELEASE,
            today=TODAY,
            attested_commit_reader=lambda sha: "chore: no issue ref",
        )
        self.assertEqual(code, 1)
        self.assertIn("0 linked issues", msg)

    def test_multi_commit_attestation_in_pr_title_blocked(self) -> None:
        ev = _make_event(
            title=f"chore: title attest {_attest_block([SHA_A, SHA_B])}",
            body="Refs #101, #202",
        )
        code, msg = guard.evaluate(
            ev,
            ACTIVE_RELEASE,
            today=TODAY,
            attested_commit_reader=lambda sha: "fix: step",
        )
        self.assertEqual(code, 1)
        self.assertIn("2 retroactively attested commits", msg)

    def test_multi_commit_attestation_in_commit_message_blocked_when_cross_issue(self) -> None:
        ev = _make_event(title="chore: clean body", body="Refs #101")
        code, msg = guard.evaluate(
            ev,
            ACTIVE_RELEASE,
            today=TODAY,
            commit_messages=[f"chore: hidden attest\n\nRefs #202\n{_attest_block([SHA_A, SHA_B])}"],
            attested_commit_reader=lambda sha: "fix: step",
        )
        self.assertEqual(code, 1)
        self.assertIn("2 linked issues", msg)

    def test_multi_commit_attestation_cross_issue_via_attested_commit_history_blocked(self) -> None:
        ev = _make_event(
            title="chore: single issue in body only",
            body=f"Refs #101\n{_attest_block([SHA_A, SHA_B])}",
        )
        history = {
            SHA_A: "fix: first commit\n\nCloses #101",
            SHA_B: "fix: sneaky second commit\n\nFixes #999",
        }
        code, msg = guard.evaluate(
            ev,
            ACTIVE_RELEASE,
            today=TODAY,
            attested_commit_reader=history.get,
        )
        self.assertEqual(code, 1)
        self.assertIn("#101", msg)
        self.assertIn("#999", msg)

    def test_multi_commit_attestation_unreadable_sha_fails_closed(self) -> None:
        ev = _make_event(
            title="chore: single issue in body",
            body=f"Refs #4432\n{_attest_block([SHA_A, SHA_B])}",
        )
        history = {SHA_A: "fix: known commit (Refs #4432)"}
        code, msg = guard.evaluate(
            ev,
            ACTIVE_RELEASE,
            today=TODAY,
            attested_commit_reader=history.get,
        )
        self.assertEqual(code, 1)
        self.assertIn("could not be read locally", msg)
        self.assertIn(SHA_B[:12], msg)

    def test_multi_commit_attestation_cross_issue_github_repo_and_url_refs_blocked(self) -> None:
        ev = _make_event(
            title="chore: omnibus with full GitHub refs",
            body=(
                "Refs: (oahcom/AiMemoryBrainArchitecture#101), "
                "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/202\n"
                f"{_attest_block([SHA_A, SHA_B])}"
            ),
        )
        code, msg = guard.evaluate(
            ev,
            ACTIVE_RELEASE,
            today=TODAY,
            attested_commit_reader=lambda sha: "fix: step",
        )
        self.assertEqual(code, 1)
        self.assertIn("#101", msg)
        self.assertIn("#202", msg)

    def test_malformed_attestation_block_fails_closed(self) -> None:
        ev = _make_event(
            body='Refs #4432\n<!-- aimba-retroactive-attestation: {"version": 1, "attested_commits": ["not-a-sha"]} -->'
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 1)
        self.assertIn("invalid aimba-retroactive-attestation", msg)

    # --- Rule B: Ban Aimba-Supersedes-Commit ---
    def test_supersedes_trailer_in_pr_body_blocked(self) -> None:
        ev = _make_event(body=f"Refs #4432\n\nAimba-Supersedes-Commit: {SHA_A}")
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 1)
        self.assertIn("Aimba-Supersedes-Commit", msg)
        self.assertIn("PR body", msg)

    def test_supersedes_html_marker_in_pr_body_blocked(self) -> None:
        ev = _make_event(body=f"Refs #4432\n<!-- aimba-supersedes-commit: {SHA_A} -->")
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 1)
        self.assertIn("Aimba-Supersedes-Commit", msg)

    def test_supersedes_in_pr_title_blocked(self) -> None:
        ev = _make_event(
            title=f"fix: replace old PR <!-- aimba-supersedes-commit: {SHA_A} -->",
            body="Refs #4432",
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 1)
        self.assertIn("PR title", msg)

    def test_supersedes_in_commit_message_blocked_even_when_backtick_wrapped(self) -> None:
        ev = _make_event(body="Refs #4432")
        code, msg = guard.evaluate(
            ev,
            ACTIVE_RELEASE,
            today=TODAY,
            commit_messages=[
                f"fix: bypass attempt\n\n```\nAimba-Supersedes-Commit: {SHA_A}\n```\n"
                f"`<!-- aimba-supersedes-commit: {SHA_A} -->`"
            ],
        )
        self.assertEqual(code, 1)
        self.assertIn("commit #1", msg)

    def test_attestation_in_commit_message_not_stripped_by_backticks(self) -> None:
        ev = _make_event(body="Refs #101, #202")
        code, msg = guard.evaluate(
            ev,
            ACTIVE_RELEASE,
            today=TODAY,
            commit_messages=[f"chore: wrapped\n\n`{_attest_block([SHA_A, SHA_B])}`"],
            attested_commit_reader=lambda sha: "fix: step",
        )
        self.assertEqual(code, 1)
        self.assertIn("2 retroactively attested commits", msg)

    # --- Markdown block stripping applies ONLY to PR body/title ---
    def test_fenced_indented_blockquote_and_inline_examples_in_pr_body_are_ignored(self) -> None:
        ev = _make_event(
            title="feat(governance): ban `Aimba-Supersedes-Commit` (Refs #4432)",
            body=(
                "Refs #4432\n\n"
                "We now reject `Aimba-Supersedes-Commit` and `<!-- aimba-supersedes-commit: ... -->`.\n\n"
                f"> Aimba-Supersedes-Commit: {SHA_A}\n\n"
                "```markdown\n"
                f"Aimba-Supersedes-Commit: {SHA_A}\n"
                f"{_attest_block([SHA_A, SHA_B])}\n"
                "```\n"
            ),
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 0, msg)


class TestRealGitEndToEndReleaseGuard(unittest.TestCase):
    def _run_main(self, repo: Path, event_json: dict) -> int:
        ev_path = repo / "event.json"
        ev_path.write_text(json.dumps(event_json), encoding="utf-8")
        old_cwd = os.getcwd()
        os.chdir(repo)
        try:
            with (
                mock.patch.object(guard, "current_cst_date", return_value=TODAY),
                mock.patch.object(guard, "discover_remote_releases", return_value=(ACTIVE_RELEASE, None, [])),
            ):
                return guard.main([str(ev_path)])
        finally:
            os.chdir(old_cwd)

    def _event_payload(self, base_sha: str | None, head_sha: str | None, *, title: str, body: str) -> dict:
        base_obj: dict = {"ref": ACTIVE_RELEASE, "repo": {"full_name": "oahcom/AiMemoryBrainArchitecture"}}
        head_obj: dict = {"ref": "fix/e2e", "repo": {"full_name": "oahcom/AiMemoryBrainArchitecture"}}
        if base_sha is not None:
            base_obj["sha"] = base_sha
        if head_sha is not None:
            head_obj["sha"] = head_sha
        return {
            "pull_request": {
                "number": 4452,
                "title": title,
                "body": body,
                "labels": [],
                "base": base_obj,
                "head": head_obj,
            }
        }

    def test_real_git_main_blocks_backtick_wrapped_supersedes_in_commit_message(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_temp_git_repo(repo)
            base_sha = _commit(repo, "a.txt", "base\n", "chore: base")
            head_sha = _commit(
                repo,
                "a.txt",
                "head\n",
                f"fix: sneak supersedes\n\n`Aimba-Supersedes-Commit: {base_sha}`",
            )
            rc = self._run_main(
                repo,
                self._event_payload(base_sha, head_sha, title="fix: clean title", body="Refs #4432"),
            )
        self.assertEqual(rc, 1)

    def test_real_git_main_allows_same_issue_multi_commit_attestation_and_blocks_unreadable_sha(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_temp_git_repo(repo)
            c1 = _commit(repo, "a.txt", "v1\n", "fix: step 1\n\nRefs #4432")
            c2 = _commit(repo, "a.txt", "v2\n", "fix: step 2\n\nCloses #4432")
            head_sha = _commit(repo, "b.txt", "ok\n", "chore: attest single issue\n\nRefs #4432")

            rc_ok = self._run_main(
                repo,
                self._event_payload(
                    c2,
                    head_sha,
                    title="chore: single issue attest",
                    body=f"Refs #4432\n{_attest_block([c1, c2])}",
                ),
            )
            self.assertEqual(rc_ok, 0)

            rc_unreadable = self._run_main(
                repo,
                self._event_payload(
                    c2,
                    head_sha,
                    title="chore: missing sha attest",
                    body=f"Refs #4432\n{_attest_block([c1, SHA_A])}",
                ),
            )
            self.assertEqual(rc_unreadable, 1)

    def test_real_git_main_fails_closed_when_release_pr_shas_missing_or_unreadable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_temp_git_repo(repo)
            base_sha = _commit(repo, "a.txt", "base\n", "chore: base")

            rc_missing = self._run_main(
                repo,
                self._event_payload(None, base_sha, title="fix: missing base sha", body="Refs #4432"),
            )
            self.assertEqual(rc_missing, 2)

            rc_unknown = self._run_main(
                repo,
                self._event_payload(base_sha, SHA_B, title="fix: missing head obj", body="Refs #4432"),
            )
            self.assertEqual(rc_unknown, 2)

    def test_p1_bypass_regressions_fix_keyword_separators_cross_repo_dups_and_backticks(self) -> None:
        rc, _ = guard.evaluate(
            _make_event(body=f"Fix #101\nRefs #202\n{_attest_block([SHA_A, SHA_B])}"),
            ACTIVE_RELEASE,
            TODAY,
            attested_commit_reader=lambda _sha: "chore: empty",
        )
        self.assertEqual(rc, 1)

        for clause in ("Refs #101 #202", "Refs #101; #202", "Refs #101 + #202"):
            rc, _ = guard.evaluate(
                _make_event(body=f"{clause}\n{_attest_block([SHA_A, SHA_B])}"),
                ACTIVE_RELEASE,
                TODAY,
                attested_commit_reader=lambda _sha: "chore: empty",
            )
            self.assertEqual(rc, 1, msg=f"expected block for {clause}")

        rc, _ = guard.evaluate(
            _make_event(
                body=f"Refs oahcom/AiMemoryBrainArchitecture#101, oahcom/aimba-release-train#101\n{_attest_block([SHA_A, SHA_B])}"
            ),
            ACTIVE_RELEASE,
            TODAY,
            attested_commit_reader=lambda _sha: "chore: empty",
        )
        self.assertEqual(rc, 1)

        dup_block = (
            '<!-- aimba-retroactive-attestation: '
            f'{{"version": 1, "attested_commits": ["{SHA_A}", "{SHA_B}"], "attested_commits": ["{SHA_A}"]}}'
            ' -->'
        )
        rc, msg = guard.evaluate(_make_event(body=f"Refs #101, #202\n{dup_block}"), ACTIVE_RELEASE, TODAY)
        self.assertEqual(rc, 1)
        self.assertIn("invalid JSON", msg)

        rc, _ = guard.evaluate(
            _make_event(body=f"Refs #101\nCloses: `#202`\n{_attest_block([SHA_A, SHA_B])}"),
            ACTIVE_RELEASE,
            TODAY,
            attested_commit_reader=lambda _sha: "chore: empty",
        )
        self.assertEqual(rc, 1)

    def test_p1_markdown_links_bold_hyphen_chinese_and_same_repo_canonicalization(self) -> None:
        for second_line in (
            "Refs [#202](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/202)",
            "Closes **#202**",
            "Part-of #202",
            "关联 #202",
        ):
            ev = _make_event(body=f"Refs #101\n{second_line}\n{_attest_block([SHA_A, SHA_B])}")
            ev["base_repo"] = "oahcom/aimemorybrainarchitecture"
            rc, _ = guard.evaluate(ev, ACTIVE_RELEASE, TODAY, attested_commit_reader=lambda _sha: "chore: empty")
            self.assertEqual(rc, 1, msg=f"expected block for {second_line}")

        ev_same = _make_event(
            body=f"Refs #101\nRefs oahcom/AiMemoryBrainArchitecture#101\n{_attest_block([SHA_A, SHA_B])}"
        )
        ev_same["base_repo"] = "oahcom/aimemorybrainarchitecture"
        rc_same, _ = guard.evaluate(ev_same, ACTIVE_RELEASE, TODAY, attested_commit_reader=lambda _sha: "chore: empty")
        self.assertEqual(rc_same, 0)

    def test_html_comment_backtick_erasure_and_oxford_chinese_conjunctions(self) -> None:
        sneaky_sup = f"<!-- ` --> Aimba-Supersedes-Commit: {SHA_A} <!-- ` -->"
        rc_sup, _ = guard.evaluate(_make_event(body=sneaky_sup), ACTIVE_RELEASE, TODAY)
        self.assertEqual(rc_sup, 1)

        sneaky_att = f"Refs #101, #202\n<!-- ` --> {_attest_block([SHA_A, SHA_B])} <!-- ` -->"
        rc_att, _ = guard.evaluate(
            _make_event(body=sneaky_att), ACTIVE_RELEASE, TODAY, attested_commit_reader=lambda _sha: "chore: empty"
        )
        self.assertEqual(rc_att, 1)

        for clause in ("Refs #101, and #202", "关联 #101 和 #202"):
            rc, _ = guard.evaluate(
                _make_event(body=f"{clause}\n{_attest_block([SHA_A, SHA_B])}"),
                ACTIVE_RELEASE,
                TODAY,
                attested_commit_reader=lambda _sha: "chore: empty",
            )
            self.assertEqual(rc, 1, msg=f"expected block for {clause}")


if __name__ == "__main__":
    unittest.main()
