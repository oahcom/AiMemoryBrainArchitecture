#!/usr/bin/env python3
"""Contract unit and CLI tests for scripts/check_source_revision_pointers.py."""

from __future__ import annotations

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = REPO_ROOT / "scripts"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
try:
    from scripts import check_source_revision_pointers as mod
except ImportError:
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    import check_source_revision_pointers as mod  # type: ignore[no-redef]

SHA_A = "a" * 40
SHA_B = "b" * 40
SHA_C = "c" * 40


def _run_git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=repo,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=True,
    )
    return proc.stdout.strip()


def _init_git_repo(repo: Path) -> None:
    _run_git(repo, "init")
    _run_git(repo, "config", "user.name", "Test Bot")
    _run_git(repo, "config", "user.email", "test-bot@example.com")


def _write_file(repo: Path, rel_path: str, content: str) -> Path:
    target = repo / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8", newline="\n")
    return target


def _commit_all(repo: Path, message: str) -> str:
    _run_git(repo, "add", "-A")
    _run_git(repo, "commit", "-m", message)
    return _run_git(repo, "rev-parse", "HEAD")


def _run_main(argv: list[str]) -> tuple[int, str, str]:
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    with (
        contextlib.redirect_stdout(stdout_buf),
        contextlib.redirect_stderr(stderr_buf),
    ):
        rc = mod.main(argv)
    return rc, stdout_buf.getvalue(), stderr_buf.getvalue()


class TestLinkAndRegexHelpers(unittest.TestCase):
    def test_doc_roots_returns_en_and_zh_cn(self) -> None:
        root = Path("/tmp/example-repo")
        self.assertEqual(
            mod.doc_roots(root),
            (root / "docs" / "en", root / "docs" / "zh-CN"),
        )

    def test_repo_relative_posix_normalizes_and_rejects_escapes(self) -> None:
        self.assertEqual(
            mod.repo_relative_posix("docs/en/guide.md", "../specs/a.md#sec-1"),
            "docs/specs/a.md",
        )
        self.assertEqual(
            mod.repo_relative_posix("docs/en/sub/doc.md", "../../my%20file.md"),
            "docs/my file.md",
        )
        for bad_link in (
            "",
            "   ",
            "#only-fragment",
            "https://example.com/a.md",
            "http://example.com/a.md",
            "//cdn.example.com/a.md",
            "/etc/passwd",
            "../../../outside.md",
            "../..",
        ):
            self.assertIsNone(
                mod.repo_relative_posix("docs/en/guide.md", bad_link),
                f"expected None for {bad_link!r}",
            )

    def test_repo_relative_filesystem_resolves_and_blocks_escape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            doc = _write_file(root, "docs/en/guide.md", "# guide\n")
            _write_file(root, "specs/my spec.md", "# spec\n")
            self.assertEqual(
                mod.repo_relative(root, doc, "../../specs/my%20spec.md#top"),
                "specs/my spec.md",
            )
            self.assertIsNone(mod.repo_relative(root, doc, "https://x.test/a"))
            self.assertIsNone(mod.repo_relative(root, doc, "//x.test/a"))
            self.assertIsNone(mod.repo_relative(root, doc, "#frag"))
            self.assertIsNone(mod.repo_relative(root, doc, "../../../../etc/passwd"))

    def test_source_lines_and_sha_regex_contract(self) -> None:
        text = "\n".join(
            [
                "- Source: [Spec](../../specs/a.md)",
                "  - 源规范：[规范](../../specs/b.md)",
                "- 对应完整源规范: [完整](../../specs/c.md)",
                "- Unrelated: [Other](../../specs/d.md)",
            ]
        )
        self.assertEqual(len(mod.source_lines(text)), 3)
        self.assertIsNotNone(mod.SHA_RE.fullmatch(SHA_A))
        for invalid in ("A" * 40, "a" * 39, "a" * 41, "main", "HEAD", "v1.2"):
            self.assertIsNone(mod.SHA_RE.fullmatch(invalid))


