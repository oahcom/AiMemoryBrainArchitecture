#!/usr/bin/env python3
"""Unit tests for DM-14 machine-stamped approval retirement in doc_mgmt_archive."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import check_document_management as gate  # noqa: E402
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


if __name__ == "__main__":
    unittest.main()
