#!/usr/bin/env python3
"""Tests for the committed-HEAD CRLF line-ending gate."""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


CI_DIR = Path(__file__).resolve().parent / "ci"
if str(CI_DIR) not in sys.path:
    sys.path.insert(0, str(CI_DIR))

import check_line_endings as cle

CHECKER = CI_DIR / "check_line_endings.py"


@contextlib.contextmanager
def working_directory(path: Path):
    previous = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(previous)


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
        encoding="utf-8",
        errors="replace",
    )


class LineEndingTests(unittest.TestCase):

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.repo = Path(self.tempdir.name)

        git(self.repo, "init", "-q")

    def tearDown(self):
        self.tempdir.cleanup()

    def write_files(self, files):
        """Write fixture files as exact bytes."""
        for name, content in files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)

    def commit(self, files):
        self.write_files(files)

        git(
            self.repo,
            "-c", "core.autocrlf=false",
            "add", "-A",
        )
        git(
            self.repo,
            "-c", "user.email=line-endings@example.invalid",
            "-c", "user.name=Line Ending Test",
            "commit", "-q", "-m", "test fixture",
        )

    def replace_blob(self, name, content):
        """Store raw bytes as the HEAD blob for ``name``.

        ``git add`` normalises a path whose ``text`` attribute is set, so a
        CRLF blob under a text path can only be produced by writing the
        object directly — which is how the real defect via #855 landed.
        """
        object_id = subprocess.run(
            ["git", "hash-object", "-w", "--stdin"],
            cwd=self.repo,
            input=content,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
        ).stdout.decode().strip()

        git(
            self.repo,
            "update-index",
            "--add",
            "--cacheinfo",
            f"100644,{object_id},{name}",
        )
        git(
            self.repo,
            "-c", "user.email=line-endings@example.invalid",
            "-c", "user.name=Line Ending Test",
            "commit", "-q", "-m", "replace blob",
        )

    def run_checker(self, cwd=None):
        return subprocess.run(
            [sys.executable, str(CHECKER)],
            cwd=cwd or self.repo,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            text=True,
        )

    @staticmethod
    def output(result):
        return result.stdout + result.stderr

    def assert_result(self, result, expected_code):
        self.assertEqual(
            result.returncode,
            expected_code,
            msg=self.output(result),
        )

    def assert_output_contains(self, result, expected):
        self.assertIn(
            expected,
            self.output(result),
            msg=self.output(result),
        )

    def assert_no_error_annotation(self, result):
        self.assertNotIn(
            "::error::",
            self.output(result),
            msg=self.output(result),
        )

    def test_lf_only_file_passes(self):
        self.commit({
            "docs/readme.md": b"first line\nsecond line\n",
        })

        result = self.run_checker()

        self.assert_result(result, 0)
        self.assert_no_error_annotation(result)

    def test_crlf_file_fails_and_names_path(self):
        self.commit({
            "docs/crlf.md": b"first line\r\nsecond line\r\n",
        })

        result = self.run_checker()

        self.assert_result(result, 1)
        self.assert_output_contains(
            result,
            "::error::CRLF line endings in committed file 'docs/crlf.md'",
        )
        self.assert_output_contains(
            result,
            "2 CRLF sequences, 2 total lines",
        )

    def test_crlf_gitattributes_is_reported(self):
        """The policy file itself is gated; a suffix list can never see it."""
        self.commit({
            ".gitattributes": b"* text=auto\n",
            "docs/readme.md": b"clean\n",
        })

        self.replace_blob(
            ".gitattributes",
            b"* text=auto\r\n*.md text eol=lf\r\n",
        )

        result = self.run_checker()

        # Assert the annotation before the exit code so a suffix-list
        # regression fails naming the path, not just the exit status.
        self.assert_output_contains(
            result,
            "::error::CRLF line endings in committed file '.gitattributes'",
        )
        self.assert_result(result, 1)
        self.assert_output_contains(
            result,
            "2 CRLF sequences, 2 total lines",
        )

    def test_text_unset_exempts_frozen_prompt(self):
        self.commit({
            ".gitattributes": (
                b"frozen-prompt.md -text\n"
            ),
            "frozen-prompt.md": (
                b"first line\r\nsecond line\r\n"
            ),
        })

        result = self.run_checker()

        self.assert_result(result, 0)
        self.assert_no_error_annotation(result)
        # Only .gitattributes is left to inspect; the exempt path is skipped
        # instead of the gate going blind.
        self.assert_output_contains(result, "1 files inspected")

    def test_unlisted_extension_is_inspected(self):
        self.commit({
            "evidence.txt": b"first line\r\nsecond line\r\n",
        })

        result = self.run_checker()

        self.assert_result(result, 1)
        self.assert_output_contains(
            result,
            "::error::CRLF line endings in committed file 'evidence.txt'",
        )
        self.assert_output_contains(
            result,
            "2 CRLF sequences, 2 total lines",
        )

    def test_extensionless_text_blob_is_inspected(self):
        self.commit({
            "extensionless": b"first line\r\nsecond line\r\n",
        })

        result = self.run_checker()

        self.assert_result(result, 1)
        self.assert_output_contains(
            result,
            "::error::CRLF line endings in committed file 'extensionless'",
        )
        self.assert_output_contains(
            result,
            "2 CRLF sequences, 2 total lines",
        )

    def test_extensionless_text_attribute_with_lf_passes(self):
        self.commit({
            ".gitattributes": b"policy-file text\n",
            "policy-file": b"first line\nsecond line\n",
        })

        result = self.run_checker()

        self.assert_result(result, 0)
        self.assert_no_error_annotation(result)
        self.assert_output_contains(result, "2 files inspected")

    def test_extensionless_text_attribute_with_crlf_fails(self):
        self.commit({
            ".gitattributes": b"policy-file text\n",
            "policy-file": b"first line\nsecond line\n",
        })

        self.replace_blob(
            "policy-file",
            b"first line\r\nsecond line\r\n",
        )

        result = self.run_checker()

        self.assert_result(result, 1)
        self.assert_output_contains(
            result,
            "::error::CRLF line endings in committed file 'policy-file'",
        )

    def test_inspected_count_is_reported(self):
        """A gate that inspects nothing must not report success."""
        self.commit({
            "docs/readme.md": b"clean\n",
        })

        result = self.run_checker()

        self.assert_result(result, 0)
        self.assert_output_contains(
            result,
            "Line-ending check: 1 files inspected, "
            "0 binary skipped, 0 violations.",
        )

    def test_binary_content_is_skipped_and_counted(self):
        self.commit({
            "docs/readme.md": b"clean\n",
            "assets/payload.bin": b"\x00\x01\r\n\x02",
        })

        result = self.run_checker()

        self.assert_result(result, 0)
        self.assert_no_error_annotation(result)
        self.assert_output_contains(
            result,
            "1 files inspected, 1 binary skipped",
        )

    def test_binary_attribute_exempts_crlf_file(self):
        """The ``binary`` attribute is consulted alongside ``text``.

        ``binary`` sets ``-diff -merge -text``, so a later ``text=auto`` can
        leave ``text`` non-unset while ``binary`` is still ``set``. Only
        reading ``text`` would then flag a path Git calls binary.
        """
        self.commit({
            ".gitattributes": b"payload.dat binary\npayload.dat text=auto\n",
            "docs/readme.md": b"clean\n",
            "payload.dat": b"first line\nsecond line\n",
        })

        self.replace_blob(
            "payload.dat",
            b"first line\r\nsecond line\r\n",
        )

        result = self.run_checker()

        self.assert_result(result, 0)
        self.assert_no_error_annotation(result)
        # Exempt like -text: it never reaches the CRLF scan, so it is not
        # counted as content-sniffed binary either.
        self.assert_output_contains(result, "2 files inspected")

    def test_all_paths_exempt_is_an_inspection_error(self):
        """Every path opting out must not read as a clean run."""
        self.commit({
            ".gitattributes": b"* -text\n",
            "docs/readme.md": b"first line\r\nsecond line\r\n",
        })

        result = self.run_checker()

        self.assert_output_contains(
            result,
            "::error::line-ending inspection incomplete: "
            "no text blobs were inspected",
        )
        self.assert_result(result, 2)

    def test_empty_tree_is_an_inspection_error(self):
        git(
            self.repo,
            "-c", "user.email=line-endings@example.invalid",
            "-c", "user.name=Line Ending Test",
            "commit", "-q", "--allow-empty", "-m", "empty tree",
        )

        result = self.run_checker()

        self.assert_output_contains(
            result,
            "::error::line-ending inspection incomplete: "
            "HEAD tree contains no blobs to inspect",
        )
        self.assert_result(result, 2)

    def test_untracked_crlf_file_is_ignored(self):
        self.commit({
            "README.md": b"clean committed content\n",
        })

        untracked = self.repo / "untracked.md"
        untracked.write_bytes(b"untracked\r\ncontent\r\n")

        result = self.run_checker()

        self.assert_result(result, 0)
        self.assert_no_error_annotation(result)

    def test_mixed_line_endings_fail(self):
        self.commit({
            "docs/mixed.md": (
                b"first line\n"
                b"second line\r\n"
                b"third line\n"
            ),
        })

        result = self.run_checker()

        self.assert_result(result, 1)
        self.assert_output_contains(
            result,
            "::error::CRLF line endings in committed file 'docs/mixed.md'",
        )
        self.assert_output_contains(
            result,
            "1 CRLF sequences, 3 total lines",
        )

    def test_empty_file_passes(self):
        self.commit({
            "docs/empty.md": b"",
        })

        result = self.run_checker()

        self.assert_result(result, 0)
        self.assert_no_error_annotation(result)

    def test_non_git_directory_returns_inspection_error(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_checker(cwd=Path(directory))

        self.assert_result(result, 2)
        self.assert_output_contains(
            result,
            "::error::line-ending inspection incomplete:",
        )

    def test_lone_cr_passes(self):
        self.commit({
            "a.py": b"print('ok')\n",
            "b.txt": b"lone\rcarriage\rreturn\n",
            "empty.txt": b"",
        })

        result = self.run_checker()

        self.assert_result(result, 0)
        self.assert_no_error_annotation(result)
        self.assert_output_contains(
            result,
            "Line-ending check: 3 files inspected, "
            "0 binary skipped, 0 violations.",
        )

    def test_multiple_crlf_files_report_counts(self):
        self.commit({
            "clean.txt": b"ok\n",
            "bad1.txt": b"a\r\nb\r\nc",
            "dir/bad2.md": b"x\ny\r\nz\n",
        })

        result = self.run_checker()

        self.assert_result(result, 1)
        self.assert_output_contains(
            result,
            "::error::CRLF line endings in committed file 'bad1.txt': "
            "2 CRLF sequences, 3 total lines",
        )
        self.assert_output_contains(
            result,
            "::error::CRLF line endings in committed file 'dir/bad2.md': "
            "1 CRLF sequences, 3 total lines",
        )
        self.assert_output_contains(
            result,
            "Line-ending check: 3 files inspected, "
            "0 binary skipped, 2 violations.",
        )

    def test_ignores_working_tree_and_staged_crlf(self):
        self.commit({"tracked.txt": b"clean\n"})

        # Dirty working tree with CRLF on tracked file.
        (self.repo / "tracked.txt").write_bytes(b"dirty\r\nworking\r\n")
        # Staged (uncommitted) CRLF file.
        (self.repo / "staged.txt").write_bytes(b"staged\r\ncrlf\r\n")
        git(self.repo, "-c", "core.autocrlf=false", "add", "staged.txt")

        result = self.run_checker()

        self.assert_result(result, 0)
        self.assert_no_error_annotation(result)
        self.assert_output_contains(
            result,
            "1 files inspected, 0 binary skipped, 0 violations.",
        )

    def test_duplicate_blob_oids_checked_for_every_path(self):
        shared = b"dup\r\ncontent\r\n"
        self.commit({"copy1.txt": shared, "copy2.txt": shared})

        result = self.run_checker()

        self.assert_result(result, 1)
        self.assert_output_contains(result, "committed file 'copy1.txt'")
        self.assert_output_contains(result, "committed file 'copy2.txt'")
        self.assert_output_contains(
            result,
            "2 files inspected, 0 binary skipped, 2 violations.",
        )

    def test_binary_sniff_boundary_late_nul_fails(self):
        self.commit({
            "clean.txt": b"ok\n",
            "binary_early_nul.bin": b"hdr\x00\r\nbody\r\n",
        })

        result = self.run_checker()
        self.assert_result(result, 0)
        self.assert_no_error_annotation(result)
        self.assert_output_contains(
            result,
            "1 files inspected, 1 binary skipped, 0 violations.",
        )

        # A blob whose first NUL is at offset BINARY_SNIFF_BYTES (8000) is not
        # treated as binary and must fail on CRLF.
        late_nul = b"x" * cle.BINARY_SNIFF_BYTES + b"\x00\r\n"
        self.replace_blob("late_nul.txt", late_nul)

        result_late = self.run_checker()
        self.assert_result(result_late, 1)
        self.assert_output_contains(
            result_late,
            "committed file 'late_nul.txt'",
        )

    def test_unborn_head_returns_inspection_error(self):
        result = self.run_checker()

        self.assert_result(result, 2)
        self.assert_output_contains(
            result,
            "::error::line-ending inspection incomplete:",
        )

    def test_all_binary_repo_returns_inspection_error(self):
        self.commit({"only.bin": b"\x00\x01\r\n"})

        result = self.run_checker()

        self.assert_result(result, 2)
        self.assert_output_contains(result, "no text blobs were inspected")

    def test_run_git_success_and_inspection_error(self):
        with working_directory(self.repo):
            self.assertEqual(
                cle.run_git(["rev-parse", "--is-inside-work-tree"]).strip(),
                b"true",
            )

        with tempfile.TemporaryDirectory() as directory:
            with working_directory(Path(directory)):
                with self.assertRaisesRegex(
                    cle.InspectionError,
                    r"git ls-tree -r -z HEAD failed",
                ):
                    cle.run_git(["ls-tree", "-r", "-z", "HEAD"])

    def test_committed_blobs_attribute_values_and_blob_contents(self):
        self.commit({
            ".gitattributes": (
                b"exempt.txt -text\n"
                b"asset.bin binary\n"
                b"auto.md text=auto\n"
            ),
            "exempt.txt": b"keep\r\ncrlf\r\n",
            "asset.bin": b"\x00\x01\x02",
            "auto.md": b"hello\n",
            "nested/file with spaces.txt": b"",
        })

        with working_directory(self.repo):
            self.assertEqual(cle.attribute_values([], b"text"), {})
            self.assertEqual(cle.blob_contents([]), {})

            entries = cle.committed_blobs()
            by_path = {path: oid for oid, path in entries}
            self.assertEqual(
                set(by_path),
                {
                    b".gitattributes",
                    b"exempt.txt",
                    b"asset.bin",
                    b"auto.md",
                    b"nested/file with spaces.txt",
                },
            )

            paths = list(by_path.keys())
            text_attrs = cle.attribute_values(paths, b"text")
            binary_attrs = cle.attribute_values(paths, b"binary")
            self.assertEqual(text_attrs[b"exempt.txt"], b"unset")
            self.assertEqual(text_attrs[b"auto.md"], b"auto")
            self.assertEqual(
                text_attrs[b"nested/file with spaces.txt"],
                b"unspecified",
            )
            self.assertEqual(binary_attrs[b"asset.bin"], b"set")
            self.assertEqual(binary_attrs[b"auto.md"], b"unspecified")

            contents = cle.blob_contents(list(by_path.values()))
            self.assertEqual(contents[by_path[b"asset.bin"]], b"\x00\x01\x02")
            self.assertEqual(
                contents[by_path[b"nested/file with spaces.txt"]],
                b"",
            )
            self.assertEqual(contents[by_path[b"auto.md"]], b"hello\n")

    def test_main_direct_return_codes(self):
        self.commit({"ok.txt": b"clean\n"})

        with working_directory(self.repo):
            stdout = io.StringIO()
            stderr = io.StringIO()
            with (
                contextlib.redirect_stdout(stdout),
                contextlib.redirect_stderr(stderr),
            ):
                code = cle.main()
            self.assertEqual(code, 0)
            self.assertIn("0 violations.", stdout.getvalue())
            self.assertEqual(stderr.getvalue(), "")

            self.replace_blob("ok.txt", b"broken\r\n")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with (
                contextlib.redirect_stdout(stdout),
                contextlib.redirect_stderr(stderr),
            ):
                code = cle.main()
            self.assertEqual(code, 1)
            self.assertIn(
                "::error::CRLF line endings in committed file 'ok.txt'",
                stderr.getvalue(),
            )


class LineEndingHelperTests(unittest.TestCase):

    def test_looks_binary_sniff_boundary(self):
        cases = [
            ("empty", b"", False),
            ("plain_text", b"plain ascii text\nsecond line\n", False),
            ("leading_nul", b"\x00leading nul", True),
            (
                "nul_at_7999",
                b"a" * (cle.BINARY_SNIFF_BYTES - 1) + b"\x00",
                True,
            ),
            (
                "nul_at_8000",
                b"a" * cle.BINARY_SNIFF_BYTES + b"\x00",
                False,
            ),
        ]
        for label, payload, expected in cases:
            with self.subTest(label=label):
                self.assertIs(cle.looks_binary(payload), expected)

    def test_line_count_variants(self):
        cases = [
            (b"", 0),
            (b"\n", 1),
            (b"single unterminated", 1),
            (b"single terminated\n", 1),
            (b"one\ntwo\n", 2),
            (b"one\ntwo", 2),
            (b"one\r\ntwo\r\nthree", 3),
        ]
        for payload, expected in cases:
            with self.subTest(payload=payload):
                self.assertEqual(cle.line_count(payload), expected)

    def test_error_writes_github_annotation_to_stderr(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            cle.error("sample failure")
        self.assertEqual(stdout.getvalue(), "")
        self.assertEqual(stderr.getvalue(), "::error::sample failure\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
