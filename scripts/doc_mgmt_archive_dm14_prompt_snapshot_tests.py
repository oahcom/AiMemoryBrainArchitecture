#!/usr/bin/env python3
"""Prompt-snapshot exemption tests for DM-14 archive machine retirement."""
from __future__ import annotations

import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import check_document_management as gate  # noqa: E402
from document_management.scope_registry import PROMPT_SNAPSHOT_PINNED_BLOBS  # noqa: E402
from test_check_document_management import _git, _repo  # noqa: E402


CLASSIFIED_TEXT = (
    "---\n"
    "document_metadata:\n"
    '  steward: "Architecture Governance"\n'
    "  domain: memory-compiler\n"
    "  role: design-specification\n"
    "  lifecycle:\n"
    "    approval:\n"
    "      decision_status: Approved\n"
    '      approver: "Architecture Governance"\n'
    '      decision_date: "2026-12-01"\n'
    "      approved_version:\n"
    "        scheme: content-hash\n"
    '        value: "sha256:0000000000000000000000000000000000000000000000000000000000000000"\n'
    "      approval_scope:\n"
    "        type: Full-document\n"
    "      approval_applicability: Not-Applicable-To-Current-Version\n"
    "    evidence_verification:\n"
    "      verification_status: Unverified\n"
    "    usage_status: Active\n"
    "    modification_status: Pending-Reapproval\n"
    "  authority:\n"
    "    canonical_status: Non-Canonical\n"
    "    canonical_conflict_status: None\n"
    "    normative_status: Informative\n"
    "---\n"
    "# Frozen body\n"
)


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


