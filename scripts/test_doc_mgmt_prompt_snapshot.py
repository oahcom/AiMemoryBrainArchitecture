#!/usr/bin/env python3
"""Unit tests for the narrow fail-closed prompt-snapshot.baseline DM-01 exemption."""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_document_management as gate  # noqa: E402
from test_check_document_management import _git, _repo  # noqa: E402


def _run_gate(root: Path, *args: str) -> tuple[int, str]:
    buf = io.StringIO()
    old_argv = sys.argv
    try:
        sys.argv = ["check_document_management.py", "--root", str(root), *args]
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code = gate.main()
    except SystemExit as exc:
        code = int(exc.code) if isinstance(exc.code, int) else 1
    finally:
        sys.argv = old_argv
    return code, buf.getvalue()


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _add_prompt_snapshot_scope(root: Path, *, reason: str = "Immutable historical prompt snapshots.", reason_zh: str = "不可变历史提示词快照。") -> None:
    reg_path = root / "00-governance/document-scope-registry.yaml"
    reg_text = reg_path.read_text(encoding="utf-8")
    addition = f"""  prompt-snapshot:
    baseline:
      - "14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.en.md"
      - "14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.zh-CN.md"
    include:
      - "14-ai-development/prompts/**"
    exclude: []
    reason: {reason!r}
    reason_zh: {reason_zh!r}
"""
    if "categorized_scopes: {}" in reg_text:
        reg_text = reg_text.replace("categorized_scopes: {}", "categorized_scopes:\n" + addition, 1)
    elif "categorized_scopes:" in reg_text:
        reg_text = reg_text.rstrip() + "\n" + addition
    else:
        reg_text = reg_text.rstrip() + "\ncategorized_scopes:\n" + addition
    reg_path.write_text(reg_text, encoding="utf-8")


def _build_repo(root: Path, *, reason: str = "Immutable historical prompt snapshots.", reason_zh: str = "不可变历史提示词快照。") -> str:
    _write(
        root / "14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.en.md",
        "# Prompt v1 EN\nOriginal immutable snapshot.\n",
    )
    _write(
        root / "14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.zh-CN.md",
        "# Prompt v1 ZH\n原始不可变快照。\n",
    )
    _add_prompt_snapshot_scope(root, reason=reason, reason_zh=reason_zh)
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "config", "user.name", "Test User")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    return _git(root, "rev-parse", "HEAD")


class PromptSnapshotExemptionTest(unittest.TestCase):
    def test_prompt_snapshot_baseline_exempt_in_incremental_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            base_sha = _build_repo(root)
            _write(
                root / "14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.en.md",
                "# Prompt v1 EN\nRestored immutable snapshot.\n",
            )
            _write(
                root / "14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.zh-CN.md",
                "# Prompt v1 ZH\n还原后的不可变快照。\n",
            )
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "restore v1")
            code, out = _run_gate(root, "--require-changed", base_sha)
            self.assertEqual(code, 0, out)
            self.assertNotIn("DM-01 missing document_metadata block", out)

    def test_unlisted_prompt_and_ordinary_doc_still_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            base_sha = _build_repo(root)
            _write(
                root / "14-ai-development/prompts/global/new-prompt-v2.en.md",
                "# New prompt without metadata\n",
            )
            _write(
                root / "00-governance/unclassified.md",
                "# Ordinary doc without metadata\n",
            )
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "add unclassified")
            code, out = _run_gate(root, "--require-changed", base_sha)
            self.assertEqual(code, 1, out)
            self.assertIn(
                "DM-01 missing document_metadata block: 14-ai-development/prompts/global/new-prompt-v2.en.md",
                out,
            )
            self.assertIn(
                "DM-01 missing document_metadata block: 00-governance/unclassified.md",
                out,
            )

    def test_strict_mode_still_requires_metadata_for_prompt_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            _build_repo(root)
            code, out = _run_gate(root, "--strict")
            self.assertEqual(code, 1, out)
            self.assertIn(
                "DM-01 missing document_metadata block: 14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.en.md",
                out,
            )

    def test_invalid_prompt_snapshot_declaration_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            base_sha = _build_repo(root, reason="", reason_zh="")
            _write(
                root / "14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.en.md",
                "# Prompt v1 EN\nRestored.\n",
            )
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "touch v1")
            code, out = _run_gate(root, "--require-changed", base_sha)
            self.assertEqual(code, 1, out)
            self.assertIn(
                "DM-01 missing document_metadata block: 14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.en.md",
                out,
            )


if __name__ == "__main__":
    unittest.main()
