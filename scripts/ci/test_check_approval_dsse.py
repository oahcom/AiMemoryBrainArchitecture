#!/usr/bin/env python3
"""Unit tests for scripts/ci/check_approval_dsse.py."""
from __future__ import annotations

import base64
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_approval_dsse as dsse


def _make_ed25519_keypair():
    priv = ed25519.Ed25519PrivateKey.generate()
    pub_pem = priv.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return priv, pub_pem


def _sign_apr_v2(
    root: Path,
    priv: ed25519.Ed25519PrivateKey,
    key_id: str,
    record_id: str,
    doc_rel: str,
    *,
    approver: str = "Alice Owner",
    github_login: str = "oahcom",
    change_type: str = "INITIAL",
    supersedes: list[str] | None = None,
    write_sidecar: bool = True,
) -> Path:
    import yaml

    rec_dir = root / "09-security-governance" / "approval-records"
    rec_dir.mkdir(parents=True, exist_ok=True)
    yaml_path = rec_dir / f"{record_id}.yaml"
    rec_obj = {
        "schema_version": 2,
        "record_id": record_id,
        "document_path": doc_rel,
        "decision": "APPROVED",
        "approver": approver,
        "recorded_by": "Bob Witness",
        "change_type": change_type,
        "supersedes": supersedes or [],
    }
    raw_yaml = yaml.safe_dump(rec_obj, sort_keys=False).encode("utf-8")
    yaml_path.write_bytes(raw_yaml)

    doc_text = (root / doc_rel).read_text(encoding="utf-8")
    stmt = {
        "_type": dsse.IN_TOTO_STATEMENT_TYPE,
        "subject": [{
            "name": f"09-security-governance/approval-records/{record_id}.yaml",
            "digest": {
                "sha256": hashlib.sha256(raw_yaml).hexdigest(),
                "aimba_canonical_body_sha256": dsse.compute_body_hash(doc_text),
                "gitBlob": dsse.compute_git_blob_sha1(raw_yaml),
            },
        }],
        "predicateType": dsse.APR_V2_PREDICATE_TYPE,
        "predicate": {
            "approver_identity": {
                "oidc_issuer": "https://github.com/login/oauth",
                "subject_uri": f"https://github.com/{github_login}",
                "github_login": github_login,
            },
            "change_type": change_type,
        },
    }
    payload_bytes = json.dumps(stmt, separators=(",", ":")).encode("utf-8")
    pae = dsse.dsse_pae(dsse.DSSE_PAYLOAD_TYPE, payload_bytes)
    sig = priv.sign(pae)
    sidecar = {
        "dsseEnvelope": {
            "payloadType": dsse.DSSE_PAYLOAD_TYPE,
            "payload": base64.b64encode(payload_bytes).decode("ascii"),
            "signatures": [{"keyid": key_id, "sig": base64.b64encode(sig).decode("ascii")}],
        }
    }
    if write_sidecar:
        yaml_path.with_suffix(".sigstore.json").write_text(json.dumps(sidecar), encoding="utf-8")
    return yaml_path