def _add_prompt_snapshot_scope(
    root: Path,
    *,
    reason: str = "Immutable historical prompt snapshots.",
    reason_zh: str = "不可变历史提示词快照。",
    baseline_paths: list[str] | None = None,
) -> None:
    reg_path = root / "00-governance/document-scope-registry.yaml"
    reg_text = reg_path.read_text(encoding="utf-8")
    paths = (
        sorted(PROMPT_SNAPSHOT_PINNED_BLOBS)
        if baseline_paths is None
        else baseline_paths
    )
    baseline_block = "\n".join(f'      - "{p}"' for p in paths)
    addition = f"""  prompt-snapshot:
    baseline:
{baseline_block}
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


_PROMPT_V1_EN = "14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.en.md"
_PROMPT_V1_ZH = "14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.zh-CN.md"


def _authoritative_prompt_text(rel: str) -> str:
    return (Path(__file__).resolve().parent.parent / rel).read_text(encoding="utf-8")


def _write_all_authoritative_prompts(
    root: Path,
    *,
    en_text: str | None = None,
    zh_text: str | None = None,
) -> None:
    for rel in sorted(PROMPT_SNAPSHOT_PINNED_BLOBS):
        if rel == _PROMPT_V1_EN and en_text is not None:
            _write(root / rel, en_text)
        elif rel == _PROMPT_V1_ZH and zh_text is not None:
            _write(root / rel, zh_text)
        else:
            _write(root / rel, _authoritative_prompt_text(rel))


def _build_prompt_snapshot_repo(
    root: Path,
    *,
    reason: str = "Immutable historical prompt snapshots.",
    reason_zh: str = "不可变历史提示词快照。",
    en_text: str | None = None,
    zh_text: str | None = None,
) -> str:
    _write_all_authoritative_prompts(root, en_text=en_text, zh_text=zh_text)
    _add_prompt_snapshot_scope(root, reason=reason, reason_zh=reason_zh)
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "config", "user.name", "Test User")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    return _git(root, "rev-parse", "HEAD")


class PromptSnapshotExemptionTest(unittest.TestCase):
    """Unit tests for the narrow fail-closed prompt-snapshot.baseline DM-01 exemption."""

    def test_prompt_snapshot_baseline_exempt_in_incremental_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            base_sha = _build_prompt_snapshot_repo(
                root,
                en_text="# Prompt v1 EN\nAccidental drift before restoration.\n",
                zh_text="# Prompt v1 ZH\n还原前漂移内容。\n",
            )
            _write(root / _PROMPT_V1_EN, _authoritative_prompt_text(_PROMPT_V1_EN))
            _write(root / _PROMPT_V1_ZH, _authoritative_prompt_text(_PROMPT_V1_ZH))
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "restore authoritative v1 snapshots")
            code, out = _run_gate(root, "--require-changed", base_sha)
            self.assertEqual(code, 0, out)
            self.assertNotIn("DM-01 missing document_metadata block", out)
            self.assertNotIn("DM-01 prompt-snapshot content tamper", out)

    def test_tampered_prompt_snapshot_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            base_sha = _build_prompt_snapshot_repo(root)
            _write(
                root / _PROMPT_V1_EN,
                _authoritative_prompt_text(_PROMPT_V1_EN) + "\n<!-- tampered -->\n",
            )
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "tamper immutable v1 prompt")
            code, out = _run_gate(root, "--require-changed", base_sha)
            self.assertEqual(code, 1, out)
            self.assertIn(f"DM-01 prompt-snapshot content tamper: {_PROMPT_V1_EN}", out)
            self.assertIn(f"DM-01 missing document_metadata block: {_PROMPT_V1_EN}", out)

    def test_unlisted_prompt_and_ordinary_doc_still_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            base_sha = _build_prompt_snapshot_repo(root)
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
            _build_prompt_snapshot_repo(root)
            code, out = _run_gate(root, "--strict")
            self.assertEqual(code, 1, out)
            self.assertIn(
                f"DM-01 missing document_metadata block: {_PROMPT_V1_EN}",
                out,
            )

    def test_invalid_prompt_snapshot_declaration_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            base_sha = _build_prompt_snapshot_repo(
                root,
                reason="",
                reason_zh="",
                en_text="# Prompt v1 EN\nBefore restore.\n",
            )
            _write(root / _PROMPT_V1_EN, _authoritative_prompt_text(_PROMPT_V1_EN))
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "touch v1")
            code, out = _run_gate(root, "--require-changed", base_sha)
            self.assertEqual(code, 1, out)
            self.assertIn(
                f"DM-01 missing document_metadata block: {_PROMPT_V1_EN}",
                out,
            )
            self.assertIn("DM-14 categorized_scopes 'prompt-snapshot'", out)

    def test_missing_prompt_snapshot_scope_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            _write(root / _PROMPT_V1_EN, _authoritative_prompt_text(_PROMPT_V1_EN))
            _write(root / _PROMPT_V1_ZH, _authoritative_prompt_text(_PROMPT_V1_ZH))
            _git(root, "init", "-q")
            _git(root, "config", "user.email", "test@example.com")
            _git(root, "config", "user.name", "Test User")
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "base without prompt-snapshot scope")
            base_sha = _git(root, "rev-parse", "HEAD")

            # Tamper v1 prompt even with classified frontmatter while prompt-snapshot is absent.
            _write(root / _PROMPT_V1_EN, CLASSIFIED_TEXT + "# Tampered v1\n")
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "tamper without prompt-snapshot scope")

            members, errors = gate.prompt_snapshot_members(root)
            self.assertEqual(members, set())
            self.assertTrue(any("prompt-snapshot" in err and "missing" in err for err in errors), errors)
            self.assertTrue(any(f"DM-01 prompt-snapshot content tamper: {_PROMPT_V1_EN}" in err for err in errors), errors)

            code, out = _run_gate(root, "--require-changed", base_sha)
            self.assertEqual(code, 1, out)
            self.assertIn("DM-14 categorized_scopes 'prompt-snapshot' is missing", out)
            self.assertIn(f"DM-01 prompt-snapshot content tamper: {_PROMPT_V1_EN}", out)

    def test_deleted_pinned_prompt_snapshot_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            base_sha = _build_prompt_snapshot_repo(root)
            (root / _PROMPT_V1_EN).unlink()
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "delete pinned prompt snapshot")

            members, errors = gate.prompt_snapshot_members(root)
            self.assertNotIn(_PROMPT_V1_EN, members)
            self.assertTrue(
                any(f"DM-01 prompt-snapshot missing pinned file: {_PROMPT_V1_EN}" in err for err in errors),
                errors,
            )

            code, out = _run_gate(root, "--require-changed", base_sha)
            self.assertEqual(code, 1, out)
            self.assertIn(f"DM-01 prompt-snapshot missing pinned file: {_PROMPT_V1_EN}", out)

    def test_deleted_pinned_prompt_and_baseline_removal_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            base_sha = _build_prompt_snapshot_repo(root)
            (root / _PROMPT_V1_EN).unlink()
            reg_path = root / "00-governance/document-scope-registry.yaml"
            reg_lines = [
                line for line in reg_path.read_text(encoding="utf-8").splitlines()
                if _PROMPT_V1_EN not in line
            ]
            reg_path.write_text("\n".join(reg_lines) + "\n", encoding="utf-8")
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "delete pinned prompt and remove baseline entry")

            members, errors = gate.prompt_snapshot_members(root)
            self.assertNotIn(_PROMPT_V1_EN, members)
            self.assertTrue(
                any(f"DM-01 prompt-snapshot missing pinned file: {_PROMPT_V1_EN}" in err for err in errors),
                errors,
            )
            self.assertTrue(
                any(
                    f"DM-14 categorized_scopes 'prompt-snapshot' missing authoritative pinned path in baseline: {_PROMPT_V1_EN}"
                    in err
                    for err in errors
                ),
                errors,
            )

            code, out = _run_gate(root, "--require-changed", base_sha)
            self.assertEqual(code, 1, out)
            self.assertIn(f"DM-01 prompt-snapshot missing pinned file: {_PROMPT_V1_EN}", out)
            self.assertIn(
                f"DM-14 categorized_scopes 'prompt-snapshot' missing authoritative pinned path in baseline: {_PROMPT_V1_EN}",
                out,
            )


    def test_complete_prompt_directory_and_scope_deletion_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            base_sha = _build_prompt_snapshot_repo(root)
            shutil.rmtree(root / "14-ai-development/prompts")
            reg_path = root / "00-governance/document-scope-registry.yaml"
            reg_text = reg_path.read_text(encoding="utf-8")
            marker = "  prompt-snapshot:"
            self.assertIn(marker, reg_text)
            reg_path.write_text(
                reg_text.split(marker, 1)[0]
                + "  other-scope:\n    baseline: []\n    include:\n      - \"00-governance/none/**\"\n    exclude: []\n    reason: 'Other.'\n    reason_zh: '其他。'\n",
                encoding="utf-8",
            )
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "delete all prompts dir and prompt-snapshot scope")

            code, out = _run_gate(root, "--require-changed", base_sha)
            self.assertEqual(code, 1, out)
            self.assertIn("DM-14 categorized_scopes 'prompt-snapshot' is missing", out)
            self.assertIn(f"DM-01 prompt-snapshot missing pinned file: {_PROMPT_V1_EN}", out)

    def test_internal_symlink_substitution_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            base_sha = _build_prompt_snapshot_repo(root)
            copy_target = root / "00-governance/copied-prompt.md"
            _write(copy_target, _authoritative_prompt_text(_PROMPT_V1_EN))
            target_path = root / _PROMPT_V1_EN
            target_path.unlink()
            os.symlink(os.path.relpath(copy_target, target_path.parent), target_path)
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "replace pinned prompt with internal symlink")

            members, errors = gate.prompt_snapshot_members(root, base_ref=base_sha)
            self.assertNotIn(_PROMPT_V1_EN, members)
            self.assertTrue(
                any(f"DM-01 prompt-snapshot symlink rejected: {_PROMPT_V1_EN}" in err for err in errors),
                errors,
            )
            code, out = _run_gate(root, "--require-changed", base_sha)
            self.assertEqual(code, 1, out)
            self.assertIn(f"DM-01 prompt-snapshot symlink rejected: {_PROMPT_V1_EN}", out)
