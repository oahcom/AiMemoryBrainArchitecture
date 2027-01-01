#!/usr/bin/env python3
"""Unit tests for DM-14 machine-stamped approval retirement in doc_mgmt_archive."""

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


# Forward-only coverage append for main: these definitions are appended before the
# first test class. On release the identical later definitions override them; on
# main they add the missing prompt-snapshot helper functions and assertions.
import contextlib
import io
import shutil

from document_management.scope_registry import PROMPT_SNAPSHOT_PINNED_BLOBS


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
class HistoricalArchiveMachineRetirementTests(unittest.TestCase):
    """DM14-P2b: machine-stamped Approved retirement and freeze boundary tests."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = _repo(self._tmp.name)
        _git(self.root, "init", "-q")
        _git(self.root, "config", "user.email", "test@example.invalid")
        _git(self.root, "config", "user.name", "Test")
        _git(self.root, "config", "core.autocrlf", "false")
        self.classified = self.root / "04-memory-compiler/phase-3.6-test.md"
        self.classified.parent.mkdir(parents=True, exist_ok=True)
        self.classified.write_bytes(CLASSIFIED_TEXT.encode("utf-8"))
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-q", "-m", "add classified phase doc")
        self.base_classified = _git(self.root, "rev-parse", "HEAD")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _commit_and_errors(self, base: str, msg: str) -> list[str]:
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-q", "-m", msg)
        return gate.historical_archive_change_errors(self.root, base)

    def _assert_frozen(self, filename: str, errors: list[str]) -> None:
        self.assertTrue(
            any(
                filename in err and "DM-14 historical-archive content is frozen" in err
                for err in errors
            ),
            f"expected DM-14 freeze error for {filename}, got: {errors}",
        )

    def _reset_and_write(self, path: Path, content: bytes | str) -> None:
        _git(self.root, "reset", "--hard", self.base_classified)
        path.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)

    def test_metadata_only_status_retirement_passes(self) -> None:
        retired = CLASSIFIED_TEXT.replace(
            "decision_status: Approved", "decision_status: Under-Review"
        )
        self.classified.write_bytes(retired.encode("utf-8"))
        errors = self._commit_and_errors(self.base_classified, "metadata-only status retirement")
        self.assertFalse(any("phase-3.6-test.md" in e for e in errors), errors)

    def test_crlf_preserved_status_retirement_passes(self) -> None:
        crlf_doc = self.root / "04-memory-compiler/phase-3.6-crlf.md"
        crlf_base_text = CLASSIFIED_TEXT.replace("\n", "\r\n")
        crlf_doc.write_bytes(crlf_base_text.encode("utf-8"))
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-q", "-m", "add crlf classified doc")
        base_crlf = _git(self.root, "rev-parse", "HEAD")

        crlf_doc.write_bytes(
            crlf_base_text.replace("decision_status: Approved", "decision_status: Draft").encode("utf-8")
        )
        errors = self._commit_and_errors(base_crlf, "retire crlf preserving crlf")
        self.assertFalse(any("phase-3.6-crlf.md" in e for e in errors), errors)

    def test_status_retirement_with_lf_to_crlf_rewrite_is_rejected(self) -> None:
        retired_crlf = CLASSIFIED_TEXT.replace(
            "decision_status: Approved", "decision_status: Under-Review"
        ).replace("\n", "\r\n")
        self._reset_and_write(self.classified, retired_crlf)
        self._assert_frozen(
            "phase-3.6-test.md",
            self._commit_and_errors(self.base_classified, "retire status and convert LF to CRLF"),
        )

    def test_status_retirement_with_crlf_to_lf_rewrite_is_rejected(self) -> None:
        crlf_doc = self.root / "04-memory-compiler/phase-3.6-crlf-to-lf.md"
        crlf_base_text = CLASSIFIED_TEXT.replace("\n", "\r\n")
        crlf_doc.write_bytes(crlf_base_text.encode("utf-8"))
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-q", "-m", "add crlf doc")
        base_crlf = _git(self.root, "rev-parse", "HEAD")

        crlf_doc.write_bytes(
            CLASSIFIED_TEXT.replace("decision_status: Approved", "decision_status: Under-Review").encode("utf-8")
        )
        self._assert_frozen(
            "phase-3.6-crlf-to-lf.md",
            self._commit_and_errors(base_crlf, "retire status and convert CRLF to LF"),
        )

    def test_status_retirement_with_single_line_cr_injection_is_rejected(self) -> None:
        retired_mixed = CLASSIFIED_TEXT.replace(
            "decision_status: Approved\n", "decision_status: Under-Review\r\n", 1
        )
        self._reset_and_write(self.classified, retired_mixed)
        self._assert_frozen(
            "phase-3.6-test.md",
            self._commit_and_errors(self.base_classified, "retire status with CR on changed line"),
        )

    def test_status_retirement_with_file_mode_change_is_rejected(self) -> None:
        retired = CLASSIFIED_TEXT.replace(
            "decision_status: Approved", "decision_status: Under-Review"
        )
        self._reset_and_write(self.classified, retired)
        os.chmod(self.classified, 0o755)
        _git(self.root, "add", "-A")
        _git(self.root, "update-index", "--chmod=+x", "04-memory-compiler/phase-3.6-test.md")
        _git(self.root, "commit", "-q", "-m", "retire status and flip executable mode")
        errors = gate.historical_archive_change_errors(self.root, self.base_classified)
        self._assert_frozen("phase-3.6-test.md", errors)

    def test_disallowed_frontmatter_and_body_mutations_are_rejected(self) -> None:
        cases = (
            (
                "trailing_frontmatter_key",
                CLASSIFIED_TEXT.replace(
                    "decision_status: Approved\n",
                    "decision_status: Under-Review\n      forged_trailing_key: true\n",
                    1,
                ),
            ),
            (
                "inline_comment_injection",
                CLASSIFIED_TEXT.replace(
                    "decision_status: Approved",
                    "decision_status: Under-Review  # forged inline comment",
                    1,
                ),
            ),
            (
                "inconsistent_indentation",
                CLASSIFIED_TEXT.replace(
                    "      decision_status: Approved",
                    "       decision_status: Under-Review",
                    1,
                ),
            ),
            (
                "uncontrolled_frontmatter_prefix",
                CLASSIFIED_TEXT.replace(
                    "---\ndocument_metadata:",
                    "---\ninjected_note: forged\ndocument_metadata:",
                    1,
                ),
            ),
            (
                "malformed_frontmatter",
                "---\ndocument_metadata:\n  broken line without colon\n---\n# Frozen body\n",
            ),
            (
                "partial_metadata",
                "---\ndocument_metadata:\n  domain: memory-compiler\n  role: design-specification\n---\n# Frozen body\n",
            ),
            (
                "comment_injection_inside_metadata",
                CLASSIFIED_TEXT.replace(
                    "decision_status: Approved",
                    "decision_status: Under-Review\n      # forged comment",
                ),
            ),
            (
                "non_decision_status_mutation",
                CLASSIFIED_TEXT.replace("normative_status: Informative", "normative_status: Normative"),
            ),
            ("body_edit", CLASSIFIED_TEXT + "body mutation\n"),
        )
        for label, mutated_text in cases:
            with self.subTest(case=label):
                self._reset_and_write(self.classified, mutated_text)
                self._assert_frozen(
                    "phase-3.6-test.md",
                    self._commit_and_errors(self.base_classified, f"mutate {label}"),
                )

    def test_head_body_edit_cannot_be_masked_by_clean_working_tree(self) -> None:
        self._reset_and_write(self.classified, CLASSIFIED_TEXT + "body mutation\n")
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-q", "-m", "committed body mutation")
        self.classified.write_bytes(CLASSIFIED_TEXT.encode("utf-8"))
        self._assert_frozen(
            "phase-3.6-test.md",
            gate.historical_archive_change_errors(self.root, self.base_classified),
        )

    def test_inserting_metadata_into_unclassified_archive_is_rejected(self) -> None:
        unclassified = self.root / "04-memory-compiler/phase-1-unclassified.md"
        unclassified.write_bytes(b"# Raw historical evidence\n")
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-q", "-m", "add unclassified archive")
        base_unclassified = _git(self.root, "rev-parse", "HEAD")

        unclassified.write_bytes(
            CLASSIFIED_TEXT.replace("decision_status: Approved", "decision_status: Draft").encode("utf-8")
        )
        self._assert_frozen(
            "phase-1-unclassified.md",
            self._commit_and_errors(base_unclassified, "insert metadata into unclassified archive"),
        )

    def test_delete_and_rename_classified_archive_are_rejected(self) -> None:
        self.classified.unlink()
        self._assert_frozen(
            "phase-3.6-test.md",
            self._commit_and_errors(self.base_classified, "delete classified archive"),
        )

        _git(self.root, "reset", "--hard", self.base_classified)
        self.classified.rename(self.root / "04-memory-compiler/phase-3.6-test-renamed.md")
        self._assert_frozen(
            "phase-3.6-test.md",
            self._commit_and_errors(self.base_classified, "rename classified archive"),
        )

    def test_invalid_base_metadata_and_human_approver_fail_closed(self) -> None:
        cases = (
            (
                "phase-3.6-bad-enum.md",
                CLASSIFIED_TEXT.replace("usage_status: Active", "usage_status: InvalidEnum", 1),
                CLASSIFIED_TEXT.replace("decision_status: Approved", "decision_status: Under-Review", 1),
            ),
            (
                "phase-3.6-bad-key.md",
                CLASSIFIED_TEXT.replace("domain: memory-compiler", "domain: memory-compiler\n  forged_key: true", 1),
                CLASSIFIED_TEXT.replace("decision_status: Approved", "decision_status: Under-Review", 1),
            ),
            (
                "phase-3.6-human.md",
                CLASSIFIED_TEXT.replace('approver: "Architecture Governance"', 'approver: "Alice Reviewer"'),
                CLASSIFIED_TEXT.replace('approver: "Architecture Governance"', 'approver: "Alice Reviewer"').replace(
                    "decision_status: Approved", "decision_status: Under-Review"
                ),
            ),
        )
        for fname, base_text, head_text in cases:
            with self.subTest(fname=fname):
                _git(self.root, "reset", "--hard", self.base_classified)
                doc_path = self.root / f"04-memory-compiler/{fname}"
                doc_path.write_bytes(base_text.encode("utf-8"))
                _git(self.root, "add", "-A")
                _git(self.root, "commit", "-q", "-m", f"add {fname}")
                base_doc = _git(self.root, "rev-parse", "HEAD")
                doc_path.write_bytes(head_text.encode("utf-8"))
                self._assert_frozen(fname, self._commit_and_errors(base_doc, f"retire {fname}"))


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


if __name__ == "__main__":
    unittest.main()
