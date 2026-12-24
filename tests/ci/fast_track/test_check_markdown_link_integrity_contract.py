#!/usr/bin/env python3
"""Stdlib-only contract tests for scripts/ci/check_markdown_link_integrity.py."""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PATH = REPO_ROOT / "scripts" / "ci" / "check_markdown_link_integrity.py"
SUBPROCESS_TIMEOUT = 30


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "check_markdown_link_integrity_under_test",
        SCRIPT_PATH,
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = _load_module()


class MarkdownMaskAndExtractionContractTests(unittest.TestCase):
    """Verify code-masking and link-extraction boundary rules."""

    def test_fence_length_marker_and_indentation_contract(self) -> None:
        markdown = (
            "````markdown\n"
            "[in-4-backticks](ignored1.md)\n"
            "```\n"
            "[still-in-4-backticks](ignored2.md)\n"
            "~~~~\n"
            "[mismatched-tilde](ignored3.md)\n"
            "````\n"
            "   ~~~text\n"
            "[indented-3-spaces](ignored4.md)\n"
            "   ~~~~~\n"
            "    ```\n"
            "[indented-4-not-fence](kept1.md)\n"
            "    ```\n"
            "[outside](kept2.md)\n"
        )
        masked = MOD.mask_code(markdown)
        self.assertEqual(
            len(masked.splitlines(keepends=True)),
            len(markdown.splitlines(keepends=True)),
        )
        self.assertEqual(
            MOD.extract_markdown_references(markdown),
            {"kept1.md", "kept2.md"},
        )

    def test_inline_code_and_angle_bracket_extraction_policy(self) -> None:
        markdown = (
            "Inline ``code with `tick` and [skip](skip1.md)`` end.\n"
            "Single `[skip2](skip2.md)` span.\n"
            "[inline-angle](<angle-inline.md>)\n"
            "[inline-brace]({var}/path.md)\n"
            "[titled-dq](doc1.md \"Title\")\n"
            "[titled-sq](doc2.md 'Title')\n"
            "[titled-paren](doc3.md (Title))\n"
            "[unquoted-prose](not-a-link extra)\n"
            "[ref-angle]: <ref-unwrapped.md> \"Title\"\n"
            "[ref-brace]: {placeholder}/doc.md\n"
            "[ref-plain]: ref-plain.md\n"
        )
        self.assertEqual(
            MOD.extract_markdown_references(markdown),
            {
                "doc1.md",
                "doc2.md",
                "doc3.md",
                "ref-unwrapped.md",
                "{placeholder}/doc.md",
                "ref-plain.md",
            },
        )


class TargetResolutionContractTests(unittest.TestCase):
    """Verify path normalization, directory resolution, and escape handling."""

    def test_valid_files_directories_and_non_path_targets_resolve(self) -> None:
        files = {"docs/guide.md", "docs/my file.md", "root.md"}
        directories = {"docs", "docs/sub"}

        valid_cases = [
            ("docs/index.md", "guide.md"),
            ("docs/index.md", "my%20file.md?lang=en#intro"),
            ("docs/sub/page.md", "/root.md"),
            ("docs/sub/page.md", "/docs"),
            ("docs/sub/page.md", "/docs/"),
            ("root.md", "docs/sub/"),
            ("root.md", "#only-fragment"),
            ("root.md", "?only-query=1"),
            ("root.md", "?#"),
            ("root.md", "   "),
            ("root.md", "https://example.com/x.md"),
            ("root.md", "mailto:user@example.com"),
            ("root.md", "custom+scheme-1.0://opaque"),
            ("root.md", "<placeholder>"),
            ("root.md", "{dynamic}/file.md"),
        ]
        for source_path, raw_target in valid_cases:
            with self.subTest(source=source_path, target=raw_target):
                self.assertIsNone(
                    MOD.resolve_markdown_target(
                        source_path, raw_target, files, directories
                    )
                )

    def test_escape_and_missing_targets_preserve_normalized_paths(self) -> None:
        files = {"a/b/doc.md"}
        directories = {"a", "a/b"}

        self.assertEqual(
            MOD.resolve_markdown_target(
                "a/b/doc.md", "../../../outside.md", files, directories
            ),
            "../outside.md",
        )
        self.assertEqual(
            MOD.resolve_markdown_target(
                "a/doc.md", "../..", files, directories
            ),
            "..",
        )
        self.assertEqual(
            MOD.resolve_markdown_target(
                "a/b/doc.md", "/../outside.md", files, directories
            ),
            "../outside.md",
        )
        self.assertEqual(
            MOD.resolve_markdown_target(
                "a/doc.md", "%2e%2e/%2e%2e/secret.md", files, directories
            ),
            "../secret.md",
        )
        self.assertEqual(
            MOD.resolve_markdown_target(
                "a/b/doc.md", "../missing.md#frag", files, directories
            ),
            "a/missing.md",
        )


