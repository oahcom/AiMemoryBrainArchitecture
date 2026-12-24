#!/usr/bin/env python3
"""Unit and CLI contract tests for scripts/check_policy_inheritance.py."""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = REPO_ROOT / "scripts"
SCRIPT_PATH = SCRIPTS_DIR / "check_policy_inheritance.py"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
try:
    from scripts import check_policy_inheritance as mod
except ImportError:
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    import check_policy_inheritance as mod  # type: ignore[no-redef]


def _valid_declaration(**overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        "policy_id": mod.POLICY_ID,
        "inherited_version": mod.APPROVED_VERSION,
        "source_commit": mod.SOURCE_COMMIT,
        "source_path": mod.SOURCE_PATH,
        "policy_blob_sha": mod.APPROVED_BLOB,
    }
    data.update(overrides)
    return data


def _run_main(argv: list[str]) -> tuple[int, str, str]:
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    with mock.patch.object(sys, "argv", ["check_policy_inheritance.py", *argv]):
        with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
            rc = mod.main()
    return rc, stdout_buf.getvalue(), stderr_buf.getvalue()


class TestConstantsAndGitHelpers(unittest.TestCase):
    def test_pinned_constants_and_sha_regex_contract(self) -> None:
        self.assertEqual(mod.POLICY_ID, "GOV-DOC-001")
        self.assertEqual(mod.APPROVED_VERSION, "1.1")
        self.assertIsNotNone(mod.SHA_RE.fullmatch(mod.SOURCE_COMMIT))
        self.assertIsNotNone(mod.SHA_RE.fullmatch(mod.APPROVED_BLOB))
        self.assertIsNone(mod.SHA_RE.fullmatch(mod.SOURCE_COMMIT.upper()))
        self.assertIsNone(mod.SHA_RE.fullmatch("a" * 39))
        self.assertIsNone(mod.SHA_RE.fullmatch("a" * 41))
        self.assertIsNone(mod.SHA_RE.fullmatch("g" * 40))

    def test_git_history_is_shallow_true_false_and_whitespace(self) -> None:
        fake_repo = Path("/tmp/fake-repo")
        for stdout_val, expected in (
            ("true\n", True),
            ("  TRUE  \n", True),
            ("false\n", False),
            (" False \n", False),
        ):
            completed = subprocess.CompletedProcess(
                args=["git"], returncode=0, stdout=stdout_val, stderr=""
            )
            with mock.patch.object(mod.subprocess, "run", return_value=completed) as run_mock:
                self.assertIs(mod.git_history_is_shallow(fake_repo), expected)
                run_mock.assert_called_once_with(
                    ["git", "-C", str(fake_repo), "rev-parse", "--is-shallow-repository"],
                    capture_output=True,
                    encoding="utf-8",
                    errors="replace",
                )

    def test_git_history_is_shallow_nonzero_exit_with_and_without_stderr(self) -> None:
        fake_repo = Path("/tmp/not-a-repo")
        with_err = subprocess.CompletedProcess(
            args=["git"], returncode=128, stdout="", stderr="fatal: not a git repository\n"
        )
        with mock.patch.object(mod.subprocess, "run", return_value=with_err):
            with self.assertRaises(RuntimeError) as ctx:
                mod.git_history_is_shallow(fake_repo)
        self.assertIn("fatal: not a git repository", str(ctx.exception))

        no_err = subprocess.CompletedProcess(args=["git"], returncode=128, stdout="", stderr="   \n")
        with mock.patch.object(mod.subprocess, "run", return_value=no_err):
            with self.assertRaises(RuntimeError) as ctx:
                mod.git_history_is_shallow(fake_repo)
        self.assertIn("no diagnostic", str(ctx.exception))

    def test_git_history_is_shallow_unexpected_output_fails_closed(self) -> None:
        fake_repo = Path("/tmp/weird-repo")
        for bad_out in ("", "maybe\n", "yes\n"):
            completed = subprocess.CompletedProcess(
                args=["git"], returncode=0, stdout=bad_out, stderr=""
            )
            with mock.patch.object(mod.subprocess, "run", return_value=completed):
                with self.assertRaises(RuntimeError) as ctx:
                    mod.git_history_is_shallow(fake_repo)
            self.assertIn("Unable to determine whether the Git repository has complete history", str(ctx.exception))

    def test_git_helper_strips_stdout_and_wraps_called_process_error(self) -> None:
        fake_repo = Path("/tmp/repo")
        ok = subprocess.CompletedProcess(args=["git"], returncode=0, stdout="  blob  \n", stderr="")
        with mock.patch.object(mod.subprocess, "run", return_value=ok) as run_mock:
            out = mod.git(fake_repo, "cat-file", "-t", mod.APPROVED_BLOB)
        self.assertEqual(out, "blob")
        run_mock.assert_called_once_with(
            ["git", "-C", str(fake_repo), "cat-file", "-t", mod.APPROVED_BLOB],
            check=True,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
        )

        err = subprocess.CalledProcessError(returncode=128, cmd=["git"])
        with mock.patch.object(mod.subprocess, "run", side_effect=err):
            with self.assertRaises(mod.ValidationError) as ctx:
                mod.git(fake_repo, "rev-parse", "--verify", "deadbeef^{commit}")
        self.assertEqual(
            str(ctx.exception),
            "Git verification failed: rev-parse --verify deadbeef^{commit}",
        )


