"""Unit tests for the strict DM-14 front-matter metadata-repair whitelist (Issue #3304)."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import check_document_management as gate  # noqa: E402
from dm14_metadata_repair import _mirror_entry_flagged_as_invalid  # noqa: E402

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
    return (
        f"{open_delim}"
        "document_metadata:\n"
        '  steward: "E Owner / Architecture Governance"\n'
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

    def test_deleting_head_counterpart_and_removing_archive_mirror_fails_dm14(self) -> None:
        """Deleting a valid counterpart in HEAD while removing its archive mirror pointer must fail DM-14."""
        with tempfile.TemporaryDirectory() as td:
            base_source_bc = (
                "  bilingual_counterpart:\n"
                f'    en: "{MIRROR_EN_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors:\n"
                f'      - "{MIRROR_EN_ALT_REL}"\n'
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
            head = {
                HIST_REL: _make_doc(body=BODY_EN, bilingual_block=head_source_bc),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc),
                MIRROR_EN_ALT_REL: None,
                MIRROR_ZH_REL: _make_doc(body=BODY_ZH, bilingual_block=mirror_zh_bc),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_deleting_head_counterpart_alongside_unrelated_dm02_repair_fails_dm14(self) -> None:
        """Deleting a valid HEAD counterpart cannot piggyback on an unrelated DM-02 repair."""
        with tempfile.TemporaryDirectory() as td:
            base_source_bc = (
                "  bilingual_counterpart:\n"
                f'    en: "{MIRROR_EN_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors:\n"
                f'      - "{MIRROR_EN_ALT_REL}"\n'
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
                HIST_REL: _make_doc(
                    body=BODY_EN,
                    archival_reason_key="archived_reason",
                    bilingual_block=base_source_bc,
                ),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc),
                MIRROR_EN_ALT_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc),
                MIRROR_ZH_REL: _make_doc(body=BODY_ZH, bilingual_block=mirror_zh_bc),
            }
            head = {
                HIST_REL: _make_doc(
                    body=BODY_EN,
                    archival_reason_key="archival_reason",
                    bilingual_block=head_source_bc,
                ),
                MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc),
                MIRROR_EN_ALT_REL: None,
                MIRROR_ZH_REL: _make_doc(body=BODY_ZH, bilingual_block=mirror_zh_bc),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

    def test_mirrors_index_regex_does_not_conflate_1_and_10(self) -> None:
        """Flagging mirrors[10] must allow pruning index 10 but reject pruning index 1."""
        # Direct DM-02 regex index check: mirrors[10] must not match idx=1 (and vice versa).
        self.assertTrue(
            _mirror_entry_flagged_as_invalid(
                HIST_REL,
                10,
                "bad-entry",
                base_bc={},
                head_mirrors=[],
                base_dm02=["DM-02 bilingual_counterpart.mirrors[10] invalid entry"],
                base_dm12=[],
            )
        )
        self.assertFalse(
            _mirror_entry_flagged_as_invalid(
                HIST_REL,
                1,
                MIRROR_EN_ALT_REL,
                base_bc={},
                head_mirrors=[],
                base_dm02=["DM-02 bilingual_counterpart.mirrors[10] invalid entry"],
                base_dm12=[],
            )
        )
        self.assertFalse(
            _mirror_entry_flagged_as_invalid(
                HIST_REL,
                10,
                MIRROR_EN_ALT_REL,
                base_bc={},
                head_mirrors=[],
                base_dm02=["DM-02 bilingual_counterpart.mirrors[1] invalid entry"],
                base_dm12=[],
            )
        )

        # End-to-end Git test with 11 mirrors where mirrors[10] points to itself.
        extra_mirrors = [
            f"docs/en/04-memory-compiler/phase-1-event-store-contract-m{i}.md"
            for i in range(10)
        ]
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
        base_mirrors_yaml = (
            "".join(f'      - "{p}"\n' for p in extra_mirrors)
            + f'      - "{HIST_REL}"\n'
        )
        base_source_bc = (
            "  bilingual_counterpart:\n"
            f'    en: "{MIRROR_EN_REL}"\n'
            f'    zh-CN: "{MIRROR_ZH_REL}"\n'
            "    mirrors:\n"
            f"{base_mirrors_yaml}"
        )
        base_files: dict[str, str] = {
            HIST_REL: _make_doc(body=BODY_EN, bilingual_block=base_source_bc),
            MIRROR_EN_REL: _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc),
            MIRROR_ZH_REL: _make_doc(body=BODY_ZH, bilingual_block=mirror_zh_bc),
        }
        for p in extra_mirrors:
            base_files[p] = _make_doc(body=BODY_EN, bilingual_block=mirror_en_bc)

        # Negative: dropping valid mirrors[1] alongside invalid mirrors[10] must fail.
        with tempfile.TemporaryDirectory() as td:
            kept_without_1 = [p for i, p in enumerate(extra_mirrors) if i != 1]
            head_bad_bc = (
                "  bilingual_counterpart:\n"
                f'    en: "{MIRROR_EN_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors:\n"
                + "".join(f'      - "{p}"\n' for p in kept_without_1)
            )
            head_bad = dict(base_files)
            head_bad[HIST_REL] = _make_doc(body=BODY_EN, bilingual_block=head_bad_bc)
            head_bad[extra_mirrors[1]] = _make_doc(body=BODY_EN)
            root, base_sha = _init_repo(Path(td), base_files, head_bad)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])

        # Positive: dropping only invalid mirrors[10] must pass.
        with tempfile.TemporaryDirectory() as td:
            head_good_bc = (
                "  bilingual_counterpart:\n"
                f'    en: "{MIRROR_EN_REL}"\n'
                f'    zh-CN: "{MIRROR_ZH_REL}"\n'
                "    mirrors:\n"
                + "".join(f'      - "{p}"\n' for p in extra_mirrors)
            )
            head_good = dict(base_files)
            head_good[HIST_REL] = _make_doc(body=BODY_EN, bilingual_block=head_good_bc)
            root, base_sha = _init_repo(Path(td), base_files, head_good)
            self.assertEqual(gate.historical_archive_change_errors(root, base_sha), [])

    def test_append_only_archive_addition_allowed_while_rename_fails_dm14(self) -> None:
        """DM-14 historical-archive is append-only: status A is allowed, status R is rejected."""
        new_archive = "04-memory-compiler/phase-1-new-archive-record.md"
        renamed_archive = "04-memory-compiler/phase-1-event-store-contract-renamed.md"
        with tempfile.TemporaryDirectory() as td:
            base = {HIST_REL: _make_doc(body=BODY_EN)}
            head = {
                HIST_REL: _make_doc(body=BODY_EN),
                new_archive: _make_doc(body=BODY_EN),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            self.assertEqual(gate.historical_archive_change_errors(root, base_sha), [])

        with tempfile.TemporaryDirectory() as td:
            base = {HIST_REL: _make_doc(body=BODY_EN)}
            head = {
                HIST_REL: None,
                renamed_archive: _make_doc(body=BODY_EN),
            }
            root, base_sha = _init_repo(Path(td), base, head)
            errors = gate.historical_archive_change_errors(root, base_sha)
            self.assertEqual(len(errors), 1)
            self.assertIn("DM-14 historical-archive content is frozen", errors[0])


if __name__ == "__main__":
    unittest.main()
