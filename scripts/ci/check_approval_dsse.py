#!/usr/bin/env python3
"""Offline DSSE + in-toto v1 + Sigstore sidecar verifier for APR-v2 records.

Enforces 00-governance/architecture-document-management-policy.md §4.1.1:
- schema_version: 2 APR-YYYY-NNNN.yaml MUST have a .sigstore.json sidecar.
- DSSE PAE over payloadType "application/vnd.in-toto+json".
- in-toto Statement v1 with predicateType
  "https://aimba.oahcom.dev/attestations/approval-record/v2".
- Triple subject digest binding: raw YAML sha256, target doc body_hash(),
  and gitBlob sha1.
- Approver identity validation (forbids CI / coordinator proxy identities).
- supersedes DAG uniqueness (no duplicate INITIAL, no cycles, no orphans).
- Fail-closed on Draft target documents or missing/invalid sidecars.
- Staged v1->v2 compatibility: schema_version: 1 records are grandfathered
  unless --strict-v2 is passed.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

import yaml
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519

IN_TOTO_STATEMENT_TYPE = "https://in-toto.io/Statement/v1"
DSSE_PAYLOAD_TYPE = "application/vnd.in-toto+json"
APR_V2_PREDICATE_TYPE = "https://aimba.oahcom.dev/attestations/approval-record/v2"
RECORD_ID_RE = re.compile(r"^APR-[0-9]{4}-[0-9]{4}$")
RECORDS_REL = Path("09-security-governance/approval-records")
TRUSTED_ROOTS_REL = Path("trusted-roots/approval-signers.json")
ALLOWED_CHANGE_TYPES = frozenset({"INITIAL", "AMEND", "REVOKE"})
DISALLOWED_DOC_STATUSES = frozenset({"", "Draft", "Archived", "Revoked"})


def _parse_utc_iso8601(value: Any) -> dt.datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(dt.timezone.utc)


def dsse_pae(payload_type: str, payload: bytes) -> bytes:
    """Compute DSSE Pre-Authentication Encoding (PAE)."""
    pt = payload_type.encode("utf-8")
    return f"DSSEv1 {len(pt)} ".encode("ascii") + pt + b" " + f"{len(payload)} ".encode("ascii") + payload


def compute_git_blob_sha1(raw_bytes: bytes) -> str:
    """Compute git object blob SHA-1 digest."""
    header = f"blob {len(raw_bytes)}\x00".encode("ascii")
    return hashlib.sha1(header + raw_bytes).hexdigest()


def extract_markdown_body(text: str) -> str:
    """Strip leading YAML frontmatter block if present."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if normalized.startswith("---\n"):
        end_idx = normalized.find("\n---\n", 4)
        if end_idx != -1:
            return normalized[end_idx + 5 :]
    return normalized


