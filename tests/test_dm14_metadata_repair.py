"""Unit tests for the strict DM-14 front-matter metadata-repair whitelist (Issue #3304)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import check_document_management as gate  # noqa: E402

HIST_REL = "04-memory-compiler/phase-1-event-store-contract.md"
HIST_ZH_REL = "04-memory-compiler/phase-1-event-store-contract-zh-CN.md"
MIRROR_EN_REL = "docs/en/04-memory-compiler/phase-1-event-store-contract.md"
MIRROR_EN_ALT_REL = "docs/en/04-memory-compiler/phase-1-event-store-contract-alt.md"
MIRROR_ZH_REL = "docs/zh-CN/04-memory-compiler/phase-1-event-store-contract.md"
MIRROR_ZH_ALT_REL = "docs/zh-CN/04-memory-compiler/phase-1-event-store-contract-alt.md"

BODY_EN = "\n# Phase 1 Event Store Contract\n\nNormative body line.\n"
BODY_ZH = "\n# Phase 1 Event Store 契约\n\n规范正文。\n"


def _make_doc(
    *,
    body: str,
    decision_status: str = "Draft",
    archival_reason_key: str = "archival_reason",
    archival_reference_key: str = "archival_reference",
    archived_date: str = "null",
    include_bad_bilingual: bool = False,
    bilingual_block: str | None = None,
    open_delim: str = "---\n",
    close_delim: str = "---\n",
    steward_line: str | None = '  steward: "E Owner / Architecture Governance"\n',
) -> str:
    bc_block = ""
    if bilingual_block is not None:
        bc_block = bilingual_block
    elif include_bad_bilingual:
        bc_block = (
            "  bilingual_counterpart:\n"
            f'    source: "{HIST_REL}"\n'
            f'    en: "{HIST_REL}"\n'
            f'    zh-CN: "{HIST_ZH_REL}"\n'
            "    mirrors: []\n"
        )
    steward_part = "" if steward_line is None else steward_line
    return (
        f"{open_delim}"
        "document_metadata:\n"
        f"{steward_part}"
        '  domain: "memory-compiler"\n'
        '  role: "normative-standard"\n'
        "  lifecycle:\n"
        "    approval:\n"
        f'      decision_status: "{decision_status}"\n'
        "      approver: null\n"
        "      decision_date: null\n"
        "      approved_version: null\n"
        "      approval_scope:\n"
        '        type: "Full-document"\n'
        '      approval_applicability: "Not-Applicable-To-Current-Version"\n'
        "      evidence_reference:\n"
        '        - "Issue #3120"\n'
        "      revocation: null\n"
        "    evidence_verification:\n"
        '      verification_status: "Unverified"\n'
        "      last_verified_date: null\n"
        '      last_verification_note: "Frozen for review."\n'
        '    usage_status: "Active"\n'
        '    modification_status: "Modified"\n'
        "    supersession:\n"
        "      supersedes: []\n"
        "      supersession_reason: null\n"
        "      effective_date: null\n"
        "    archival:\n"
        f"      archived_date: {archived_date}\n"
        f"      {archival_reason_key}: null\n"
        f"      {archival_reference_key}: null\n"
        "  authority:\n"
        '    canonical_status: "Non-Canonical"\n'
        "    canonical_scope: null\n"
        "    canonical_scope_id: null\n"
        "    canonical_scope_keywords:\n"
        '      - "phase-1-event-store"\n'
        '    canonical_conflict_status: "None"\n'
        "    canonical_conflict_resolution: null\n"
        '    normative_status: "Normative"\n'
        f"{bc_block}"
        f"{close_delim}"
        f"{body}"
    )


def _git(cwd: Path, *args: str) -> str:
    res = subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )
    return res.stdout.strip()


def _init_repo(tmp: Path, base_files: dict[str, str], head_files: dict[str, str | None]) -> tuple[Path, str]:
    root = tmp / "repo"
    root.mkdir()
    _git(root, "init", "-b", "main")
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "config", "user.name", "Test")
    # Copy real schema so check_document() runs with full schema validation.
    schema_dst = root / gate.SCHEMA_FILE
    schema_dst.parent.mkdir(parents=True, exist_ok=True)
    schema_dst.write_text((REPO_ROOT / gate.SCHEMA_FILE).read_text(encoding="utf-8"), encoding="utf-8")

    for rel, content in base_files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))
    _git(root, "add", ".")
    _git(root, "commit", "-m", "base")
    base_sha = _git(root, "rev-parse", "HEAD")

    for rel, content in head_files.items():
        path = root / rel
        if content is None:
            path.unlink()
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode("utf-8"))
    _git(root, "add", "-A")
    _git(root, "commit", "-m", "head")
    return root, base_sha


class TestDm14FrontmatterMetadataRepair(unittest.TestCase):
    def test_valid_nine_error_repair_passes_dm14(self) -> None:
        """Legitimate DM-02 + DM-12 front-matter repair with identical body passes."""
        with tempfile.TemporaryDirectory() as td:
            base = {
                HIST_REL: _make_doc(
                    body=BODY_EN,
                    archival_reason_key="archived_reason",
                    archival_reference_key="archived_reference",
                    include_bad_bilingual=True,
                ),
                HIST_ZH_REL: _make_doc(
                    body=BODY_ZH,
                    archival_reason_key="archived_reason",
                    archival_reference_key="archived_reference",
                    include_bad_bilingual=True,
                ),
            }
            head = {
                HIST_REL: _make_doc(body=BODY_EN),
                HIST_ZH_REL: _make_doc(body=BODY_ZH),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            self.assertEqual(gate.historical_archive_change_errors(root, base_sha), [])

    def test_one_byte_body_change_fails_dm14(self) -> None:
        """Even a 1-byte body edit (trailing space) must be rejected by DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base = {
                HIST_REL: _make_doc(
                    body=BODY_EN,
                    archival_reason_key="archived_reason",
                    archival_reference_key="archived_reference",
                    include_bad_bilingual=True,
                ),
            }
            head = {HIST_REL: _make_doc(body=BODY_EN + " ")}
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_tampering_decision_status_fails_dm14(self) -> None:
        """Mutating protected lifecycle.approval.decision_status must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base = {
                HIST_REL: _make_doc(
                    body=BODY_EN,
                    decision_status="Draft",
                    archival_reason_key="archived_reason",
                    archival_reference_key="archived_reference",
                    include_bad_bilingual=True,
                ),
            }
            head = {
                HIST_REL: _make_doc(body=BODY_EN, decision_status="Under-Review"),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_healthy_base_frontmatter_edit_fails_dm14(self) -> None:
        """A historical-archive file with 0 base errors cannot be modified."""
        with tempfile.TemporaryDirectory() as td:
            base = {HIST_REL: _make_doc(body=BODY_EN)}
            head = {
                HIST_REL: _make_doc(body=BODY_EN, archived_date='"2026-12-11"'),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_residual_error_after_partial_repair_fails_dm14(self) -> None:
        """Partial repair that leaves any residual DM-02/DM-12 error must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base = {
                HIST_REL: _make_doc(
                    body=BODY_EN,
                    archival_reason_key="archived_reason",
                    archival_reference_key="archived_reference",
                    include_bad_bilingual=True,
                ),
            }
            # Fixed archival_reason, but left archived_reference broken.
            head = {
                HIST_REL: _make_doc(
                    body=BODY_EN,
                    archival_reason_key="archival_reason",
                    archival_reference_key="archived_reference",
                    include_bad_bilingual=False,
                ),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_mode_change_fails_dm14(self) -> None:
        """Changing Git file mode (100644 -> 100755) alongside repair must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base = {
                HIST_REL: _make_doc(
                    body=BODY_EN,
                    archival_reason_key="archived_reason",
                    archival_reference_key="archived_reference",
                    include_bad_bilingual=True,
                ),
            }
            head = {HIST_REL: _make_doc(body=BODY_EN)}
            root, base_sha = _init_repo(Path(td), base, head)
            (root / HIST_REL).chmod(0o755)
            _git(root, "add", HIST_REL)
            _git(root, "commit", "-m", "chmod 755")
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_deletion_of_broken_archive_still_fails_dm14(self) -> None:
        """Deleting an existing historical-archive file remains strictly forbidden."""
        with tempfile.TemporaryDirectory() as td:
            base = {
                HIST_REL: _make_doc(
                    body=BODY_EN,
                    archival_reason_key="archived_reason",
                    archival_reference_key="archived_reference",
                ),
            }
            head = {HIST_REL: None}
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_rewriting_bilingual_source_fails_dm14(self) -> None:
        """Rewriting bilingual_counterpart.source under a base DM-12 error must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_ZH_REL}"\n'
                f'    en: "{MIRROR_EN_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors: []\n"
            )
            head_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    en: "{MIRROR_EN_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors: []\n"
            )
            base = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=base_bc),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=head_bc),
                MIRROR_ZH_REL: _make_doc(body=BODY_ZH, bilingual_block=head_bc),
            }
            head = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=head_bc),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=head_bc),
                MIRROR_ZH_REL: _make_doc(body=BODY_ZH, bilingual_block=head_bc),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_rewriting_bilingual_en_fails_dm14(self) -> None:
        """Rewriting bilingual_counterpart.en under a base DM-12 error must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    en: "{HIST_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors: []\n"
            )
            head_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    en: "{MIRROR_EN_ALT_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors: []\n"
            )
            base = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=base_bc),
                MIRROR_EN_ALT_REL: _make_doc(body=BODY_EN, bilingual_block=head_bc),
                MIRROR_ZH_REL: _make_doc(body=BODY_ZH, bilingual_block=head_bc),
            }
            head = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=head_bc),
                MIRROR_EN_ALT_REL: _make_doc(body=BODY_EN, bilingual_block=head_bc),
                MIRROR_ZH_REL: _make_doc(body=BODY_ZH, bilingual_block=head_bc),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_rewriting_bilingual_zh_cn_fails_dm14(self) -> None:
        """Rewriting bilingual_counterpart.zh-CN under a base DM-12 error must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    en: "{MIRROR_EN_REL}"\n'
                f'    zh-CN: "{HIST_ZH_REL}"\n'
                "    mirrors: []\n"
            )
            head_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    en: "{MIRROR_EN_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_ALT_REL}"\n'
                "    mirrors: []\n"
            )
            base = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=base_bc),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=head_bc),
                MIRROR_ZH_ALT_REL: _make_doc(body=BODY_ZH, bilingual_block=head_bc),
            }
            head = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=head_bc),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=head_bc),
                MIRROR_ZH_ALT_REL: _make_doc(body=BODY_ZH, bilingual_block=head_bc),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_healthy_base_dual_file_bilingual_mutation_fails_dm14(self) -> None:
        """Mutating both a healthy archive file and its counterpart together must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            healthy_source_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    en: "{MIRROR_EN_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors: []\n"
            )
            healthy_en_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors: []\n"
            )
            healthy_zh_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    en: "{MIRROR_EN_REL}"\n'
                "    mirrors: []\n"
            )
            base = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=healthy_source_bc),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=healthy_en_bc),
                MIRROR_ZH_REL: _make_doc(body=BODY_ZH, bilingual_block=healthy_zh_bc),
            }
            # Simultaneous edit strips bilingual_counterpart from archive and mirrors.
            head = {
                HIST_REL: _make_doc(body=BODY_EN),
                MIRROR_EN_REL: _make_doc(body=BODY_EN),
                MIRROR_ZH_REL: _make_doc(body=BODY_ZH),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_pruning_only_invalid_mirror_in_mixed_list_passes_dm14(self) -> None:
        """Pruning only the DM-12-flagged invalid mirror while keeping valid mirrors passes."""
        with tempfile.TemporaryDirectory() as td:
            missing_mirror = "docs/en/04-memory-compiler/missing-mirror.md"
            base_source_bc = (
                "  bilingual_counterpart:\n"
                f'    en: "{MIRROR_EN_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors:\n"
                f'      - "{MIRROR_EN_ALT_REL}"\n'
                f'      - "{missing_mirror}"\n'
            )
            head_source_bc = (
                "  bilingual_counterpart:\n"
                f'    en: "{MIRROR_EN_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors:\n"
                f'      - "{MIRROR_EN_ALT_REL}"\n'
            )
            mirror_en_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors: []\n"
            )
            mirror_zh_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    en: "{MIRROR_EN_REL}"\n'
                "    mirrors: []\n"
            )
            base = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=base_source_bc),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc),
                MIRROR_EN_ALT_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc),
                MIRROR_ZH_REL: _make_doc(body=BODY_ZH, bilingual_block=mirror_zh_bc),
            }
            head = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=head_source_bc),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc),
                MIRROR_EN_ALT_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc),
                MIRROR_ZH_REL: _make_doc(body=BODY_ZH, bilingual_block=mirror_zh_bc),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            self.assertEqual(gate.historical_archive_change_errors(root, base_sha), [])

    def test_pruning_valid_mirror_alongside_invalid_mirror_fails_dm14(self) -> None:
        """Deleting an unflagged valid mirror alongside an invalid mirror must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            missing_mirror = "docs/en/04-memory-compiler/missing-mirror.md"
            base_source_bc = (
                "  bilingual_counterpart:\n"
                f'    en: "{MIRROR_EN_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors:\n"
                f'      - "{MIRROR_EN_ALT_REL}"\n'
                f'      - "{missing_mirror}"\n'
            )
            head_source_bc = (
                "  bilingual_counterpart:\n"
                f'    en: "{MIRROR_EN_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors: []\n"
            )
            mirror_en_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors: []\n"
            )
            mirror_zh_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    en: "{MIRROR_EN_REL}"\n'
                "    mirrors: []\n"
            )
            base = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=base_source_bc),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc),
                MIRROR_EN_ALT_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc),
                MIRROR_ZH_REL: _make_doc(body=BODY_ZH, bilingual_block=mirror_zh_bc),
            }
            # Even if MIRROR_EN_ALT_REL is also detached so HEAD has 0 DM-12 errors,
            # dropping the valid mirror entry from HIST_REL must be rejected.
            head = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=head_source_bc),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc),
                MIRROR_EN_ALT_REL: _make_doc(body=BODY_EN),
                MIRROR_ZH_REL: _make_doc(body=BODY_ZH, bilingual_block=mirror_zh_bc),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_closing_delimiter_swap_dashes_to_dots_fails_dm14(self) -> None:
        """Swapping front-matter closing delimiter from --- to ... must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base = {
                HIST_REL: _make_doc(
                    body=BODY_EN,
                    archival_reason_key="archived_reason",
                    archival_reference_key="archived_reference",
                    close_delim="---\n",
                ),
            }
            head = {HIST_REL: _make_doc(body=BODY_EN, close_delim="...\n")}
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_delimiter_trailing_space_fails_dm14(self) -> None:
        """Adding trailing space to opening or closing delimiter line must fail DM-14."""
        for open_delim, close_delim in (("--- \n", "---\n"), ("---\n", "--- \n")):
            with self.subTest(open_delim=open_delim, close_delim=close_delim):
                with tempfile.TemporaryDirectory() as td:
                    base = {
                        HIST_REL: _make_doc(
                            body=BODY_EN,
                            archival_reason_key="archived_reason",
                            archival_reference_key="archived_reference",
                        ),
                    }
                    head = {
                        HIST_REL: _make_doc(
                            body=BODY_EN,
                            open_delim=open_delim,
                            close_delim=close_delim,
                        ),
                    }
                    root, base_sha = _init_repo(Path(td), base, head)
                    errors = gate.historical_archive_change_errors(root, base_sha)
                    self.assertEqual(len(errors), 1)
                    self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_delimiter_crlf_vs_lf_fails_dm14(self) -> None:
        """Changing opening or closing delimiter line ending (LF -> CRLF) must fail DM-14."""
        for open_delim, close_delim in (("---\r\n", "---\n"), ("---\n", "---\r\n")):
            with self.subTest(open_delim=open_delim, close_delim=close_delim):
                with tempfile.TemporaryDirectory() as td:
                    base = {
                        HIST_REL: _make_doc(
                            body=BODY_EN,
                            archival_reason_key="archived_reason",
                            archival_reference_key="archived_reference",
                        ),
                    }
                    head = {
                        HIST_REL: _make_doc(
                            body=BODY_EN,
                            open_delim=open_delim,
                            close_delim=close_delim,
                        ),
                    }
                    root, base_sha = _init_repo(Path(td), base, head)
                    errors = gate.historical_archive_change_errors(root, base_sha)
                    self.assertEqual(len(errors), 1)
                    self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_dropping_bilingual_block_with_valid_protected_en_fails_dm14(self) -> None:
        """Dropping bilingual_counterpart when a valid protected `en` target exists must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base_source_bc = (
                "  bilingual_counterpart:\n"
                f'    en: "{MIRROR_EN_REL}"\n'
                f'    zh-CN: "{HIST_ZH_REL}"\n'
                "    mirrors: []\n"
            )
            mirror_en_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors: []\n"
            )
            base = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=base_source_bc),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc),
            }
            head = {
                HIST_REL: _make_doc(body=BODY_EN),
                MIRROR_EN_REL: _make_doc(body=BODY_EN),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_dropping_bilingual_block_with_valid_protected_en_zh_and_bad_source_fails_dm14(self) -> None:
        """Dropping bilingual_counterpart on a bad `source` error while `en`/`zh-CN` are valid must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base_source_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{MIRROR_EN_REL}"\n'
                f'    en: "{MIRROR_EN_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors: []\n"
            )
            mirror_en_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors: []\n"
            )
            mirror_zh_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    en: "{MIRROR_EN_REL}"\n'
                "    mirrors: []\n"
            )
            base = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=base_source_bc),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc),
                MIRROR_ZH_REL: _make_doc(body=BODY_ZH, bilingual_block=mirror_zh_bc),
            }
            head = {
                HIST_REL: _make_doc(body=BODY_EN),
                MIRROR_EN_REL: _make_doc(body=BODY_EN),
                MIRROR_ZH_REL: _make_doc(body=BODY_ZH),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_dropping_bilingual_block_with_valid_mirror_and_bad_en_zh_fails_dm14(self) -> None:
        """Dropping bilingual_counterpart when a valid `mirrors` entry exists alongside bad en/zh-CN must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base_source_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                f'    en: "{HIST_REL}"\n'
                f'    zh-CN: "{HIST_ZH_REL}"\n'
                "    mirrors:\n"
                f'      - "{MIRROR_EN_REL}"\n'
            )
            mirror_en_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                "    mirrors: []\n"
            )
            base = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=base_source_bc),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc),
            }
            head = {
                HIST_REL: _make_doc(body=BODY_EN),
                MIRROR_EN_REL: _make_doc(body=BODY_EN),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_dropping_bilingual_block_when_counterpart_still_points_back_fails_dm14(self) -> None:
        """Removing bilingual_counterpart on one file while a base counterpart still names it as source at HEAD must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base = {
                HIST_REL: _make_doc(
                    body=BODY_EN,
                    archival_reason_key="archived_reason",
                    archival_reference_key="archived_reference",
                    include_bad_bilingual=True,
                ),
                HIST_ZH_REL: _make_doc(
                    body=BODY_ZH,
                    archival_reason_key="archived_reason",
                    archival_reference_key="archived_reference",
                    include_bad_bilingual=True,
                ),
            }
            # Only HIST_REL drops bilingual_counterpart; HIST_ZH_REL still points to HIST_REL at HEAD.
            head = {
                HIST_REL: _make_doc(body=BODY_EN),
                HIST_ZH_REL: _make_doc(
                    body=BODY_ZH,
                    archival_reason_key="archived_reason",
                    archival_reference_key="archived_reference",
                    include_bad_bilingual=True,
                ),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])


    def test_reverse_closure_mirror_unlisted_by_source_fails_dm14(self) -> None:
        """P1-04: Mirror pointing to HIST_REL not listed by HIST_REL must fail DM-14 via reverse closure."""
        with tempfile.TemporaryDirectory() as td:
            mirror_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                "    en: null\n"
                "    zh-CN: null\n"
                "    mirrors: []\n"
            )
            base = {
                HIST_REL: _make_doc(
                    body=BODY_EN,
                    archival_reason_key="archived_reason",
                    archival_reference_key="archived_reference",
                ),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_bc),
            }
            head = {
                HIST_REL: _make_doc(body=BODY_EN),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_bc),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_head_symlink_counterpart_cannot_spoof_base_dm12_error(self) -> None:
        """P1-05: Replacing a healthy 100644 counterpart with a symlink at HEAD must not spoof base DM-12."""
        with tempfile.TemporaryDirectory() as td:
            source_bc = (
                "  bilingual_counterpart:\n"
                "    source: null\n"
                f'    en: "{MIRROR_EN_REL}"\n'
                "    zh-CN: null\n"
                "    mirrors: []\n"
            )
            mirror_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                "    en: null\n"
                "    zh-CN: null\n"
                "    mirrors: []\n"
            )
            base = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=source_bc),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_bc),
            }
            root, base_sha = _init_repo(Path(td), base, {HIST_REL: _make_doc(body=BODY_EN)})
            mp = root / MIRROR_EN_REL
            mp.unlink()
            os.symlink("nonexistent-target.md", mp)
            subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "symlink"], cwd=root, check=True, capture_output=True)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_head_symlinked_parent_dir_rejected_by_dm14(self) -> None:
        """P1-05: Replacing a counterpart parent dir with a symlink at HEAD must not spoof base DM-12."""
        with tempfile.TemporaryDirectory() as td:
            source_bc = (
                "  bilingual_counterpart:\n"
                "    source: null\n"
                f'    en: "{MIRROR_EN_REL}"\n'
                "    zh-CN: null\n"
                "    mirrors: []\n"
            )
            mirror_bc = (
                "  bilingual_counterpart:\n"
                f'    source: "{HIST_REL}"\n'
                "    en: null\n"
                "    zh-CN: null\n"
                "    mirrors: []\n"
            )
            base = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=source_bc),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_bc),
            }
            root, base_sha = _init_repo(Path(td), base, {HIST_REL: _make_doc(body=BODY_EN)})
            shutil.rmtree(root / "docs" / "en")
            os.symlink("zh-CN", root / "docs" / "en")
            subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "symlink parent"], cwd=root, check=True, capture_output=True)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_steward_unauthorized_to_canonical_passes_dm14(self) -> None:
        """Converging a single unauthorized steward value to a canonical owner passes DM-14."""
        cases = (
            ("  steward: NOT_ASSIGNED\n", '  steward: "Architecture Governance"\n'),
            ('  steward: "Owner A"\n', '  steward: "user-authorized operator (delegated by account owner)"\n'),
            ('  steward: "Owner E"\n', '  steward: "USER-PRINCIPAL-DELEGATED"\n'),
        )
        for base_line, head_line in cases:
            with self.subTest(base_line=base_line, head_line=head_line):
                with tempfile.TemporaryDirectory() as td:
                    base = {HIST_REL: _make_doc(body=BODY_EN, steward_line=base_line)}
                    head = {HIST_REL: _make_doc(body=BODY_EN, steward_line=head_line)}
                    root, base_sha = _init_repo(Path(td), base, head)
                    self.assertEqual(gate.historical_archive_change_errors(root, base_sha), [])

    def test_steward_canonical_to_canonical_change_fails_dm14(self) -> None:
        """Rewriting an already-canonical steward to another canonical steward must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base = {HIST_REL: _make_doc(body=BODY_EN, steward_line='  steward: "Architecture Governance"\n')}
            head = {HIST_REL: _make_doc(body=BODY_EN, steward_line='  steward: "USER-PRINCIPAL-DELEGATED"\n')}
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_steward_unauthorized_to_still_unauthorized_fails_dm14(self) -> None:
        """Changing an unauthorized steward to another non-canonical steward must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base = {HIST_REL: _make_doc(body=BODY_EN, steward_line='  steward: "Owner A"\n')}
            head = {HIST_REL: _make_doc(body=BODY_EN, steward_line='  steward: "Owner B"\n')}
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_steward_repair_with_body_edit_fails_dm14(self) -> None:
        """Repairing steward while altering even 1 byte of archived body must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base = {HIST_REL: _make_doc(body=BODY_EN, steward_line="  steward: NOT_ASSIGNED\n")}
            head = {HIST_REL: _make_doc(body=BODY_EN + " ", steward_line='  steward: "Architecture Governance"\n')}
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_steward_repair_with_extra_line_comment_or_other_field_fails_dm14(self) -> None:
        """Steward repair must reject added lines, inline comments, indent changes, or other field edits."""
        bad_heads = (
            _make_doc(body=BODY_EN, steward_line='  steward: "Architecture Governance" # injected\n'),
            _make_doc(body=BODY_EN, steward_line='  steward: "Architecture Governance"\n\n'),
            _make_doc(body=BODY_EN, steward_line='    steward: "Architecture Governance"\n'),
            _make_doc(body=BODY_EN, decision_status="Under-Review", steward_line='  steward: "Architecture Governance"\n'),
        )
        for idx, head_doc in enumerate(bad_heads):
            with self.subTest(case=idx):
                with tempfile.TemporaryDirectory() as td:
                    base = {HIST_REL: _make_doc(body=BODY_EN, steward_line="  steward: NOT_ASSIGNED\n")}
                    head = {HIST_REL: head_doc}
                    root, base_sha = _init_repo(Path(td), base, head)
                    errors = gate.historical_archive_change_errors(root, base_sha)
                    self.assertEqual(len(errors), 1)
                    self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_steward_deletion_or_addition_fails_dm14(self) -> None:
        """Deleting an unauthorized steward or adding a missing steward must fail DM-14."""
        pairs = (
            ("  steward: NOT_ASSIGNED\n", None),
            (None, '  steward: "Architecture Governance"\n'),
        )
        for base_line, head_line in pairs:
            with self.subTest(base_line=base_line, head_line=head_line):
                with tempfile.TemporaryDirectory() as td:
                    base = {HIST_REL: _make_doc(body=BODY_EN, steward_line=base_line)}
                    head = {HIST_REL: _make_doc(body=BODY_EN, steward_line=head_line)}
                    root, base_sha = _init_repo(Path(td), base, head)
                    errors = gate.historical_archive_change_errors(root, base_sha)
                    self.assertEqual(len(errors), 1)
                    self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_steward_repair_with_duplicate_steward_key_fails_dm14(self) -> None:
        """Introducing duplicate steward keys in HEAD must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base = {HIST_REL: _make_doc(body=BODY_EN, steward_line="  steward: NOT_ASSIGNED\n")}
            head = {
                HIST_REL: _make_doc(
                    body=BODY_EN,
                    steward_line='  steward: "Architecture Governance"\n  steward: "Architecture Governance"\n',
                ),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])


    def test_combined_archival_and_steward_repair_rejects_inline_comment_or_indent_drift(self) -> None:
        """Combined DM-02 archival + steward repair must still reject inline comments/indent drift."""
        base_doc = _make_doc(
            body=BODY_EN,
            archival_reason_key="archived_reason",
            archival_reference_key="archived_reference",
            steward_line="  steward: NOT_ASSIGNED\n",
        )
        for bad_steward in (
            '  steward: "Architecture Governance" # injected\n',
            '    steward: "Architecture Governance"\n',
        ):
            with self.subTest(bad_steward=bad_steward):
                with tempfile.TemporaryDirectory() as td:
                    head_doc = _make_doc(
                        body=BODY_EN,
                        archival_reason_key="archival_reason",
                        archival_reference_key="archival_reference",
                        steward_line=bad_steward,
                    )
                    root, base_sha = _init_repo(Path(td), {HIST_REL: base_doc}, {HIST_REL: head_doc})
                    errors = gate.historical_archive_change_errors(root, base_sha)
                    self.assertEqual(len(errors), 1)
                    self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_combined_archival_and_clean_steward_repair_passes_dm14(self) -> None:
        """Combined DM-02 archival + clean canonical steward repair passes DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base_doc = _make_doc(
                body=BODY_EN,
                archival_reason_key="archived_reason",
                archival_reference_key="archived_reference",
                steward_line="  steward: NOT_ASSIGNED\n",
            )
            head_doc = _make_doc(
                body=BODY_EN,
                archival_reason_key="archival_reason",
                archival_reference_key="archival_reference",
                steward_line='  steward: "Architecture Governance"\n',
            )
            root, base_sha = _init_repo(Path(td), {HIST_REL: base_doc}, {HIST_REL: head_doc})
            self.assertEqual(gate.historical_archive_change_errors(root, base_sha), [])

    def test_immutable_prompt_snapshot_steward_repair_fails_dm14(self) -> None:
        """Immutable work-item prompt-v*.md snapshots must never be exempted for steward repair."""
        prompt_rel = "14-ai-development/work-items/AID-2027-1245/prompt-v1.md"
        with tempfile.TemporaryDirectory() as td:
            base = {prompt_rel: _make_doc(body=BODY_EN, steward_line="  steward: NOT_ASSIGNED\n")}
            head = {prompt_rel: _make_doc(body=BODY_EN, steward_line='  steward: "Architecture Governance"\n')}
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

if __name__ == "__main__":
    unittest.main()
# aimba-supersedes-reconcile: 9743196158394f449e2545ee8b7e347fe1545ab4 (Wave 2 Batch 3)
