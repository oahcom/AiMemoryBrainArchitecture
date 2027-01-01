#!/usr/bin/env python3
"""DAG chain propagation and provenance revocation regressions for Issue #3334.

Split from test_check_approval_dsse_security.py to keep each test module under
1,000 lines. Exercises the fail-closed contract around supersedes chains and
the provenance gate's v1 fallback:
  * a verified v2 REVOKE defeats a legacy v1 approval for the same document;
  * a revoked or invalid v2 record blocks legacy v1 fallback;
  * dag_invalid_ids propagates from a bad parent through all descendants;
  * parent verification failures (tampered/missing sidecar) propagate;
  * supersedes cycles invalidate every member.
"""

from __future__ import annotations

import base64
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_CI = Path(__file__).resolve().parent
if str(SCRIPTS_CI) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_CI))

import check_approval_dsse as dsse  # noqa: E402
import check_approved_status_provenance as provenance  # noqa: E402
from _approval_dsse_test_helpers import ApprovalDSSETestBase  # noqa: E402


class ApprovalDSSEChainAndProvenanceSecurityTests(ApprovalDSSETestBase, unittest.TestCase):
    def _legacy_initial(self, root: Path, record_id: str = "APR-2026-0001") -> None:
        _, body_hash, _ = provenance._load_document_management()
        digest = body_hash(self.sample_doc)
        rec_dir = root / dsse.RECORDS_DIR
        rec_dir.mkdir(parents=True, exist_ok=True)
        (rec_dir / f"{record_id}.yaml").write_text(
            f'schema_version: 1\nrecord_id: "{record_id}"\n'
            'document_path: "09-security-governance/demo.md"\n'
            "decision: APPROVED\n"
            f'document_version: "{digest}"\n'
            'approver: "oahcom"\n'
            'approved_at: "2026-12-02T10:00:00+08:00"\n'
            'authority_ref: "GOV-OWNER-001"\n'
            "external_anchor:\n"
            "  type: github_issue_comment\n"
            "  repository: oahcom/AiMemoryBrainArchitecture\n"
            "  issue: 2600\n"
            "  comment_id: 123456\n"
            'recorded_at: "2026-12-02T11:00:00+08:00"\n'
            'recorded_by: "Bob Example"\n'
            "change_type: INITIAL\n",
            encoding="utf-8",
        )

    def _v2_demo(self, root: Path, record_id: str = "APR-2026-0048", **kw):
        return dsse._build_signed_v2_fixture(
            root, self.ed_priv, "kms-ed-1", record_id,
            "09-security-governance/demo.md", self.sample_doc,
            extra_signers=[(self.ec_priv, "kms-ec-1")], **kw,
        )

    def _tamper_sidecar_signature(self, sidecar: Path) -> None:
        bundle = json.loads(sidecar.read_text(encoding="utf-8"))
        signatures = bundle["dsseEnvelope"]["signatures"]
        raw = base64.b64decode(signatures[0]["sig"])
        signatures[0]["sig"] = base64.b64encode(b"\x00" * len(raw)).decode("ascii")
        sidecar.write_text(json.dumps(bundle, indent=2), encoding="utf-8")

    def test_legacy_v1_record_alone_proves_document(self) -> None:
        """Control: a valid v1 record proves the document when no v2 state exists."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._legacy_initial(root)
            findings, problems = provenance.collect_findings(root)
            self.assertEqual(findings, [])
            self.assertEqual(problems, [])

    def test_v2_revoke_revokes_legacy_v1_initial_approval(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            self._legacy_initial(root)
            self._v2_demo(
                root, change_type="REVOKE", supersedes="APR-2026-0001", decision="REVOKED",
            )
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertTrue(rep.ok, rep.errors)
            self.assertEqual(
                [m["record_id"] for m in rep.verified_records], ["APR-2026-0048"]
            )
            findings, problems = provenance.collect_findings(root)
            self.assertEqual([f.path for f in findings], ["09-security-governance/demo.md"])
            self.assertEqual(problems, [])

    def test_invalid_v2_record_blocks_legacy_v1_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            self._legacy_initial(root)
            self._v2_demo(root, change_type="AMEND", supersedes="APR-2026-9999")
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertEqual(rep.verified_records, [])
            findings, problems = provenance.collect_findings(root)
            self.assertEqual([f.path for f in findings], ["09-security-governance/demo.md"])
            self.assertTrue(
                any("APR-v2 DSSE gate" in p and "supersedes target" in p for p in problems),
                problems,
            )

    def test_tampered_v2_record_blocks_legacy_v1_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            self._legacy_initial(root)
            _, sidecar = self._v2_demo(
                root, change_type="AMEND", supersedes="APR-2026-0001",
            )
            self._tamper_sidecar_signature(sidecar)
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertEqual(rep.verified_records, [])
            findings, problems = provenance.collect_findings(root)
            self.assertEqual([f.path for f in findings], ["09-security-governance/demo.md"])
            self.assertTrue(any("APR-v2 DSSE gate" in p for p in problems), problems)

    def test_dag_invalid_ids_propagate_to_all_descendants(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            self._v2_demo(root)
            self._v2_demo(
                root, record_id="APR-2026-0049", change_type="AMEND",
                supersedes="APR-2026-0048",
            )
            self._v2_demo(
                root, record_id="APR-2026-0050", change_type="AMEND",
                supersedes="APR-2026-0049",
            )
            self._v2_demo(root, record_id="APR-2026-0051")
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertEqual(rep.verified_records, [])
            self.assertTrue(any("duplicate INITIAL" in e for e in rep.errors), rep.errors)
            self.assertTrue(
                any("APR-2026-0049.yaml" in e and "DAG-invalid" in e for e in rep.errors),
                rep.errors,
            )
            self.assertTrue(
                any("APR-2026-0050.yaml" in e and "DAG-invalid" in e for e in rep.errors),
                rep.errors,
            )
            findings, problems = provenance.collect_findings(root)
            self.assertEqual([f.path for f in findings], ["09-security-governance/demo.md"])
            self.assertTrue(any("APR-v2 DSSE gate" in p for p in problems), problems)

    def test_parent_verification_failure_propagates_to_children(self) -> None:
        for mode in ("tampered_signature", "missing_sidecar"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                roots = self._write_trusted_roots(root)
                _, parent_sidecar = self._v2_demo(root)
                self._v2_demo(
                    root, record_id="APR-2026-0049", change_type="AMEND",
                    supersedes="APR-2026-0048",
                )
                self._v2_demo(
                    root, record_id="APR-2026-0050", change_type="AMEND",
                    supersedes="APR-2026-0049",
                )
                if mode == "tampered_signature":
                    self._tamper_sidecar_signature(parent_sidecar)
                else:
                    parent_sidecar.unlink()
                rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
                self.assertFalse(rep.ok)
                self.assertEqual(rep.verified_records, [])
                self.assertTrue(
                    any(
                        "APR-2026-0049.yaml" in e and "APR-2026-0048" in e
                        and ("failed verification" in e or "DAG-invalid" in e)
                        for e in rep.errors
                    ),
                    rep.errors,
                )
                self.assertTrue(
                    any(
                        "APR-2026-0050.yaml" in e and "APR-2026-0049" in e
                        and ("failed verification" in e or "DAG-invalid" in e)
                        for e in rep.errors
                    ),
                    rep.errors,
                )
                findings, problems = provenance.collect_findings(root)
                self.assertEqual([f.path for f in findings], ["09-security-governance/demo.md"])
                self.assertTrue(any("APR-v2 DSSE gate" in p for p in problems), problems)

    def test_supersedes_cycle_invalidates_every_member(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            self._v2_demo(
                root, record_id="APR-2026-0048", change_type="AMEND",
                supersedes="APR-2026-0049",
            )
            self._v2_demo(
                root, record_id="APR-2026-0049", change_type="AMEND",
                supersedes="APR-2026-0048",
            )
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertEqual(rep.verified_records, [])
            self.assertTrue(any("supersedes cycle" in e for e in rep.errors), rep.errors)

    def test_non_canonical_v2_initial_blocks_duplicate_initial_and_v1_fallback(self) -> None:
        bad_paths = (
            "./09-security-governance/demo.md",
            "09-security-governance//demo.md",
            "09-security-governance/./demo.md",
        )
        for bad_rel in bad_paths:
            with self.subTest(bad_rel=bad_rel), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                roots = self._write_trusted_roots(root)
                self._legacy_initial(root)
                dsse._build_signed_v2_fixture(
                    root, self.ed_priv, "kms-ed-1", "APR-2026-0048",
                    bad_rel, self.sample_doc,
                    extra_signers=[(self.ec_priv, "kms-ec-1")],
                )
                rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
                self.assertFalse(rep.ok)
                self.assertEqual(rep.verified_records, [])
                self.assertTrue(any("non-canonical document_path" in e for e in rep.errors), rep.errors)
                self.assertTrue(any("duplicate INITIAL" in e for e in rep.errors), rep.errors)
                findings, problems = provenance.collect_findings(root)
                self.assertEqual([f.path for f in findings], ["09-security-governance/demo.md"])
                self.assertTrue(any("APR-v2 DSSE gate" in p for p in problems), problems)

            with self.subTest(v2_dup=bad_rel), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                roots = self._write_trusted_roots(root)
                self._v2_demo(root, record_id="APR-2026-0048")
                dsse._build_signed_v2_fixture(
                    root, self.ed_priv, "kms-ed-1", "APR-2026-0049",
                    bad_rel, self.sample_doc,
                    extra_signers=[(self.ec_priv, "kms-ec-1")],
                )
                rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
                self.assertFalse(rep.ok)
                self.assertEqual(rep.verified_records, [])
                self.assertTrue(any("non-canonical document_path" in e for e in rep.errors), rep.errors)
                self.assertTrue(any("duplicate INITIAL" in e for e in rep.errors), rep.errors)

    def test_non_canonical_v2_revoke_cannot_fallback_to_legacy_v1(self) -> None:
        bad_paths = (
            "./09-security-governance/demo.md",
            "09-security-governance//demo.md",
            "09-security-governance/./demo.md",
        )
        for bad_rel in bad_paths:
            with self.subTest(bad_rel=bad_rel), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                roots = self._write_trusted_roots(root)
                self._legacy_initial(root)
                dsse._build_signed_v2_fixture(
                    root, self.ed_priv, "kms-ed-1", "APR-2026-0048",
                    bad_rel, self.sample_doc,
                    change_type="REVOKE", supersedes="APR-2026-0001", decision="REVOKED",
                    extra_signers=[(self.ec_priv, "kms-ec-1")],
                )
                rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
                self.assertFalse(rep.ok)
                self.assertEqual(rep.verified_records, [])
                self.assertTrue(any("non-canonical document_path" in e for e in rep.errors), rep.errors)
                findings, problems = provenance.collect_findings(root)
                self.assertEqual([f.path for f in findings], ["09-security-governance/demo.md"])
                self.assertTrue(any("APR-v2 DSSE gate" in p for p in problems), problems)

    def test_non_canonical_tampered_v2_record_cannot_fallback_to_legacy_v1(self) -> None:
        bad_paths = (
            "./09-security-governance/demo.md",
            "09-security-governance//demo.md",
            "09-security-governance/./demo.md",
        )
        for bad_rel in bad_paths:
            with self.subTest(bad_rel=bad_rel), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                roots = self._write_trusted_roots(root)
                self._legacy_initial(root)
                _, sidecar = dsse._build_signed_v2_fixture(
                    root, self.ed_priv, "kms-ed-1", "APR-2026-0048",
                    bad_rel, self.sample_doc,
                    change_type="AMEND", supersedes="APR-2026-0001",
                    extra_signers=[(self.ec_priv, "kms-ec-1")],
                )
                self._tamper_sidecar_signature(sidecar)
                rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
                self.assertFalse(rep.ok)
                self.assertEqual(rep.verified_records, [])
                self.assertTrue(any("non-canonical document_path" in e for e in rep.errors), rep.errors)
                findings, problems = provenance.collect_findings(root)
                self.assertEqual([f.path for f in findings], ["09-security-governance/demo.md"])
                self.assertTrue(any("APR-v2 DSSE gate" in p for p in problems), problems)

    def test_canonical_body_digest_matches_document_management_body_hash(self) -> None:
        """Cross-module regression: the APR-v2 digest must equal document_management.body_hash()."""
        _, body_hash, _ = provenance._load_document_management()
        tricky = (
            "---\n"
            "document_metadata:\n"
            "  lifecycle:\n"
            "    approval:\n"
            "      decision_status: Approved\n"
            "---\n"
            "\n"
            "  Body starts after blank lines  \n"
            "Normative line with trailing tab\t\n"
            "Unicode line separator stays content: \u2028\n"
            "\n"
            "\n"
        )
        cases = {
            "CRLF": tricky.replace("\n", "\r\n"),
            "CR": tricky.replace("\n", "\r"),
            "trailing spaces, tabs, and blank lines": tricky,
            "combined BOM, CRLF, and whitespace": "\ufeff" + tricky.replace("\n", "\r\n"),
            "no frontmatter": "  leading spaces preserved\t\n\nBody line  \n\n\n",
            "empty body": "---\ndocument_metadata: {}\n---\n\n\n",
        }
        for name, doc in cases.items():
            with self.subTest(name=name):
                self.assertEqual(dsse.canonical_body_sha256(doc), body_hash(doc))
        bom_doc = "\ufeff" + tricky
        self.assertEqual(dsse.canonical_body_sha256(bom_doc), body_hash(bom_doc))
        self.assertNotEqual(dsse.canonical_body_sha256(bom_doc), dsse.canonical_body_sha256(tricky))

    def test_v2_fixture_uses_document_management_body_hash_for_whitespace_heavy_body(self) -> None:
        _, body_hash, _ = provenance._load_document_management()
        tricky = (
            "---\n"
            "document_metadata:\n"
            "  lifecycle:\n"
            "    approval:\n"
            "      decision_status: Approved\n"
            "---\n"
            "\n"
            "# Security Contract  \n"
            "Normative body text.\t\n"
            "\n\n"
        )
        expected = body_hash(tricky)
        self.assertEqual(dsse.canonical_body_sha256(tricky), expected)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            _, sidecar_path = dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/demo.md",
                tricky,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            rep = dsse.validate_repository(root, mode="ratchet", trusted_roots_path=roots)
            self.assertTrue(rep.ok, rep.errors)
            self.assertEqual(rep.v2_verified, 1)
            bundle = json.loads(sidecar_path.read_text(encoding="utf-8"))
            payload = json.loads(base64.b64decode(bundle["dsseEnvelope"]["payload"]))
            subject = next(s for s in payload["subject"] if s["name"] == "09-security-governance/demo.md")
            self.assertEqual(subject["digest"]["aimba_canonical_body_sha256"], expected)
            findings, problems = provenance.collect_findings(root)
            self.assertEqual(findings, [])
            self.assertEqual(problems, [])

if __name__ == "__main__":
    unittest.main()