class TestValidateDeclarationContract(unittest.TestCase):
    def test_non_dict_declarations_raise_validation_error(self) -> None:
        fake_repo = Path("/tmp/repo")
        for bad in ([], "string", 42, None, True):
            with self.assertRaises(mod.ValidationError) as ctx:
                mod.validate_declaration(bad, fake_repo)  # type: ignore[arg-type]
            self.assertEqual(str(ctx.exception), "Declaration must be a JSON object")

    def test_field_mismatches_and_missing_fields_short_circuit_before_git(self) -> None:
        fake_repo = Path("/tmp/repo")
        with mock.patch.object(mod, "git") as git_mock:
            errors = mod.validate_declaration({}, fake_repo)
        git_mock.assert_not_called()
        for field in (
            "policy_id",
            "inherited_version",
            "source_commit",
            "source_path",
            "policy_blob_sha",
        ):
            self.assertTrue(any(e.startswith(f"{field}: expected ") for e in errors), errors)
        self.assertIn("source_commit is not a valid full SHA-1", errors)
        self.assertIn("policy_blob_sha is not a valid full SHA-1", errors)

    def test_invalid_sha_formats_report_sha_errors_for_non_str_and_bad_hex(self) -> None:
        fake_repo = Path("/tmp/repo")
        cases = (
            _valid_declaration(source_commit=12345, policy_blob_sha=None),
            _valid_declaration(
                source_commit=mod.SOURCE_COMMIT.upper(),
                policy_blob_sha="z" * 40,
            ),
            _valid_declaration(
                source_commit=mod.SOURCE_COMMIT[:39],
                policy_blob_sha=mod.APPROVED_BLOB + "0",
            ),
        )
        for decl in cases:
            with mock.patch.object(mod, "git") as git_mock:
                errors = mod.validate_declaration(decl, fake_repo)
            git_mock.assert_not_called()
            self.assertIn("source_commit is not a valid full SHA-1", errors)
            self.assertIn("policy_blob_sha is not a valid full SHA-1", errors)

    def test_extra_fields_tolerated_when_required_fields_and_git_pass(self) -> None:
        fake_repo = Path("/tmp/repo")
        decl = _valid_declaration(extra_metadata={"note": "allowed"})
        with mock.patch.object(
            mod,
            "git",
            side_effect=[mod.SOURCE_COMMIT, mod.APPROVED_BLOB, "blob"],
        ) as git_mock:
            errors = mod.validate_declaration(decl, fake_repo, shallow=True)
        self.assertEqual(errors, [])
        self.assertEqual(
            git_mock.call_args_list,
            [
                mock.call(fake_repo, "rev-parse", "--verify", f"{mod.SOURCE_COMMIT}^{{commit}}"),
                mock.call(fake_repo, "rev-parse", f"{mod.SOURCE_COMMIT}:{mod.SOURCE_PATH}"),
                mock.call(fake_repo, "cat-file", "-t", mod.APPROVED_BLOB),
            ],
        )

    def test_commit_lookup_failure_with_shallow_true_raises_shallow_error(self) -> None:
        fake_repo = Path("/tmp/repo")
        with mock.patch.object(
            mod,
            "git",
            side_effect=mod.ValidationError("Git verification failed: rev-parse"),
        ):
            with self.assertRaises(mod.ShallowRepositoryError) as ctx:
                mod.validate_declaration(_valid_declaration(), fake_repo, shallow=True)
        self.assertEqual(str(ctx.exception), mod.SHALLOW_HISTORY_ERROR)

    def test_commit_lookup_failure_with_shallow_false_returns_error(self) -> None:
        fake_repo = Path("/tmp/repo")
        with mock.patch.object(
            mod,
            "git",
            side_effect=mod.ValidationError("Git verification failed: rev-parse"),
        ):
            errors = mod.validate_declaration(_valid_declaration(), fake_repo, shallow=False)
        self.assertEqual(errors, ["Git verification failed: rev-parse"])

    def test_commit_resolving_to_unexpected_sha_returns_early(self) -> None:
        fake_repo = Path("/tmp/repo")
        with mock.patch.object(mod, "git", return_value="1" * 40) as git_mock:
            errors = mod.validate_declaration(_valid_declaration(), fake_repo)
        self.assertEqual(errors, ["Source Commit resolved to an unexpected object"])
        self.assertEqual(git_mock.call_count, 1)

    def test_blob_mismatch_and_non_blob_object_type_both_reported(self) -> None:
        fake_repo = Path("/tmp/repo")
        wrong_blob = "2" * 40
        with mock.patch.object(
            mod,
            "git",
            side_effect=[mod.SOURCE_COMMIT, wrong_blob, "tree"],
        ):
            errors = mod.validate_declaration(_valid_declaration(), fake_repo)
        self.assertEqual(
            errors,
            [
                f"Source Blob mismatch: expected {mod.APPROVED_BLOB}, received {wrong_blob}",
                "Resolved policy object is not a Git blob",
            ],
        )

    def test_non_blob_object_type_fails_even_when_blob_sha_matches(self) -> None:
        fake_repo = Path("/tmp/repo")
        with mock.patch.object(
            mod,
            "git",
            side_effect=[mod.SOURCE_COMMIT, mod.APPROVED_BLOB, "commit"],
        ):
            errors = mod.validate_declaration(_valid_declaration(), fake_repo)
        self.assertEqual(errors, ["Resolved policy object is not a Git blob"])

    def test_blob_lookup_failure_returns_error_even_when_shallow_true(self) -> None:
        fake_repo = Path("/tmp/repo")
        with mock.patch.object(
            mod,
            "git",
            side_effect=[
                mod.SOURCE_COMMIT,
                mod.ValidationError("Git verification failed: rev-parse blob"),
            ],
        ):
            errors = mod.validate_declaration(_valid_declaration(), fake_repo, shallow=True)
        self.assertEqual(errors, ["Git verification failed: rev-parse blob"])


