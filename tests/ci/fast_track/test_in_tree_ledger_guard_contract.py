#!/usr/bin/env python3
"""Unit and real-git integration tests for scripts/ci/in_tree_ledger_guard.py."""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parents[3] / "scripts" / "ci")
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

import work_item_uniqueness_core as core
from in_tree_ledger_guard import reject_candidate_in_tree_ledger


class _CustomIncompleteError(RuntimeError):
    """Distinct exception subclass for testing custom incomplete_exc wiring."""


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return proc.stdout.strip()


def _init_repo(repo: Path) -> None:
    _git(repo, "init")
    _git(repo, "config", "user.name", "Test Operator")
    _git(repo, "config", "user.email", "test@example.invalid")


def _commit_files(repo: Path, files: dict[str, str | None], message: str) -> str:
    for rel_path, content in files.items():
        target = repo / rel_path
        if content is None:
            if target.exists():
                target.unlink()
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "--allow-empty", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


class RejectCandidateInTreeLedgerUnitTests(unittest.TestCase):
    """Direct behavior and edge-case tests for reject_candidate_in_tree_ledger."""

    REGISTRY = "14-ai-development/work-items/registry/work-item-claims.yaml"

    def test_raises_when_base_absent_and_head_introduces_ledger(self) -> None:
        calls: list[tuple[str, str]] = []

        def blob_at_fn(ref: str, path: str) -> str | None:
            calls.append((ref, path))
            if ref == "base-sha":
                return None
            if ref == "head-sha":
                return "schema_version: 1\nclaims: []\n"
            raise AssertionError(f"unexpected ref: {ref}")

        with self.assertRaises(_CustomIncompleteError) as ctx:
            reject_candidate_in_tree_ledger(
                "base-sha",
                "head-sha",
                self.REGISTRY,
                blob_at_fn,
                _CustomIncompleteError,
            )

        msg = str(ctx.exception)
        self.assertIn(self.REGISTRY, msg)
        self.assertIn("base-sha", msg)
        self.assertIn("absent from the target tree", msg)
        self.assertIn("present in the candidate", msg)
        self.assertIn("in-tree ledger bootstrap is retired", msg)
        self.assertIn("origin/work-item-claims (--registry-ref)", msg)
        self.assertEqual(
            calls,
            [("base-sha", self.REGISTRY), ("head-sha", self.REGISTRY)],
        )

    def test_allows_when_absent_in_both_base_and_head(self) -> None:
        calls: list[tuple[str, str]] = []

        def blob_at_fn(ref: str, path: str) -> str | None:
            calls.append((ref, path))
            return None

        result = reject_candidate_in_tree_ledger(
            "base-sha",
            "head-sha",
            self.REGISTRY,
            blob_at_fn,
            _CustomIncompleteError,
        )

        self.assertIsNone(result)
        self.assertEqual(
            calls,
            [("base-sha", self.REGISTRY), ("head-sha", self.REGISTRY)],
        )

    def test_allows_and_short_circuits_when_present_in_base_and_head(self) -> None:
        calls: list[tuple[str, str]] = []

        def blob_at_fn(ref: str, path: str) -> str | None:
            calls.append((ref, path))
            return "schema_version: 1\nclaims: []\n"

        result = reject_candidate_in_tree_ledger(
            "base-sha",
            "head-sha",
            self.REGISTRY,
            blob_at_fn,
            _CustomIncompleteError,
        )

        self.assertIsNone(result)
        self.assertEqual(calls, [("base-sha", self.REGISTRY)])

    def test_allows_and_short_circuits_when_present_in_base_and_removed_in_head(
        self,
    ) -> None:
        calls: list[tuple[str, str]] = []

        def blob_at_fn(ref: str, path: str) -> str | None:
            calls.append((ref, path))
            return "schema_version: 1\nclaims: []\n" if ref == "base-sha" else None

        result = reject_candidate_in_tree_ledger(
            "base-sha",
            "head-sha",
            self.REGISTRY,
            blob_at_fn,
            _CustomIncompleteError,
        )

        self.assertIsNone(result)
        self.assertEqual(calls, [("base-sha", self.REGISTRY)])

    def test_fails_closed_when_head_blob_is_empty_string(self) -> None:
        """An empty string blob is present (not None) and must be rejected."""
        def blob_at_fn(ref: str, _path: str) -> str | None:
            return None if ref == "base-sha" else ""

        with self.assertRaises(_CustomIncompleteError):
            reject_candidate_in_tree_ledger(
                "base-sha",
                "head-sha",
                self.REGISTRY,
                blob_at_fn,
                _CustomIncompleteError,
            )

    def test_fails_closed_when_head_blob_is_whitespace_only(self) -> None:
        def blob_at_fn(ref: str, _path: str) -> str | None:
            return None if ref == "base-sha" else "   \n\t\n"

        with self.assertRaises(_CustomIncompleteError):
            reject_candidate_in_tree_ledger(
                "base-sha",
                "head-sha",
                self.REGISTRY,
                blob_at_fn,
                _CustomIncompleteError,
            )

    def test_allows_when_base_blob_is_empty_string(self) -> None:
        """Empty string in base means the file exists in base (is not None)."""
        calls: list[tuple[str, str]] = []

        def blob_at_fn(ref: str, path: str) -> str | None:
            calls.append((ref, path))
            return "" if ref == "base-sha" else "schema_version: 1\nclaims: []\n"

        result = reject_candidate_in_tree_ledger(
            "base-sha",
            "head-sha",
            self.REGISTRY,
            blob_at_fn,
            _CustomIncompleteError,
        )

        self.assertIsNone(result)
        self.assertEqual(calls, [("base-sha", self.REGISTRY)])

    def test_propagates_base_lookup_exception_without_checking_head(self) -> None:
        calls: list[tuple[str, str]] = []

        def blob_at_fn(ref: str, path: str) -> str | None:
            calls.append((ref, path))
            raise core.Incomplete("unreadable base commit")

        with self.assertRaisesRegex(core.Incomplete, "unreadable base commit"):
            reject_candidate_in_tree_ledger(
                "bad-base",
                "head-sha",
                self.REGISTRY,
                blob_at_fn,
                _CustomIncompleteError,
            )

        self.assertEqual(calls, [("bad-base", self.REGISTRY)])

    def test_propagates_head_lookup_exception(self) -> None:
        calls: list[tuple[str, str]] = []

        def blob_at_fn(ref: str, path: str) -> str | None:
            calls.append((ref, path))
            if ref == "base-sha":
                return None
            raise core.Incomplete("unreadable head commit")

        with self.assertRaisesRegex(core.Incomplete, "unreadable head commit"):
            reject_candidate_in_tree_ledger(
                "base-sha",
                "bad-head",
                self.REGISTRY,
                blob_at_fn,
                _CustomIncompleteError,
            )

        self.assertEqual(
            calls,
            [("base-sha", self.REGISTRY), ("bad-head", self.REGISTRY)],
        )


