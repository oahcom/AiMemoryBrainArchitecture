#!/usr/bin/env python3
"""Offline DSSE + in-toto Statement v1 / Sigstore sidecar verifier for APR records.

Implements SEC12-06 (Issue #3334) and SCHEMA-v2.md (Issue #3384):
- Preserves Zero Historical Mutation for legacy v1 records (APR-2026-0001..0043.yaml).
- Enforces DSSE PAE + Ed25519 / ECDSA-P256-SHA256 verification against
  trusted-roots/approval-signers.json for all schema_version >= 2 APR records
  and .sigstore.json sidecars.
- Enforces raw-byte sha256 + aimba_canonical_body_sha256 binding, forbids
  script-generated / CI / coordinator-session approvers, forbids duplicate INITIAL
  in v2 chains, and rejects Approved claims on Draft/Under-Review documents.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519

IN_TOTO_STATEMENT_TYPE = "https://in-toto.io/Statement/v1"
APR_V2_PREDICATE_TYPE = "https://aimba.oahcom.dev/attestations/approval-record/v2"
DSSE_PAYLOAD_TYPE_INTOTO = "application/vnd.in-toto+json"
DSSE_PAYLOAD_TYPE_ENVELOPE_V2 = "application/vnd.aimba.approval.envelope.v2+json"
ALLOWED_CHANGE_TYPES = frozenset({"INITIAL", "AMEND", "REVOKE"})
FORBIDDEN_SIGNER_MARKERS = (
    "architecture governance",
    "user-principal-delegated",
    "coordinator session",
    "github-actions",
)
APR_FILENAME_RE = re.compile(r"^APR-[0-9]{4}-[0-9]{4}\.yaml$")


@dataclass(frozen=True)
class VerificationResult:
    ok: bool
    errors: list[str]
    legacy_count: int = 0
    v2_verified_count: int = 0


def dsse_pae(payload_type: str, payload: bytes) -> bytes:
    """Compute DSSE Pre-Authentication Encoding (PAE) bytes."""
    pt_bytes = payload_type.encode("utf-8")
    header = f"DSSEv1 {len(pt_bytes)} ".encode("ascii") + pt_bytes + f" {len(payload)} ".encode("ascii")
    return header + payload


def rfc9162_merkle_root(leaves: list[bytes]) -> str:
    """Compute RFC 9162 domain-separated SHA-256 Merkle root hex digest."""
    if not leaves:
        return hashlib.sha256(b"").hexdigest()
    nodes = [hashlib.sha256(b"\x00" + leaf).digest() for leaf in leaves]
    while len(nodes) > 1:
        nxt: list[bytes] = []
        for i in range(0, len(nodes), 2):
            if i + 1 < len(nodes):
                nxt.append(hashlib.sha256(b"\x01" + nodes[i] + nodes[i + 1]).digest())
            else:
                nxt.append(nodes[i])
        nodes = nxt
    return nodes[0].hex()


def canonical_body_hash(markdown_text: str) -> str:
    """Compute §9.1 normalized body SHA-256 (frontmatter excluded)."""
    unified = markdown_text.replace("\r\n", "\n").replace("\r", "\n")
    lines = unified.split("\n")
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                lines = lines[idx + 1 :]
                break
    stripped = [line.rstrip(" \t") for line in lines]
    while stripped and stripped[0] == "":
        stripped.pop(0)
    while stripped and stripped[-1] == "":
        stripped.pop()
    body = "\n".join(stripped) + ("\n" if stripped else "")
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def extract_decision_status(markdown_text: str) -> str | None:
    """Extract document_metadata.lifecycle.approval.decision_status from YAML frontmatter."""
    unified = markdown_text.replace("\r\n", "\n").replace("\r", "\n")
    lines = unified.split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            fm_text = "\n".join(lines[1:idx])
            data = yaml.safe_load(fm_text)
            if not isinstance(data, dict):
                return None
            meta = data.get("document_metadata", {})
            if not isinstance(meta, dict):
                return None
            lifecycle = meta.get("lifecycle", {})
            if not isinstance(lifecycle, dict):
                return None
            approval = lifecycle.get("approval", {})
            if not isinstance(approval, dict):
                return None
            val = approval.get("decision_status")
            return str(val) if val is not None else None
    return None


def _load_public_key(signer: dict[str, Any]):
    pem_b64 = signer.get("public_key_pem_b64", "")
    pem_bytes = base64.b64decode(pem_b64)
    return serialization.load_pem_public_key(pem_bytes)


def _verify_sig(public_key: Any, algorithm: str, pae_bytes: bytes, sig_b64: str) -> bool:
    try:
        sig = base64.b64decode(sig_b64, validate=True)
    except Exception:
        return False
    try:
        if algorithm == "Ed25519" and isinstance(public_key, ed25519.Ed25519PublicKey):
            public_key.verify(sig, pae_bytes)
            return True
        if algorithm == "ECDSA-P256-SHA256" and isinstance(public_key, ec.EllipticCurvePublicKey):
            public_key.verify(sig, pae_bytes, ec.ECDSA(hashes.SHA256()))
            return True
    except InvalidSignature:
        return False
    return False


def _is_forbidden_actor(value: str | None) -> bool:
    if not value or not isinstance(value, str):
        return True
    lowered = value.strip().casefold()
    return any(marker in lowered for marker in FORBIDDEN_SIGNER_MARKERS)


def load_trusted_roots(roots_path: Path) -> dict[str, dict[str, Any]]:
    data = json.loads(roots_path.read_text(encoding="utf-8"))
    signers: dict[str, dict[str, Any]] = {}
    for entry in data.get("signers", []):
        if entry.get("status") == "ACTIVE" and entry.get("key_id"):
            signers[entry["key_id"]] = entry
    return signers


def verify_v2_record(
    root: Path,
    apr_path: Path,
    apr_data: dict[str, Any],
    trusted_signers: dict[str, dict[str, Any]],
) -> list[str]:
    """Verify a schema_version == 2 APR YAML and its .sigstore.json DSSE sidecar."""
    errors: list[str] = []
    sidecar_path = apr_path.with_suffix(".sigstore.json")
    if not sidecar_path.is_file():
        return [f"{apr_path.name}: missing required .sigstore.json DSSE sidecar"]

    if _is_forbidden_actor(apr_data.get("approver")):
        errors.append(f"{apr_path.name}: forbidden or missing approver {apr_data.get('approver')!r}")
    if _is_forbidden_actor(apr_data.get("recorded_by")):
        errors.append(f"{apr_path.name}: forbidden or missing recorded_by {apr_data.get('recorded_by')!r}")

    change_type = apr_data.get("change_type")
    if change_type not in ALLOWED_CHANGE_TYPES:
        errors.append(f"{apr_path.name}: invalid change_type {change_type!r}")
    elif change_type in {"AMEND", "REVOKE"} and not apr_data.get("supersedes"):
        errors.append(f"{apr_path.name}: {change_type} requires supersedes")
    elif change_type == "INITIAL" and apr_data.get("supersedes"):
        errors.append(f"{apr_path.name}: INITIAL must not set supersedes")

    try:
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"{sidecar_path.name}: invalid JSON ({exc})"]

    envelope = sidecar.get("dsseEnvelope", sidecar)
    payload_type = envelope.get("payloadType")
    if payload_type not in {DSSE_PAYLOAD_TYPE_INTOTO, DSSE_PAYLOAD_TYPE_ENVELOPE_V2}:
        errors.append(f"{sidecar_path.name}: unsupported DSSE payloadType {payload_type!r}")
        return errors

    try:
        payload_bytes = base64.b64decode(envelope["payload"], validate=True)
        statement = json.loads(payload_bytes.decode("utf-8"))
    except Exception as exc:
        errors.append(f"{sidecar_path.name}: invalid DSSE payload ({exc})")
        return errors

    pae_bytes = dsse_pae(payload_type, payload_bytes)
    signatures = envelope.get("signatures", [])
    if not isinstance(signatures, list) or not signatures:
        errors.append(f"{sidecar_path.name}: DSSE envelope has no signatures")
        return errors

    valid_roles: set[str] = set()
    valid_count = 0
    for sig_entry in signatures:
        key_id = sig_entry.get("keyid", "")
        sig_b64 = sig_entry.get("sig", "")
        signer = trusted_signers.get(key_id)
        if not signer:
            errors.append(f"{sidecar_path.name}: untrusted or inactive keyid {key_id!r}")
            continue
        pub_key = _load_public_key(signer)
        if not _verify_sig(pub_key, signer["algorithm"], pae_bytes, sig_b64):
            errors.append(f"{sidecar_path.name}: invalid DSSE signature for keyid {key_id!r}")
            continue
        valid_count += 1
        valid_roles.add(signer.get("role", ""))

    if valid_count == 0:
        errors.append(f"{sidecar_path.name}: zero valid signatures")

    # Verify in-toto Statement v1 subject binding to APR YAML raw bytes + target doc
    if payload_type == DSSE_PAYLOAD_TYPE_INTOTO:
        if statement.get("_type") != IN_TOTO_STATEMENT_TYPE:
            errors.append(f"{sidecar_path.name}: _type must be {IN_TOTO_STATEMENT_TYPE}")
        if statement.get("predicateType") != APR_V2_PREDICATE_TYPE:
            errors.append(f"{sidecar_path.name}: predicateType must be {APR_V2_PREDICATE_TYPE}")

        apr_raw_sha256 = hashlib.sha256(apr_path.read_bytes()).hexdigest()
        subjects = {s.get("name"): s.get("digest", {}) for s in statement.get("subject", []) if isinstance(s, dict)}
        apr_digest = subjects.get(apr_path.name) or subjects.get(str(apr_path.relative_to(root)))
        if not apr_digest or apr_digest.get("sha256") != apr_raw_sha256:
            errors.append(f"{sidecar_path.name}: APR raw sha256 mismatch (frontmatter or body tampered)")

        doc_rel = apr_data.get("document_path", "")
        target_path = root / doc_rel
        if not target_path.is_file():
            errors.append(f"{apr_path.name}: target document_path missing: {doc_rel}")
        else:
            doc_text = target_path.read_text(encoding="utf-8")
            doc_body_sha = canonical_body_hash(doc_text)
            doc_raw_sha = hashlib.sha256(target_path.read_bytes()).hexdigest()
            doc_status = extract_decision_status(doc_text)
            if apr_data.get("decision") == "APPROVED" and doc_status in {"Draft", "Under-Review"}:
                errors.append(f"{apr_path.name}: APPROVED record targets {doc_status} document {doc_rel}")
            doc_digest = subjects.get(doc_rel, {})
            if doc_digest.get("sha256") and doc_digest["sha256"] != doc_raw_sha:
                errors.append(f"{sidecar_path.name}: target document raw sha256 mismatch")
            if doc_digest.get("aimba_canonical_body_sha256") and doc_digest["aimba_canonical_body_sha256"] != doc_body_sha:
                errors.append(f"{sidecar_path.name}: target document canonical body sha256 mismatch")

        pred = statement.get("predicate", {})
        ident = pred.get("approver_identity", {})
        if _is_forbidden_actor(ident.get("github_login")):
            errors.append(f"{sidecar_path.name}: forbidden approver_identity.github_login")

    return errors


def verify_repository(root: Path, strict_v2_only: bool = False) -> VerificationResult:
    roots_path = root / "trusted-roots" / "approval-signers.json"
    if not roots_path.is_file():
        return VerificationResult(False, [f"missing {roots_path}"])
    trusted_signers = load_trusted_roots(roots_path)

    apr_dir = root / "09-security-governance" / "approval-records"
    if not apr_dir.is_dir():
        return VerificationResult(False, [f"missing {apr_dir}"])

    errors: list[str] = []
    legacy_count = 0
    v2_count = 0
    v2_initial_docs: dict[str, str] = {}

    for apr_path in sorted(apr_dir.glob("APR-*.yaml")):
        if not APR_FILENAME_RE.match(apr_path.name):
            continue
        data = yaml.safe_load(apr_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            errors.append(f"{apr_path.name}: invalid YAML mapping")
            continue
        sv = data.get("schema_version")
        if sv == 1:
            if strict_v2_only:
                errors.append(f"{apr_path.name}: schema_version 1 forbidden under --strict-v2-only")
            else:
                legacy_count += 1
            continue
        if sv != 2:
            errors.append(f"{apr_path.name}: unsupported schema_version {sv!r}")
            continue

        v2_count += 1
        doc_rel = data.get("document_path", "")
        if data.get("change_type") == "INITIAL":
            if doc_rel in v2_initial_docs:
                errors.append(
                    f"{apr_path.name}: duplicate INITIAL for {doc_rel} (already {v2_initial_docs[doc_rel]})"
                )
            else:
                v2_initial_docs[doc_rel] = apr_path.name

        errors.extend(verify_v2_record(root, apr_path, data, trusted_signers))

    return VerificationResult(ok=not errors, errors=errors, legacy_count=legacy_count, v2_verified_count=v2_count)


def _make_signed_v2_fixture(
    tmp: Path,
    doc_status: str = "Approved",
    tamper_frontmatter: bool = False,
    omit_sidecar: bool = False,
    forged_approver: bool = False,
    duplicate_initial: bool = False,
) -> Path:
    """Create an isolated temporary repo fixture for offline DSSE self-tests."""
    priv = ed25519.Ed25519PrivateKey.generate()
    pub_pem = priv.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    roots_dir = tmp / "trusted-roots"
    roots_dir.mkdir(parents=True, exist_ok=True)
    (roots_dir / "approval-signers.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "signers": [
                    {
                        "key_id": "test-owner-i",
                        "role": "Owner-I",
                        "algorithm": "Ed25519",
                        "status": "ACTIVE",
                        "public_key_pem_b64": base64.b64encode(pub_pem).decode("ascii"),
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    doc_rel = "09-security-governance/sample-contract.md"
    doc_path = tmp / doc_rel
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_text = (
        "---\n"
        "document_metadata:\n"
        "  lifecycle:\n"
        "    approval:\n"
        f"      decision_status: {doc_status}\n"
        "---\n"
        "# Sample Contract\n\nBody text.\n"
    )
    doc_path.write_text(doc_text, encoding="utf-8")

    apr_dir = tmp / "09-security-governance" / "approval-records"
    apr_dir.mkdir(parents=True, exist_ok=True)

    def write_one(record_id: str, change_type: str = "INITIAL"):
        apr_path = apr_dir / f"{record_id}.yaml"
        apr_obj = {
            "schema_version": 2,
            "record_id": record_id,
            "document_path": doc_rel,
            "decision": "APPROVED",
            "approver": "Architecture Governance" if forged_approver else "oahcom",
            "recorded_by": "oahcom",
            "change_type": change_type,
        }
        apr_path.write_text(yaml.safe_dump(apr_obj, sort_keys=False), encoding="utf-8")
        if omit_sidecar:
            return
        statement = {
            "_type": IN_TOTO_STATEMENT_TYPE,
            "predicateType": APR_V2_PREDICATE_TYPE,
            "subject": [
                {"name": apr_path.name, "digest": {"sha256": hashlib.sha256(apr_path.read_bytes()).hexdigest()}},
                {
                    "name": doc_rel,
                    "digest": {
                        "sha256": hashlib.sha256(doc_path.read_bytes()).hexdigest(),
                        "aimba_canonical_body_sha256": canonical_body_hash(doc_text),
                    },
                },
            ],
            "predicate": {
                "approver_identity": {"github_login": "oahcom", "oidc_issuer": "https://token.actions.githubusercontent.com"},
                "change_type": change_type,
            },
        }
        payload_bytes = json.dumps(statement, separators=(",", ":")).encode("utf-8")
        pae = dsse_pae(DSSE_PAYLOAD_TYPE_INTOTO, payload_bytes)
        sig_b64 = base64.b64encode(priv.sign(pae)).decode("ascii")
        sidecar = {
            "dsseEnvelope": {
                "payloadType": DSSE_PAYLOAD_TYPE_INTOTO,
                "payload": base64.b64encode(payload_bytes).decode("ascii"),
                "signatures": [{"keyid": "test-owner-i", "sig": sig_b64}],
            }
        }
        apr_path.with_suffix(".sigstore.json").write_text(json.dumps(sidecar), encoding="utf-8")
        if tamper_frontmatter:
            apr_path.write_text(apr_path.read_text(encoding="utf-8") + "# 1-char tamper\n", encoding="utf-8")

    write_one("APR-2026-0044")
    if duplicate_initial:
        write_one("APR-2026-0045")
    return tmp


def self_test() -> int:
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        res_ok = verify_repository(_make_signed_v2_fixture(base / "ok"))
        assert res_ok.ok and res_ok.v2_verified_count == 1, f"expected PASS: {res_ok}"
        assert not verify_repository(_make_signed_v2_fixture(base / "tamper", tamper_frontmatter=True)).ok
        assert not verify_repository(_make_signed_v2_fixture(base / "nosidecar", omit_sidecar=True)).ok
        assert not verify_repository(_make_signed_v2_fixture(base / "forged", forged_approver=True)).ok
        assert not verify_repository(_make_signed_v2_fixture(base / "dup", duplicate_initial=True)).ok
        assert not verify_repository(_make_signed_v2_fixture(base / "draft", doc_status="Draft")).ok
    print("check_approval_dsse.py self-test OK (6/6 assertions passed)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify APR-2026 v2 DSSE/Sigstore approval records.")
    parser.add_argument("--root", default=".", help="Repository root path")
    parser.add_argument("--strict-v2-only", action="store_true", help="Fail if schema_version 1 records exist")
    parser.add_argument("--self-test", action="store_true", help="Run offline positive/negative self-tests")
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    res = verify_repository(Path(args.root).resolve(), strict_v2_only=args.strict_v2_only)
    if not res.ok:
        for err in res.errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print(f"APR DSSE gate PASS (legacy_v1={res.legacy_count}, v2_verified={res.v2_verified_count})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
