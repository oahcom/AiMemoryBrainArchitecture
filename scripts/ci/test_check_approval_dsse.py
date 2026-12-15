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
from _approval_dsse_test_helpers import (  # noqa: E402
    ApprovalDSSETestBase,
    _make_fulcio_leaf_cert,
    _make_fulcio_root_ca,
    _make_rekor_tlog_entry,
)


class TestCheckApprovalDSSE(ApprovalDSSETestBase, unittest.TestCase):
    def test_dsse_pae_exact_framing(self) -> None:
        pae = dsse.dsse_pae("application/vnd.in-toto+json", b'{"a":1}')
        self.assertEqual(pae, b'DSSEv1 28 application/vnd.in-toto+json 7 {"a":1}')

    def test_valid_v2_two_of_n_ed25519_and_ecdsa_kms_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/demo.md",
                self.sample_doc,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertTrue(rep.ok, rep.errors)
            self.assertEqual(rep.v2_verified, 1)

    def test_single_signature_rejected_fail_closed(self) -> None:
        """P0-4 negative test: only 1 valid signature must fail closed when 2-of-N is required."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root, required_v2_signatures=2, distinct_roles_required=True)
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/demo.md",
                self.sample_doc,
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("insufficient valid distinct signatures" in e for e in rep.errors),
                rep.errors,
            )

    def test_two_same_role_signatures_rejected_fail_closed(self) -> None:
        """P0-4 negative test: 2 valid signatures from the same role must fail closed."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root, required_v2_signatures=2, distinct_roles_required=True)
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/demo.md",
                self.sample_doc,
                extra_signers=[(self.ed_same_role_priv, "kms-ed-same-role")],
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("distinct roles threshold not met" in e for e in rep.errors),
                rep.errors,
            )

    def test_duplicate_same_key_signatures_rejected(self) -> None:
        """Duplicate signatures from the same key_id must not satisfy 2-of-N quorum."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root, required_v2_signatures=2, distinct_roles_required=True)
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/demo.md",
                self.sample_doc,
                extra_signers=[(self.ed_priv, "kms-ed-1")],
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(any("duplicate signature from keyid" in e for e in rep.errors), rep.errors)

    def _setup_fulcio_bundle(
        self,
        root: Path,
        *,
        self_signed_leaf: bool = False,
        forge_rekor_set: bool = False,
        rekor_time_offset_hours: int = 0,
        signers: list[dict] | None = None,
        cert1_subject_uri: str = "https://github.com/oahcom",
        cert2_subject_uri: str = "https://github.com/arch-reviewer",
        cert1_oidc_issuer: str = "https://github.com/login/oauth",
        cert2_oidc_issuer: str = "https://github.com/login/oauth",
        bundle_role1: str | None = "Owner-I",
        bundle_role2: str | None = "Architecture-Governance",
        bundle_login1: str | None = None,
        bundle_login2: str | None = None,
        predicate_subject_uri: str = "https://github.com/oahcom",
        predicate_login: str = "oahcom",
    ) -> Path:
        now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        ca_priv = ec.generate_private_key(ec.SECP256R1())
        ca_cert = _make_fulcio_root_ca(
            ca_priv,
            not_before=now - dt.timedelta(days=1),
            not_after=now + dt.timedelta(days=365),
        )
        ca_pem = ca_cert.public_bytes(serialization.Encoding.PEM).decode("utf-8")

        rekor_priv = ec.generate_private_key(ec.SECP256R1())
        rekor_pub_pem = rekor_priv.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode("utf-8")

        roots = self._write_trusted_roots(
            root,
            signers=signers,
            required_v2_signatures=2,
            distinct_roles_required=True,
            fulcio_root_cas=[ca_pem],
            rekor_public_keys=[rekor_pub_pem],
        )

        leaf1_priv = ec.generate_private_key(ec.SECP256R1())
        leaf2_priv = ec.generate_private_key(ec.SECP256R1())

        cert1_der = _make_fulcio_leaf_cert(
            leaf1_priv,
            leaf1_priv if self_signed_leaf else ca_priv,
            None if self_signed_leaf else ca_cert,
            oidc_issuer=cert1_oidc_issuer,
            subject_uri=cert1_subject_uri,
            not_before=now - dt.timedelta(minutes=5),
            not_after=now + dt.timedelta(minutes=5),
            cn="fulcio-owner-i",
        )
        cert2_der = _make_fulcio_leaf_cert(
            leaf2_priv,
            ca_priv,
            ca_cert,
            oidc_issuer=cert2_oidc_issuer,
            subject_uri=cert2_subject_uri,
            not_before=now - dt.timedelta(minutes=5),
            not_after=now + dt.timedelta(minutes=5),
            cn="fulcio-arch-gov",
        )

        doc_rel = "09-security-governance/oidc.md"
        doc_path = root / doc_rel
        doc_path.parent.mkdir(parents=True, exist_ok=True)
        doc_path.write_text(self.sample_doc, encoding="utf-8")
        doc_bytes = doc_path.read_bytes()

        rec_dir = root / dsse.RECORDS_DIR
        rec_dir.mkdir(parents=True, exist_ok=True)
        yaml_path = rec_dir / "APR-2026-0048.yaml"
        yaml_path.write_text(
            'schema_version: 2\nrecord_id: "APR-2026-0048"\n'
            f'document_path: "{doc_rel}"\ndecision: "APPROVED"\n'
            f'approver: "{predicate_login}"\nchange_type: "INITIAL"\n',
            encoding="utf-8",
        )
        stmt = {
            "_type": dsse.INTOTO_STATEMENT_TYPE,
            "subject": [{
                "name": doc_rel,
                "digest": {
                    "sha256": dsse.raw_sha256(doc_bytes),
                    "aimba_canonical_body_sha256": dsse.canonical_body_sha256(self.sample_doc),
                    "gitBlob": dsse.git_blob_sha1(doc_bytes),
                },
            }],
            "predicateType": dsse.APR_V2_PREDICATE_TYPE,
            "predicate": {
                "record_id": "APR-2026-0048",
                "document_path": doc_rel,
                "decision": "APPROVED",
                "change_type": "INITIAL",
                "supersedes": None,
                "approver_identity": {
                    "oidc_issuer": "https://github.com/login/oauth",
                    "subject_uri": predicate_subject_uri,
                    "github_login": predicate_login,
                },
            },
        }
        payload = json.dumps(stmt, sort_keys=True, separators=(",", ":")).encode("utf-8")
        pae = dsse.dsse_pae(dsse.DSSE_PAYLOAD_TYPE, payload)
        sig1 = leaf1_priv.sign(pae, ec.ECDSA(hashes.SHA256()))
        sig2 = leaf2_priv.sign(pae, ec.ECDSA(hashes.SHA256()))
        integrated_ts = int((now + dt.timedelta(hours=rekor_time_offset_hours)).timestamp())
        tlog1 = _make_rekor_tlog_entry(rekor_priv, payload, integrated_ts, log_index=42, forge_set=forge_rekor_set)
        tlog2 = _make_rekor_tlog_entry(rekor_priv, payload, integrated_ts, log_index=43, forge_set=False)

        signer1_mat: dict = {
            "certificate": {"rawBytes": base64.b64encode(cert1_der).decode("ascii")},
            "tlogEntries": [tlog1],
        }
        if bundle_role1 is not None:
            signer1_mat["role"] = bundle_role1
        if bundle_login1 is not None:
            signer1_mat["github_login"] = bundle_login1

        signer2_mat: dict = {
            "certificate": {"rawBytes": base64.b64encode(cert2_der).decode("ascii")},
            "tlogEntries": [tlog2],
        }
        if bundle_role2 is not None:
            signer2_mat["role"] = bundle_role2
        if bundle_login2 is not None:
            signer2_mat["github_login"] = bundle_login2

        bundle = {
            "verificationMaterial": {
                "signers": [signer1_mat, signer2_mat],
            },
            "dsseEnvelope": {
                "payloadType": dsse.DSSE_PAYLOAD_TYPE,
                "payload": base64.b64encode(payload).decode("ascii"),
                "signatures": [
                    {"keyid": "", "sig": base64.b64encode(sig1).decode("ascii")},
                    {"keyid": "", "sig": base64.b64encode(sig2).decode("ascii")},
                ],
            },
        }
        yaml_path.with_suffix(".sigstore.json").write_text(json.dumps(bundle), encoding="utf-8")
        return roots

    def test_valid_fulcio_ca_chain_and_rekor_set_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._setup_fulcio_bundle(root)
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertTrue(rep.ok, rep.errors)
            self.assertEqual(rep.v2_verified, 1)

    def test_fulcio_self_signed_cert_rejected_fail_closed(self) -> None:
        """P0-1 negative test: self-signed X.509 certificate must fail closed."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._setup_fulcio_bundle(root, self_signed_leaf=True)
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("self-signed Fulcio leaf certificate" in e for e in rep.errors),
                rep.errors,
            )

    def test_fulcio_forged_rekor_set_rejected_fail_closed(self) -> None:
        """P0-1 negative test: forged base64 signedEntryTimestamp must fail closed."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._setup_fulcio_bundle(root, forge_rekor_set=True)
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("Rekor signedEntryTimestamp cryptographic verification failed" in e for e in rep.errors),
                rep.errors,
            )

    def test_fulcio_expired_integrated_time_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._setup_fulcio_bundle(root, rekor_time_offset_hours=2)
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(any("outside Fulcio cert validity" in e for e in rep.errors), rep.errors)

    def test_fulcio_unregistered_signers_with_forged_roles_rejected_fail_closed(self) -> None:
        """Unregistered Fulcio certs (eve/eve2) forging unsigned bundle role/login must fail closed."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._setup_fulcio_bundle(
                root,
                cert1_subject_uri="https://github.com/eve",
                cert2_subject_uri="https://github.com/eve2",
                bundle_role1="Owner-I",
                bundle_role2="Architecture-Governance",
                bundle_login1="oahcom",
                bundle_login2="arch-reviewer",
                predicate_subject_uri="https://github.com/eve",
                predicate_login="eve",
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("not an ACTIVE registered signer in trusted-roots" in e for e in rep.errors),
                rep.errors,
            )
            self.assertTrue(
                any("insufficient valid distinct signatures" in e for e in rep.errors),
                rep.errors,
            )

    def test_fulcio_inactive_registered_signer_rejected_fail_closed(self) -> None:
        """Registered Fulcio signer with status != ACTIVE must be rejected."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inactive_signers = [
                {
                    "key_id": "kms-ed-1",
                    "role": "Owner-I",
                    "github_login": "oahcom",
                    "oidc_issuer": "https://github.com/login/oauth",
                    "subject_uri": "https://github.com/oahcom",
                    "algorithm": "Ed25519",
                    "status": "ACTIVE",
                    "public_key_pem": self.ed_pub_pem,
                },
                {
                    "key_id": "kms-ec-1",
                    "role": "Architecture-Governance",
                    "github_login": "arch-reviewer",
                    "oidc_issuer": "https://github.com/login/oauth",
                    "subject_uri": "https://github.com/arch-reviewer",
                    "algorithm": "ECDSA-P256-SHA256",
                    "status": "REVOKED",
                    "public_key_pem": self.ec_pub_pem,
                },
            ]
            roots = self._setup_fulcio_bundle(root, signers=inactive_signers)
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("not an ACTIVE registered signer in trusted-roots" in e for e in rep.errors),
                rep.errors,
            )

    def test_fulcio_uses_authoritative_registry_role_ignoring_unsigned_bundle_fields(self) -> None:
        """Authoritative role/login must come from trusted-roots, ignoring unsigned bundle values."""
        # Positive: registered ACTIVE signers with distinct registry roles pass even when bundle omits/spoofs role.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._setup_fulcio_bundle(
                root,
                bundle_role1=None,
                bundle_role2="Spoofed-Role-Ignored",
                bundle_login1="spoofed-eve",
                bundle_login2="spoofed-eve2",
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertTrue(rep.ok, rep.errors)
            self.assertEqual(rep.v2_verified, 1)

        # Negative: two ACTIVE signers with the same registry role (Owner-I) cannot forge distinct roles via bundle.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._setup_fulcio_bundle(
                root,
                cert1_subject_uri="https://github.com/oahcom",
                cert2_subject_uri="https://github.com/oahcom-backup",
                bundle_role1="Owner-I",
                bundle_role2="Architecture-Governance",
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("distinct roles threshold not met" in e for e in rep.errors),
                rep.errors,
            )

    def test_frontmatter_one_char_tamper_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/demo.md",
                self.sample_doc,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            doc_path = root / "09-security-governance/demo.md"
            doc_path.write_text(self.sample_doc.replace("Approved", "ApproveX"), encoding="utf-8")
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(any("full-file sha256 mismatch" in e for e in rep.errors))

    def test_missing_sidecar_and_orphan_sidecar_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/demo.md",
                self.sample_doc,
                write_sidecar=False,
            )
            (root / dsse.RECORDS_DIR / "APR-2026-0099.sigstore.json").write_text("{}", encoding="utf-8")
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(any("missing required Sigstore DSSE sidecar" in e for e in rep.errors))
            self.assertTrue(any("orphan sigstore sidecar" in e for e in rep.errors))

    def test_forbidden_ci_and_revoked_signer_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(
                root,
                signers=[
                    {
                        "key_id": "kms-revoked",
                        "role": "Owner-I",
                        "github_login": "oahcom",
                        "algorithm": "Ed25519",
                        "status": "REVOKED",
                        "public_key_pem": self.ed_pub_pem,
                    },
                    {
                        "key_id": "kms-ec-1",
                        "role": "Architecture-Governance",
                        "github_login": "arch-reviewer",
                        "algorithm": "ECDSA-P256-SHA256",
                        "status": "ACTIVE",
                        "public_key_pem": self.ec_pub_pem,
                    },
                ],
            )
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-revoked",
                "APR-2026-0048",
                "09-security-governance/demo.md",
                self.sample_doc,
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(any("status is 'REVOKED'" in e for e in rep.errors))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(
                root,
                signers=[
                    {
                        "key_id": "kms-bot",
                        "role": "Owner-I",
                        "github_login": "coordinator session",
                        "algorithm": "Ed25519",
                        "status": "ACTIVE",
                        "public_key_pem": self.ed_pub_pem,
                    },
                    {
                        "key_id": "kms-ec-1",
                        "role": "Architecture-Governance",
                        "github_login": "arch-reviewer",
                        "algorithm": "ECDSA-P256-SHA256",
                        "status": "ACTIVE",
                        "public_key_pem": self.ec_pub_pem,
                    },
                ],
            )
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-bot",
                "APR-2026-0048",
                "09-security-governance/demo.md",
                self.sample_doc,
                approver_login="coordinator session",
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(any("forbidden" in e for e in rep.errors))

    def test_dag_amend_passes_and_duplicate_initial_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0048",
                "09-security-governance/demo.md",
                self.sample_doc,
                change_type="INITIAL",
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0049",
                "09-security-governance/demo.md",
                self.sample_doc,
                change_type="AMEND",
                supersedes="APR-2026-0048",
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertTrue(rep.ok, rep.errors)

            # Add duplicate INITIAL -> must fail.
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-1",
                "APR-2026-0050",
                "09-security-governance/demo.md",
                self.sample_doc,
                change_type="INITIAL",
                extra_signers=[(self.ec_priv, "kms-ec-1")],
            )
            rep2 = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep2.ok)
            self.assertTrue(any("duplicate INITIAL" in e for e in rep2.errors))

    def test_ratchet_vs_strict_grandfathering(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_trusted_roots(root)
            rec_dir = root / dsse.RECORDS_DIR
            rec_dir.mkdir(parents=True, exist_ok=True)
            (rec_dir / "APR-2026-0001.yaml").write_text(
                'schema_version: 1\nrecord_id: "APR-2026-0001"\ndocument_path: "a.md"\n',
                encoding="utf-8",
            )
            # Wave-0 #3978 records APR-2026-0044..0047 are grandfathered in ratchet mode.
            (rec_dir / "APR-2026-0047.yaml").write_text(
                'schema_version: 1\nrecord_id: "APR-2026-0047"\ndocument_path: "w0.md"\n',
                encoding="utf-8",
            )
            rep_ratchet = dsse.validate_repository(root, mode="ratchet")
            self.assertTrue(rep_ratchet.ok, rep_ratchet.errors)
            self.assertEqual(rep_ratchet.grandfathered_v1, ["APR-2026-0001", "APR-2026-0047"])

            rep_strict = dsse.validate_repository(root, mode="strict")
            self.assertFalse(rep_strict.ok)

            # New v1 record APR-2026-0048 is NEVER grandfathered even in ratchet mode.
            (rec_dir / "APR-2026-0048.yaml").write_text(
                'schema_version: 1\nrecord_id: "APR-2026-0048"\ndocument_path: "b.md"\n',
                encoding="utf-8",
            )
            rep_new_v1 = dsse.validate_repository(root, mode="ratchet")
            self.assertFalse(rep_new_v1.ok)

    def test_in_place_historical_mutation_detected_via_base_ref(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_trusted_roots(root)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            rec_dir = root / dsse.RECORDS_DIR
            rec_dir.mkdir(parents=True, exist_ok=True)
            apr = rec_dir / "APR-2026-0001.yaml"
            apr.write_text('schema_version: 1\nrecord_id: "APR-2026-0001"\ndocument_path: "a.md"\n', encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "base"], cwd=root, check=True)

            # Mutate historical APR in place.
            apr.write_text('schema_version: 1\nrecord_id: "APR-2026-0001"\ndocument_path: "tampered.md"\n', encoding="utf-8")
            rep = dsse.validate_repository(root, mode="ratchet", base_ref="HEAD")
            self.assertFalse(rep.ok)
            self.assertTrue(any("in-place mutation" in e for e in rep.errors))

    def test_missing_records_dir_fails_closed_in_strict_and_ratchet(self) -> None:
        """P1-1 regression: deleted/missing records_dir must fail closed in both strict and ratchet modes."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_trusted_roots(root)
            # Ensure records_dir does not exist.
            self.assertFalse((root / dsse.RECORDS_DIR).exists())

            rep_strict = dsse.validate_repository(root, mode="strict")
            self.assertFalse(rep_strict.ok)
            self.assertTrue(any("directory not found" in e for e in rep_strict.errors), rep_strict.errors)
            self.assertEqual(dsse.main(["--root", str(root), "--mode", "strict"]), 1)

            rep_ratchet = dsse.validate_repository(root, mode="ratchet")
            self.assertFalse(rep_ratchet.ok)
            self.assertTrue(any("directory not found" in e for e in rep_ratchet.errors), rep_ratchet.errors)
            self.assertEqual(dsse.main(["--root", str(root), "--mode", "ratchet"]), 1)

    def test_filename_stem_mismatch_rejected_in_ratchet_mode(self) -> None:
        """P1-2 regression: APR-2026-9999.yaml claiming grandfathered record_id APR-2026-0001 must fail in ratchet mode."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_trusted_roots(root)
            rec_dir = root / dsse.RECORDS_DIR
            rec_dir.mkdir(parents=True, exist_ok=True)
            (rec_dir / "APR-2026-9999.yaml").write_text(
                'schema_version: 1\nrecord_id: "APR-2026-0001"\ndocument_path: "spoofed.md"\n',
                encoding="utf-8",
            )
            rep = dsse.validate_repository(root, mode="ratchet")
            self.assertFalse(rep.ok)
            self.assertEqual(rep.grandfathered_v1, [])
            self.assertTrue(
                any("filename stem 'APR-2026-9999' does not match record_id 'APR-2026-0001'" in e for e in rep.errors),
                rep.errors,
            )
            self.assertEqual(dsse.main(["--root", str(root), "--mode", "ratchet"]), 1)

    def test_duplicate_record_id_across_files_rejected(self) -> None:
        """P1-2 regression: two files declaring the same record_id must be rejected in ratchet and strict modes."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_trusted_roots(root)
            rec_dir = root / dsse.RECORDS_DIR
            rec_dir.mkdir(parents=True, exist_ok=True)
            (rec_dir / "APR-2026-0001.yaml").write_text(
                'schema_version: 1\nrecord_id: "APR-2026-0001"\ndocument_path: "a.md"\n',
                encoding="utf-8",
            )
            (rec_dir / "APR-2026-9999.yaml").write_text(
                'schema_version: 1\nrecord_id: "APR-2026-0001"\ndocument_path: "b.md"\n',
                encoding="utf-8",
            )
            rep_ratchet = dsse.validate_repository(root, mode="ratchet")
            self.assertFalse(rep_ratchet.ok)
            self.assertTrue(
                any("duplicate record_id 'APR-2026-0001'" in e for e in rep_ratchet.errors),
                rep_ratchet.errors,
            )
            rep_strict = dsse.validate_repository(root, mode="strict")
            self.assertFalse(rep_strict.ok)
            self.assertTrue(
                any("duplicate record_id 'APR-2026-0001'" in e for e in rep_strict.errors),
                rep_strict.errors,
            )

    def test_tampered_historical_v1_record_cli_rejected_with_base_ref(self) -> None:
        """P1-2/P1-3 regression: tampering a historical v1 record with --base-ref must return non-zero via CLI."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_trusted_roots(root)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            rec_dir = root / dsse.RECORDS_DIR
            rec_dir.mkdir(parents=True, exist_ok=True)
            apr = rec_dir / "APR-2026-0001.yaml"
            apr.write_text('schema_version: 1\nrecord_id: "APR-2026-0001"\ndocument_path: "a.md"\n', encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "base"], cwd=root, check=True)

            apr.write_text(
                'schema_version: 1\nrecord_id: "APR-2026-0001"\ndocument_path: "tampered-history.md"\n',
                encoding="utf-8",
            )
            rc = dsse.main(["--root", str(root), "--mode", "ratchet", "--base-ref", "HEAD"])
            self.assertEqual(rc, 1)

    def test_cli_self_test_exits_zero(self) -> None:
        self.assertEqual(dsse.main(["--self-test"]), 0)


    def test_kms_p384_key_rejected_when_declared_ecdsa_p256(self) -> None:
        """P2-01: Signer declaring ECDSA-P256-SHA256 must reject SECP384R1 public key."""
        p384_priv = ec.generate_private_key(ec.SECP384R1())
        p384_pub_pem = p384_priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode("utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(
                root,
                required_v2_signatures=2,
                distinct_roles_required=True,
                signers=[
                    {
                        "key_id": "kms-p384-spoof",
                        "role": "Owner-I",
                        "github_login": "oahcom",
                        "oidc_issuer": "https://github.com/login/oauth",
                        "subject_uri": "https://github.com/oahcom",
                        "algorithm": "ECDSA-P256-SHA256",
                        "status": "ACTIVE",
                        "public_key_pem": p384_pub_pem,
                    }
                ],
            )
            dsse._build_signed_v2_fixture(
                root,
                p384_priv,
                "kms-p384-spoof",
                "APR-2026-9901",
                "09-security-governance/demo.md",
                self.sample_doc,
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("does not match declared algorithm ECDSA-P256-SHA256" in e for e in rep.errors),
                f"Expected algorithm/curve mismatch error, got: {rep.errors}",
            )

    def test_kms_ed25519_and_ecdsa_cross_algorithm_rejected(self) -> None:
        """P2-01: Ed25519 key declared as ECDSA-P256-SHA256 and P-256 key declared as Ed25519 must fail."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(
                root,
                required_v2_signatures=2,
                distinct_roles_required=True,
                signers=[
                    {
                        "key_id": "kms-ed-as-ec",
                        "role": "Owner-I",
                        "github_login": "oahcom",
                        "oidc_issuer": "https://github.com/login/oauth",
                        "subject_uri": "https://github.com/oahcom",
                        "algorithm": "ECDSA-P256-SHA256",
                        "status": "ACTIVE",
                        "public_key_pem": self.ed_pub_pem,
                    }
                ],
            )
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-as-ec",
                "APR-2026-9902",
                "09-security-governance/demo.md",
                self.sample_doc,
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("does not match declared algorithm ECDSA-P256-SHA256" in e for e in rep.errors),
                f"Expected Ed25519-as-ECDSA mismatch error, got: {rep.errors}",
            )

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(
                root,
                required_v2_signatures=2,
                distinct_roles_required=True,
                signers=[
                    {
                        "key_id": "kms-ec-as-ed",
                        "role": "Owner-I",
                        "github_login": "oahcom",
                        "oidc_issuer": "https://github.com/login/oauth",
                        "subject_uri": "https://github.com/oahcom",
                        "algorithm": "Ed25519",
                        "status": "ACTIVE",
                        "public_key_pem": self.ec_pub_pem,
                    }
                ],
            )
            dsse._build_signed_v2_fixture(
                root,
                self.ec_priv,
                "kms-ec-as-ed",
                "APR-2026-9903",
                "09-security-governance/demo.md",
                self.sample_doc,
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("does not match declared algorithm Ed25519" in e for e in rep.errors),
                f"Expected ECDSA-as-Ed25519 mismatch error, got: {rep.errors}",
            )

    def test_kms_duplicate_spki_across_distinct_key_ids_rejected(self) -> None:
        """R2-P1-01: Two distinct KMS key_ids sharing the same SPKI public key must not satisfy quorum."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(
                root,
                required_v2_signatures=2,
                distinct_roles_required=True,
                signers=[
                    {
                        "key_id": "kms-ed-role-a",
                        "role": "Owner-I",
                        "github_login": "oahcom",
                        "oidc_issuer": "https://github.com/login/oauth",
                        "subject_uri": "https://github.com/oahcom",
                        "algorithm": "Ed25519",
                        "status": "ACTIVE",
                        "public_key_pem": self.ed_pub_pem,
                    },
                    {
                        "key_id": "kms-ed-role-b",
                        "role": "Architecture-Governance",
                        "github_login": "arch-reviewer",
                        "oidc_issuer": "https://github.com/login/oauth",
                        "subject_uri": "https://github.com/arch-reviewer",
                        "algorithm": "Ed25519",
                        "status": "ACTIVE",
                        "public_key_pem": self.ed_pub_pem,
                    },
                ],
            )
            dsse._build_signed_v2_fixture(
                root,
                self.ed_priv,
                "kms-ed-role-a",
                "APR-2026-9904",
                "09-security-governance/demo.md",
                self.sample_doc,
                extra_signers=[(self.ed_priv, "kms-ed-role-b")],
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("duplicate public key (SPKI sha256" in e for e in rep.errors),
                f"Expected SPKI deduplication error, got: {rep.errors}",
            )

    def test_fulcio_duplicate_spki_and_1to1_signature_binding_rejected(self) -> None:
        """R2-P1-01: Fulcio must deduplicate by SPKI DER SHA-256 and bind each signer 1:1 to a signature."""
        now = dt.datetime.now(dt.timezone.utc)
        ca_priv = ec.generate_private_key(ec.SECP256R1())
        ca_cert = _make_fulcio_root_ca(ca_priv, now - dt.timedelta(days=1), now + dt.timedelta(days=1))
        ca_pem = ca_cert.public_bytes(serialization.Encoding.PEM).decode("utf-8")
        rekor_priv = ec.generate_private_key(ec.SECP256R1())
        rekor_pub_pem = rekor_priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode("utf-8")
        shared_leaf_priv = ec.generate_private_key(ec.SECP256R1())
        cert1_der = _make_fulcio_leaf_cert(
            shared_leaf_priv, ca_priv, ca_cert,
            oidc_issuer="https://github.com/login/oauth",
            subject_uri="https://github.com/oahcom",
            not_before=now - dt.timedelta(minutes=5),
            not_after=now + dt.timedelta(minutes=5),
            cn="fulcio-leaf-a",
        )
        cert2_der = _make_fulcio_leaf_cert(
            shared_leaf_priv, ca_priv, ca_cert,
            oidc_issuer="https://github.com/login/oauth",
            subject_uri="https://github.com/arch-reviewer",
            not_before=now - dt.timedelta(minutes=5),
            not_after=now + dt.timedelta(minutes=5),
            cn="fulcio-leaf-b",
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(
                root,
                fulcio_root_cas=[ca_pem],
                rekor_public_keys=[rekor_pub_pem],
                signers=[
                    {
                        "key_id": "fulcio-owner-shared",
                        "role": "Owner-I",
                        "github_login": "oahcom",
                        "oidc_issuer": "https://github.com/login/oauth",
                        "subject_uri": "https://github.com/oahcom",
                        "algorithm": "ECDSA-P256-SHA256",
                        "status": "ACTIVE",
                    },
                    {
                        "key_id": "fulcio-gov-shared",
                        "role": "Architecture-Governance",
                        "github_login": "arch-reviewer",
                        "oidc_issuer": "https://github.com/login/oauth",
                        "subject_uri": "https://github.com/arch-reviewer",
                        "algorithm": "ECDSA-P256-SHA256",
                        "status": "ACTIVE",
                    },
                ],
            )
            doc_rel = "09-security-governance/oidc-spki.md"
            doc_path = root / doc_rel
            doc_path.parent.mkdir(parents=True, exist_ok=True)
            doc_path.write_text(self.sample_doc, encoding="utf-8")
            doc_bytes = doc_path.read_bytes()
            rec_dir = root / dsse.RECORDS_DIR
            rec_dir.mkdir(parents=True, exist_ok=True)
            yaml_path = rec_dir / "APR-2026-9905.yaml"
            yaml_path.write_text(
                'schema_version: 2\nrecord_id: "APR-2026-9905"\n'
                f'document_path: "{doc_rel}"\ndecision: "APPROVED"\n'
                'approver: "oahcom"\nchange_type: "INITIAL"\n',
                encoding="utf-8",
            )
            stmt = {
                "_type": dsse.INTOTO_STATEMENT_TYPE,
                "subject": [{
                    "name": doc_rel,
                    "digest": {
                        "sha256": dsse.raw_sha256(doc_bytes),
                        "aimba_canonical_body_sha256": dsse.canonical_body_sha256(self.sample_doc),
                        "gitBlob": dsse.git_blob_sha1(doc_bytes),
                    },
                }],
                "predicateType": dsse.APR_V2_PREDICATE_TYPE,
                "predicate": {
                    "record_id": "APR-2026-9905",
                    "document_path": doc_rel,
                    "decision": "APPROVED",
                    "change_type": "INITIAL",
                    "supersedes": None,
                    "approver_identity": {
                        "oidc_issuer": "https://github.com/login/oauth",
                        "subject_uri": "https://github.com/oahcom",
                        "github_login": "oahcom",
                    },
                },
            }
            payload = json.dumps(stmt, sort_keys=True, separators=(",", ":")).encode("utf-8")
            pae = dsse.dsse_pae(dsse.DSSE_PAYLOAD_TYPE, payload)
            sig = shared_leaf_priv.sign(pae, ec.ECDSA(hashes.SHA256()))
            integrated_ts = int(now.timestamp())
            bundle = {
                "verificationMaterial": {
                    "signers": [
                        {
                            "certificate": {"rawBytes": base64.b64encode(cert1_der).decode("ascii")},
                            "tlogEntries": [_make_rekor_tlog_entry(rekor_priv, payload, integrated_ts, log_index=51)],
                        },
                        {
                            "certificate": {"rawBytes": base64.b64encode(cert2_der).decode("ascii")},
                            "tlogEntries": [_make_rekor_tlog_entry(rekor_priv, payload, integrated_ts, log_index=52)],
                        },
                    ],
                },
                "dsseEnvelope": {
                    "payloadType": dsse.DSSE_PAYLOAD_TYPE,
                    "payload": base64.b64encode(payload).decode("ascii"),
                    "signatures": [
                        {"keyid": "", "sig": base64.b64encode(sig).decode("ascii")},
                        {"keyid": "", "sig": base64.b64encode(sig).decode("ascii")},
                    ],
                },
            }
            yaml_path.with_suffix(".sigstore.json").write_text(json.dumps(bundle), encoding="utf-8")
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(
                any("duplicate Fulcio signer public key (SPKI sha256" in e for e in rep.errors),
                f"Expected Fulcio SPKI deduplication error, got: {rep.errors}",
            )

            # Also verify 1:1 binding: a single signature entry cannot satisfy two signers.
            bundle["dsseEnvelope"]["signatures"] = [
                {"keyid": "", "sig": base64.b64encode(sig).decode("ascii")},
            ]
            yaml_path.with_suffix(".sigstore.json").write_text(json.dumps(bundle), encoding="utf-8")
            rep_one_sig = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep_one_sig.ok)
            self.assertTrue(
                any("cryptographic signature verification failed" in e for e in rep_one_sig.errors),
                f"Expected 1:1 signature binding failure, got: {rep_one_sig.errors}",
            )

if __name__ == "__main__":
    unittest.main()
