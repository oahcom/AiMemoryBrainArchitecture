#!/usr/bin/env python3
"""Unit tests for scripts/ci/check_approval_dsse.py (Issue #3334 G1)."""

from __future__ import annotations

import base64
import datetime as dt
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519

SCRIPTS_CI = Path(__file__).resolve().parent
if str(SCRIPTS_CI) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_CI))

import check_approval_dsse as dsse  # noqa: E402
import check_approved_status_provenance as provenance  # noqa: E402
from _approval_dsse_test_helpers import (  # noqa: E402
    ApprovalDSSETestBase,
    _make_fulcio_leaf_cert,
    _make_fulcio_root_ca,
    _make_rekor_tlog_entry,
)


class TestCheckApprovalDSSESecurity(ApprovalDSSETestBase, unittest.TestCase):
    def test_document_path_traversal_and_absolute_paths_rejected(self) -> None:
        for bad_path in ("../etc/passwd", "09-security-governance/../../etc/passwd", "/etc/passwd"):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                roots = self._write_trusted_roots(root)
                rec_dir = root / dsse.RECORDS_DIR
                rec_dir.mkdir(parents=True, exist_ok=True)
                (rec_dir / "APR-2026-0048.yaml").write_text(
                    f'schema_version: 2\nrecord_id: "APR-2026-0048"\ndocument_path: "{bad_path}"\n',
                    encoding="utf-8",
                )
                report = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
                self.assertFalse(report.ok, bad_path)
                self.assertTrue(
                    any("invalid document_path" in e for e in report.errors),
                    (bad_path, report.errors),
                )
        with tempfile.TemporaryDirectory() as tmp_outer, tempfile.TemporaryDirectory() as tmp_repo:
            root = Path(tmp_repo)
            roots = self._write_trusted_roots(root)
            outside_file = Path(tmp_outer) / "secret.md"
            outside_file.write_text(self.sample_doc, encoding="utf-8")
            link_path = root / "09-security-governance" / "escape.md"
            link_path.parent.mkdir(parents=True, exist_ok=True)
            link_path.symlink_to(outside_file)
            rec_dir = root / dsse.RECORDS_DIR
            rec_dir.mkdir(parents=True, exist_ok=True)
            (rec_dir / "APR-2026-0048.yaml").write_text(
                'schema_version: 2\nrecord_id: "APR-2026-0048"\ndocument_path: "09-security-governance/escape.md"\n',
                encoding="utf-8",
            )
            report = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(report.ok)
            self.assertTrue(
                any("escapes repository root" in e for e in report.errors),
                report.errors,
            )

    def test_draft_target_document_rejected_fail_closed(self) -> None:
        draft_doc = self.sample_doc.replace("decision_status: Approved", "decision_status: Draft")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/draft-demo.md",
                draft_doc,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            report = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(report.ok)
            self.assertTrue(
                any("decision_status 'Draft'" in e for e in report.errors),
                report.errors,
            )

    def test_duplicate_yaml_record_identity_fields_rejected(self) -> None:
        """Duplicate top-level approval-record identity fields fail closed."""
        duplicate_documents = {
            "record_id": (
                'schema_version: 1\n'
                'record_id: "APR-2026-0001"\n'
                'record_id: "APR-2026-0001"\n'
                'document_path: "a.md"\n'
            ),
            "document_path": (
                'schema_version: 1\n'
                'record_id: "APR-2026-0001"\n'
                'document_path: "a.md"\n'
                'document_path: "b.md"\n'
            ),
        }
        for duplicate_field, raw_yaml in duplicate_documents.items():
            with self.subTest(field=duplicate_field), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self._write_trusted_roots(root)
                rec_dir = root / dsse.RECORDS_DIR
                rec_dir.mkdir(parents=True, exist_ok=True)
                (rec_dir / "APR-2026-0001.yaml").write_text(raw_yaml, encoding="utf-8")
                report = dsse.validate_repository(root, mode="ratchet")
                self.assertFalse(report.ok)
                self.assertTrue(
                    any("failed to parse YAML" in error and "duplicate key" in error for error in report.errors),
                    report.errors,
                )

    def test_duplicate_nested_frontmatter_decision_status_rejected(self) -> None:
        duplicate_doc = (
            "---\n"
            "document_metadata:\n"
            "  lifecycle:\n"
            "    approval:\n"
            "      decision_status: Draft\n"
            "      decision_status: Approved\n"
            "---\n\n"
            "# Security Contract\n\nNormative body text.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/duplicate-status.md",
                duplicate_doc,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            report = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(report.ok)
            self.assertTrue(
                any("frontmatter YAML is invalid" in error and "duplicate key 'decision_status'" in error
                    for error in report.errors),
                report.errors,
            )

    def test_duplicate_key_safe_loader_rejects_nested_mapping_duplicates(self) -> None:
        with self.assertRaisesRegex(Exception, "duplicate key 'nested_key'"):
            dsse.strict_yaml_load("outer:\n  nested_key: first\n  nested_key: second\n")

    def test_yaml_merge_key_rejected_in_loader_apr_and_frontmatter(self) -> None:
        """P1-01 regression: YAML merge key '<<' (including duplicate '<<') must fail closed."""
        inline_merge_yaml = "obj: {<<: {x: 1}}\n"
        with self.assertRaisesRegex(Exception, "YAML merge key '<<' is forbidden"):
            dsse.strict_yaml_load(inline_merge_yaml)

        dup_merge_yaml = "a: &a {x: 1}\nb: &b {y: 2}\nobj: {<<: *a, <<: *b}\n"
        with self.assertRaisesRegex(Exception, "YAML (aliases are|merge key '<<' is) forbidden"):
            dsse.strict_yaml_load(dup_merge_yaml)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            rec_dir = root / dsse.RECORDS_DIR
            rec_dir.mkdir(parents=True, exist_ok=True)
            (rec_dir / "APR-2026-0001.yaml").write_text(
                'schema_version: 1\nrecord_id: "APR-2026-0001"\n<<: {document_path: "a.md"}\n',
                encoding="utf-8",
            )
            rep_apr = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(rep_apr.ok)
            self.assertTrue(
                any("YAML merge key '<<' is forbidden" in e for e in rep_apr.errors),
                rep_apr.errors,
            )

        merge_frontmatter_doc = (
            "---\n"
            "document_metadata:\n"
            "  <<: {decision_status: Draft}\n"
            "---\n\n"
            "# Security Contract\n\nNormative body text.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/merge-fm.md",
                merge_frontmatter_doc,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            rep_fm = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(rep_fm.ok)
            self.assertTrue(
                any("frontmatter YAML is invalid" in e and "YAML merge key '<<' is forbidden" in e
                    for e in rep_fm.errors),
                rep_fm.errors,
            )

    def test_utf8_bom_frontmatter_draft_and_duplicate_status_rejected(self) -> None:
        """P1-02 regression: UTF-8 BOM prefix must not bypass frontmatter YAML checks or Draft rejection."""
        bom_dup_doc = (
            "\ufeff---\n"
            "document_metadata:\n"
            "  lifecycle:\n"
            "    approval:\n"
            "      decision_status: Draft\n"
            "      decision_status: Approved\n"
            "---\n\n"
            "# Security Contract\n\nNormative body text.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/bom-dup.md",
                bom_dup_doc,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("frontmatter YAML is invalid" in e and "duplicate key 'decision_status'" in e
                    for e in rep.errors),
                rep.errors,
            )

        bom_draft_doc = "\ufeff" + self.sample_doc.replace("decision_status: Approved", "decision_status: Draft")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/bom-draft.md",
                bom_draft_doc,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            rep_draft = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(rep_draft.ok)
            self.assertTrue(
                any("decision_status 'Draft'" in e for e in rep_draft.errors),
                rep_draft.errors,
            )

    def test_unclosed_frontmatter_fails_closed(self) -> None:
        """P1-02 regression: unclosed YAML frontmatter delimiter must fail closed."""
        for prefix in ("", "\ufeff"):
            unclosed_doc = (
                f"{prefix}---\n"
                "document_metadata:\n"
                "  decision_status: Draft\n"
                "# Body without closing frontmatter fence\n"
            )
            with self.subTest(has_bom=bool(prefix)), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                roots = self._write_trusted_roots(root)
                dsse._build_signed_v2_fixture(
                    root,
                    self.ed_priv,
                    "kms-ed-1",
                    "APR-2026-0048",
                    "09-security-governance/unclosed-fm.md",
                    unclosed_doc,
                    extra_signers=[(self.ec_priv, "kms-ec-1")],
                )
                rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
                self.assertFalse(rep.ok)
                self.assertTrue(
                    any("unclosed YAML frontmatter" in e for e in rep.errors),
                    rep.errors,
                )

    def test_missing_or_invalid_trusted_roots_fails_closed_in_ratchet(self) -> None:
        """P1-03 regression: missing or invalid trusted-roots/approval-signers.json must fail closed in ratchet mode."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rec_dir = root / dsse.RECORDS_DIR
            rec_dir.mkdir(parents=True, exist_ok=True)
            (rec_dir / "APR-2026-0001.yaml").write_text(
                'schema_version: 1\nrecord_id: "APR-2026-0001"\ndocument_path: "a.md"\n',
                encoding="utf-8",
            )
            self.assertFalse((root / dsse.DEFAULT_TRUSTED_ROOTS).exists())
            rep = dsse.validate_repository(root, mode="ratchet")
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("failed to load trusted-roots" in e and "not found" in e for e in rep.errors),
                rep.errors,
            )
            self.assertEqual(dsse.main(["--root", str(root), "--mode", "ratchet"]), 1)

            # Malformed JSON must also fail closed.
            bad_roots = root / dsse.DEFAULT_TRUSTED_ROOTS
            bad_roots.parent.mkdir(parents=True, exist_ok=True)
            bad_roots.write_text("{not-valid-json", encoding="utf-8")
            rep_bad = dsse.validate_repository(root, mode="ratchet")
            self.assertFalse(rep_bad.ok)
            self.assertTrue(any("failed to load trusted-roots" in e for e in rep_bad.errors), rep_bad.errors)

    def test_cli_strict_and_strict_v2_aliases_fail_closed_on_v1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            rec_dir = root / dsse.RECORDS_DIR
            rec_dir.mkdir(parents=True, exist_ok=True)
            (rec_dir / "APR-2026-0001.yaml").write_text(
                'schema_version: 1\nrecord_id: "APR-2026-0001"\ndocument_path: "a.md"\n',
                encoding="utf-8",
            )
            self.assertEqual(dsse.main(["--root", str(root), "--trusted-roots", str(roots), "--mode", "ratchet"]), 0)
            self.assertEqual(dsse.main(["--root", str(root), "--trusted-roots", str(roots), "--mode", "strict"]), 1)
            self.assertEqual(dsse.main(["--root", str(root), "--trusted-roots", str(roots), "--strict"]), 1)
            self.assertEqual(dsse.main(["--root", str(root), "--trusted-roots", str(roots), "--strict-v2"]), 1)

    def test_ratchet_base_ref_rejects_newly_added_v1_grandfather_bypass(self) -> None:
        """P1-01 regression: ratchet + base_ref rejects newly added v1 APR-2025-9999 / APR-2026-0000 / APR-2026-0046."""
        # Direct _is_grandfathered_id boundary checks.
        self.assertTrue(dsse._is_grandfathered_id("APR-2026-0001"))
        self.assertTrue(dsse._is_grandfathered_id("APR-2026-0047"))
        self.assertFalse(dsse._is_grandfathered_id("APR-2025-9999"))
        self.assertFalse(dsse._is_grandfathered_id("APR-2026-0000"))
        self.assertFalse(dsse._is_grandfathered_id("APR-2026-0048"))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            rec_dir = root / dsse.RECORDS_DIR
            rec_dir.mkdir(parents=True, exist_ok=True)
            (rec_dir / "APR-2026-0001.yaml").write_text(
                'schema_version: 1\nrecord_id: "APR-2026-0001"\ndocument_path: "a.md"\n',
                encoding="utf-8",
            )
            subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", str(root), "config", "user.name", "Test"], check=True)
            subprocess.run(["git", "-C", str(root), "add", "."], check=True)
            subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "init"], check=True)

            # Baseline committed v1 record is grandfathered.
            rep_base = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots, base_ref="HEAD")
            self.assertTrue(rep_base.ok, rep_base.errors)
            self.assertEqual(rep_base.grandfathered_v1, ["APR-2026-0001"])

            for spoof_id in ("APR-2025-9999", "APR-2026-0000", "APR-2026-0046"):
                spoof_path = rec_dir / f"{spoof_id}.yaml"
                spoof_path.write_text(
                    f'schema_version: 1\nrecord_id: "{spoof_id}"\ndocument_path: "spoof.md"\n',
                    encoding="utf-8",
                )
                subprocess.run(["git", "-C", str(root), "add", str(spoof_path)], check=True)
                with self.subTest(spoof_id=spoof_id):
                    rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots, base_ref="HEAD")
                    self.assertFalse(rep.ok, f"expected {spoof_id} to be rejected")
                    self.assertNotIn(spoof_id, rep.grandfathered_v1)
                subprocess.run(["git", "-C", str(root), "reset", "-q", "HEAD", "--", str(spoof_path)], check=True)
                spoof_path.unlink()

    def test_trusted_roots_rejects_empty_duplicate_and_malformed_signers(self) -> None:
        """P1-02 regression: duplicate key_id, empty signers, and malformed signer entries must fail closed."""
        active_signer = {
            "key_id": "kms-ed-1",
            "role": "Owner-I",
            "github_login": "oahcom",
            "oidc_issuer": "https://github.com/login/oauth",
            "subject_uri": "https://github.com/oahcom",
            "algorithm": "Ed25519",
            "status": "ACTIVE",
        }
        revoked_signer = dict(active_signer, status="REVOKED")
        cases = [
            ("empty_signers", [], "non-empty list"),
            ("duplicate_key_id", [revoked_signer, active_signer], "duplicate key_id"),
            ("non_dict_entry", ["not-a-dict"], "must be a JSON object"),
            ("missing_key_id", [{"role": "Owner-I", "status": "ACTIVE"}], "missing non-empty string 'key_id'"),
            ("blank_key_id", [{"key_id": "   ", "role": "Owner-I"}], "missing non-empty string 'key_id'"),
        ]
        for label, bad_signers, expected_msg in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                rec_dir = root / dsse.RECORDS_DIR
                rec_dir.mkdir(parents=True, exist_ok=True)
                (rec_dir / "APR-2026-0001.yaml").write_text(
                    'schema_version: 1\nrecord_id: "APR-2026-0001"\ndocument_path: "a.md"\n',
                    encoding="utf-8",
                )
                roots = root / dsse.DEFAULT_TRUSTED_ROOTS
                roots.parent.mkdir(parents=True, exist_ok=True)
                roots.write_text(
                    json.dumps({"required_v2_signatures": 2, "distinct_roles_required": True, "signers": bad_signers}),
                    encoding="utf-8",
                )
                rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
                self.assertFalse(rep.ok, f"case {label} unexpectedly passed")
                self.assertTrue(
                    any(expected_msg in e for e in rep.errors),
                    f"case {label}: expected {expected_msg!r} in {rep.errors}",
                )

    def test_yaml_loader_rejects_aliases_and_non_string_keys(self) -> None:
        """P2-01 regression: DuplicateKeySafeLoader must reject YAML aliases and non-string mapping keys."""
        alias_bomb = "a: &a [1, 2]\nb: [*a, *a]\n"
        with self.assertRaises(Exception) as ctx_alias:
            dsse.strict_yaml_load(alias_bomb)
        self.assertIn("YAML aliases are forbidden", str(ctx_alias.exception))

        for label, payload in (
            ("int_key", "123: foo\n"),
            ("bool_key", "true: bar\n"),
            ("null_key", "null: baz\n"),
        ):
            with self.subTest(case=label):
                with self.assertRaises(Exception) as ctx_key:
                    dsse.strict_yaml_load(payload)
                self.assertIn("YAML mapping keys must be strings", str(ctx_key.exception))

        # End-to-end rejection via validate_repository for alias, non-string key, and non-string record_id/document_path.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            rec_dir = root / dsse.RECORDS_DIR
            rec_dir.mkdir(parents=True, exist_ok=True)
            (rec_dir / "APR-2026-0048.yaml").write_text(
                'schema_version: 2\nrecord_id: &r "APR-2026-0048"\ndocument_path: *r\n',
                encoding="utf-8",
            )
            (rec_dir / "APR-2026-0049.yaml").write_text(
                'schema_version: 2\nrecord_id: "APR-2026-0049"\n123: bad\n',
                encoding="utf-8",
            )
            (rec_dir / "APR-2026-0050.yaml").write_text(
                "schema_version: 2\nrecord_id: 20260050\ndocument_path: 456\n",
                encoding="utf-8",
            )
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(any("YAML aliases are forbidden" in e for e in rep.errors), rep.errors)
            self.assertTrue(any("YAML mapping keys must be strings" in e for e in rep.errors), rep.errors)
            self.assertTrue(any("record_id must be a string" in e for e in rep.errors), rep.errors)

    def test_canonical_body_sha256_strips_utf8_bom_consistently(self) -> None:
        """P2-02 regression: canonical_body_sha256 strips leading UTF-8 BOM consistently with frontmatter parser."""
        bom_doc = "\ufeff" + self.sample_doc
        self.assertEqual(
            dsse.canonical_body_sha256(bom_doc),
            dsse.canonical_body_sha256(self.sample_doc),
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/bom-valid.md",
                bom_doc,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertTrue(rep.ok, rep.errors)
            self.assertEqual(rep.v2_verified, 1)



    def _legacy_initial(self, root: Path, record_id: str = "APR-2026-0001") -> None:
        rec_dir = root / dsse.RECORDS_DIR
        rec_dir.mkdir(parents=True, exist_ok=True)
        _, body_hash, _ = provenance._load_document_management()
        document_version = body_hash(self.sample_doc)
        (rec_dir / f"{record_id}.yaml").write_text(
            f'schema_version: 1\nrecord_id: "{record_id}"\n'
            'document_path: "09-security-governance/demo.md"\n'
            'decision: "APPROVED"\n'
            f'document_version: "{document_version}"\n'
            'approver: "Alice Example"\n'
            'approved_at: "2026-12-02T10:00:00+08:00"\n'
            'authority_ref: "GOV-OWNER-001"\n'
            'external_anchor:\n'
            '  type: "github_issue_comment"\n'
            '  repository: "oahcom/AiMemoryBrainArchitecture"\n'
            '  issue: 2600\n'
            '  comment_id: 123456\n'
            'recorded_at: "2026-12-02T11:00:00+08:00"\n'
            'recorded_by: "Bob Example"\n'
            'change_type: "INITIAL"\n',
            encoding="utf-8",
            newline="\n",
        )

    def _v2_demo(self, root: Path, record_id: str = "APR-2026-0048", **kw):
        return dsse._build_signed_v2_fixture(
            root, self.ed_priv, "kms-ed-1", record_id, "09-security-governance/demo.md", self.sample_doc,
            extra_signers=[(self.ec_priv, "kms-ec-1")], **kw,
        )

    def test_v2_initial_cannot_duplicate_legacy_v1_initial_in_any_lexical_order(self) -> None:
        cases = (
            ("APR-2026-0001", "APR-2025-0001"),  # v2 sorts before legacy
            ("APR-2026-0001", "APR-2026-0000"),
            ("APR-2026-0047", "APR-2026-0000"),
            ("APR-2026-0001", "APR-2026-0048"),  # legacy sorts before v2
        )
        for legacy_id, v2_id in cases:
            with self.subTest(legacy_id=legacy_id, v2_id=v2_id), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                roots = self._write_trusted_roots(root)
                self._legacy_initial(root, legacy_id)
                self._v2_demo(root, v2_id)
                rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
                self.assertFalse(rep.ok)
                self.assertEqual(rep.verified_records, [])
                self.assertTrue(
                    any("duplicate INITIAL" in e and legacy_id in e for e in rep.errors),
                    rep.errors,
                )

    def test_v2_amend_superseding_legacy_v1_initial_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            self._legacy_initial(root)
            self._v2_demo(root, change_type="AMEND", supersedes="APR-2026-0001")
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertTrue(rep.ok, rep.errors)
            self.assertEqual([m["record_id"] for m in rep.verified_records], ["APR-2026-0048"])

    def test_dag_invalid_v2_record_is_not_verified_or_proven(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_trusted_roots(root)
            self._v2_demo(root, change_type="AMEND", supersedes="APR-2026-9999")
            rep = dsse.validate_repository(root, mode="ratchet")
            self.assertFalse(rep.ok)
            self.assertEqual(rep.verified_records, [])
            self.assertEqual(rep.v2_verified, 0)
            self.assertTrue(any("supersedes target" in e for e in rep.errors), rep.errors)
            findings, problems = provenance.collect_findings(root)
            self.assertEqual([f.path for f in findings], ["09-security-governance/demo.md"])
            self.assertTrue(any("APR-v2 DSSE gate" in p and "supersedes target" in p for p in problems), problems)
            baseline = root / "baseline.txt"
            self.assertEqual(provenance.write_baseline(baseline, findings, "2026-12-23"), 1)
            self.assertIn("09-security-governance/demo.md\t", baseline.read_text(encoding="utf-8"))

    def test_revoked_v2_record_is_not_proven(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_trusted_roots(root)
            self._v2_demo(root)
            self._v2_demo(root, record_id="APR-2026-0049", change_type="REVOKE",
                         supersedes="APR-2026-0048", decision="REVOKED")
            rep = dsse.validate_repository(root, mode="ratchet")
            self.assertTrue(rep.ok, rep.errors)
            self.assertEqual(len(rep.verified_records), 2)
            findings, problems = provenance.collect_findings(root)
            self.assertEqual([f.path for f in findings], ["09-security-governance/demo.md"])
            self.assertEqual(problems, [])

    def test_v2_revoke_overrides_legacy_v1_approval(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            self._legacy_initial(root)
            doc_path = root / "09-security-governance/demo.md"
            doc_path.parent.mkdir(parents=True, exist_ok=True)
            doc_path.write_text(self.sample_doc, encoding="utf-8", newline="\n")
            findings, problems = provenance.collect_findings(root)
            self.assertEqual((findings, problems), ([], []))

            self._v2_demo(
                root,
                change_type="REVOKE",
                supersedes="APR-2026-0001",
                decision="REVOKED",
            )
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertTrue(rep.ok, rep.errors)
            self.assertEqual(
                [meta["record_id"] for meta in rep.verified_records],
                ["APR-2026-0048"],
            )
            findings, problems = provenance.collect_findings(root)
            self.assertEqual([f.path for f in findings], ["09-security-governance/demo.md"])
            self.assertEqual(problems, [])

    def test_supersedes_chain_propagates_invalid_parent_signature(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_trusted_roots(root)
            self._v2_demo(root, record_id="APR-2026-0048")
            self._v2_demo(
                root,
                record_id="APR-2026-0049",
                change_type="AMEND",
                supersedes="APR-2026-0048",
            )
            self._v2_demo(
                root,
                record_id="APR-2026-0050",
                change_type="AMEND",
                supersedes="APR-2026-0049",
            )
            sidecar = root / dsse.RECORDS_DIR / "APR-2026-0048.sigstore.json"
            bundle = json.loads(sidecar.read_text(encoding="utf-8"))
            sig = bytearray(base64.b64decode(bundle["dsseEnvelope"]["signatures"][0]["sig"]))
            sig[0] ^= 0xFF
            bundle["dsseEnvelope"]["signatures"][0]["sig"] = base64.b64encode(bytes(sig)).decode("ascii")
            sidecar.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")

            rep = dsse.validate_repository(root, mode="ratchet")
            self.assertFalse(rep.ok)
            self.assertEqual(rep.verified_records, [])
            self.assertTrue(
                any(
                    "APR-2026-0049" in e
                    and "supersedes invalid parent" in e
                    and "APR-2026-0048" in e
                    for e in rep.errors
                ),
                rep.errors,
            )
            self.assertTrue(
                any(
                    "APR-2026-0050" in e
                    and "supersedes invalid parent" in e
                    and "APR-2026-0049" in e
                    for e in rep.errors
                ),
                rep.errors,
            )
            findings, problems = provenance.collect_findings(root)
            self.assertEqual([f.path for f in findings], ["09-security-governance/demo.md"])
            self.assertTrue(any("APR-v2 DSSE gate" in p for p in problems), problems)

    def test_supersedes_chain_propagates_dag_invalid_parent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_trusted_roots(root)
            self._v2_demo(root, record_id="APR-2026-0048")
            self._v2_demo(root, record_id="APR-2026-0049")
            self._v2_demo(
                root,
                record_id="APR-2026-0050",
                change_type="AMEND",
                supersedes="APR-2026-0048",
            )
            self._v2_demo(
                root,
                record_id="APR-2026-0051",
                change_type="AMEND",
                supersedes="APR-2026-0050",
            )

            rep = dsse.validate_repository(root, mode="ratchet")
            self.assertFalse(rep.ok)
            self.assertEqual(rep.verified_records, [])
            self.assertTrue(any("duplicate INITIAL" in e for e in rep.errors), rep.errors)
            self.assertTrue(
                any(
                    "APR-2026-0050" in e and "supersedes invalid parent" in e
                    for e in rep.errors
                ),
                rep.errors,
            )
            self.assertTrue(
                any(
                    "APR-2026-0051" in e and "supersedes invalid parent" in e
                    for e in rep.errors
                ),
                rep.errors,
            )
            findings, problems = provenance.collect_findings(root)
            self.assertEqual([f.path for f in findings], ["09-security-governance/demo.md"])
            self.assertTrue(any("APR-v2 DSSE gate" in p for p in problems), problems)

    def test_provenance_gate_accepts_verified_v2_record(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_trusted_roots(root)
            self._v2_demo(root)
            findings, problems = provenance.collect_findings(root)
            self.assertEqual(findings, [])
            self.assertEqual(problems, [])
            (root / "09-security-governance/demo.md").write_text(self.sample_doc + "tampered\n", encoding="utf-8")
            findings, _ = provenance.collect_findings(root)
            self.assertEqual([f.path for f in findings], ["09-security-governance/demo.md"])

class TrustedRootsAndMerkleTests(unittest.TestCase):
    def test_repo_trusted_roots_registry_loads_without_placeholder_active_keys(self) -> None:
        roots_path = Path(__file__).resolve().parents[2] / dsse.DEFAULT_TRUSTED_ROOTS
        self.assertTrue(roots_path.is_file(), f"missing {roots_path}")
        raw_text = roots_path.read_text(encoding="utf-8")
        self.assertNotIn("FupBqBqwo", raw_text)
        self.assertNotIn('"oidc_issuer": "https://token.actions.githubusercontent.com"', raw_text)
        cfg = dsse._load_trusted_root_config(roots_path)
        self.assertEqual(cfg.required_v2_signatures, 2)
        self.assertTrue(cfg.distinct_roles_required)
        self.assertIn("owner-i-ed25519-v1", cfg.signers)
        self.assertIn("arch-gov-ed25519-v1", cfg.signers)
        for key_id, entry in cfg.signers.items():
            self.assertEqual(entry.get("status"), "PENDING_KEY_CEREMONY", key_id)
            self.assertIsNone(entry.get("public_key_pem"), key_id)
            self.assertFalse(dsse._is_forbidden_identity(entry.get("oidc_issuer", "")), key_id)

    def test_rfc9162_merkle_root_domain_separation(self) -> None:
        import hashlib
        empty = dsse.rfc9162_merkle_root([])
        self.assertEqual(empty, hashlib.sha256(b"").hexdigest())
        leaf_a = b"leaf-a"
        leaf_b = b"leaf-b"
        h_a = hashlib.sha256(b"\x00" + leaf_a).digest()
        h_b = hashlib.sha256(b"\x00" + leaf_b).digest()
        expected = hashlib.sha256(b"\x01" + h_a + h_b).hexdigest()
        self.assertEqual(dsse.rfc9162_merkle_root([leaf_a, leaf_b]), expected)



class StrictJsonDuplicateKeyTests(ApprovalDSSETestBase, unittest.TestCase):
    def test_strict_json_loads_rejects_duplicate_keys_and_nonstandard_constants(self) -> None:
        for raw in (
            '{"a": 1, "a": 2}',
            '{"outer": {"k": 1, "k": 2}}',
            '{"items": [{"x": true, "x": false}]}',
        ):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError) as ctx:
                    dsse.strict_json_loads(raw, context="test")
                self.assertIn("Duplicate JSON key", str(ctx.exception))

        for bad_const in ('{"v": NaN}', '{"v": Infinity}'):
            with self.subTest(bad_const=bad_const):
                with self.assertRaises(ValueError) as ctx:
                    dsse.strict_json_loads(bad_const, context="test")
                self.assertIn("Non-standard JSON constant", str(ctx.exception))

    def test_sidecar_duplicate_json_key_rejected_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            _, sidecar_path = dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/bom-valid.md",
                self.sample_doc,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            raw = sidecar_path.read_text(encoding="utf-8")
            tampered = raw.replace('"payloadType":', '"payloadType": "dup", "payloadType":', 1)
            sidecar_path.write_text(tampered, encoding="utf-8")
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(any("Duplicate JSON key" in e for e in rep.errors), rep.errors)

    def test_dsse_payload_duplicate_json_key_rejected_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            _, sidecar_path = dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/bom-valid.md",
                self.sample_doc,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            bundle = json.loads(sidecar_path.read_text(encoding="utf-8"))
            orig_payload = base64.b64decode(bundle["dsseEnvelope"]["payload"]).decode("utf-8")
            dup_payload = orig_payload.replace('"decision":', '"decision": "REJECT", "decision":', 1).encode("utf-8")
            pae = dsse.dsse_pae(dsse.DSSE_PAYLOAD_TYPE, dup_payload)
            bundle["dsseEnvelope"]["payload"] = base64.b64encode(dup_payload).decode("ascii")
            bundle["dsseEnvelope"]["signatures"] = [
                {"keyid": "kms-ed-1", "sig": base64.b64encode(dsse._sign_pae(self.ed_priv, pae)).decode("ascii")},
                {"keyid": "kms-ec-1", "sig": base64.b64encode(dsse._sign_pae(self.ec_priv, pae)).decode("ascii")},
            ]
            sidecar_path.write_text(json.dumps(bundle, indent=2), encoding="utf-8")
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(any("Duplicate JSON key" in e for e in rep.errors), rep.errors)

    def test_trusted_roots_duplicate_json_key_rejected_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tr_path = Path(tmp) / "approval-signers.json"
            tr_path.write_text(
                '{"schema_version": 1, "signers": [{"key_id": "k1", "key_id": "k2"}]}',
                encoding="utf-8",
            )
            with self.assertRaises(ValueError) as ctx:
                dsse._load_trusted_root_config(tr_path)
            self.assertIn("Duplicate JSON key", str(ctx.exception))

    def test_rekor_canonicalized_body_duplicate_json_key_rejected_fail_closed(self) -> None:
        rekor_priv = ec.generate_private_key(ec.SECP256R1())
        body_raw = b'{"kind":"dsse","spec":{"payloadHash":"abc","payloadHash":"def"}}'
        entry = {
            "logID": dsse.rekor_log_id_from_public_key(rekor_priv.public_key()),
            "logIndex": 1,
            "integratedTime": 1700000000,
            "canonicalizedBody": base64.b64encode(body_raw).decode("ascii"),
            "inclusionPromise": {
                "signedEntryTimestamp": base64.b64encode(b"dummy").decode("ascii"),
            },
        }
        _, errs = dsse._verify_rekor_tlog_entry(
            entry,
            b"{}",
            dsse.dsse_pae(dsse.DSSE_PAYLOAD_TYPE, b"{}"),
            {entry["logID"]: rekor_priv.public_key()},
        )
        self.assertTrue(any("Duplicate JSON key" in e for e in errs), errs)

    def test_kms_oidc_issuer_mismatch_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            roots_data = json.loads(roots.read_text(encoding="utf-8"))
            roots_data["signers"][0]["oidc_issuer"] = "https://accounts.google.com"
            roots.write_text(json.dumps(roots_data, indent=2), encoding="utf-8")
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0050",
                "09-security-governance/kms-issuer.md",
                self.sample_doc,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("approver_identity" in e or "oidc_issuer" in e for e in rep.errors),
                rep.errors,
            )

    def test_kms_subject_uri_mismatch_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            roots_data = json.loads(roots.read_text(encoding="utf-8"))
            roots_data["signers"][0]["subject_uri"] = "https://github.com/impostor"
            roots.write_text(json.dumps(roots_data, indent=2), encoding="utf-8")
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0051",
                "09-security-governance/kms-subject.md",
                self.sample_doc,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("approver_identity" in e or "subject_uri" in e for e in rep.errors),
                rep.errors,
            )

    def test_kms_missing_oidc_issuer_or_subject_uri_in_trusted_roots_rejected(self) -> None:
        for field in ("oidc_issuer", "subject_uri"):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                roots = self._write_trusted_roots(root)
                roots_data = json.loads(roots.read_text(encoding="utf-8"))
                del roots_data["signers"][0][field]
                roots.write_text(json.dumps(roots_data, indent=2), encoding="utf-8")
                dsse._build_signed_v2_fixture(
                    root,
                    self.ed_priv,
                    "kms-ed-1",
                    "APR-2026-0052",
                    "09-security-governance/kms-missing-field.md",
                    self.sample_doc,
                    extra_signers=[(self.ec_priv, "kms-ec-1")],
                )
                rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
                self.assertFalse(rep.ok)
                self.assertTrue(any(field in e for e in rep.errors), rep.errors)

    def test_kms_split_identity_across_two_signers_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            roots_data = json.loads(roots.read_text(encoding="utf-8"))
            # Signer 0 has matching github_login ('oahcom') but wrong subject_uri.
            roots_data["signers"][0]["subject_uri"] = "https://github.com/other-user"
            # Signer 1 has matching subject_uri ('https://github.com/oahcom') but different github_login.
            roots_data["signers"][1]["subject_uri"] = "https://github.com/oahcom"
            roots.write_text(json.dumps(roots_data, indent=2), encoding="utf-8")
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0053",
                "09-security-governance/kms-split-id.md",
                self.sample_doc,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(any("approver_identity" in e for e in rep.errors), rep.errors)

    def test_trusted_roots_hard_floor_rejects_quorum_downgrade_and_distinct_roles_false(self) -> None:
        """R2 P1-01: Hard floor rejects required_v2_signatures < 2 and distinct_roles_required=False."""
        for bad_req in (1, 0, -1, False):
            with self.subTest(required_v2_signatures=bad_req), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                roots = self._write_trusted_roots(
                    root,
                    required_v2_signatures=bad_req,  # type: ignore[arg-type]
                    distinct_roles_required=True,
                )
                (root / dsse.RECORDS_DIR).mkdir(parents=True, exist_ok=True)
                rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
                self.assertFalse(rep.ok)
                self.assertTrue(any("required_v2_signatures" in e for e in rep.errors), rep.errors)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(
                root,
                required_v2_signatures=2,
                distinct_roles_required=False,
            )
            (root / dsse.RECORDS_DIR).mkdir(parents=True, exist_ok=True)
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(any("distinct_roles_required" in e for e in rep.errors), rep.errors)

    def _init_git_repo_with_base(self, root: Path, *, include_trusted_roots: bool = True, req_sigs: int = 2) -> str:
        subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.name", "Test"], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.invalid"], check=True)
        (root / dsse.RECORDS_DIR).mkdir(parents=True, exist_ok=True)
        (root / dsse.RECORDS_DIR / "APR-2026-0001.yaml").write_text(
            "record_id: APR-2026-0001\nschema_version: 1\ndocument_path: 00-governance/demo.md\n",
            encoding="utf-8",
        )
        if include_trusted_roots:
            roots = self._write_trusted_roots(root, required_v2_signatures=req_sigs, distinct_roles_required=True)
            data = json.loads(roots.read_text(encoding="utf-8"))
            data["forbidden_approvers"] = ["github-actions[bot]", "coordinator session"]
            data["forbidden_oidc_issuers"] = ["https://token.actions.githubusercontent.com"]
            roots.write_text(json.dumps(data, indent=2), encoding="utf-8")
        subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "base"], check=True)
        return subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

    def test_candidate_pr_cannot_inject_rogue_signer_into_trusted_roots_with_base_ref(self) -> None:
        """R2 P1-01: Candidate PR editing trusted-roots to self-sign APR-v2 must fail closed against --base-ref."""
        rogue_ed_priv = ed25519.Ed25519PrivateKey.generate()
        rogue_ec_priv = ec.generate_private_key(ec.SECP256R1())
        rogue_ed_pem = rogue_ed_priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode("utf-8")
        rogue_ec_pem = rogue_ec_priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode("utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base_sha = self._init_git_repo_with_base(root, include_trusted_roots=True)
            roots = root / dsse.DEFAULT_TRUSTED_ROOTS
            data = json.loads(roots.read_text(encoding="utf-8"))
            data["signers"].extend([
                {
                    "key_id": "rogue-ed-1",
                    "role": "Owner-I",
                    "github_login": "oahcom",
                    "oidc_issuer": "https://github.com/login/oauth",
                    "subject_uri": "https://github.com/oahcom",
                    "algorithm": "Ed25519",
                    "status": "ACTIVE",
                    "public_key_pem": rogue_ed_pem,
                },
                {
                    "key_id": "rogue-ec-1",
                    "role": "Architecture-Governance",
                    "github_login": "oahcom",
                    "oidc_issuer": "https://github.com/login/oauth",
                    "subject_uri": "https://github.com/oahcom",
                    "algorithm": "ECDSA-P256-SHA256",
                    "status": "ACTIVE",
                    "public_key_pem": rogue_ec_pem,
                },
            ])
            roots.write_text(json.dumps(data, indent=2), encoding="utf-8")
            dsse._build_signed_v2_fixture(
                root,
                rogue_ed_priv,
                "rogue-ed-1",
                "APR-2026-0048",
                "09-security-governance/rogue-self-auth.md",
                self.sample_doc,
                extra_signers=[(rogue_ec_priv, "rogue-ec-1")],
            )
            rep = dsse.validate_repository(root, mode="ratchet", base_ref=base_sha)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("self-authorization vector blocked" in e for e in rep.errors),
                rep.errors,
            )
            self.assertTrue(
                any("not in trusted-roots" in e or "unknown signer" in e or "untrusted" in e for e in rep.errors),
                rep.errors,
            )

    def test_candidate_pr_cannot_downgrade_or_delete_trusted_roots_relative_to_base_ref(self) -> None:
        """R2 P1-01: Downgrading threshold, dropping forbidden lists, or deleting trusted-roots fails closed."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base_sha = self._init_git_repo_with_base(root, include_trusted_roots=True, req_sigs=3)
            roots = root / dsse.DEFAULT_TRUSTED_ROOTS

            # Case 1: Downgrade required_v2_signatures from 3 to 2 relative to base_ref.
            data = json.loads(roots.read_text(encoding="utf-8"))
            data["required_v2_signatures"] = 2
            roots.write_text(json.dumps(data, indent=2), encoding="utf-8")
            rep = dsse.validate_repository(root, mode="ratchet", base_ref=base_sha)
            self.assertFalse(rep.ok)
            self.assertTrue(any("downgraded" in e for e in rep.errors), rep.errors)

            # Case 2: Remove entry from forbidden_approvers relative to base_ref.
            data["required_v2_signatures"] = 3
            data["forbidden_approvers"] = ["coordinator session"]
            roots.write_text(json.dumps(data, indent=2), encoding="utf-8")
            rep = dsse.validate_repository(root, mode="ratchet", base_ref=base_sha)
            self.assertFalse(rep.ok)
            self.assertTrue(any("removed forbidden_approvers" in e for e in rep.errors), rep.errors)

            # Case 3: Delete trusted-roots/approval-signers.json relative to base_ref.
            roots.unlink()
            rep = dsse.validate_repository(root, mode="ratchet", base_ref=base_sha)
            self.assertFalse(rep.ok)
            self.assertTrue(any("deleted or removed" in e for e in rep.errors), rep.errors)

    def test_bootstrap_pr_blocks_v2_self_authorization_but_allows_grandfathered_v1(self) -> None:
        """R2 P1-01: When base_ref lacks trusted-roots, v2 records cannot self-authorize, while v1 passes."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base_sha = self._init_git_repo_with_base(root, include_trusted_roots=False)
            self._write_trusted_roots(root, required_v2_signatures=2, distinct_roles_required=True)

            # Bootstrap with only grandfathered v1 passes.
            rep_ok = dsse.validate_repository(root, mode="ratchet", base_ref=base_sha)
            self.assertTrue(rep_ok.ok, rep_ok.errors)

            # Adding a v2 record signed by the un-committed bootstrap trust root fails closed.
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/bootstrap-self-auth.md",
                self.sample_doc,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            rep_bad = dsse.validate_repository(root, mode="ratchet", base_ref=base_sha)
            self.assertFalse(rep_bad.ok)
            self.assertTrue(any("un-committed bootstrap" in e for e in rep_bad.errors), rep_bad.errors)

    def test_candidate_pr_cannot_bypass_apr_comutation_via_git_rename(self) -> None:
        """R2-P1-02: Renaming a file into/out of approval-records while editing trusted-roots must fail closed."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Seed a staged YAML outside approval-records in the base commit.
            staged = root / "docs" / "staged-apr.yaml"
            staged.parent.mkdir(parents=True, exist_ok=True)
            staged.write_text(
                'schema_version: 2\nrecord_id: "APR-2026-0048"\n'
                'document_path: "09-security-governance/demo.md"\ndecision: "APPROVED"\n'
                'approver: "oahcom"\nchange_type: "INITIAL"\n',
                encoding="utf-8",
            )
            base_sha = self._init_git_repo_with_base(root, include_trusted_roots=True)

            # Candidate PR mutates trusted-roots and uses `git mv` to rename docs/staged-apr.yaml into RECORDS_DIR.
            roots = root / dsse.DEFAULT_TRUSTED_ROOTS
            data = json.loads(roots.read_text(encoding="utf-8"))
            data["signers"].append(
                {
                    "key_id": "rogue-signer",
                    "role": "Security-Auditor",
                    "github_login": "rogue",
                    "oidc_issuer": "https://github.com/login/oauth",
                    "subject_uri": "https://github.com/rogue",
                    "algorithm": "Ed25519",
                    "status": "ACTIVE",
                    "public_key_pem": self.ed_same_role_pub_pem,
                }
            )
            roots.write_text(json.dumps(data, indent=2), encoding="utf-8")
            dst = root / dsse.RECORDS_DIR / "APR-2026-0048.yaml"
            subprocess.run(
                ["git", "-C", str(root), "mv", "docs/staged-apr.yaml", str(dst.relative_to(root))],
                check=True,
                capture_output=True,
            )

            _, _, root_errs = dsse.resolve_trusted_root_for_repo(root, None, base_sha)
            self.assertTrue(
                any("self-authorization vector blocked" in e for e in root_errs),
                f"Expected rename co-mutation block, got: {root_errs}",
            )


if __name__ == "__main__":
    unittest.main()
