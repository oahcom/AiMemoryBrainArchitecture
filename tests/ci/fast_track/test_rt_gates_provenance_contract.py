"""Contract and boundary unit tests for scripts/ci/rt_gates_provenance.py (stdlib-only)."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ci import rt_gates_provenance as prov


def _git_env() -> dict[str, str]:
    env = dict(os.environ)
    env.update(
        {
            "GIT_AUTHOR_NAME": "Contract Test",
            "GIT_AUTHOR_EMAIL": "contract-test@example.com",
            "GIT_COMMITTER_NAME": "Contract Test",
            "GIT_COMMITTER_EMAIL": "contract-test@example.com",
        }
    )
    return env


def _run_git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        check=True,
        capture_output=True,
        text=True,
        env=_git_env(),
    )
    return proc.stdout.strip()


class TestProvenanceConstantsAndExceptionContract(unittest.TestCase):
    def test_constants_and_exception_hierarchy(self) -> None:
        self.assertEqual(prov.UNKNOWN_COMMIT_SHA, "UNKNOWN")
        self.assertTrue(issubclass(prov.CommitShaResolutionError, RuntimeError))
        self.assertIsNotNone(prov.COMMIT_SHA_RE.fullmatch("0123456789abcdef" * 2 + "01234567"))
        self.assertIsNone(prov.COMMIT_SHA_RE.fullmatch("A" * 40))
        self.assertIsNone(prov.COMMIT_SHA_RE.fullmatch("a" * 39))
        self.assertIsNone(prov.COMMIT_SHA_RE.fullmatch("a" * 41))


class TestValidateCommitShaContract(unittest.TestCase):
    def test_accepts_valid_lowercase_40_hex_and_strips_outer_whitespace(self) -> None:
        valid_cases = (
            ("all_ones", "1" * 40, "1" * 40),
            ("all_f", "f" * 40, "f" * 40),
            ("mixed_digits_and_hex", "0123456789abcdef0123456789abcdef01234567", "0123456789abcdef0123456789abcdef01234567"),
            ("trailing_zero_boundary", "1" + ("0" * 39), "1" + ("0" * 39)),
            ("leading_zero_boundary", ("0" * 39) + "1", ("0" * 39) + "1"),
            ("surrounding_whitespace", "  \t" + ("a" * 40) + "\r\n ", "a" * 40),
        )
        for label, raw, expected in valid_cases:
            with self.subTest(label=label):
                self.assertEqual(prov.validate_commit_sha(raw), expected)

    def test_rejects_non_string_types_with_type_name(self) -> None:
        bad_inputs = (
            None,
            12345,
            3.14,
            True,
            b"a" * 40,
            bytearray(b"a" * 40),
            ["a" * 40],
            {"sha": "a" * 40},
            Path("a" * 40),
        )
        for bad in bad_inputs:
            with self.subTest(type_name=type(bad).__name__):
                with self.assertRaisesRegex(
                    prov.CommitShaResolutionError,
                    rf"40-character lowercase hex string, got {type(bad).__name__}",
                ):
                    prov.validate_commit_sha(bad)

    def test_rejects_empty_whitespace_and_unknown_sentinel_case_insensitively(self) -> None:
        for bad in ("", "   ", "\n\t\r ", "UNKNOWN", "unknown", "Unknown", "  uNkNoWn\n"):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(
                    prov.CommitShaResolutionError,
                    "UNKNOWN commit SHA is forbidden",
                ):
                    prov.validate_commit_sha(bad)

    def test_rejects_malformed_length_uppercase_non_hex_and_non_ascii(self) -> None:
        malformed_cases = (
            ("short_7", "a1b2c3d"),
            ("short_39", "a" * 39),
            ("long_41", "a" * 41),
            ("all_uppercase", "A" * 40),
            ("single_uppercase", ("a" * 39) + "F"),
            ("non_hex_g", "g" * 40),
            ("non_hex_z", "z" * 40),
            ("internal_space", ("a" * 20) + " " + ("b" * 19)),
            ("internal_newline", ("a" * 20) + "\n" + ("b" * 20)),
            ("ref_name", "HEAD"),
            ("arabic_indic_digits", "\u0660" * 40),
            ("fullwidth_hex", "\uff41" * 40),
        )
        for label, bad in malformed_cases:
            with self.subTest(label=label):
                with self.assertRaisesRegex(
                    prov.CommitShaResolutionError,
                    "expected 40 lowercase hex characters",
                ):
                    prov.validate_commit_sha(bad)

    def test_rejects_all_zero_commit_sha_including_padded(self) -> None:
        for bad in ("0" * 40, "  " + ("0" * 40) + "\n"):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(
                    prov.CommitShaResolutionError,
                    "all-zero commit SHA is forbidden",
                ):
                    prov.validate_commit_sha(bad)


class TestResolveCommitShaStrictRealGitContract(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_resolves_head_across_commits_subdirectory_and_detached_head(self) -> None:
        _run_git(self.root, "init", "-q")
        target = self.root / "nested" / "file.txt"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("v1\n", encoding="utf-8")
        _run_git(self.root, "add", "nested/file.txt")
        _run_git(self.root, "commit", "-q", "-m", "c1")
        sha1 = _run_git(self.root, "rev-parse", "HEAD")

        self.assertEqual(prov.resolve_commit_sha_strict(self.root), sha1)
        self.assertEqual(prov.resolve_commit_sha_strict(target.parent), sha1)

        target.write_text("v2\n", encoding="utf-8")
        _run_git(self.root, "add", "nested/file.txt")
        _run_git(self.root, "commit", "-q", "-m", "c2")
        sha2 = _run_git(self.root, "rev-parse", "HEAD")
        self.assertNotEqual(sha1, sha2)
        self.assertEqual(prov.resolve_commit_sha_strict(self.root), sha2)

        _run_git(self.root, "checkout", "-q", "--detach", sha1)
        self.assertEqual(prov.resolve_commit_sha_strict(self.root), sha1)

    def test_fails_closed_on_unborn_head_non_git_missing_dir_and_file_path(self) -> None:
        # Non-git directory
        with self.assertRaisesRegex(
            prov.CommitShaResolutionError,
            r"git rev-parse HEAD failed \(rc=\d+\)",
        ):
            prov.resolve_commit_sha_strict(self.root)

        # Unborn HEAD (initialized repo with zero commits)
        unborn = self.root / "unborn"
        unborn.mkdir()
        _run_git(unborn, "init", "-q")
        with self.assertRaisesRegex(
            prov.CommitShaResolutionError,
            r"git rev-parse HEAD failed \(rc=128\)",
        ):
            prov.resolve_commit_sha_strict(unborn)

        # Non-existent directory raises OSError wrapped in CommitShaResolutionError
        missing = self.root / "does-not-exist"
        with self.assertRaises(prov.CommitShaResolutionError) as missing_cm:
            prov.resolve_commit_sha_strict(missing)
        self.assertIsInstance(missing_cm.exception.__cause__, OSError)
        self.assertIn("cannot resolve HEAD commit SHA", str(missing_cm.exception))

        # File path instead of directory raises NotADirectoryError (OSError) wrapped
        regular_file = self.root / "not-a-dir.txt"
        regular_file.write_text("hello\n", encoding="utf-8")
        with self.assertRaises(prov.CommitShaResolutionError) as file_cm:
            prov.resolve_commit_sha_strict(regular_file)
        self.assertIsInstance(file_cm.exception.__cause__, OSError)

    def test_resolves_real_repository_checkout_head(self) -> None:
        sha = prov.resolve_commit_sha_strict(REPO_ROOT)
        self.assertIsNotNone(prov.COMMIT_SHA_RE.fullmatch(sha))
        self.assertNotEqual(sha, "0" * 40)


class TestResolveCommitShaStrictSubprocessContract(unittest.TestCase):
    def test_invokes_git_rev_parse_with_expected_arguments_and_strips_output(self) -> None:
        expected_sha = "b" * 40
        completed = subprocess.CompletedProcess(
            args=["git", "rev-parse", "HEAD"],
            returncode=0,
            stdout=f"  {expected_sha}\r\n",
            stderr="",
        )
        fake_root = Path("/tmp/fake-repo-root")
        with mock.patch.object(prov.subprocess, "run", return_value=completed) as run_mock:
            actual = prov.resolve_commit_sha_strict(fake_root, timeout=15)

        self.assertEqual(actual, expected_sha)
        run_mock.assert_called_once_with(
            ["git", "rev-parse", "HEAD"],
            cwd=str(fake_root),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )

    def test_default_timeout_is_60_seconds(self) -> None:
        expected_sha = "c" * 40
        completed = subprocess.CompletedProcess(
            args=["git", "rev-parse", "HEAD"],
            returncode=0,
            stdout=expected_sha + "\n",
            stderr="",
        )
        with mock.patch.object(prov.subprocess, "run", return_value=completed) as run_mock:
            self.assertEqual(prov.resolve_commit_sha_strict(Path("/tmp/repo")), expected_sha)
        self.assertEqual(run_mock.call_args.kwargs["timeout"], 60)

    def test_wraps_timeout_and_os_error_preserving_cause(self) -> None:
        timeout_exc = subprocess.TimeoutExpired(cmd=["git", "rev-parse", "HEAD"], timeout=5)
        with mock.patch.object(prov.subprocess, "run", side_effect=timeout_exc):
            with self.assertRaises(prov.CommitShaResolutionError) as cm:
                prov.resolve_commit_sha_strict(Path("/tmp/repo"), timeout=5)
        self.assertIs(cm.exception.__cause__, timeout_exc)
        self.assertIn("cannot resolve HEAD commit SHA", str(cm.exception))

        os_exc = FileNotFoundError("git binary missing")
        with mock.patch.object(prov.subprocess, "run", side_effect=os_exc):
            with self.assertRaises(prov.CommitShaResolutionError) as cm2:
                prov.resolve_commit_sha_strict(Path("/tmp/repo"))
        self.assertIs(cm2.exception.__cause__, os_exc)
        self.assertIn("git binary missing", str(cm2.exception))

    def test_nonzero_returncode_prefers_stderr_and_falls_back_to_stdout(self) -> None:
        cases = (
            ("stderr_detail", 128, "stdout msg", "fatal: not a git repository\n", "fatal: not a git repository"),
            ("stdout_fallback", 2, "fallback stdout detail\n", "", "fallback stdout detail"),
            ("empty_output", 1, "", "", "rc=1"),
        )
        for label, rc, stdout, stderr, expected_substr in cases:
            with self.subTest(label=label):
                completed = subprocess.CompletedProcess(
                    args=["git", "rev-parse", "HEAD"],
                    returncode=rc,
                    stdout=stdout,
                    stderr=stderr,
                )
                with mock.patch.object(prov.subprocess, "run", return_value=completed):
                    with self.assertRaises(prov.CommitShaResolutionError) as cm:
                        prov.resolve_commit_sha_strict(Path("/tmp/repo"))
                self.assertIn(f"rc={rc}", str(cm.exception))
                self.assertIn(expected_substr, str(cm.exception))

    def test_zero_returncode_with_invalid_stdout_fails_closed(self) -> None:
        for bad_stdout in ("UNKNOWN\n", "", "   \n", ("0" * 40) + "\n", ("A" * 40) + "\n", "deadbeef\n"):
            with self.subTest(bad_stdout=bad_stdout):
                completed = subprocess.CompletedProcess(
                    args=["git", "rev-parse", "HEAD"],
                    returncode=0,
                    stdout=bad_stdout,
                    stderr="",
                )
                with mock.patch.object(prov.subprocess, "run", return_value=completed):
                    with self.assertRaises(prov.CommitShaResolutionError):
                        prov.resolve_commit_sha_strict(Path("/tmp/repo"))


if __name__ == "__main__":
    unittest.main()