class TestMainCliContract(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.tmp_path = Path(self._tmpdir.name)

    def test_main_missing_declaration_and_directory_return_1_before_git(self) -> None:
        missing = self.tmp_path / "does-not-exist.json"
        with mock.patch.object(mod, "git_history_is_shallow") as shallow_mock:
            rc_missing, out_missing, err_missing = _run_main(
                ["--repo", str(self.tmp_path), "--declaration", str(missing)]
            )
            rc_dir, out_dir, err_dir = _run_main(
                ["--repo", str(self.tmp_path), "--declaration", str(self.tmp_path)]
            )
        shallow_mock.assert_not_called()
        self.assertEqual(rc_missing, 1)
        self.assertEqual(out_missing, "")
        self.assertIn("FAIL: declaration file missing:", err_missing)
        self.assertEqual(rc_dir, 1)
        self.assertEqual(out_dir, "")
        self.assertIn("FAIL: declaration file missing:", err_dir)

    def test_main_relative_declaration_resolved_against_repo_and_passes(self) -> None:
        rel_decl = ".governance/GOV-DOC-001-inheritance.json"
        decl_path = self.tmp_path / rel_decl
        decl_path.parent.mkdir(parents=True, exist_ok=True)
        decl_path.write_text(json.dumps(_valid_declaration()), encoding="utf-8")

        resolved_repo = self.tmp_path.resolve()
        with (
            mock.patch.object(mod, "git_history_is_shallow", return_value=False) as shallow_mock,
            mock.patch.object(
                mod,
                "git",
                side_effect=[mod.SOURCE_COMMIT, mod.APPROVED_BLOB, "blob"],
            ) as git_mock,
        ):
            rc, stdout, stderr = _run_main(
                [
                    "--repo",
                    str(self.tmp_path),
                    "--declaration",
                    rel_decl,
                ]
            )
        self.assertEqual(rc, 0, stderr)
        self.assertEqual(stderr, "")
        expected_lines = [
            "Policy ID: PASS",
            "Approved version: PASS",
            "Source Commit SHA: PASS",
            "Source Blob SHA: PASS",
            "Git object verification: PASS",
            "POLICY INHERITANCE: PASS",
        ]
        self.assertEqual(stdout.splitlines(), expected_lines)
        shallow_mock.assert_called_once_with(resolved_repo)
        self.assertEqual(
            git_mock.call_args_list,
            [
                mock.call(resolved_repo, "rev-parse", "--verify", f"{mod.SOURCE_COMMIT}^{{commit}}"),
                mock.call(resolved_repo, "rev-parse", f"{mod.SOURCE_COMMIT}:{mod.SOURCE_PATH}"),
                mock.call(resolved_repo, "cat-file", "-t", mod.APPROVED_BLOB),
            ],
        )

    def test_main_non_git_repo_exits_2_with_error_annotation(self) -> None:
        decl_path = self.tmp_path / "decl.json"
        decl_path.write_text(json.dumps(_valid_declaration()), encoding="utf-8")
        rc, stdout, stderr = _run_main(
            ["--repo", str(self.tmp_path), "--declaration", "decl.json"]
        )
        self.assertEqual(rc, 2)
        self.assertEqual(stdout, "")
        self.assertIn("::error::Unable to determine Git history completeness:", stderr)

    def test_main_malformed_json_and_non_object_json_return_1(self) -> None:
        bad_json = self.tmp_path / "bad.json"
        bad_json.write_text("{not valid json", encoding="utf-8")
        list_json = self.tmp_path / "list.json"
        list_json.write_text("[]", encoding="utf-8")

        with mock.patch.object(mod, "git_history_is_shallow", return_value=False):
            rc_bad, out_bad, err_bad = _run_main(
                ["--repo", str(self.tmp_path), "--declaration", str(bad_json)]
            )
            rc_list, out_list, err_list = _run_main(
                ["--repo", str(self.tmp_path), "--declaration", str(list_json)]
            )
        self.assertEqual(rc_bad, 1)
        self.assertEqual(out_bad, "")
        self.assertIn("FAIL:", err_bad)
        self.assertEqual(rc_list, 1)
        self.assertEqual(out_list, "")
        self.assertIn("FAIL: Declaration must be a JSON object", err_list)

    def test_main_oserror_reading_declaration_returns_1(self) -> None:
        decl_path = self.tmp_path / "decl.json"
        decl_path.write_text("{}", encoding="utf-8")
        with mock.patch.object(mod, "git_history_is_shallow", return_value=False):
            with mock.patch.object(Path, "read_text", side_effect=OSError("permission denied")):
                rc, stdout, stderr = _run_main(
                    ["--repo", str(self.tmp_path), "--declaration", str(decl_path)]
                )
        self.assertEqual(rc, 1)
        self.assertEqual(stdout, "")
        self.assertIn("FAIL: permission denied", stderr)

    def test_main_shallow_repository_error_returns_2_incomplete(self) -> None:
        decl_path = self.tmp_path / "decl.json"
        decl_path.write_text(json.dumps(_valid_declaration()), encoding="utf-8")
        with mock.patch.object(mod, "git_history_is_shallow", return_value=True):
            with mock.patch.object(
                mod,
                "validate_declaration",
                side_effect=mod.ShallowRepositoryError(mod.SHALLOW_HISTORY_ERROR),
            ):
                rc, stdout, stderr = _run_main(
                    ["--repo", str(self.tmp_path), "--declaration", str(decl_path)]
                )
        self.assertEqual(rc, 2)
        self.assertEqual(stdout, "")
        self.assertIn(f"INCOMPLETE: {mod.SHALLOW_HISTORY_ERROR}", stderr)

    def test_main_validation_errors_print_each_error_and_fail_banner(self) -> None:
        decl_path = self.tmp_path / "bad_fields.json"
        decl_path.write_text(
            json.dumps(_valid_declaration(policy_id="WRONG", source_path="bad/path.md")),
            encoding="utf-8",
        )
        with mock.patch.object(mod, "git_history_is_shallow", return_value=False):
            rc, stdout, stderr = _run_main(
                ["--repo", str(self.tmp_path), "--declaration", str(decl_path)]
            )
        self.assertEqual(rc, 1)
        self.assertEqual(stdout.strip(), "POLICY INHERITANCE: FAIL")
        self.assertIn("ERROR: policy_id: expected 'GOV-DOC-001', received 'WRONG'", stderr)
        self.assertIn("ERROR: source_path:", stderr)

    def test_cli_subprocess_missing_required_arg_exits_2(self) -> None:
        result = subprocess.run(
            [sys.executable, "-S", str(SCRIPT_PATH), "--repo", str(REPO_ROOT)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("--declaration", result.stderr)


if __name__ == "__main__":
    unittest.main()