class TestCheckApprovalDsse(unittest.TestCase):
    def _setup_repo(self, tmp: Path, decision_status: str = "Approved") -> tuple[ed25519.Ed25519PrivateKey, str]:
        priv, pub_pem = _make_ed25519_keypair()
        key_id = "test-owner-key-1"
        tr_dir = tmp / "trusted-roots"
        tr_dir.mkdir(parents=True, exist_ok=True)
        (tr_dir / "approval-signers.json").write_text(json.dumps({
            "schema_version": 1,
            "allowed_algorithms": ["Ed25519", "ECDSA-P256-SHA256"],
            "forbidden_proxy_identities": ["coordinator session", "github-actions[bot]"],
            "trusted_keys": [{
                "key_id": key_id,
                "github_login": "oahcom",
                "algorithm": "Ed25519",
                "status": "ACTIVE",
                "public_key_pem": pub_pem,
            }],
        }), encoding="utf-8")

        doc_path = tmp / "09-security-governance" / "sample-contract.md"
        doc_path.parent.mkdir(parents=True, exist_ok=True)
        doc_path.write_text(
            f"---\ndocument_metadata:\n  lifecycle:\n    approval:\n      decision_status: {decision_status}\n---\n\n# Sample Contract\n\nBody text.\n",
            encoding="utf-8",
        )
        return priv, key_id

    def test_valid_v2_record_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            priv, kid = self._setup_repo(tmp)
            _sign_apr_v2(tmp, priv, kid, "APR-2026-9001", "09-security-governance/sample-contract.md")
            v2_cnt, v1_list, errors = dsse.validate_approval_records(tmp)
            self.assertEqual(v2_cnt, 1)
            self.assertEqual(v1_list, [])
            self.assertEqual(errors, [])

    def test_tampered_yaml_one_char_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            priv, kid = self._setup_repo(tmp)
            yp = _sign_apr_v2(tmp, priv, kid, "APR-2026-9002", "09-security-governance/sample-contract.md")
            yp.write_text(yp.read_text(encoding="utf-8").replace("Alice Owner", "Alice Ownar"), encoding="utf-8")
            _, _, errors = dsse.validate_approval_records(tmp)
            self.assertTrue(any("sha256 mismatch" in e for e in errors), errors)

    def test_missing_sidecar_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            priv, kid = self._setup_repo(tmp)
            _sign_apr_v2(tmp, priv, kid, "APR-2026-9003", "09-security-governance/sample-contract.md", write_sidecar=False)
            _, _, errors = dsse.validate_approval_records(tmp)
            self.assertTrue(any("missing required .sigstore.json" in e for e in errors), errors)

    def test_forbidden_proxy_approver_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            priv, kid = self._setup_repo(tmp)
            _sign_apr_v2(tmp, priv, kid, "APR-2026-9004", "09-security-governance/sample-contract.md", approver="coordinator session")
            _, _, errors = dsse.validate_approval_records(tmp)
            self.assertTrue(any("forbidden proxy/auto identity" in e for e in errors), errors)

    def test_draft_target_doc_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            priv, kid = self._setup_repo(tmp, decision_status="Draft")
            _sign_apr_v2(tmp, priv, kid, "APR-2026-9005", "09-security-governance/sample-contract.md")
            _, _, errors = dsse.validate_approval_records(tmp)
            self.assertTrue(any("Draft target document" in e for e in errors), errors)

    def test_duplicate_initial_and_cycle_fail(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            priv, kid = self._setup_repo(tmp)
            _sign_apr_v2(tmp, priv, kid, "APR-2026-9006", "09-security-governance/sample-contract.md", change_type="INITIAL")
            _sign_apr_v2(tmp, priv, kid, "APR-2026-9007", "09-security-governance/sample-contract.md", change_type="INITIAL")
            _, _, errors = dsse.validate_approval_records(tmp)
            self.assertTrue(any("duplicate v2 INITIAL" in e for e in errors), errors)

    def test_v1_staged_compatibility(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            self._setup_repo(tmp)
            rec_dir = tmp / "09-security-governance" / "approval-records"
            rec_dir.mkdir(parents=True, exist_ok=True)
            (rec_dir / "APR-2026-0001.yaml").write_text("schema_version: 1\nrecord_id: APR-2026-0001\n", encoding="utf-8")
            _, v1_list, errors = dsse.validate_approval_records(tmp, strict_v2=False)
            self.assertEqual(v1_list, ["APR-2026-0001.yaml"])
            self.assertEqual(errors, [])
            _, _, strict_errors = dsse.validate_approval_records(tmp, strict_v2=True)
            self.assertTrue(any("--strict-v2" in e for e in strict_errors), strict_errors)


if __name__ == "__main__":
    unittest.main()
