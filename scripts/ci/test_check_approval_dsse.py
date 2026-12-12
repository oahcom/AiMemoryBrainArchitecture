#!/usr/bin/env python3
"""Comprehensive unit tests for scripts/ci/check_approval_dsse.py (Issue #3334 G1)."""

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
from cryptography.x509.oid import NameOID

SCRIPTS_CI = Path(__file__).resolve().parent
if str(SCRIPTS_CI) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_CI))

import check_approval_dsse as dsse  # noqa: E402


def _make_fulcio_root_ca(
    ca_priv: ec.EllipticCurvePrivateKey,
    not_before: dt.datetime,
    not_after: dt.datetime,
    cn: str = "Fulcio Test Root CA",
) -> x509.Certificate:
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])
    return (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(ca_priv.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(not_before)
        .not_valid_after(not_after)
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(private_key=ca_priv, algorithm=hashes.SHA256())
    )


def _make_fulcio_leaf_cert(
    leaf_priv: ec.EllipticCurvePrivateKey,
    issuer_priv: ec.EllipticCurvePrivateKey,
    issuer_cert: x509.Certificate | None,
    oidc_issuer: str,
    subject_uri: str,
    not_before: dt.datetime,
    not_after: dt.datetime,
    cn: str = "fulcio-leaf-test",
) -> bytes:
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])
    issuer = issuer_cert.subject if issuer_cert is not None else subject
    builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(leaf_priv.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(not_before)
        .not_valid_after(not_after)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.SubjectAlternativeName([x509.UniformResourceIdentifier(subject_uri)]),
            critical=False,
        )
        .add_extension(
            x509.UnrecognizedExtension(
                x509.ObjectIdentifier("1.3.6.1.4.1.57264.1.1"),
                oidc_issuer.encode("utf-8"),
            ),
            critical=False,
        )
    )
    cert = builder.sign(private_key=issuer_priv, algorithm=hashes.SHA256())
    return cert.public_bytes(serialization.Encoding.DER)


def _make_rekor_tlog_entry(
    rekor_priv: ec.EllipticCurvePrivateKey,
    payload_bytes: bytes,
    integrated_time: int,
    log_index: int = 42,
    forge_set: bool = False,
) -> dict:
    log_id_hex = dsse.rekor_log_id_from_public_key(rekor_priv.public_key())
    body_obj = {
        "apiVersion": "0.0.1",
        "kind": "dsse",
        "spec": {
            "payloadHash": {
                "algorithm": "sha256",
                "value": dsse.raw_sha256(payload_bytes),
            }
        },
    }
    body_b64 = base64.b64encode(
        json.dumps(body_obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).decode("ascii")
    if forge_set:
        set_sig = b"rekor-set-bytes-forged"
    else:
        set_payload = dsse.rekor_set_canonical_payload(body_b64, integrated_time, log_id_hex, log_index)
        set_sig = rekor_priv.sign(set_payload, ec.ECDSA(hashes.SHA256()))
    return {
        "logIndex": str(log_index),
        "logId": {"keyId": base64.b64encode(bytes.fromhex(log_id_hex)).decode("ascii")},
        "integratedTime": str(integrated_time),
        "canonicalizedBody": body_b64,
        "inclusionPromise": {
            "signedEntryTimestamp": base64.b64encode(set_sig).decode("ascii"),
        },
    }


class TestCheckApprovalDSSE(unittest.TestCase):
    def setUp(self) -> None:
        self.ed_priv = ed25519.Ed25519PrivateKey.generate()
        self.ed_pub_pem = self.ed_priv.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode("utf-8")

        self.ec_priv = ec.generate_private_key(ec.SECP256R1())
        self.ec_pub_pem = self.ec_priv.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode("utf-8")

        self.ed_same_role_priv = ed25519.Ed25519PrivateKey.generate()
        self.ed_same_role_pub_pem = self.ed_same_role_priv.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode("utf-8")

        self.sample_doc = (
            "---\n"
            "document_metadata:\n"
            "  lifecycle:\n"
            "    approval:\n"
            "      decision_status: Approved\n"
            "---\n\n"
            "# Security Contract\n\nNormative body text.\n"
        )

    def _write_trusted_roots(
        self,
        root: Path,
        signers: list[dict] | None = None,
        required_v2_signatures: int = 2,
        distinct_roles_required: bool = True,
        fulcio_root_cas: list[str] | None = None,
        rekor_public_keys: list[str] | None = None,
    ) -> Path:
        if signers is None:
            signers = [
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
                    "status": "ACTIVE",
                    "public_key_pem": self.ec_pub_pem,
                },
                {
                    "key_id": "kms-ed-same-role",
                    "role": "Owner-I",
                    "github_login": "oahcom-backup",
                    "oidc_issuer": "https://github.com/login/oauth",
                    "subject_uri": "https://github.com/oahcom-backup",
                    "algorithm": "Ed25519",
                    "status": "ACTIVE",
                    "public_key_pem": self.ed_same_role_pub_pem,
                },
            ]
        payload = {
            "required_v2_signatures": required_v2_signatures,
            "distinct_roles_required": distinct_roles_required,
            "fulcio_root_cas": fulcio_root_cas or [],
            "rekor_public_keys": rekor_public_keys or [],
            "signers": signers,
        }
        path = root / dsse.DEFAULT_TRUSTED_ROOTS
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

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
            roots = self._write_trusted_roots(root, required_v2_signatures=2, distinct_roles_required=False)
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


if __name__ == "__main__":
    unittest.main()