class TestScanDocumentsContract(unittest.TestCase):
    def test_bilingual_accurate_pointers_pass(self) -> None:
        docs = [
            (
                "docs/en/a.md",
                f"- Source: [A](../../specs/a.md)\n- Source revision: {SHA_A}\n",
            ),
            (
                "docs/zh-CN/b.md",
                f"- 对应完整源规范：[B](../../specs/b.md)\n- 源文件版本：{SHA_B}\n",
            ),
        ]
        blobs = {"specs/a.md": SHA_A, "specs/b.md": SHA_B}
        totals, details, bad = mod._scan_documents(
            docs, blobs.get, mod.repo_relative_posix
        )
        self.assertEqual(totals["pointers"], 2)
        self.assertEqual(totals["accurate"], 2)
        self.assertEqual(totals["stale"], 0)
        self.assertEqual(bad, [])
        self.assertTrue(any("ACCURATE docs/en/a.md:2 -> specs/a.md" in d for d in details))
        self.assertTrue(any("ACCURATE docs/zh-CN/b.md:2 -> specs/b.md" in d for d in details))

    def test_multi_pair_document_order_pairing(self) -> None:
        doc_text = "\n".join(
            [
                "- Source: [First](../../specs/first.md)",
                f"- Source revision: {SHA_A}",
                "- Source: [Second](../../specs/second.md)",
                f"- Source revision: {SHA_B}",
            ]
        )
        blobs = {"specs/first.md": SHA_A, "specs/second.md": SHA_B}
        totals, _, bad = mod._scan_documents(
            [("docs/en/multi.md", doc_text)], blobs.get, mod.repo_relative_posix
        )
        self.assertEqual(totals["pointers"], 2)
        self.assertEqual(totals["accurate"], 2)
        self.assertEqual(bad, [])

        # Mutate only second blob: first stays accurate, second becomes STALE.
        blobs_stale = {"specs/first.md": SHA_A, "specs/second.md": SHA_C}
        totals2, _, bad2 = mod._scan_documents(
            [("docs/en/multi.md", doc_text)], blobs_stale.get, mod.repo_relative_posix
        )
        self.assertEqual(totals2["accurate"], 1)
        self.assertEqual(totals2["stale"], 1)
        self.assertEqual(len(bad2), 1)
        self.assertEqual(
            bad2[0][0],
            ("STALE", "docs/en/multi.md", "specs/second.md", SHA_B, SHA_C),
        )

    def test_non_blob_reference_fails_and_preserves_pair_alignment(self) -> None:
        doc_text = "\n".join(
            [
                "- Source: [First](../../specs/first.md)",
                "- Source revision: main",
                "- Source: [Second](../../specs/second.md)",
                f"- Source revision: {SHA_B}",
            ]
        )
        blobs = {"specs/first.md": SHA_A, "specs/second.md": SHA_B}
        totals, details, bad = mod._scan_documents(
            [("docs/en/movable.md", doc_text)], blobs.get, mod.repo_relative_posix
        )
        self.assertEqual(totals["non_blob_reference"], 1)
        self.assertEqual(totals["pointers"], 1)
        self.assertEqual(totals["accurate"], 1)
        self.assertEqual(len(bad), 1)
        self.assertEqual(bad[0][0], ("NON_BLOB_REFERENCE", "docs/en/movable.md", "main"))
        self.assertTrue(any("NON_BLOB_REFERENCE docs/en/movable.md:2 -> main" in d for d in details))

    def test_unresolved_missing_source_line_or_missing_blob(self) -> None:
        doc_missing_source = f"- Source revision: {SHA_A}\n"
        totals, _, bad = mod._scan_documents(
            [("docs/en/orphan.md", doc_missing_source)],
            {}.get,
            mod.repo_relative_posix,
        )
        self.assertEqual(totals["unresolved"], 1)
        self.assertEqual(
            bad[0][0], ("UNRESOLVED", "docs/en/orphan.md", "NO_SOURCE_LINK", SHA_A)
        )

        doc_missing_blob = (
            f"- Source: [Ghost](../../specs/ghost.md)\n- Source revision: {SHA_A}\n"
        )
        totals2, _, bad2 = mod._scan_documents(
            [("docs/en/ghost.md", doc_missing_blob)],
            {}.get,
            mod.repo_relative_posix,
        )
        self.assertEqual(totals2["unresolved"], 1)
        self.assertEqual(
            bad2[0][0], ("UNRESOLVED", "docs/en/ghost.md", "specs/ghost.md", SHA_A)
        )

    def test_dereferenced_valid_bad_and_mixed_with_live_pair(self) -> None:
        # Uses links[-1] from the DEREFERENCED source line, and does not shift live_sources.
        doc_text = "\n".join(
            [
                "- Source: [Old](../../specs/old.md) DEREFERENCED -> [New](../../specs/new.md)",
                "- Source revision: DEREFERENCED (retired)",
                "- Source: [Live](../../specs/live.md)",
                f"- Source revision: {SHA_A}",
            ]
        )
        blobs = {"specs/new.md": SHA_B, "specs/live.md": SHA_A}
        totals, details, bad = mod._scan_documents(
            [("docs/en/mixed.md", doc_text)], blobs.get, mod.repo_relative_posix
        )
        self.assertEqual(totals["pointers"], 2)
        self.assertEqual(totals["dereferenced"], 1)
        self.assertEqual(totals["accurate"], 1)
        self.assertEqual(totals["bad_dereference"], 0)
        self.assertEqual(bad, [])
        self.assertTrue(any("DEREFERENCED docs/en/mixed.md:2 -> specs/new.md" in d for d in details))

        # Missing surviving replacement blob -> BAD_DEREFERENCE.
        totals_missing, _, bad_missing = mod._scan_documents(
            [("docs/en/mixed.md", doc_text)],
            {"specs/live.md": SHA_A}.get,
            mod.repo_relative_posix,
        )
        self.assertEqual(totals_missing["bad_dereference"], 1)
        self.assertEqual(
            bad_missing[0][0], ("BAD_DEREFERENCE", "docs/en/mixed.md", "specs/new.md")
        )

        # No DEREFERENCED source link at all -> alternative_missing=NO_LINK.
        doc_no_link = "- Source revision: DEREFERENCED\n"
        totals_nolink, _, bad_nolink = mod._scan_documents(
            [("docs/en/nolink.md", doc_no_link)], {}.get, mod.repo_relative_posix
        )
        self.assertEqual(totals_nolink["bad_dereference"], 1)
        self.assertEqual(
            bad_nolink[0][0], ("BAD_DEREFERENCE", "docs/en/nolink.md", "NO_LINK")
        )


