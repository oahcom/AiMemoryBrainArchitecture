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


def _make_fulcio_cert(
    priv_key: ec.EllipticCurvePrivateKey,
    oidc_issuer: str,
    subject_uri: str,
    not_before: dt.datetime,
    not_after: dt.datetime,
) -> bytes:
    subject = issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "fulcio-test")])
    builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(priv_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(not_before)
        .not_valid_after(not_after)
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
    cert = builder.sign(private_key=priv_key, algorithm=hashes.SHA256())
    return cert.public_bytes(serialization.Encoding.DER)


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

        self.sample_doc = (
            "---\n"
            "document_metadata:\n"
            "  lifecycle:\n"
            "    approval:\n"
            "      decision_status: Approved\n"
            "---\n\n"
            "# Security Contract\n\nNormative body text.\n"
        )

    def _write_trusted_roots(self, root: Path, signers: list[dict] | None = None) -> Path:
        if signers is None:
            signers = [
                {
                    "key_id": "kms-ed-1",
                    "github_login": "oahcom",
                    "algorithm": "Ed25519",
                    "status": "ACTIVE",
                    "public_key_pem": self.ed_pub_pem,
                },
                {
                    "key_id": "kms-ec-1",
                    "github_login": "oahcom",
                    "algorithm": "ECDSA-P256-SHA256",
                    "status": "ACTIVE",
                    "public_key_pem": self.ec_pub_pem,
                },
            ]
        path = root / dsse.DEFAULT_TRUSTED_ROOTS
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"signers": signers}), encoding="utf-8")
        return path

    def test_dsse_pae_exact_framing(self) -> None:
        pae = dsse.dsse_pae("application/vnd.in-toto+json", b'{"a":1}')
        self.assertEqual(pae, b'DSSEv1 28 application/vnd.in-toto+json 7 {"a":1}')

    def test_valid_v2_ed25519_kms_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            dsse._build_signed_v2_fixture(
                root, self.ed_priv, "kms-ed-1", "APR-2026-0044",
                "09-security-governance/demo.md", self.sample_doc,
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertTrue(rep.ok, rep.errors)
            self.assertEqual(rep.v2_verified, 1)

    def test_valid_v2_ecdsa_p256_kms_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            doc_rel = "09-security-governance/ec-demo.md"
            doc_path = root / doc_rel
            doc_path.parent.mkdir(parents=True, exist_ok=True)
            doc_path.write_text(self.sample_doc, encoding="utf-8")
            doc_bytes = doc_path.read_bytes()

            rec_dir = root / dsse.RECORDS_DIR
            rec_dir.mkdir(parents=True, exist_ok=True)
            yaml_path = rec_dir / "APR-2026-0044.yaml"
            yaml_path.write_text(
                'schema_version: 2\nrecord_id: "APR-2026-0044"\n'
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
                    "record_id": "APR-2026-0044",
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
            payload = json.dumps(stmt, sort_keys=True).encode("utf-8")
            sig = self.ec_priv.sign(dsse.dsse_pae(dsse.DSSE_PAYLOAD_TYPE, payload), ec.ECDSA(hashes.SHA256()))
            bundle = {
                "verificationMaterial": {"publicKey": {"hint": "kms-ec-1"}},
                "dsseEnvelope": {
                    "payloadType": dsse.DSSE_PAYLOAD_TYPE,
                    "payload": base64.b64encode(payload).decode("ascii"),
                    "signatures": [{"keyid": "kms-ec-1", "sig": base64.b64encode(sig).decode("ascii")}],
                },
            }
            yaml_path.with_suffix(".sigstore.json").write_text(json.dumps(bundle), encoding="utf-8")

            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertTrue(rep.ok, rep.errors)
            self.assertEqual(rep.v2_verified, 1)

    def test_valid_fulcio_oidc_and_rekor_set_passes_and_expired_fails(self) -> None:
        now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        cert_der = _make_fulcio_cert(
            self.ec_priv,
            oidc_issuer="https://github.com/login/oauth",
            subject_uri="https://github.com/oahcom",
            not_before=now - dt.timedelta(minutes=5),
            not_after=now + dt.timedelta(minutes=5),
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            doc_rel = "09-security-governance/oidc.md"
            doc_path = root / doc_rel
            doc_path.parent.mkdir(parents=True, exist_ok=True)
            doc_path.write_text(self.sample_doc, encoding="utf-8")
            doc_bytes = doc_path.read_bytes()

            rec_dir = root / dsse.RECORDS_DIR
            rec_dir.mkdir(parents=True, exist_ok=True)
            yaml_path = rec_dir / "APR-2026-0044.yaml"
            yaml_path.write_text(
                'schema_version: 2\nrecord_id: "APR-2026-0044"\n'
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
                    "record_id": "APR-2026-0044",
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
            payload = json.dumps(stmt, sort_keys=True).encode("utf-8")
            sig = self.ec_priv.sign(dsse.dsse_pae(dsse.DSSE_PAYLOAD_TYPE, payload), ec.ECDSA(hashes.SHA256()))
            bundle = {
                "verificationMaterial": {
                    "certificate": {"rawBytes": base64.b64encode(cert_der).decode("ascii")},
                    "tlogEntries": [{
                        "logIndex": "42",
                        "integratedTime": str(int(now.timestamp())),
                        "inclusionPromise": {
                            "signedEntryTimestamp": base64.b64encode(b"rekor-set-bytes").decode("ascii"),
                        },
                    }],
                },
                "dsseEnvelope": {
                    "payloadType": dsse.DSSE_PAYLOAD_TYPE,
                    "payload": base64.b64encode(payload).decode("ascii"),
                    "signatures": [{"keyid": "", "sig": base64.b64encode(sig).decode("ascii")}],
                },
            }
            sidecar = yaml_path.with_suffix(".sigstore.json")
            sidecar.write_text(json.dumps(bundle), encoding="utf-8")

            rep_ok = dsse.validate_repository(root, mode="strict")
            self.assertTrue(rep_ok.ok, rep_ok.errors)

            # Move integratedTime outside cert validity -> must fail closed.
            bundle["verificationMaterial"]["tlogEntries"][0]["integratedTime"] = str(
                int((now + dt.timedelta(hours=2)).timestamp())
            )
            sidecar.write_text(json.dumps(bundle), encoding="utf-8")
            rep_bad = dsse.validate_repository(root, mode="strict")
            self.assertFalse(rep_bad.ok)
            self.assertTrue(any("outside Fulcio cert validity" in e for e in rep_bad.errors))

    def test_frontmatter_one_char_tamper_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            dsse._build_signed_v2_fixture(
                root, self.ed_priv, "kms-ed-1", "APR-2026-0044",
                "09-security-governance/demo.md", self.sample_doc,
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
                root, self.ed_priv, "kms-ed-1", "APR-2026-0044",
                "09-security-governance/demo.md", self.sample_doc,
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
                signers=[{
                    "key_id": "kms-revoked",
                    "github_login": "oahcom",
                    "algorithm": "Ed25519",
                    "status": "REVOKED",
                    "public_key_pem": self.ed_pub_pem,
                }],
            )
            dsse._build_signed_v2_fixture(
                root, self.ed_priv, "kms-revoked", "APR-2026-0044",
                "09-security-governance/demo.md", self.sample_doc,
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(any("status is 'REVOKED'" in e for e in rep.errors))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(
                root,
                signers=[{
                    "key_id": "kms-bot",
                    "github_login": "coordinator session",
                    "algorithm": "Ed25519",
                    "status": "ACTIVE",
                    "public_key_pem": self.ed_pub_pem,
                }],
            )
            dsse._build_signed_v2_fixture(
                root, self.ed_priv, "kms-bot", "APR-2026-0044",
                "09-security-governance/demo.md", self.sample_doc,
                approver_login="coordinator session",
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertFalse(rep.ok)
            self.assertTrue(any("forbidden" in e for e in rep.errors))

    def test_dag_amend_passes_and_duplicate_initial_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = self._write_trusted_roots(root)
            dsse._build_signed_v2_fixture(
                root, self.ed_priv, "kms-ed-1", "APR-2026-0044",
                "09-security-governance/demo.md", self.sample_doc,
                change_type="INITIAL",
            )
            dsse._build_signed_v2_fixture(
                root, self.ed_priv, "kms-ed-1", "APR-2026-0045",
                "09-security-governance/demo.md", self.sample_doc,
                change_type="AMEND", supersedes="APR-2026-0044",
            )
            rep = dsse.validate_repository(root, mode="strict", trusted_roots_path=roots)
            self.assertTrue(rep.ok, rep.errors)

            # Add duplicate INITIAL -> must fail.
            dsse._build_signed_v2_fixture(
                root, self.ed_priv, "kms-ed-1", "APR-2026-0046",
                "09-security-governance/demo.md", self.sample_doc,
                change_type="INITIAL",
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
            rep_ratchet = dsse.validate_repository(root, mode="ratchet")
            self.assertTrue(rep_ratchet.ok, rep_ratchet.errors)
            self.assertEqual(rep_ratchet.grandfathered_v1, ["APR-2026-0001"])

            rep_strict = dsse.validate_repository(root, mode="strict")
            self.assertFalse(rep_strict.ok)

            # New v1 record APR-2026-0044 is NEVER grandfathered even in ratchet mode.
            (rec_dir / "APR-2026-0044.yaml").write_text(
                'schema_version: 1\nrecord_id: "APR-2026-0044"\ndocument_path: "b.md"\n',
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

    def test_cli_self_test_exits_zero(self) -> None:
        self.assertEqual(dsse.main(["--self-test"]), 0)


class TrustedRootsAndMerkleTests(unittest.TestCase):
    def test_repo_trusted_roots_registry_loads(self) -> None:
        roots_path = Path(__file__).resolve().parents[2] / dsse.DEFAULT_TRUSTED_ROOTS
        self.assertTrue(roots_path.is_file(), f"missing {roots_path}")
        roots = dsse._load_trusted_roots(roots_path)
        self.assertIn("owner-i-ed25519-v1", roots)
        self.assertIn("arch-gov-ed25519-v1", roots)
        self.assertIn("BEGIN PUBLIC KEY", roots["owner-i-ed25519-v1"]["public_key_pem"])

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
