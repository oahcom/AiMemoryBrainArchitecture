"""Contract and boundary unit tests for scripts/ci/check_work_item_placeholders.py.

Pure Python 3.11 stdlib-only suite covering:
- Placeholder token grammar and deliberate prose/diff-hunk ceiling
- Value-slot normalization (list markers, wrapper depth cap, key: value parsing)
- Per-file violation reporting (POSIX paths, 1-based lines, CRLF/LF handling)
- Tree scanning scope, depth boundaries, deterministic ordering, symlinks, and
  fail-closed behavior on unreadable or invalid-UTF-8 files
- End-to-end CLI subprocess contracts ([sys.executable, "-S", ...]) against real
  temporary Git repositories (exit codes 0/1/2, stdout/stderr, GHA annotations)
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PATH = REPO_ROOT / "scripts" / "ci" / "check_work_item_placeholders.py"
WORK_ITEMS_REL = Path("14-ai-development/work-items")


def _load_gate_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "check_work_item_placeholders_under_test",
        SCRIPT_PATH,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module spec from {SCRIPT_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GATE = _load_gate_module()


def _run_git(repo_root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )


def _init_git_repo(repo_root: Path) -> None:
    _run_git(repo_root, "init")
    _run_git(repo_root, "config", "user.name", "Test Worker")
    _run_git(repo_root, "config", "user.email", "test-worker@example.invalid")


def _commit_all(repo_root: Path, message: str = "seed work items") -> None:
    _run_git(repo_root, "add", "-A")
    _run_git(repo_root, "commit", "--allow-empty", "-m", message)


def _run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-S", str(SCRIPT_PATH), *args],
        cwd=str(cwd) if cwd is not None else None,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


class TestModuleConstantsAndPlaceholderGrammar(unittest.TestCase):
    def test_module_constants_contract(self) -> None:
        self.assertEqual(GATE.WORK_ITEMS, "14-ai-development/work-items")
        self.assertEqual(GATE.FILE_GLOBS, ("*/session-evidence.md", "*/prompt-v*.md"))

    def test_is_placeholder_accepts_valid_tokens(self) -> None:
        valid_tokens = [
            "@@A@@",
            "@@0@@",
            "@@SESSION@@",
            "@@WORK_ITEM_ID@@",
            "@@owner.role:v1-draft_2@@",
            "@@2026-12-24:sha.head@@",
        ]
        for token in valid_tokens:
            with self.subTest(token=token):
                self.assertTrue(GATE.is_placeholder(token))

    def test_is_placeholder_rejects_malformed_and_embedded_tokens(self) -> None:
        invalid_tokens = [
            "",
            "@@@@",
            "@@ @@",
            "@@SESSION @@",
            "@@ SESSION@@",
            "@SESSION@",
            "@@@SESSION@@@",
            "@@SESSION/ID@@",
            "@@SESSION+ID@@",
            "@@SESSION$@@",
            "prefix @@SESSION@@",
            "@@SESSION@@ suffix",
            "@@A@@ @@B@@",
            "@@ -387,7 +387,7 @@",
            "@@SESSION@@\n",
            "6b0e7b83-580c-83ec-b0fb-7cab7a335e60",
        ]
        for token in invalid_tokens:
            with self.subTest(token=token):
                self.assertFalse(GATE.is_placeholder(token))


class TestValueSlotExtractionContract(unittest.TestCase):
    def test_list_markers_stripped_but_other_markdown_prefixes_preserved(self) -> None:
        for line in (
            "- @@SESSION@@",
            "* @@SESSION@@",
            "+ @@SESSION@@",
            "    -   @@SESSION@@",
            "\t*\t@@SESSION@@",
        ):
            with self.subTest(line=line):
                self.assertEqual(GATE.value_slot(line), "@@SESSION@@")
                self.assertTrue(GATE.is_placeholder(GATE.value_slot(line)))

        for non_list_line in (
            "1. @@SESSION@@",
            "> @@SESSION@@",
            "## @@SESSION@@",
            "--- @@SESSION@@",
        ):
            with self.subTest(line=non_list_line):
                self.assertFalse(GATE.is_placeholder(GATE.value_slot(non_list_line)))

    def test_wrapper_unwrapping_combinations_and_three_pass_ceiling(self) -> None:
        wrapped_cases = [
            ("**@@SESSION@@**", "@@SESSION@@"),
            ("__@@SESSION@@__", "@@SESSION@@"),
            ("`@@SESSION@@`", "@@SESSION@@"),
            ("```@@SESSION@@```", "@@SESSION@@"),
            ('"@@SESSION@@"', "@@SESSION@@"),
            ("'@@SESSION@@'", "@@SESSION@@"),
            ("**__'\"`@@SESSION@@`\"'__**", "@@SESSION@@"),
            # Three space-separated wrapper layers unwrap in 3 passes.
            ("` \" '__@@SESSION@@__' \" `", "@@SESSION@@"),
        ]
        for raw, expected in wrapped_cases:
            with self.subTest(raw=raw):
                slot = GATE.value_slot(raw)
                self.assertEqual(slot, expected)
                self.assertTrue(GATE.is_placeholder(slot))

        # Four space-separated wrapper layers exceed the 3-iteration cap.
        four_layers = "` \" ' ** @@SESSION@@ ** ' \" `"
        self.assertEqual(GATE.value_slot(four_layers), "** @@SESSION@@ **")
        self.assertFalse(GATE.is_placeholder(GATE.value_slot(four_layers)))

    def test_key_value_splitting_and_post_split_unwrapping(self) -> None:
        positive_cases = [
            "implementing_ai_session: @@SESSION@@",
            "- implementing_ai_session: `@@SESSION@@`",
            "* **implementing_ai_session**: \"__@@SESSION@@__\"",
            "+ **implementing_ai_session: `@@SESSION@@`**",
            "  implementing_ai_session:   '@@SESSION@@'  ",
            "review.session-id: ```@@REV_1@@```",
        ]
        for line in positive_cases:
            with self.subTest(line=line):
                self.assertTrue(GATE.is_placeholder(GATE.value_slot(line)))

        negative_cases = [
            # No space after colon -> not split as key-value.
            "implementing_ai_session:@@SESSION@@",
            # Backtick in key is excluded by ^[^:`]+:\s+.
            "`implementing_ai_session`: @@SESSION@@",
            # Empty key before colon.
            ": @@SESSION@@",
            # Splits only on the first ": ", so trailing token stays embedded.
            "meta: nested: @@SESSION@@",
            # Deliberate prose ceiling: placeholder embedded with surrounding text.
            "- Each file starts with `@@FILE@@ <repo-relative-path>`",
            "note: replace @@SESSION@@ before merging",
            "implementing_ai_session: @@SESSION@@ (pending)",
        ]
        for line in negative_cases:
            with self.subTest(line=line):
                self.assertFalse(GATE.is_placeholder(GATE.value_slot(line)))


class TestViolationsInContract(unittest.TestCase):
    def test_violations_in_reports_posix_path_1_based_lines_and_mixed_eol(self) -> None:
        text = (
            "# Session Evidence\r\n"
            "\r\n"
            "implementing_ai_session: 6b0e7b83-580c-83ec-b0fb-7cab7a335e60\n"
            "  - `@@SESSION@@`  \r\n"
            "@@ -10,4 +10,5 @@ def ok():\n"
            "owner: **@@OWNER_ID@@**\n"
        )
        rel_path = Path("14-ai-development/work-items/AID-999/session-evidence.md")
        found = GATE.violations_in(rel_path, text)
        self.assertEqual(
            found,
            [
                "14-ai-development/work-items/AID-999/session-evidence.md:4: "
                "unresolved placeholder value: - `@@SESSION@@`",
                "14-ai-development/work-items/AID-999/session-evidence.md:6: "
                "unresolved placeholder value: owner: **@@OWNER_ID@@**",
            ],
        )

    def test_violations_in_empty_and_clean_inputs(self) -> None:
        rel_path = Path("14-ai-development/work-items/AID-000/prompt-v1.md")
        self.assertEqual(GATE.violations_in(rel_path, ""), [])
        self.assertEqual(GATE.violations_in(rel_path, "   \n\t\n"), [])
        clean = (
            "```diff\n"
            "@@ -1,2 +1,2 @@\n"
            "-old\n"
            "+new\n"
            "```\n"
            "- Protocol marker `@@FILE@@ <path>` in prose\n"
        )
        self.assertEqual(GATE.violations_in(rel_path, clean), [])


class TestScanTreeContract(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.work_items = self.root / WORK_ITEMS_REL
        self.work_items.mkdir(parents=True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write(self, rel: str, content: str) -> Path:
        target = self.work_items / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return target

    def test_scan_enforces_glob_scope_depth_and_ignores_directories(self) -> None:
        # Matched files (3 total)
        self._write("AID-001/session-evidence.md", "implementing_ai_session: ok\n")
        self._write("AID-001/prompt-v1.md", "task: clean\n")
        self._write("AID-001/prompt-v12-final.md", "reviewer: @@REV@@\n")

        # Ignored files with placeholders (wrong name or wrong depth)
        self._write("AID-001/manifest.yaml", "session: @@IGNORED_MANIFEST@@\n")
        self._write("AID-001/prompt.md", "@@IGNORED_PROMPT@@\n")
        self._write("AID-001/session-evidence-v2.md", "@@IGNORED_EVIDENCE@@\n")
        self._write("session-evidence.md", "@@IGNORED_SHALLOW@@\n")
        self._write("AID-001/nested/session-evidence.md", "@@IGNORED_DEEP@@\n")
        self._write("AID-001/nested/prompt-v1.md", "@@IGNORED_DEEP_PROMPT@@\n")

        # Directories matching file globs must be skipped by path.is_file()
        (self.work_items / "AID-DIR" / "session-evidence.md").mkdir(parents=True)
        (self.work_items / "AID-DIR" / "prompt-v1.md").mkdir(parents=True)

        found, scanned = GATE.scan(self.root)
        self.assertEqual(scanned, 3)
        self.assertEqual(len(found), 1)
        self.assertIn("AID-001/prompt-v12-final.md:1:", found[0])

    def test_scan_returns_violations_in_deterministic_sorted_order(self) -> None:
        self._write("AID-003/session-evidence.md", "`@@S3@@`\n")
        self._write("AID-001/prompt-v2.md", "`@@P1_2@@`\n")
        self._write("AID-001/prompt-v1.md", "`@@P1_1@@`\n")
        self._write("AID-002/session-evidence.md", "`@@S2@@`\n")

        found, scanned = GATE.scan(self.root)
        self.assertEqual(scanned, 4)
        self.assertEqual(
            [msg.split(":", 1)[0] for msg in found],
            [
                "14-ai-development/work-items/AID-001/prompt-v1.md",
                "14-ai-development/work-items/AID-001/prompt-v2.md",
                "14-ai-development/work-items/AID-002/session-evidence.md",
                "14-ai-development/work-items/AID-003/session-evidence.md",
            ],
        )

    def test_scan_empty_work_items_directory(self) -> None:
        found, scanned = GATE.scan(self.root)
        self.assertEqual(found, [])
        self.assertEqual(scanned, 0)

    def test_scan_fail_closed_on_invalid_utf8_and_continues_remaining_files(self) -> None:
        bad_file = self.work_items / "AID-001" / "session-evidence.md"
        bad_file.parent.mkdir(parents=True, exist_ok=True)
        bad_file.write_bytes(b"\xff\xfe\x80\x81")
        self._write("AID-002/prompt-v1.md", "session: @@LATER_VIOLATION@@\n")

        found, scanned = GATE.scan(self.root)
        self.assertEqual(scanned, 2)
        self.assertEqual(len(found), 2)
        self.assertIn("AID-001/session-evidence.md: cannot read:", found[0])
        self.assertIn("AID-002/prompt-v1.md:1: unresolved placeholder value:", found[1])

    def test_scan_fail_closed_on_unreadable_file(self) -> None:
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("root bypasses chmod 0o000 read restrictions")
        target = self._write("AID-PERM/session-evidence.md", "ok: resolved\n")
        target.chmod(0o000)
        try:
            found, scanned = GATE.scan(self.root)
        finally:
            target.chmod(0o644)

        self.assertEqual(scanned, 1)
        self.assertEqual(len(found), 1)
        self.assertIn("AID-PERM/session-evidence.md: cannot read:", found[0])

    def test_scan_handles_valid_and_broken_symlinks(self) -> None:
        external = self.root / "external-evidence.md"
        external.write_text("implementing_ai_session: @@LINKED_TOKEN@@\n", encoding="utf-8")

        item_dir = self.work_items / "AID-LINK"
        item_dir.mkdir(parents=True)
        (item_dir / "session-evidence.md").symlink_to(external)
        (item_dir / "prompt-v1.md").symlink_to(self.root / "does-not-exist.md")

        found, scanned = GATE.scan(self.root)
        # Valid symlink is a file (scanned & flagged); broken symlink is not a file.
        self.assertEqual(scanned, 1)
        self.assertEqual(len(found), 1)
        self.assertIn("AID-LINK/session-evidence.md:1:", found[0])
        self.assertIn("@@LINKED_TOKEN@@", found[0])


class TestCliSubprocessContract(unittest.TestCase):
    def test_cli_pass_against_real_git_repo_default_and_explicit_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            _init_git_repo(repo)
            item = repo / WORK_ITEMS_REL / "AID-2026-100"
            item.mkdir(parents=True)
            (item / "session-evidence.md").write_text(
                "## implementing_ai_session\n\n"
                "implementing_ai_session: 6b0e7b83-580c-83ec-b0fb-7cab7a335e60\n"
                "```diff\n@@ -1,2 +1,2 @@\n```\n",
                encoding="utf-8",
            )
            (item / "prompt-v1.md").write_text(
                "- Output format uses `@@FILE@@ <repo-relative-path>` headers.\n",
                encoding="utf-8",
            )
            _commit_all(repo)

            # Default --root "." from repo cwd
            proc_default = _run_cli(cwd=repo)
            self.assertEqual(proc_default.returncode, 0, msg=proc_default.stderr)
            self.assertEqual(
                proc_default.stdout.strip(),
                "WORK ITEM PLACEHOLDERS: PASS (2 file(s) scanned)",
            )
            self.assertEqual(proc_default.stderr, "")

            # Explicit --root path from outside repo cwd
            proc_explicit = _run_cli("--root", str(repo), cwd=Path(tmp))
            self.assertEqual(proc_explicit.returncode, 0, msg=proc_explicit.stderr)
            self.assertEqual(
                proc_explicit.stdout.strip(),
                "WORK ITEM PLACEHOLDERS: PASS (2 file(s) scanned)",
            )
            self.assertEqual(proc_explicit.stderr, "")

            # Relative --root path resolution
            proc_rel = _run_cli("--root", "./repo", cwd=Path(tmp))
            self.assertEqual(proc_rel.returncode, 0, msg=proc_rel.stderr)
            self.assertEqual(
                proc_rel.stdout.strip(),
                "WORK ITEM PLACEHOLDERS: PASS (2 file(s) scanned)",
            )

    def test_cli_fail_exit_1_with_github_actions_annotations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            _init_git_repo(repo)
            item = repo / WORK_ITEMS_REL / "AID-2026-566"
            item.mkdir(parents=True)
            (item / "session-evidence.md").write_text(
                "# Evidence\n\nimplementing_ai_session: @@SESSION@@\n",
                encoding="utf-8",
            )
            (item / "prompt-v2.md").write_text(
                "- `@@REVIEWER@@`\n",
                encoding="utf-8",
            )
            _commit_all(repo)

            proc = _run_cli("--root", str(repo))
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(proc.stdout, "")
            stderr_lines = proc.stderr.splitlines()
            self.assertEqual(len(stderr_lines), 3)
            self.assertEqual(
                stderr_lines[0],
                "::error::14-ai-development/work-items/AID-2026-566/prompt-v2.md:1: "
                "unresolved placeholder value: - `@@REVIEWER@@`",
            )
            self.assertEqual(
                stderr_lines[1],
                "::error::14-ai-development/work-items/AID-2026-566/session-evidence.md:3: "
                "unresolved placeholder value: implementing_ai_session: @@SESSION@@",
            )
            self.assertEqual(
                stderr_lines[2],
                "WORK ITEM PLACEHOLDERS: FAIL (2 violation(s) in 2 file(s))",
            )

    def test_cli_incomplete_exit_2_when_work_items_missing_or_not_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing_repo = Path(tmp) / "missing_repo"
            missing_repo.mkdir()
            _init_git_repo(missing_repo)
            _commit_all(missing_repo, "empty repo")

            proc_missing = _run_cli("--root", str(missing_repo))
            self.assertEqual(proc_missing.returncode, 2)
            self.assertEqual(proc_missing.stdout, "")
            self.assertIn(
                f"::error::INCOMPLETE: 14-ai-development/work-items is absent under "
                f"{missing_repo.resolve()}",
                proc_missing.stderr,
            )

            file_repo = Path(tmp) / "file_repo"
            (file_repo / "14-ai-development").mkdir(parents=True)
            (file_repo / WORK_ITEMS_REL).write_text("not a dir\n", encoding="utf-8")

            proc_file = _run_cli("--root", str(file_repo))
            self.assertEqual(proc_file.returncode, 2)
            self.assertEqual(proc_file.stdout, "")
            self.assertIn("::error::INCOMPLETE:", proc_file.stderr)

    def test_cli_fail_closed_exit_1_on_invalid_utf8_in_git_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "bad_utf8_repo"
            repo.mkdir()
            _init_git_repo(repo)
            item = repo / WORK_ITEMS_REL / "AID-2026-999"
            item.mkdir(parents=True)
            (item / "session-evidence.md").write_bytes(b"\x80\x81\xfe\xff")
            _commit_all(repo, "seed invalid utf8")

            proc = _run_cli("--root", str(repo))
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(proc.stdout, "")
            self.assertIn(
                "::error::14-ai-development/work-items/AID-2026-999/session-evidence.md: "
                "cannot read:",
                proc.stderr,
            )
            self.assertIn(
                "WORK ITEM PLACEHOLDERS: FAIL (1 violation(s) in 1 file(s))",
                proc.stderr,
            )


if __name__ == "__main__":
    unittest.main()