def compute_body_hash(text: str) -> str:
    """Compute DM-10 §9.1 normalized body SHA-256."""
    body = extract_markdown_body(text)
    lines = [line.rstrip(" \t") for line in body.split("\n")]
    while lines and lines[0] == "":
        lines.pop(0)
    while lines and lines[-1] == "":
        lines.pop()
    canonical = "\n".join(lines) + ("\n" if lines else "")
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def read_markdown_decision_status(text: str) -> str | None:
    """Read lifecycle.approval.decision_status from markdown frontmatter."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if not normalized.startswith("---\n"):
        return None
    end_idx = normalized.find("\n---\n", 4)
    if end_idx == -1:
        return None
    try:
        meta = yaml.safe_load(normalized[4:end_idx]) or {}
    except yaml.YAMLError:
        return None
    if not isinstance(meta, dict):
        return None
    dm = meta.get("document_metadata") or {}
    if not isinstance(dm, dict):
        return None
    approval = ((dm.get("lifecycle") or {}).get("approval") or {})
    if not isinstance(approval, dict):
        return None
    status = approval.get("decision_status")
    return str(status) if status is not None else None


def load_trusted_roots(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"trusted roots must be a JSON object: {path}")
    return data


def _verify_sig_with_key(key_entry: dict[str, Any], pae_bytes: bytes, sig_bytes: bytes) -> bool:
    pem = key_entry.get("public_key_pem")
    if not isinstance(pem, str) or not pem.strip():
        return False
    status = str(key_entry.get("status", "")).upper()
    if status != "ACTIVE":
        return False
    alg = str(key_entry.get("algorithm", ""))
    pub = serialization.load_pem_public_key(pem.encode("utf-8"))
    try:
        if alg == "Ed25519" and isinstance(pub, ed25519.Ed25519PublicKey):
            pub.verify(sig_bytes, pae_bytes)
            return True
        if alg == "ECDSA-P256-SHA256" and isinstance(pub, ec.EllipticCurvePublicKey):
            pub.verify(sig_bytes, pae_bytes, ec.ECDSA(hashes.SHA256()))
            return True
    except InvalidSignature:
        return False
    return False


def _verify_dsse_envelope_with_key(
    envelope: dict[str, Any],
    trusted_roots: dict[str, Any],
) -> tuple[bytes | None, dict[str, Any] | None, list[str]]:
    """Verify DSSE envelope signature(s) against trusted_roots. Returns (payload_bytes, key_entry, errors)."""
    errors: list[str] = []
    if envelope.get("payloadType") != DSSE_PAYLOAD_TYPE:
        errors.append(f"invalid DSSE payloadType: {envelope.get('payloadType')!r}")
        return None, None, errors
    payload_b64 = envelope.get("payload")
    if not isinstance(payload_b64, str) or not payload_b64:
        errors.append("missing DSSE payload")
        return None, None, errors
    try:
        payload_bytes = base64.b64decode(payload_b64, validate=True)
    except Exception as exc:
        errors.append(f"invalid base64 DSSE payload: {exc}")
        return None, None, errors

    signatures = envelope.get("signatures")
    if not isinstance(signatures, list) or not signatures:
        errors.append("missing DSSE signatures")
        return None, None, errors

    keys_by_id = {
        k.get("key_id"): k
        for k in (trusted_roots.get("trusted_keys") or [])
        if isinstance(k, dict) and k.get("key_id")
    }
    allowed_algs = set(trusted_roots.get("allowed_algorithms") or ["Ed25519", "ECDSA-P256-SHA256"])
    pae = dsse_pae(DSSE_PAYLOAD_TYPE, payload_bytes)

    matched_key: dict[str, Any] | None = None
    for sig_entry in signatures:
        if not isinstance(sig_entry, dict):
            continue
        keyid = sig_entry.get("keyid")
        sig_b64 = sig_entry.get("sig")
        if not isinstance(keyid, str) or not isinstance(sig_b64, str):
            continue
        key_entry = keys_by_id.get(keyid)
        if not key_entry:
            continue
        if key_entry.get("algorithm") not in allowed_algs:
            continue
        try:
            sig_bytes = base64.b64decode(sig_b64, validate=True)
        except Exception:
            continue
        if _verify_sig_with_key(key_entry, pae, sig_bytes):
            matched_key = key_entry
            break

    if matched_key is None:
        errors.append("no DSSE signature verified against active trusted-roots key")
        return None, None, errors
    return payload_bytes, matched_key, errors


def verify_dsse_envelope(envelope: dict[str, Any], trusted_roots: dict[str, Any]) -> tuple[bytes | None, list[str]]:
    """Verify DSSE envelope signature(s) against trusted_roots. Returns (payload_bytes, errors)."""
    payload_bytes, _, errors = _verify_dsse_envelope_with_key(envelope, trusted_roots)
    return payload_bytes, errors


def _check_forbidden_identity(value: Any, forbidden: set[str], label: str, errors: list[str]) -> None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{label} missing or empty")
        return
    lowered = value.strip().lower()
    if lowered in forbidden or any(lowered.startswith(f) for f in forbidden):
        errors.append(f"{label} uses forbidden proxy/auto identity: {value!r}")


def validate_v2_record(
    root: Path,
    yaml_path: Path,
    yaml_data: dict[str, Any],
    trusted_roots: dict[str, Any],
) -> list[str]:
    errors: list[str] = []
    record_id = yaml_data.get("record_id")
    if not isinstance(record_id, str) or not RECORD_ID_RE.match(record_id) or yaml_path.stem != record_id:
        errors.append(f"{yaml_path.name}: invalid or mismatched record_id {record_id!r}")

    sidecar_path = yaml_path.with_suffix(".sigstore.json")
    if not sidecar_path.is_file():
        errors.append(f"{yaml_path.name}: missing required .sigstore.json sidecar")
        return errors

    try:
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"{sidecar_path.name}: invalid JSON ({exc})")
        return errors

    envelope = sidecar.get("dsseEnvelope") if isinstance(sidecar, dict) and "dsseEnvelope" in sidecar else sidecar
    if not isinstance(envelope, dict):
        errors.append(f"{sidecar_path.name}: missing DSSE envelope")
        return errors

    payload_bytes, matched_key, sig_errors = _verify_dsse_envelope_with_key(envelope, trusted_roots)
    if sig_errors or payload_bytes is None or matched_key is None:
        errors.extend(f"{yaml_path.name}: {e}" for e in sig_errors)
        return errors

    try:
        stmt = json.loads(payload_bytes.decode("utf-8"))
    except Exception as exc:
        errors.append(f"{yaml_path.name}: invalid in-toto JSON payload ({exc})")
        return errors

    if stmt.get("_type") != IN_TOTO_STATEMENT_TYPE:
        errors.append(f"{yaml_path.name}: invalid in-toto _type {stmt.get('_type')!r}")
    if stmt.get("predicateType") != APR_V2_PREDICATE_TYPE:
        errors.append(f"{yaml_path.name}: invalid predicateType {stmt.get('predicateType')!r}")

    raw_yaml = yaml_path.read_bytes()
    raw_sha256 = hashlib.sha256(raw_yaml).hexdigest()
    git_blob = compute_git_blob_sha1(raw_yaml)

    subjects = stmt.get("subject")
    if not isinstance(subjects, list) or not subjects or not isinstance(subjects[0], dict):
        errors.append(f"{yaml_path.name}: missing in-toto subject[0]")
        return errors
    resolved_root = root.resolve()
    try:
        expected_subject_name = yaml_path.resolve().relative_to(resolved_root).as_posix()
    except ValueError:
        expected_subject_name = str(RECORDS_REL / yaml_path.name)
    if subjects[0].get("name") != expected_subject_name:
        errors.append(
            f"{yaml_path.name}: subject[0].name mismatch "
            f"(got {subjects[0].get('name')!r}, expected {expected_subject_name!r})"
        )
    digests = subjects[0].get("digest") or {}
    if digests.get("sha256") != raw_sha256:
        errors.append(f"{yaml_path.name}: raw YAML sha256 mismatch (frontmatter/file tampered)")
    if digests.get("gitBlob") != git_blob:
        errors.append(f"{yaml_path.name}: gitBlob sha1 mismatch")

    doc_rel = yaml_data.get("document_path")
    if not isinstance(doc_rel, str) or not doc_rel.strip():
        errors.append(f"{yaml_path.name}: missing document_path")
        return errors
    if Path(doc_rel).is_absolute():
        errors.append(f"{yaml_path.name}: document_path must be repo-relative (path traversal denied): {doc_rel}")
    else:
        target_doc = (resolved_root / doc_rel).resolve()
        root_prefix = str(resolved_root) if str(resolved_root).endswith(os.sep) else str(resolved_root) + os.sep
        if target_doc == resolved_root or not str(target_doc).startswith(root_prefix):
            errors.append(f"{yaml_path.name}: target document_path escapes repo root (path traversal denied): {doc_rel}")
        elif not target_doc.is_file():
            errors.append(f"{yaml_path.name}: target document_path does not exist: {doc_rel}")
        else:
            doc_text = target_doc.read_text(encoding="utf-8")
            status = read_markdown_decision_status(doc_text)
            if status is None or status.strip() in DISALLOWED_DOC_STATUSES:
                errors.append(
                    f"{yaml_path.name}: fail-closed on disallowed target document status {status!r} for {doc_rel}"
                )
            expected_body_sha = compute_body_hash(doc_text)
            if digests.get("aimba_canonical_body_sha256") != expected_body_sha:
                errors.append(f"{yaml_path.name}: aimba_canonical_body_sha256 mismatch for {doc_rel}")

    forbidden = {str(x).strip().lower() for x in (trusted_roots.get("forbidden_proxy_identities") or [])}
    _check_forbidden_identity(yaml_data.get("approver"), forbidden, f"{yaml_path.name} approver", errors)
    _check_forbidden_identity(yaml_data.get("recorded_by"), forbidden, f"{yaml_path.name} recorded_by", errors)

    pred = stmt.get("predicate") or {}
    if not isinstance(pred, dict):
        errors.append(f"{yaml_path.name}: missing predicate object")
        return errors
    ident = pred.get("approver_identity") or {}
    if not isinstance(ident, dict) or not ident.get("oidc_issuer") or not ident.get("subject_uri") or not ident.get("github_login"):
        errors.append(f"{yaml_path.name}: predicate.approver_identity incomplete")
    else:
        gh_login = str(ident.get("github_login")).strip()
        oidc_issuer = str(ident.get("oidc_issuer")).strip()
        _check_forbidden_identity(gh_login, forbidden, f"{yaml_path.name} github_login", errors)
        key_login = str(matched_key.get("github_login") or "").strip()
        if not key_login or gh_login != key_login:
            errors.append(
                f"{yaml_path.name}: signing key github_login {key_login!r} does not match "
                f"predicate.approver_identity.github_login {gh_login!r}"
            )
        oidc_entries = [
            e for e in (trusted_roots.get("oidc_issuers") or [])
            if isinstance(e, dict) and e.get("issuer") == oidc_issuer
        ]
        if not oidc_entries:
            errors.append(f"{yaml_path.name}: disallowed oidc_issuer {oidc_issuer!r}")
        else:
            allowed_logins = oidc_entries[0].get("allowed_github_logins")
            if not isinstance(allowed_logins, list) or gh_login not in allowed_logins:
                errors.append(
                    f"{yaml_path.name}: oidc_issuer {oidc_issuer!r} does not authorize github_login {gh_login!r}"
                )

    nb_raw = matched_key.get("not_before")
    na_raw = matched_key.get("not_after")
    if nb_raw is not None or na_raw is not None:
        yaml_at = yaml_data.get("approved_at")
        pred_at = pred.get("approved_at")
        approved_at_raw = yaml_at if yaml_at is not None else pred_at
        if yaml_at is not None and pred_at is not None and str(yaml_at) != str(pred_at):
            errors.append(f"{yaml_path.name}: approved_at mismatch between YAML and predicate")
        approved_at = _parse_utc_iso8601(approved_at_raw)
        if approved_at is None:
            errors.append(f"{yaml_path.name}: missing or invalid UTC ISO8601 approved_at for key validity check")
        else:
            if nb_raw is not None:
                nb_dt = _parse_utc_iso8601(nb_raw)
                if nb_dt is None or approved_at < nb_dt:
                    errors.append(
                        f"{yaml_path.name}: approved_at {approved_at_raw!r} precedes signing key not_before {nb_raw!r}"
                    )
            if na_raw is not None:
                na_dt = _parse_utc_iso8601(na_raw)
                if na_dt is None or approved_at > na_dt:
                    errors.append(
                        f"{yaml_path.name}: signing key expired (approved_at {approved_at_raw!r} > not_after {na_raw!r})"
                    )

    change_type = yaml_data.get("change_type")
    if change_type not in ALLOWED_CHANGE_TYPES or pred.get("change_type") != change_type:
        errors.append(f"{yaml_path.name}: invalid or mismatched change_type {change_type!r}")

    return errors


def validate_v2_dag(v2_records: list[tuple[Path, dict[str, Any]]]) -> list[str]:
    """Enforce unique INITIAL per document_path and acyclic supersedes DAG."""
    errors: list[str] = []
    by_id: dict[str, dict[str, Any]] = {}
    initials_by_doc: dict[str, list[str]] = {}
    for path, data in v2_records:
        rid = str(data.get("record_id", path.stem))
        by_id[rid] = data
        doc = str(data.get("document_path", ""))
        ct = data.get("change_type")
        if ct == "INITIAL":
            initials_by_doc.setdefault(doc, []).append(rid)

    for doc, rids in initials_by_doc.items():
        if len(rids) > 1:
            errors.append(f"duplicate v2 INITIAL for {doc}: {', '.join(sorted(rids))}")

    for path, data in v2_records:
        rid = str(data.get("record_id", path.stem))
        ct = data.get("change_type")
        sup = data.get("supersedes")
        if ct == "INITIAL" and sup:
            errors.append(f"{rid}: INITIAL must not carry supersedes")
        if ct in ("AMEND", "REVOKE"):
            if not isinstance(sup, list) or not sup:
                errors.append(f"{rid}: {ct} must carry non-empty supersedes list")
            else:
                for parent in sup:
                    if parent not in by_id:
                        errors.append(f"{rid}: supersedes unknown record {parent!r}")

    # Cycle detection
    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited or node not in by_id:
            return False
        visiting.add(node)
        for parent in (by_id[node].get("supersedes") or []):
            if isinstance(parent, str) and dfs(parent):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    for rid in sorted(by_id):
        if dfs(rid):
            errors.append(f"supersedes DAG cycle detected involving {rid}")
            break
    return errors


def validate_approval_records(
    root: Path,
    *,
    strict_v2: bool = False,
    trusted_roots_path: Path | None = None,
) -> tuple[int, list[str], list[str]]:
    tr_path = trusted_roots_path or (root / TRUSTED_ROOTS_REL)
    if not tr_path.is_file():
        return 0, [], [f"missing trusted-roots registry: {tr_path}"]
    trusted_roots = load_trusted_roots(tr_path)

    records_dir = root / RECORDS_REL
    if not records_dir.is_dir():
        return 0, [], [f"missing approval-records directory: {records_dir}"]

    legacy_v1: list[str] = []
    v2_records: list[tuple[Path, dict[str, Any]]] = []
    errors: list[str] = []

    for yaml_path in sorted(records_dir.glob("APR-*.yaml")):
        try:
            data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"{yaml_path.name}: YAML parse error ({exc})")
            continue
        if not isinstance(data, dict):
            errors.append(f"{yaml_path.name}: YAML root must be a mapping")
            continue
        sv = data.get("schema_version")
        if sv == 1:
            if strict_v2:
                errors.append(f"{yaml_path.name}: schema_version 1 rejected under --strict-v2")
            else:
                legacy_v1.append(yaml_path.name)
        elif sv == 2:
            v2_records.append((yaml_path, data))
            errors.extend(validate_v2_record(root, yaml_path, data, trusted_roots))
        else:
            errors.append(f"{yaml_path.name}: unsupported schema_version {sv!r}")

    if v2_records:
        errors.extend(validate_v2_dag(v2_records))
    return len(v2_records), legacy_v1, errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify APR-v2 DSSE/Sigstore approval records.")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--trusted-roots", type=Path, default=None)
    parser.add_argument("--strict-v2", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    v2_count, legacy_v1, errors = validate_approval_records(
        args.root.resolve(),
        strict_v2=args.strict_v2,
        trusted_roots_path=args.trusted_roots.resolve() if args.trusted_roots else None,
    )
    if args.json:
        print(json.dumps({
            "v2_verified": v2_count,
            "legacy_v1_grandfathered": len(legacy_v1),
            "errors": errors,
            "status": "PASS" if not errors else "FAIL",
        }, indent=2))
    else:
        print(f"APR_DSSE_CHECK: v2_verified={v2_count} legacy_v1_grandfathered={len(legacy_v1)} errors={len(errors)}")
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