class TestGitRepoAndCliRatchet(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.repo = Path(self._tmpdir.name).resolve()
        _init_git_repo(self.repo)

    def test_cli_pass_fail_and_ignores_non_bilingual_docs(self) -> None:
        _write_file(self.repo, "specs/core.md", "# Core v1\n")
        _commit_all(self.repo, "add core spec")
        core_sha = mod.git_blob(self.repo, "specs/core.md")
        self.assertIsNotNone(core_sha)
        assert core_sha is not None
        self.assertIsNone(mod.git_blob(self.repo, "specs/does-not-exist.md"))

        _write_file(
            self.repo,
            "docs/en/core.md",
            f"- Source: [Core](../../specs/core.md)\n- Source revision: {core_sha}\n",
        )
        # Outside docs/en and docs/zh-CN: must be ignored even with a bad pointer.
        _write_file(
            self.repo,
            "docs/other/ignored.md",
            "- Source: [Core](../../specs/core.md)\n- Source revision: HEAD\n",
        )
        _commit_all(self.repo, "add accurate en pointer")

        rc, out, err = _run_main(["--root", str(self.repo)])
        self.assertEqual(rc, 0, f"stderr={err}\nstdout={out}")
        self.assertIn("SOURCE_POINTER_SCAN", out)
        self.assertIn("POINTERS=1", out)
        self.assertIn("ACCURATE=1", out)
        self.assertIn("BAD=0", out)

        # Uncommitted edit introducing a stale pointer in working tree must fail.
        _write_file(
            self.repo,
            "docs/zh-CN/core.md",
            f"- 源规范：[Core](../../specs/core.md)\n- 源版本：{SHA_B}\n",
        )
        rc2, out2, _ = _run_main(["--root", str(self.repo)])
        self.assertEqual(rc2, 1)
        self.assertIn("STALE=1", out2)
        self.assertIn("BAD=1", out2)

    def test_base_ref_ratchet_grandfathers_debt_and_catches_regressions(self) -> None:
        _write_file(self.repo, "specs/s1.md", "# S1 v1\n")
        _write_file(self.repo, "specs/s2.md", "# S2 v1\n")
        _commit_all(self.repo, "add specs")
        s1_sha = mod.git_blob(self.repo, "specs/s1.md")
        s2_sha = mod.git_blob(self.repo, "specs/s2.md")
        assert s1_sha is not None and s2_sha is not None

        # Base commit carries 1 pre-existing stale pointer.
        _write_file(
            self.repo,
            "docs/en/s1.md",
            f"- Source: [S1](../../specs/s1.md)\n- Source revision: {SHA_A}\n",
        )
        base_commit = _commit_all(self.repo, "base with one stale pointer")

        # Without --base-ref: fails with exit 1.
        rc_strict, out_strict, _ = _run_main(["--root", str(self.repo)])
        self.assertEqual(rc_strict, 1)
        self.assertIn("BAD=1", out_strict)

        # With --base-ref: identical debt is grandfathered -> exit 0.
        rc_gf, out_gf, err_gf = _run_main(
            ["--root", str(self.repo), "--base-ref", base_commit]
        )
        self.assertEqual(rc_gf, 0, f"stderr={err_gf}\nstdout={out_gf}")
        self.assertIn(f"BASE_REF={base_commit}", out_gf)
        self.assertIn("BASE_BAD=1", out_gf)
        self.assertIn("GRANDFATHERED_BAD=1", out_gf)
        self.assertIn("NEW_BAD=0", out_gf)
        self.assertIn("GRANDFATHERED_BASE_DEBT STALE docs/en/s1.md:2", out_gf)

        # Adding a second bad pointer fails closed with NEW_BAD=1.
        _write_file(
            self.repo,
            "docs/en/s2.md",
            "- Source: [S2](../../specs/s2.md)\n- Source revision: main\n",
        )
        rc_reg, out_reg, _ = _run_main(
            ["--root", str(self.repo), "--base-ref", base_commit]
        )
        self.assertEqual(rc_reg, 1)
        self.assertIn("GRANDFATHERED_BAD=1", out_reg)
        self.assertIn("NEW_BAD=1", out_reg)
        self.assertIn("NEW_BAD_POINTER NON_BLOB_REFERENCE docs/en/s2.md:2", out_reg)

        # Fixing both pointers passes with GRANDFATHERED_BAD=0, NEW_BAD=0.
        _write_file(
            self.repo,
            "docs/en/s1.md",
            f"- Source: [S1](../../specs/s1.md)\n- Source revision: {s1_sha}\n",
        )
        _write_file(
            self.repo,
            "docs/en/s2.md",
            f"- Source: [S2](../../specs/s2.md)\n- Source revision: {s2_sha}\n",
        )
        rc_fix, out_fix, _ = _run_main(
            ["--root", str(self.repo), "--base-ref", base_commit]
        )
        self.assertEqual(rc_fix, 0)
        self.assertIn("BASE_BAD=1", out_fix)
        self.assertIn("GRANDFATHERED_BAD=0", out_fix)
        self.assertIn("NEW_BAD=0", out_fix)

    def test_base_ref_fails_closed_on_invalid_or_unresolvable_ref(self) -> None:
        _write_file(self.repo, "README.md", "# empty\n")
        _commit_all(self.repo, "init")

        for bad_ref in ("", "   ", mod.ZERO_SHA, "refs/heads/nonexistent-ref"):
            rc, out, err = _run_main(
                ["--root", str(self.repo), "--base-ref", bad_ref]
            )
            self.assertEqual(rc, 2, f"ref={bad_ref!r} out={out!r} err={err!r}")
            self.assertIn("ERROR: base-ref ratchet failed closed:", err)


class TestGitPlumbingErrorPaths(unittest.TestCase):
    def test_read_git_blobs_empty_and_malformed_outputs_fail_closed(self) -> None:
        root = Path("/tmp")
        self.assertEqual(mod._read_git_blobs(root, []), [])

        cases = [
            subprocess.CompletedProcess(["git"], 1, stdout=b"", stderr=b"boom"),
            subprocess.CompletedProcess(["git"], 0, stdout=b"no-newline"),
            subprocess.CompletedProcess(["git"], 0, stdout=f"{SHA_A} missing\n".encode()),
            subprocess.CompletedProcess(["git"], 0, stdout=f"{SHA_A} blob 10\nhi".encode()),
        ]
        for proc in cases:
            with mock.patch.object(mod.subprocess, "run", return_value=proc):
                with self.assertRaises(mod.BaseRefError):
                    mod._read_git_blobs(root, [SHA_A])

    def test_scan_git_ref_ls_tree_errors_fail_closed(self) -> None:
        root = Path("/tmp")
        bad_ls_tree_outputs = [
            subprocess.CompletedProcess(["git"], 1, stdout=b"", stderr=b"err"),
            subprocess.CompletedProcess(["git"], 0, stdout=b"no-tab-separator\0"),
            subprocess.CompletedProcess(["git"], 0, stdout=b"100644 blob\tREADME.md\0"),
        ]
        for proc in bad_ls_tree_outputs:
            with (
                mock.patch.object(mod, "_resolve_git_commit", return_value=SHA_A),
                mock.patch.object(mod.subprocess, "run", return_value=proc),
            ):
                with self.assertRaises(mod.BaseRefError):
                    mod.scan_git_ref(root, "HEAD")


if __name__ == "__main__":
    unittest.main()