class BaselineAndRatchetContractTests(unittest.TestCase):
    """Verify baseline validation, UTF-8 decoding, and ratchet diffing."""

    def test_read_baseline_validation_boundaries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            missing = root / "missing.txt"
            entries, err = MOD.read_baseline(missing)
            self.assertIsNone(entries)
            self.assertIn("baseline is missing", err or "")

            whitespace = root / "whitespace.txt"
            whitespace.write_text("   \n\t\n", encoding="utf-8")
            entries, err = MOD.read_baseline(whitespace)
            self.assertIsNone(entries)
            self.assertIn("baseline is empty", err or "")

            duplicate = root / "duplicate.txt"
            duplicate.write_text(
                "a.md\tmissing.md\na.md\tmissing.md\n",
                encoding="utf-8",
            )
            entries, err = MOD.read_baseline(duplicate)
            self.assertIsNone(entries)
            self.assertIn("duplicate entries", err or "")

            for name, body in [
                ("no_tab.txt", "a.md missing.md\n"),
                ("empty_src.txt", "\tmissing.md\n"),
                ("empty_dst.txt", "a.md\t\n"),
            ]:
                path = root / name
                path.write_text(body, encoding="utf-8")
                entries, err = MOD.read_baseline(path)
                self.assertIsNone(entries)
                self.assertIn("malformed entries", err or "")

            bad_utf8 = root / "bad_utf8.txt"
            bad_utf8.write_bytes(b"\xff\xfe\x00")
            entries, err = MOD.read_baseline(bad_utf8)
            self.assertIsNone(entries)
            self.assertIn("unable to read baseline", err or "")

            valid = root / "valid.txt"
            valid.write_text(
                "\na.md\tm1.md\n\nb.md\tm2.md\n",
                encoding="utf-8",
            )
            entries, err = MOD.read_baseline(valid)
            self.assertIsNone(err)
            self.assertEqual(entries, {"a.md\tm1.md", "b.md\tm2.md"})

    def test_decode_git_output_and_ratchet_ordering(self) -> None:
        with self.assertRaises(MOD.GitOutputDecodeError) as ctx:
            MOD.decode_git_output(b"\xff\xfe", "git show HEAD:bad.md")
        self.assertIn("git show HEAD:bad.md", str(ctx.exception))
        self.assertIn("utf-8", str(ctx.exception))

        errors = MOD.check_ratchet(
            {"z.md\tnew2.md", "a.md\tnew1.md", "keep.md\tsame.md"},
            {"keep.md\tsame.md", "y.md\told2.md", "b.md\told1.md"},
        )
        self.assertEqual(
            errors,
            [
                "new dangling Markdown reference: a.md -> new1.md",
                "new dangling Markdown reference: z.md -> new2.md",
                "baseline entry is no longer dangling; remove it from the baseline: b.md -> old1.md",
                "baseline entry is no longer dangling; remove it from the baseline: y.md -> old2.md",
            ],
        )


