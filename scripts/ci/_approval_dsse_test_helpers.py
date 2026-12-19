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


class ApprovalDSSETestBase(unittest.TestCase):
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