class RejectCandidateInTreeLedgerGitIntegrationTests(unittest.TestCase):
    """Real git-tree integration tests using work_item_uniqueness_core.blob_at."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        _init_repo(self.repo)
        self._prev_git_cwd = core._GIT_CWD
        core._GIT_CWD = str(self.repo)

    def tearDown(self) -> None:
        core._GIT_CWD = self._prev_git_cwd
        self._tmp.cleanup()

    def test_real_git_rejects_candidate_introducing_in_tree_ledger(self) -> None:
        base_sha = _commit_files(self.repo, {"README.md": "base\n"}, "base without ledger")
        head_sha = _commit_files(
            self.repo,
            {core.DEFAULT_REGISTRY: "schema_version: 1\nclaims: []\n"},
            "candidate adds in-tree ledger",
        )

        with self.assertRaises(core.Incomplete) as ctx:
            reject_candidate_in_tree_ledger(
                base_sha,
                head_sha,
                core.DEFAULT_REGISTRY,
                core.blob_at,
                core.Incomplete,
            )

        msg = str(ctx.exception)
        self.assertIn(core.DEFAULT_REGISTRY, msg)
        self.assertIn(base_sha, msg)
        self.assertIn("in-tree ledger bootstrap is retired", msg)

    def test_real_git_rejects_candidate_introducing_zero_byte_ledger(self) -> None:
        base_sha = _commit_files(self.repo, {"README.md": "base\n"}, "base without ledger")
        head_sha = _commit_files(
            self.repo,
            {core.DEFAULT_REGISTRY: ""},
            "candidate adds empty in-tree ledger",
        )

        with self.assertRaises(core.Incomplete):
            reject_candidate_in_tree_ledger(
                base_sha,
                head_sha,
                core.DEFAULT_REGISTRY,
                core.blob_at,
                core.Incomplete,
            )

    def test_real_git_allows_when_neither_commit_has_ledger(self) -> None:
        base_sha = _commit_files(self.repo, {"README.md": "base\n"}, "base")
        head_sha = _commit_files(self.repo, {"README.md": "head\n"}, "head")

        result = reject_candidate_in_tree_ledger(
            base_sha,
            head_sha,
            core.DEFAULT_REGISTRY,
            core.blob_at,
            core.Incomplete,
        )
        self.assertIsNone(result)

    def test_real_git_allows_when_base_already_has_ledger(self) -> None:
        base_sha = _commit_files(
            self.repo,
            {core.DEFAULT_REGISTRY: "schema_version: 1\nclaims: []\n"},
            "base with ledger",
        )
        head_sha = _commit_files(
            self.repo,
            {core.DEFAULT_REGISTRY: None},
            "candidate removes ledger",
        )

        result = reject_candidate_in_tree_ledger(
            base_sha,
            head_sha,
            core.DEFAULT_REGISTRY,
            core.blob_at,
            core.Incomplete,
        )
        self.assertIsNone(result)

    def test_real_git_fails_closed_on_invalid_commit_ref(self) -> None:
        base_sha = _commit_files(self.repo, {"README.md": "base\n"}, "base")

        with self.assertRaises(core.Incomplete):
            reject_candidate_in_tree_ledger(
                base_sha,
                "0" * 40,
                core.DEFAULT_REGISTRY,
                core.blob_at,
                core.Incomplete,
            )

    def test_load_claims_delegates_to_in_tree_ledger_guard(self) -> None:
        base_sha = _commit_files(self.repo, {"README.md": "base\n"}, "base without ledger")
        head_clean = _commit_files(self.repo, {"NOTES.md": "ok\n"}, "clean candidate")

        claims, source = core.load_claims(base_sha, head_clean, core.DEFAULT_REGISTRY)
        self.assertEqual(claims, [])
        self.assertEqual(source, "absent (no ledger in either tree)")

        head_with_ledger = _commit_files(
            self.repo,
            {core.DEFAULT_REGISTRY: "schema_version: 1\nclaims: []\n"},
            "candidate adds in-tree ledger",
        )
        with self.assertRaisesRegex(
            core.Incomplete,
            "in-tree ledger bootstrap is retired",
        ):
            core.load_claims(base_sha, head_with_ledger, core.DEFAULT_REGISTRY)


if __name__ == "__main__":
    unittest.main()