class CliGitRepoContractTests(unittest.TestCase):
    """End-to-end CLI contract tests against real temporary Git repositories."""

    def _run_git(self, repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args],
            cwd=repo,
            check=True,
            capture_output=True,
            text=True,
            timeout=SUBPROCESS_TIMEOUT,
        )

    def _write_files(self, repo: Path, files: dict[str, str | bytes]) -> None:
        for rel_path, content in files.items():
            full = repo / rel_path
            full.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, bytes):
                full.write_bytes(content)
            else:
                full.write_text(content, encoding="utf-8", newline="\n")

    def _init_repo(
        self,
        tmp_dir: str,
        files: dict[str, str | bytes],
    ) -> tuple[Path, Path]:
        repo = Path(tmp_dir) / "repo"
        repo.mkdir()
        self._run_git(repo, "init")
        self._run_git(repo, "config", "user.name", "Test Bot")
        self._run_git(repo, "config", "user.email", "test@example.com")

        script_copy = repo / "scripts" / "ci" / "check_markdown_link_integrity.py"
        script_copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SCRIPT_PATH, script_copy)

        self._write_files(repo, files)
        self._run_git(repo, "add", "-A")
        self._run_git(repo, "commit", "-m", "initial fixture")
        return repo, script_copy

    def _run_cli(
        self,
        repo: Path,
        script_copy: Path,
        *args: str,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-S", str(script_copy), *args],
            cwd=repo,
            capture_output=True,
            text=True,
            timeout=SUBPROCESS_TIMEOUT,
        )

    def test_cli_pass_fail_and_working_tree_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo, script_copy = self._init_repo(
                tmp,
                {
                    "docs/target.md": "# Target\n",
                    "docs/index.md": (
                        "[ok](target.md)\n"
                        "[dir](/docs/)\n"
                        "[known-dangling](legacy.md)\n"
                    ),
                    "scripts/ci/baselines/dangling-markdown-refs.txt": (
                        "docs/index.md\tlegacy.md\n"
                    ),
                },
            )

            passed = self._run_cli(repo, script_copy)
            self.assertEqual(passed.returncode, 0, passed.stderr)
            self.assertIn(
                "Markdown link integrity: PASS (1 pre-existing dangling references)",
                passed.stdout,
            )

            # Working-tree mutations (untracked rescue file or uncommitted broken link)
            # must not affect HEAD inspection because read_git_tree reads Git objects only.
            (repo / "docs" / "legacy.md").write_text("# Untracked\n", encoding="utf-8")
            (repo / "docs" / "index.md").write_text(
                "[uncommitted](does-not-exist.md)\n",
                encoding="utf-8",
            )
            isolated = self._run_cli(repo, script_copy)
            self.assertEqual(isolated.returncode, 0, isolated.stderr)

            # Committing a new dangling reference must fail with exit code 1.
            self._run_git(repo, "checkout", "--", "docs/index.md")
            (repo / "docs" / "legacy.md").unlink()
            self._write_files(
                repo,
                {
                    "docs/index.md": (
                        "[known-dangling](legacy.md)\n"
                        "[new-dangling](missing-new.md)\n"
                    )
                },
            )
            self._run_git(repo, "add", "docs/index.md")
            self._run_git(repo, "commit", "-m", "add dangling link")
            new_fail = self._run_cli(repo, script_copy)
            self.assertEqual(new_fail.returncode, 1)
            self.assertIn(
                "::error::new dangling Markdown reference: docs/index.md -> missing-new.md",
                new_fail.stderr,
            )

            # Fixing the baselined link without removing it from baseline must fail exit 1.
            self._write_files(
                repo,
                {"docs/index.md": "[ok](target.md)\n"},
            )
            self._run_git(repo, "add", "docs/index.md")
            self._run_git(repo, "commit", "-m", "fix baselined link")
            stale_fail = self._run_cli(repo, script_copy)
            self.assertEqual(stale_fail.returncode, 1)
            self.assertIn(
                "::error::baseline entry is no longer dangling; remove it from the baseline: "
                "docs/index.md -> legacy.md",
                stale_fail.stderr,
            )

    def test_cli_tree_flag_and_incomplete_exit_code_2_boundaries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo, script_copy = self._init_repo(
                tmp,
                {
                    "docs/a.md": "[dangling](old.md)\n",
                    "scripts/ci/baselines/dangling-markdown-refs.txt": (
                        "docs/a.md\told.md\n"
                    ),
                },
            )
            first_sha = self._run_git(repo, "rev-parse", "HEAD").stdout.strip()

            self._write_files(
                repo,
                {"docs/b.md": "[new-break](nope.md)\n"},
            )
            self._run_git(repo, "add", "docs/b.md")
            self._run_git(repo, "commit", "-m", "second commit with new break")

            self.assertEqual(self._run_cli(repo, script_copy).returncode, 1)
            hist_ok = self._run_cli(repo, script_copy, "--tree", first_sha)
            self.assertEqual(hist_ok.returncode, 0, hist_ok.stderr)

            bad_tree = self._run_cli(repo, script_copy, "--tree", "nonexistent-ref")
            self.assertEqual(bad_tree.returncode, 2)
            self.assertIn("::error::INCOMPLETE: unable to inspect Git tree", bad_tree.stderr)

            # Non-UTF-8 Markdown blob committed in Git must fail closed with exit code 2.
            self._write_files(repo, {"docs/bad_utf8.md": b"\xff\xfeinvalid"})
            self._run_git(repo, "add", "docs/bad_utf8.md")
            self._run_git(repo, "commit", "-m", "commit non-utf8 markdown")
            bad_utf8 = self._run_cli(repo, script_copy)
            self.assertEqual(bad_utf8.returncode, 2)
            self.assertIn("::error::INCOMPLETE:", bad_utf8.stderr)
            self.assertIn("git output decode failed", bad_utf8.stderr)

            # Missing baseline must fail closed with exit code 2.
            baseline = repo / "scripts" / "ci" / "baselines" / "dangling-markdown-refs.txt"
            baseline.unlink()
            missing_base = self._run_cli(repo, script_copy)
            self.assertEqual(missing_base.returncode, 2)
            self.assertIn("::error::INCOMPLETE: baseline is missing", missing_base.stderr)

    def test_write_baseline_dirty_refusal_growth_refusal_and_atomic_shrink(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            baseline_rel = "scripts/ci/baselines/dangling-markdown-refs.txt"
            initial_baseline = "docs/a.md\tmissing1.md\ndocs/b.md\tmissing2.md\n"
            repo, script_copy = self._init_repo(
                tmp,
                {
                    "docs/a.md": "[m1](missing1.md)\n",
                    "docs/b.md": "[m2](missing2.md)\n",
                    baseline_rel: initial_baseline,
                },
            )
            baseline_file = repo / baseline_rel

            # 1. Dirty working tree must refuse with exit code 2.
            untracked = repo / "untracked.txt"
            untracked.write_text("dirty\n", encoding="utf-8")
            dirty = self._run_cli(repo, script_copy, "--write-baseline")
            self.assertEqual(dirty.returncode, 2)
            self.assertIn("working tree is not clean", dirty.stderr)
            self.assertEqual(baseline_file.read_text(encoding="utf-8"), initial_baseline)
            untracked.unlink()

            # 2. Clean tree with a newly added dangling link must refuse growth (exit 2).
            self._write_files(
                repo,
                {"docs/c.md": "[m3](missing3.md)\n"},
            )
            self._run_git(repo, "add", "docs/c.md")
            self._run_git(repo, "commit", "-m", "add third dangling link")
            growth = self._run_cli(repo, script_copy, "--write-baseline")
            self.assertEqual(growth.returncode, 2)
            self.assertIn("this baseline may only shrink", growth.stderr)
            self.assertIn("+ docs/c.md\tmissing3.md", growth.stderr)
            self.assertEqual(baseline_file.read_text(encoding="utf-8"), initial_baseline)

            # 3. Clean tree where dangling refs strictly shrink must write atomically (exit 0).
            self._write_files(
                repo,
                {
                    "docs/b.md": "# Fixed\n",
                    "docs/c.md": "# Fixed\n",
                },
            )
            self._run_git(repo, "add", "docs/b.md", "docs/c.md")
            self._run_git(repo, "commit", "-m", "fix two dangling links")

            shrunk = self._run_cli(repo, script_copy, "--write-baseline")
            self.assertEqual(shrunk.returncode, 0, shrunk.stderr)
            self.assertIn("baseline written: 1 entries", shrunk.stdout)
            self.assertEqual(
                baseline_file.read_bytes(),
                b"docs/a.md\tmissing1.md\n",
            )
            leftovers = list(baseline_file.parent.glob("*.tmp"))
            self.assertEqual(leftovers, [])


if __name__ == "__main__":
    unittest.main()
