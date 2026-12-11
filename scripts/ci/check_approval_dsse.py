#!/usr/bin/env python3
"""SEC12-06 (Issue #3334) APR-2026 v2 DSSE / Sigstore anti-tamper validator.

Enforces the dual-file approval record contract:
  * `09-security-governance/approval-records/APR-YYYY-NNNN.yaml` (`schema_version: 2`)
  * `09-security-governance/approval-records/APR-YYYY-NNNN.sigstore.json`
    (DSSE PAE over in-toto Statement v1 + Fulcio OIDC certificate chain & Rekor SET,
     or pre-registered hardware KMS public keys in `trusted-roots/approval-signers.json`
     enforcing 2-of-N distinct-role quorum).

Ratchet / grandfathering policy:
  * Existing unsigned historical records `APR-2026-0001`..`APR-2026-0047`
    (`schema_version: 1`) are grandfathered in default `ratchet` mode so CI does
    not break before Owner-executed OIDC signing, while any new record
    (`>= APR-2026-0048`), any `schema_version: 2` record, any orphan sidecar, or
    any in-place historical mutation (with `--base-ref`) fails closed (exit 1).
  * `--strict` (or `--mode strict`) disables grandfathering and fails closed on
    every unsigned v1 record.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore[import-untyped]
except Exception:  # pragma: no cover - fallback when PyYAML is absent
    yaml = None  # type: ignore[assignment]

RECORDS_DIR = "09-security-governance/approval-records"
DEFAULT_TRUSTED_ROOTS = "trusted-roots/approval-signers.json"
RECORD_ID_RE = re.compile(r"^APR-([0-9]{4})-([0-9]{4})$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
SHA1_RE = re.compile(r"^[0-9a-f]{40}$")

DSSE_PAYLOAD_TYPE = "application/vnd.in-toto+json"
INTOTO_STATEMENT_TYPE = "https://in-toto.io/Statement/v1"
APR_V2_PREDICATE_TYPE = "https://aimba.oahcom.dev/attestations/approval-record/v2"
ALLOWED_CHANGE_TYPES = frozenset({"INITIAL", "AMEND", "REVOKE"})
ALLOWED_DECISIONS = frozenset({"APPROVED", "REVOKED"})
ALLOWED_KMS_ALGORITHMS = frozenset({"Ed25519", "ECDSA-P256-SHA256"})

# Historical unsigned v1 ceiling (APR-2026-0001..0047, aligned with Wave-0 #3978).
LEGACY_V1_MAX_YEAR = 2026
LEGACY_V1_MAX_SEQ = 47

DEFAULT_REQUIRED_V2_SIGNATURES = 2
DEFAULT_DISTINCT_ROLES_REQUIRED = True

# Fulcio OIDC issuer X.509 extension OIDs (v1 and v2).
FULCIO_ISSUER_OIDS = (
    "1.3.6.1.4.1.57264.1.1",
    "1.3.6.1.4.1.57264.1.8",
)

FORBIDDEN_SIGNER_TOKENS = (
    "coordinator session",
    "architecture governance",
    "user-principal-delegated",
    "user-authorized operator",
    "github-actions",
    "token.actions.githubusercontent.com",
    "dependabot",
    "bot",
    "ci-runner",
    "automation",
)


@dataclass
class TrustedRootConfig:
    signers: dict[str, dict[str, Any]] = field(default_factory=dict)
    required_v2_signatures: int = DEFAULT_REQUIRED_V2_SIGNATURES
    distinct_roles_required: bool = DEFAULT_DISTINCT_ROLES_REQUIRED
    fulcio_root_cas: list[Any] = field(default_factory=list)
    rekor_public_keys: dict[str, Any] = field(default_factory=dict)


@dataclass
class ValidationReport:
    mode: str
    total_records: int = 0
    v2_verified: int = 0
    grandfathered_v1: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def dsse_pae(payload_type: str, payload: bytes) -> bytes:
    """Compute DSSE v1 Pre-Authentication Encoding (PAE)."""
    pt_bytes = payload_type.encode("utf-8")
    return b"DSSEv1 %d %b %d %b" % (len(pt_bytes), pt_bytes, len(payload), payload)


def raw_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\x00".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def canonical_body_sha256(text: str) -> str:
    """Compute canonical body SHA-256 matching check_document_management.body_hash()."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    body = normalized
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                body = "\n".join(lines[idx + 1 :])
                break
    return hashlib.sha256(body.strip().encode("utf-8")).hexdigest()


def _strict_b64decode(value: Any, label: str) -> bytes:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty base64 string")
    if any(ch.isspace() for ch in value):
        raise ValueError(f"{label} contains whitespace")
    try:
        decoded = base64.b64decode(value.encode("ascii"), validate=True)
    except Exception as exc:
        raise ValueError(f"{label} is not valid base64: {exc}") from exc
    if not decoded:
        raise ValueError(f"{label} decoded to empty bytes")
    return decoded


def _is_forbidden_identity(value: str) -> bool:
    lowered = value.strip().lower()
    if not lowered:
        return True
    return any(token in lowered for token in FORBIDDEN_SIGNER_TOKENS)


def _is_grandfathered_id(record_id: str) -> bool:
    match = RECORD_ID_RE.match(record_id)
    if not match:
        return False
    year, seq = int(match.group(1)), int(match.group(2))
    return (year, seq) <= (LEGACY_V1_MAX_YEAR, LEGACY_V1_MAX_SEQ)


def _load_yaml_file(path: Path) -> dict[str, Any]:
    raw_text = path.read_text(encoding="utf-8")
    if yaml is not None:
        parsed = yaml.safe_load(raw_text)
    else:  # pragma: no cover - fallback when PyYAML is not installed
        scripts_dir = Path(__file__).resolve().parents[1]
        if str(scripts_dir) not in sys.path:
            sys.path.insert(0, str(scripts_dir))
        from check_document_management import parse_yaml_subset  # noqa: PLC0415

        parsed = parse_yaml_subset(raw_text)
    if not isinstance(parsed, dict):
        raise ValueError("YAML root must be a mapping")
    return parsed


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


def rekor_log_id_from_public_key(public_key: Any) -> str:
    """Compute Sigstore Rekor logID (lowercase hex SHA-256 of SPKI DER)."""
    from cryptography.hazmat.primitives import serialization

    der = public_key.public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return hashlib.sha256(der).hexdigest()


def rekor_set_canonical_payload(
    canonicalized_body_b64: str,
    integrated_time: int,
    log_id_hex: str,
    log_index: int,
) -> bytes:
    """Build RFC 8785 canonical JSON payload signed by Rekor for SET verification."""
    obj = {
        "body": canonicalized_body_b64,
        "integratedTime": int(integrated_time),
        "logID": log_id_hex.lower(),
        "logIndex": int(log_index),
    }
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _load_x509_cert_bytes(raw: bytes) -> Any:
    from cryptography import x509

    if b"-----BEGIN CERTIFICATE-----" in raw:
        return x509.load_pem_x509_certificate(raw)
    return x509.load_der_x509_certificate(raw)


def _load_trusted_root_config(path: Path | None) -> TrustedRootConfig:
    if path is None or not path.is_file():
        return TrustedRootConfig()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("trusted-roots file must be a JSON object")
    signers = data.get("signers")
    if not isinstance(signers, list):
        raise ValueError("trusted-roots file missing 'signers' list")

    req_sigs = data.get("required_v2_signatures", DEFAULT_REQUIRED_V2_SIGNATURES)
    if isinstance(req_sigs, bool) or not isinstance(req_sigs, int) or req_sigs < 1:
        raise ValueError(f"trusted-roots required_v2_signatures must be an integer >= 1, got {req_sigs!r}")

    distinct_roles = data.get("distinct_roles_required", DEFAULT_DISTINCT_ROLES_REQUIRED)
    if not isinstance(distinct_roles, bool):
        raise ValueError(f"trusted-roots distinct_roles_required must be a boolean, got {distinct_roles!r}")

    indexed: dict[str, dict[str, Any]] = {}
    for entry in signers:
        if isinstance(entry, dict) and isinstance(entry.get("key_id"), str):
            norm = dict(entry)
            if not norm.get("public_key_pem") and isinstance(norm.get("public_key_pem_b64"), str):
                norm["public_key_pem"] = base64.b64decode(norm["public_key_pem_b64"]).decode("utf-8")
            indexed[norm["key_id"]] = norm

    fulcio_cas: list[Any] = []
    raw_cas = data.get("fulcio_root_cas") or []
    if not isinstance(raw_cas, list):
        raise ValueError("trusted-roots fulcio_root_cas must be a list")
    for item in raw_cas:
        if isinstance(item, str) and item.strip():
            fulcio_cas.append(_load_x509_cert_bytes(item.encode("utf-8")))
        elif isinstance(item, dict):
            if item.get("status") is not None and item.get("status") != "ACTIVE":
                continue
            pem = item.get("cert_pem") or item.get("pem")
            if not pem and isinstance(item.get("cert_pem_b64"), str):
                pem = base64.b64decode(item["cert_pem_b64"]).decode("utf-8")
            if isinstance(pem, str) and pem.strip():
                fulcio_cas.append(_load_x509_cert_bytes(pem.encode("utf-8")))

    rekor_keys: dict[str, Any] = {}
    raw_rekor = data.get("rekor_public_keys") or []
    if not isinstance(raw_rekor, list):
        raise ValueError("trusted-roots rekor_public_keys must be a list")
    if raw_rekor:
        from cryptography.hazmat.primitives import serialization

        for item in raw_rekor:
            pem_str: str | None = None
            declared_log_id: str | None = None
            if isinstance(item, str) and item.strip():
                pem_str = item
            elif isinstance(item, dict):
                if item.get("status") is not None and item.get("status") != "ACTIVE":
                    continue
                pem_str = item.get("public_key_pem")
                if not pem_str and isinstance(item.get("public_key_pem_b64"), str):
                    pem_str = base64.b64decode(item["public_key_pem_b64"]).decode("utf-8")
                if isinstance(item.get("log_id"), str) and item["log_id"].strip():
                    declared_log_id = item["log_id"].strip().lower()
            if isinstance(pem_str, str) and pem_str.strip():
                pub = serialization.load_pem_public_key(pem_str.encode("utf-8"))
                derived_id = rekor_log_id_from_public_key(pub)
                if declared_log_id and declared_log_id != derived_id:
                    raise ValueError(
                        f"trusted-roots rekor log_id {declared_log_id!r} does not match derived SPKI sha256 {derived_id!r}"
                    )
                rekor_keys[derived_id] = pub

    return TrustedRootConfig(
        signers=indexed,
        required_v2_signatures=req_sigs,
        distinct_roles_required=distinct_roles,
        fulcio_root_cas=fulcio_cas,
        rekor_public_keys=rekor_keys,
    )


def _load_trusted_roots(path: Path | None) -> dict[str, dict[str, Any]]:
    return _load_trusted_root_config(path).signers


def _verify_crypto_sig(public_key: Any, signature: bytes, data: bytes) -> None:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec, ed25519

    if isinstance(public_key, ed25519.Ed25519PublicKey):
        public_key.verify(signature, data)
    elif isinstance(public_key, ec.EllipticCurvePublicKey):
        if isinstance(public_key.curve, ec.SECP256R1):
            public_key.verify(signature, data, ec.ECDSA(hashes.SHA256()))
        elif isinstance(public_key.curve, ec.SECP384R1):
            public_key.verify(signature, data, ec.ECDSA(hashes.SHA384()))
        else:
            raise ValueError(f"unsupported EC curve: {public_key.curve.name}")
    else:
        raise ValueError(f"unsupported public key type: {type(public_key).__name__}")


def _cert_validity_window(cert: Any) -> tuple[dt.datetime, dt.datetime]:
    not_before = getattr(cert, "not_valid_before_utc", None) or cert.not_valid_before.replace(tzinfo=dt.timezone.utc)
    not_after = getattr(cert, "not_valid_after_utc", None) or cert.not_valid_after.replace(tzinfo=dt.timezone.utc)
    return not_before, not_after


def _is_ca_cert(cert: Any) -> bool:
    from cryptography import x509

    try:
        bc = cert.extensions.get_extension_for_class(x509.BasicConstraints).value
        return bool(bc.ca)
    except x509.ExtensionNotFound:
        return False


def _verify_x509_chain(
    leaf_cert: Any,
    intermediates: list[Any],
    trusted_cas: list[Any],
    at_time: dt.datetime | None,
) -> list[str]:
    """Cryptographically verify leaf_cert chains to a trusted Fulcio Root CA."""
    if not trusted_cas:
        return ["Fulcio verification requires at least one trusted Fulcio Root CA in trusted-roots"]
    if _is_ca_cert(leaf_cert):
        return ["Fulcio leaf certificate must not have BasicConstraints CA=true"]
    if leaf_cert.issuer == leaf_cert.subject:
        return ["self-signed Fulcio leaf certificate is rejected"]

    current = leaf_cert
    visited_fps: set[bytes] = set()
    from cryptography.hazmat.primitives import hashes

    for _depth in range(6):
        fp = current.fingerprint(hashes.SHA256())
        if fp in visited_fps:
            return ["Fulcio X.509 certificate chain contains a cycle"]
        visited_fps.add(fp)

        # Check direct issuance by any trusted Fulcio Root CA.
        for ca in trusted_cas:
            if current.issuer != ca.subject:
                continue
            try:
                current.verify_directly_issued_by(ca)
            except Exception:
                continue
            if at_time is not None:
                nb, na = _cert_validity_window(ca)
                if not (nb <= at_time <= na):
                    return [
                        f"Rekor integratedTime {at_time.isoformat()} outside Fulcio Root CA validity "
                        f"[{nb.isoformat()}, {na.isoformat()}]"
                    ]
            return []

        # Otherwise walk through an intermediate CA certificate.
        next_cert = None
        for inter in intermediates:
            if not _is_ca_cert(inter):
                continue
            if current.issuer != inter.subject:
                continue
            try:
                current.verify_directly_issued_by(inter)
            except Exception:
                continue
            if at_time is not None:
                nb, na = _cert_validity_window(inter)
                if not (nb <= at_time <= na):
                    return [
                        f"Rekor integratedTime {at_time.isoformat()} outside Fulcio intermediate CA validity "
                        f"[{nb.isoformat()}, {na.isoformat()}]"
                    ]
            next_cert = inter
            break

        if next_cert is None:
            break
        current = next_cert

    return ["Fulcio X.509 certificate chain is not issued by any trusted Fulcio Root CA"]


def _verify_rekor_tlog_entry(
    entry: dict[str, Any],
    payload_bytes: bytes,
    pae: bytes,
    trusted_rekor_keys: dict[str, Any],
) -> tuple[dt.datetime | None, list[str]]:
    """Cryptographically verify Rekor signedEntryTimestamp (SET) and payload binding."""
    errors: list[str] = []
    ts: dt.datetime | None = None

    integrated = entry.get("integratedTime")
    if isinstance(integrated, bool) or not isinstance(integrated, (int, str)) or not str(integrated).isdigit():
        errors.append("tlogEntries[0].integratedTime must be a unix timestamp")
    else:
        ts = dt.datetime.fromtimestamp(int(integrated), tz=dt.timezone.utc)

    log_index_raw = entry.get("logIndex")
    if isinstance(log_index_raw, bool) or not isinstance(log_index_raw, (int, str)) or not str(log_index_raw).isdigit():
        errors.append("tlogEntries[0].logIndex must be a non-negative integer")
        log_index = -1
    else:
        log_index = int(log_index_raw)

    promise = entry.get("inclusionPromise")
    set_b64 = promise.get("signedEntryTimestamp") if isinstance(promise, dict) else None
    set_sig_bytes: bytes | None = None
    try:
        set_sig_bytes = _strict_b64decode(set_b64, "tlogEntries[0].inclusionPromise.signedEntryTimestamp")
    except ValueError as exc:
        errors.append(str(exc))

    body_b64 = entry.get("canonicalizedBody")
    body_bytes: bytes | None = None
    try:
        body_bytes = _strict_b64decode(body_b64, "tlogEntries[0].canonicalizedBody")
    except ValueError as exc:
        errors.append(str(exc))

    if body_bytes is not None:
        try:
            body_obj = json.loads(body_bytes.decode("utf-8"))
        except Exception as exc:
            errors.append(f"tlogEntries[0].canonicalizedBody is not valid JSON: {exc}")
            body_obj = None
        if not isinstance(body_obj, dict):
            errors.append("tlogEntries[0].canonicalizedBody must decode to a JSON object")
        else:
            spec = body_obj.get("spec")
            expected_payload_sha = raw_sha256(payload_bytes)
            expected_pae_sha = raw_sha256(pae)
            bound = False
            if isinstance(spec, dict):
                candidates = [
                    spec.get("payloadHash"),
                    spec.get("envelopeHash"),
                    (spec.get("content") or {}).get("payloadHash") if isinstance(spec.get("content"), dict) else None,
                    (spec.get("content") or {}).get("envelopeHash") if isinstance(spec.get("content"), dict) else None,
                ]
                for cand in candidates:
                    if isinstance(cand, dict) and cand.get("value") in {expected_payload_sha, expected_pae_sha}:
                        bound = True
                        break
            if not bound:
                errors.append(
                    "tlogEntries[0].canonicalizedBody does not cryptographically bind DSSE payload/PAE sha256"
                )

    log_id_hex: str | None = None
    log_id_obj = entry.get("logId")
    if isinstance(log_id_obj, dict) and isinstance(log_id_obj.get("keyId"), str):
        try:
            log_id_hex = _strict_b64decode(log_id_obj["keyId"], "tlogEntries[0].logId.keyId").hex()
        except ValueError as exc:
            errors.append(str(exc))
    elif isinstance(entry.get("logID"), str) and SHA256_RE.match(entry["logID"].lower()):
        log_id_hex = entry["logID"].lower()
    else:
        errors.append("tlogEntries[0] missing valid logId.keyId or logID")

    if not trusted_rekor_keys:
        errors.append("Rekor SET verification requires at least one trusted Rekor public key in trusted-roots")
        return ts, errors

    if log_id_hex and log_id_hex not in trusted_rekor_keys:
        errors.append(f"Rekor logID {log_id_hex!r} is not in trusted-roots")
        return ts, errors

    if not errors and set_sig_bytes is not None and isinstance(body_b64, str) and ts is not None and log_id_hex:
        rekor_pub = trusted_rekor_keys[log_id_hex]
        set_payload = rekor_set_canonical_payload(body_b64, int(integrated), log_id_hex, log_index)
        try:
            _verify_crypto_sig(rekor_pub, set_sig_bytes, set_payload)
        except Exception as exc:
            errors.append(f"Rekor signedEntryTimestamp cryptographic verification failed: {exc}")

    return ts, errors


def _extract_cert_identity(cert: Any) -> tuple[str | None, list[str]]:
    from cryptography import x509

    issuer_val: str | None = None
    for oid_str in FULCIO_ISSUER_OIDS:
        try:
            ext = cert.extensions.get_extension_for_oid(x509.ObjectIdentifier(oid_str))
            raw = ext.value.value
            if isinstance(raw, bytes):
                # Fulcio v2 wraps UTF8String ASN.1 tag (0x0c, len, bytes); v1 is raw UTF-8.
                if len(raw) >= 2 and raw[0] == 0x0C and raw[1] == len(raw) - 2:
                    issuer_val = raw[2:].decode("utf-8", errors="strict")
                else:
                    issuer_val = raw.decode("utf-8", errors="strict")
                break
        except x509.ExtensionNotFound:
            continue

    subjects: list[str] = []
    try:
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        for uri in san.get_values_for_type(x509.UniformResourceIdentifier):
            subjects.append(uri)
        for email in san.get_values_for_type(x509.RFC822Name):
            subjects.append(email)
    except x509.ExtensionNotFound:
        pass
    return issuer_val, subjects


def _extract_certs_from_material(mat: dict[str, Any]) -> tuple[Any | None, list[Any], list[str]]:
    """Extract (leaf_cert, intermediates, errors) from a Fulcio verificationMaterial object."""
    cert_blobs: list[bytes] = []
    cert_obj = mat.get("certificate")
    chain_obj = mat.get("x509CertificateChain")
    if isinstance(cert_obj, dict) and isinstance(cert_obj.get("rawBytes"), str):
        try:
            cert_blobs.append(_strict_b64decode(cert_obj["rawBytes"], "certificate.rawBytes"))
        except ValueError as exc:
            return None, [], [str(exc)]
    elif isinstance(chain_obj, dict):
        certs = chain_obj.get("certificates")
        if isinstance(certs, list) and certs:
            for idx, item in enumerate(certs):
                if not isinstance(item, dict) or not isinstance(item.get("rawBytes"), str):
                    return None, [], [f"x509CertificateChain.certificates[{idx}].rawBytes invalid"]
                try:
                    cert_blobs.append(_strict_b64decode(item["rawBytes"], f"x509CertificateChain[{idx}].rawBytes"))
                except ValueError as exc:
                    return None, [], [str(exc)]
    elif isinstance(mat.get("certificatePem"), str):
        cert_blobs.append(mat["certificatePem"].encode("utf-8"))

    if not cert_blobs:
        return None, [], ["verificationMaterial missing Fulcio certificate"]

    parsed: list[Any] = []
    for idx, blob in enumerate(cert_blobs):
        try:
            parsed.append(_load_x509_cert_bytes(blob))
        except Exception as exc:
            return None, [], [f"invalid X.509 certificate[{idx}]: {exc}"]
    return parsed[0], parsed[1:], []


def _verify_fulcio_bundle(
    material: dict[str, Any],
    signatures: list[dict[str, Any]],
    payload_bytes: bytes,
    pae: bytes,
    expected_identity: dict[str, Any],
    trusted_config: TrustedRootConfig,
) -> list[str]:
    from cryptography.hazmat.primitives import hashes

    errors: list[str] = []
    if not trusted_config.signers:
        return ["Fulcio verificationMaterial requires non-empty trusted-roots/approval-signers.json"]

    active_signers: list[tuple[str, dict[str, Any]]] = [
        (key_id, entry)
        for key_id, entry in trusted_config.signers.items()
        if isinstance(entry, dict) and entry.get("status") == "ACTIVE"
    ]

    signer_materials: list[dict[str, Any]]
    if isinstance(material.get("signers"), list) and material["signers"]:
        signer_materials = [m for m in material["signers"] if isinstance(m, dict)]
    else:
        signer_materials = [material]

    valid_signer_ids: set[str] = set()
    valid_registry_key_ids: set[str] = set()
    valid_roles: set[str] = set()
    valid_logins: set[str] = set()
    primary_matched = False

    exp_issuer = expected_identity.get("oidc_issuer")
    exp_subject = expected_identity.get("subject_uri")
    exp_login = expected_identity.get("github_login")

    for s_idx, smat in enumerate(signer_materials):
        leaf_cert, intermediates, cert_errs = _extract_certs_from_material(smat)
        if cert_errs or leaf_cert is None:
            errors.extend(f"fulcio_signer[{s_idx}]: {e}" for e in cert_errs)
            continue

        signer_errs: list[str] = []

        # 1. Verify Rekor transparency log entry SET cryptographically & integratedTime within cert validity.
        tlog = smat.get("tlogEntries")
        ts: dt.datetime | None = None
        if not isinstance(tlog, list) or not tlog:
            signer_errs.append("verificationMaterial missing non-empty tlogEntries (Rekor SET)")
        else:
            entry = tlog[0]
            if not isinstance(entry, dict):
                signer_errs.append("tlogEntries[0] must be an object")
            else:
                ts, tlog_errs = _verify_rekor_tlog_entry(
                    entry, payload_bytes, pae, trusted_config.rekor_public_keys
                )
                signer_errs.extend(tlog_errs)
                if ts is not None:
                    not_before, not_after = _cert_validity_window(leaf_cert)
                    if not (not_before <= ts <= not_after):
                        signer_errs.append(
                            f"Rekor integratedTime {ts.isoformat()} outside Fulcio cert validity "
                            f"[{not_before.isoformat()}, {not_after.isoformat()}]"
                        )

        # 2. Verify X.509 certificate chain against trusted Fulcio Root CA(s).
        chain_errs = _verify_x509_chain(leaf_cert, intermediates, trusted_config.fulcio_root_cas, ts)
        signer_errs.extend(chain_errs)

        # 3. Verify OIDC issuer and SAN subjects (anti-CI / anti-spoofing).
        cert_issuer, cert_subjects = _extract_cert_identity(leaf_cert)
        if not cert_issuer or _is_forbidden_identity(cert_issuer):
            signer_errs.append(f"Fulcio OIDC issuer {cert_issuer!r} is missing or forbidden")
        if not cert_subjects:
            signer_errs.append("Fulcio certificate missing SAN subject")
        for subj in cert_subjects:
            if _is_forbidden_identity(subj):
                signer_errs.append(f"Fulcio SAN subject {subj!r} is a forbidden automated/CI identity")

        if len(signer_materials) == 1:
            if cert_issuer != exp_issuer:
                signer_errs.append(
                    f"Fulcio OIDC issuer mismatch: cert={cert_issuer!r} != predicate={exp_issuer!r}"
                )
            if exp_subject not in cert_subjects:
                signer_errs.append(
                    f"Fulcio SAN subject mismatch: {exp_subject!r} not in {cert_subjects!r}"
                )

        # 3b. Match extracted (cert_issuer, cert_subjects) strictly against ACTIVE trusted-roots signers.
        # Never trust unsigned bundle fields such as 'role' or 'github_login'.
        matched_entries: list[tuple[str, dict[str, Any]]] = []
        if cert_issuer and cert_subjects:
            for reg_key_id, reg_entry in active_signers:
                reg_issuer = reg_entry.get("oidc_issuer")
                reg_subject = reg_entry.get("subject_uri")
                if (
                    isinstance(reg_issuer, str)
                    and reg_issuer == cert_issuer
                    and isinstance(reg_subject, str)
                    and reg_subject in cert_subjects
                ):
                    matched_entries.append((reg_key_id, reg_entry))

        matched_key_id: str | None = None
        pinned_role: str | None = None
        pinned_login: str | None = None
        if not matched_entries:
            signer_errs.append(
                f"fulcio_signer[{s_idx}]: Fulcio certificate identity "
                f"(issuer={cert_issuer!r}, subjects={cert_subjects!r}) "
                f"is not an ACTIVE registered signer in trusted-roots"
            )
        elif len(matched_entries) > 1:
            dup_ids = sorted(k for k, _ in matched_entries)
            signer_errs.append(
                f"fulcio_signer[{s_idx}]: ambiguous ACTIVE trusted-roots signer match "
                f"for Fulcio identity ({cert_issuer!r}, {cert_subjects!r}): {dup_ids}"
            )
        else:
            matched_key_id, reg_entry = matched_entries[0]
            reg_login = reg_entry.get("github_login")
            if not isinstance(reg_login, str) or not reg_login.strip() or _is_forbidden_identity(reg_login):
                signer_errs.append(
                    f"trusted signer {matched_key_id!r} has missing or forbidden github_login {reg_login!r}"
                )
            else:
                pinned_login = reg_login.strip()
            reg_role = reg_entry.get("role")
            if trusted_config.distinct_roles_required and (not isinstance(reg_role, str) or not reg_role.strip()):
                signer_errs.append(f"trusted signer {matched_key_id!r} missing required non-empty role")
            elif isinstance(reg_role, str) and reg_role.strip():
                pinned_role = reg_role.strip()

        # 4. Verify DSSE PAE signature against this Fulcio certificate's public key.
        sig_verified = False
        for idx, sig_entry in enumerate(signatures):
            if not isinstance(sig_entry, dict):
                continue
            try:
                sig_bytes = _strict_b64decode(sig_entry.get("sig"), f"signatures[{idx}].sig")
                _verify_crypto_sig(leaf_cert.public_key(), sig_bytes, pae)
                sig_verified = True
                break
            except Exception:
                continue
        if not sig_verified:
            signer_errs.append("DSSE PAE cryptographic signature verification failed against Fulcio certificate")

        if signer_errs:
            errors.extend(signer_errs)
            continue

        cert_fp = leaf_cert.fingerprint(hashes.SHA256()).hex()
        if cert_fp in valid_signer_ids:
            errors.append(f"duplicate Fulcio signer certificate {cert_fp[:16]}...")
            continue
        if matched_key_id in valid_registry_key_ids:
            errors.append(
                f"duplicate Fulcio signature from registered signer {matched_key_id!r} is not counted toward quorum"
            )
            continue
        valid_signer_ids.add(cert_fp)
        if matched_key_id is not None:
            valid_registry_key_ids.add(matched_key_id)
        if pinned_login is not None:
            valid_logins.add(pinned_login)
        if pinned_role is not None:
            valid_roles.add(pinned_role)

        if cert_issuer == exp_issuer and exp_subject in cert_subjects and pinned_login == exp_login:
            primary_matched = True

    if not primary_matched:
        errors.append(
            f"no verified ACTIVE Fulcio signer matches predicate approver_identity "
            f"({exp_issuer!r}, {exp_subject!r}, github_login={exp_login!r})"
        )

    req_sigs = trusted_config.required_v2_signatures
    if len(valid_signer_ids) < req_sigs:
        errors.append(
            f"insufficient valid distinct signatures: got {len(valid_signer_ids)}, required {req_sigs}"
        )
    if trusted_config.distinct_roles_required and len(valid_roles) < req_sigs:
        errors.append(
            f"distinct roles threshold not met: got {len(valid_roles)} distinct role(s) "
            f"({sorted(valid_roles)}), required {req_sigs}"
        )

    return errors


def _verify_kms_bundle(
    material: dict[str, Any],
    signatures: list[dict[str, Any]],
    pae: bytes,
    trusted_config: TrustedRootConfig,
    expected_identity: dict[str, Any],
) -> list[str]:
    from cryptography.hazmat.primitives import serialization

    errors: list[str] = []
    trusted_roots = trusted_config.signers
    if not trusted_roots:
        return ["KMS verificationMaterial requires non-empty trusted-roots/approval-signers.json"]

    key_hint = material.get("publicKey", {}).get("hint") if isinstance(material.get("publicKey"), dict) else None
    valid_key_ids: set[str] = set()
    valid_roles: set[str] = set()
    valid_logins: set[str] = set()

    for idx, sig_entry in enumerate(signatures):
        if not isinstance(sig_entry, dict):
            errors.append(f"signatures[{idx}] must be an object")
            continue
        keyid = sig_entry.get("keyid") or (key_hint if len(signatures) == 1 else None)
        if not isinstance(keyid, str) or keyid not in trusted_roots:
            errors.append(f"signatures[{idx}].keyid {keyid!r} is not in trusted-roots")
            continue
        if keyid in valid_key_ids:
            errors.append(f"duplicate signature from keyid {keyid!r} is not counted toward quorum")
            continue
        signer = trusted_roots[keyid]
        if signer.get("status") != "ACTIVE":
            errors.append(f"trusted signer {keyid!r} status is {signer.get('status')!r}, expected ACTIVE")
            continue
        alg = signer.get("algorithm")
        if alg not in ALLOWED_KMS_ALGORITHMS:
            errors.append(f"trusted signer {keyid!r} algorithm {alg!r} not in {sorted(ALLOWED_KMS_ALGORITHMS)}")
            continue
        signer_issuer = signer.get("oidc_issuer")
        if isinstance(signer_issuer, str) and signer_issuer.strip() and _is_forbidden_identity(signer_issuer):
            errors.append(f"trusted signer {keyid!r} has forbidden oidc_issuer {signer_issuer!r}")
            continue
        pinned_login = signer.get("github_login")
        if not isinstance(pinned_login, str) or not pinned_login.strip() or _is_forbidden_identity(pinned_login):
            errors.append(f"trusted signer {keyid!r} has missing or forbidden identity {pinned_login!r}")
            continue
        role = signer.get("role")
        if trusted_config.distinct_roles_required and (not isinstance(role, str) or not role.strip()):
            errors.append(f"trusted signer {keyid!r} missing required non-empty role")
            continue
        pem = signer.get("public_key_pem")
        if not isinstance(pem, str) or not pem.strip():
            errors.append(f"trusted signer {keyid!r} missing public_key_pem")
            continue
        try:
            pub = serialization.load_pem_public_key(pem.encode("utf-8"))
            sig_bytes = _strict_b64decode(sig_entry.get("sig"), f"signatures[{idx}].sig")
            _verify_crypto_sig(pub, sig_bytes, pae)
        except Exception as exc:
            errors.append(f"DSSE PAE signature verification failed for keyid {keyid!r}: {exc}")
            continue

        valid_key_ids.add(keyid)
        valid_logins.add(pinned_login)
        if isinstance(role, str) and role.strip():
            valid_roles.add(role.strip())

    req_sigs = trusted_config.required_v2_signatures
    if len(valid_key_ids) < req_sigs:
        errors.append(
            f"insufficient valid distinct signatures: got {len(valid_key_ids)}, required {req_sigs}"
        )
    if trusted_config.distinct_roles_required and len(valid_roles) < req_sigs:
        errors.append(
            f"distinct roles threshold not met: got {len(valid_roles)} distinct role(s) "
            f"({sorted(valid_roles)}), required {req_sigs}"
        )
    expected_login = expected_identity.get("github_login")
    if valid_key_ids and expected_login not in valid_logins:
        errors.append(
            f"no verified KMS signer matches predicate github_login={expected_login!r} "
            f"(verified logins={sorted(valid_logins)})"
        )
    return errors


def _validate_v2_record(
    root: Path,
    yaml_path: Path,
    data: dict[str, Any],
    trusted_config: TrustedRootConfig,
) -> tuple[list[str], dict[str, Any] | None]:
    errors: list[str] = []
    rel_yaml = yaml_path.relative_to(root).as_posix()
    record_id = data.get("record_id")
    if not isinstance(record_id, str) or not RECORD_ID_RE.match(record_id):
        return [f"{rel_yaml}: invalid record_id {record_id!r}"], None
    if yaml_path.stem != record_id:
        errors.append(f"{rel_yaml}: record_id {record_id!r} does not match filename stem {yaml_path.stem!r}")

    doc_path_str = data.get("document_path")
    if not isinstance(doc_path_str, str) or not doc_path_str.strip():
        return [f"{rel_yaml}: missing document_path"], None
    doc_rel = doc_path_str.strip().replace("\\", "/")

    # Validate sidecar exists.
    sidecar_path = yaml_path.with_suffix(".sigstore.json")
    if not sidecar_path.is_file():
        errors.append(f"{rel_yaml}: missing required Sigstore DSSE sidecar {sidecar_path.name}")
        return errors, None

    try:
        bundle = json.loads(sidecar_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"{rel_yaml}: invalid JSON in {sidecar_path.name}: {exc}"], None
    if not isinstance(bundle, dict):
        return [f"{rel_yaml}: {sidecar_path.name} root must be a JSON object"], None

    envelope = bundle.get("dsseEnvelope")
    material = bundle.get("verificationMaterial")
    if not isinstance(envelope, dict):
        errors.append(f"{rel_yaml}: {sidecar_path.name} missing dsseEnvelope")
        return errors, None
    if not isinstance(material, dict):
        errors.append(f"{rel_yaml}: {sidecar_path.name} missing verificationMaterial")
        return errors, None

    payload_type = envelope.get("payloadType")
    if payload_type != DSSE_PAYLOAD_TYPE:
        errors.append(f"{rel_yaml}: dsseEnvelope.payloadType must be {DSSE_PAYLOAD_TYPE!r}, got {payload_type!r}")
        return errors, None

    signatures = envelope.get("signatures")
    if not isinstance(signatures, list) or not signatures:
        errors.append(f"{rel_yaml}: dsseEnvelope.signatures must be a non-empty list")
        return errors, None

    try:
        payload_bytes = _strict_b64decode(envelope.get("payload"), "dsseEnvelope.payload")
        statement = json.loads(payload_bytes.decode("utf-8"))
    except Exception as exc:
        return [f"{rel_yaml}: invalid DSSE payload: {exc}"], None

    if not isinstance(statement, dict):
        return [f"{rel_yaml}: in-toto statement must be a JSON object"], None
    if statement.get("_type") != INTOTO_STATEMENT_TYPE:
        errors.append(f"{rel_yaml}: statement._type must be {INTOTO_STATEMENT_TYPE!r}")
    if statement.get("predicateType") != APR_V2_PREDICATE_TYPE:
        errors.append(f"{rel_yaml}: statement.predicateType must be {APR_V2_PREDICATE_TYPE!r}")

    predicate = statement.get("predicate")
    if not isinstance(predicate, dict):
        errors.append(f"{rel_yaml}: statement.predicate must be an object")
        return errors, None

    # Validate predicate <-> YAML binding.
    if predicate.get("record_id") != record_id:
        errors.append(f"{rel_yaml}: predicate.record_id mismatch")
    if predicate.get("document_path") != doc_rel:
        errors.append(f"{rel_yaml}: predicate.document_path mismatch")
    decision = data.get("decision")
    if decision not in ALLOWED_DECISIONS or predicate.get("decision") != decision:
        errors.append(f"{rel_yaml}: invalid or mismatched decision {decision!r}")

    change_type = data.get("change_type")
    if change_type not in ALLOWED_CHANGE_TYPES or predicate.get("change_type") != change_type:
        errors.append(f"{rel_yaml}: invalid or mismatched change_type {change_type!r}")

    supersedes = data.get("supersedes")
    if predicate.get("supersedes") != supersedes:
        errors.append(f"{rel_yaml}: predicate.supersedes mismatch with YAML")
    if change_type == "INITIAL" and supersedes:
        errors.append(f"{rel_yaml}: INITIAL record must not carry supersedes")
    if change_type in {"AMEND", "REVOKE"} and (not isinstance(supersedes, str) or not RECORD_ID_RE.match(supersedes)):
        errors.append(f"{rel_yaml}: {change_type} requires valid supersedes APR-YYYY-NNNN")

    # Validate approver_identity (anti-spoofing / anti-CI-signing).
    identity = predicate.get("approver_identity")
    if not isinstance(identity, dict):
        errors.append(f"{rel_yaml}: predicate.approver_identity must be an object")
        return errors, None
    for req_key in ("oidc_issuer", "subject_uri", "github_login"):
        val = identity.get(req_key)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"{rel_yaml}: predicate.approver_identity.{req_key} is missing or empty")
        elif _is_forbidden_identity(val):
            errors.append(f"{rel_yaml}: predicate.approver_identity.{req_key}={val!r} is forbidden")

    yaml_approver = data.get("approver")
    if not isinstance(yaml_approver, str) or yaml_approver.strip() != identity.get("github_login"):
        errors.append(f"{rel_yaml}: YAML approver {yaml_approver!r} must match predicate github_login")
    elif _is_forbidden_identity(yaml_approver):
        errors.append(f"{rel_yaml}: YAML approver {yaml_approver!r} is forbidden")

    # Verify target document exists and matches full-file sha256 + canonical body sha256 + gitBlob.
    # Note: NEVER skip Draft or Under-Review documents!
    target_doc = root / doc_rel
    if not target_doc.is_file():
        errors.append(f"{rel_yaml}: target document does not exist: {doc_rel}")
    else:
        doc_raw = target_doc.read_bytes()
        try:
            doc_text = doc_raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"{rel_yaml}: target document {doc_rel} is not valid UTF-8: {exc}")
            doc_text = ""
        expected_raw_sha = raw_sha256(doc_raw)
        expected_body_sha = canonical_body_sha256(doc_text) if doc_text else ""
        expected_git_blob = git_blob_sha1(doc_raw)

        subjects = statement.get("subject")
        if not isinstance(subjects, list) or not subjects:
            errors.append(f"{rel_yaml}: statement.subject must be a non-empty list")
        else:
            doc_subj = next(
                (s for s in subjects if isinstance(s, dict) and s.get("name") == doc_rel),
                None,
            )
            if doc_subj is None:
                errors.append(f"{rel_yaml}: statement.subject missing entry for {doc_rel!r}")
            else:
                digests = doc_subj.get("digest")
                if not isinstance(digests, dict):
                    errors.append(f"{rel_yaml}: subject.digest must be an object")
                else:
                    if digests.get("sha256") != expected_raw_sha:
                        errors.append(
                            f"{rel_yaml}: full-file sha256 mismatch for {doc_rel} "
                            f"(frontmatter or body tampered)"
                        )
                    if digests.get("aimba_canonical_body_sha256") != expected_body_sha:
                        errors.append(f"{rel_yaml}: aimba_canonical_body_sha256 mismatch for {doc_rel}")
                    if digests.get("gitBlob") != expected_git_blob:
                        errors.append(f"{rel_yaml}: gitBlob sha1 mismatch for {doc_rel}")

            # Optional APR YAML raw-bytes subject binding (enforced if present).
            apr_subj = next(
                (s for s in subjects if isinstance(s, dict) and s.get("name") == rel_yaml),
                None,
            )
            if apr_subj is not None:
                apr_digests = apr_subj.get("digest") or {}
                if apr_digests.get("sha256") != raw_sha256(yaml_path.read_bytes()):
                    errors.append(f"{rel_yaml}: APR YAML raw sha256 mismatch")

    # Verify cryptographic signatures over DSSE PAE.
    pae = dsse_pae(payload_type, payload_bytes)
    if any(k in material for k in ("certificate", "x509CertificateChain", "certificatePem", "signers")):
        crypto_errors = _verify_fulcio_bundle(
            material, signatures, payload_bytes, pae, identity, trusted_config
        )
    elif "publicKey" in material:
        crypto_errors = _verify_kms_bundle(material, signatures, pae, trusted_config, identity)
    else:
        crypto_errors = ["verificationMaterial must contain Fulcio certificate or KMS publicKey"]
    errors.extend(f"{rel_yaml}: {err}" for err in crypto_errors)

    meta = {
        "record_id": record_id,
        "document_path": doc_rel,
        "change_type": change_type,
        "supersedes": supersedes,
        "path": rel_yaml,
    }
    return errors, meta


def _check_history_immutability(root: Path, base_ref: str) -> list[str]:
    """Fail closed if any existing APR YAML or sigstore sidecar was modified/deleted."""
    res = subprocess.run(
        ["git", "-C", str(root), "diff", "--name-status", base_ref, "--", RECORDS_DIR],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return [f"git diff against {base_ref!r} failed: {res.stderr.strip()}"]
    errors: list[str] = []
    for line in res.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        status = parts[0]
        rel = parts[1] if len(parts) > 1 else ""
        if not (rel.endswith(".yaml") or rel.endswith(".sigstore.json")):
            continue
        name = Path(rel).name
        if not name.startswith("APR-"):
            continue
        if not status.startswith("A"):
            errors.append(f"in-place mutation ({status}) of historical approval record {rel} is forbidden")
    return errors


def validate_repository(
    root: Path,
    mode: str = "ratchet",
    trusted_roots_path: Path | None = None,
    base_ref: str | None = None,
) -> ValidationReport:
    report = ValidationReport(mode=mode)
    records_dir = root / RECORDS_DIR
    if not records_dir.is_dir():
        report.errors.append(
            f"{RECORDS_DIR} directory not found (fail-closed: approval records directory is required)"
        )
        return report

    if base_ref:
        report.errors.extend(_check_history_immutability(root, base_ref))

    roots_file = trusted_roots_path if trusted_roots_path is not None else (root / DEFAULT_TRUSTED_ROOTS)
    try:
        trusted_config = _load_trusted_root_config(roots_file)
    except Exception as exc:
        report.errors.append(f"failed to load trusted-roots: {exc}")
        return report

    yaml_files = sorted(records_dir.glob("APR-*.yaml"))
    sidecar_files = sorted(records_dir.glob("APR-*.sigstore.json"))
    yaml_stems = {p.stem for p in yaml_files}
    for sidecar in sidecar_files:
        stem = sidecar.name[: -len(".sigstore.json")]
        if stem not in yaml_stems:
            report.errors.append(f"{sidecar.relative_to(root).as_posix()}: orphan sigstore sidecar without YAML")

    v2_records_by_id: dict[str, dict[str, Any]] = {}
    all_records_by_id: dict[str, dict[str, Any]] = {}
    v2_initials_by_doc: dict[str, list[str]] = {}
    seen_record_ids: dict[str, str] = {}

    for yaml_path in yaml_files:
        report.total_records += 1
        rel = yaml_path.relative_to(root).as_posix()
        try:
            data = _load_yaml_file(yaml_path)
        except Exception as exc:
            report.errors.append(f"{rel}: failed to parse YAML: {exc}")
            continue

        record_id = str(data.get("record_id", "")).strip()
        schema_version = data.get("schema_version")
        doc_path = str(data.get("document_path", "")).strip().replace("\\", "/")

        id_error = False
        if not record_id:
            report.errors.append(f"{rel}: missing or empty record_id")
            id_error = True
        else:
            if yaml_path.stem != record_id:
                report.errors.append(
                    f"{rel}: filename stem {yaml_path.stem!r} does not match record_id {record_id!r}"
                )
                id_error = True
            if record_id in seen_record_ids:
                report.errors.append(
                    f"{rel}: duplicate record_id {record_id!r} (already declared in {seen_record_ids[record_id]})"
                )
                id_error = True
            else:
                seen_record_ids[record_id] = rel

        if id_error:
            continue

        all_records_by_id[record_id] = {"document_path": doc_path, "schema_version": schema_version}

        if str(schema_version) == "1":
            if mode == "ratchet" and _is_grandfathered_id(record_id):
                report.grandfathered_v1.append(record_id)
                continue
            report.errors.append(
                f"{rel}: schema_version 1 record ({record_id}) is unsigned and not eligible for grandfathering in {mode} mode"
            )
            continue

        if str(schema_version) != "2":
            report.errors.append(f"{rel}: unsupported schema_version {schema_version!r} (expected 2)")
            continue

        errs, meta = _validate_v2_record(root, yaml_path, data, trusted_config)
        if errs:
            report.errors.extend(errs)
        else:
            report.v2_verified += 1
        if meta:
            v2_records_by_id[meta["record_id"]] = meta
            if meta["change_type"] == "INITIAL":
                v2_initials_by_doc.setdefault(meta["document_path"], []).append(meta["record_id"])

    # Enforce DAG uniqueness & supersedes integrity across v2 records.
    for doc_path, ids in v2_initials_by_doc.items():
        if len(ids) > 1:
            report.errors.append(
                f"duplicate INITIAL v2 approval records for {doc_path}: {', '.join(sorted(ids))}"
            )

    for rec_id, meta in v2_records_by_id.items():
        sup = meta.get("supersedes")
        if not sup:
            continue
        if sup == rec_id:
            report.errors.append(f"{meta['path']}: record cannot supersede itself ({rec_id})")
            continue
        parent = all_records_by_id.get(sup)
        if parent is None:
            report.errors.append(f"{meta['path']}: supersedes target {sup!r} does not exist")
        elif parent["document_path"] != meta["document_path"]:
            report.errors.append(
                f"{meta['path']}: supersedes target {sup!r} belongs to {parent['document_path']!r}, "
                f"not {meta['document_path']!r}"
            )
        # Cycle check within v2 chain.
        visited = {rec_id}
        cursor = sup
        while cursor in v2_records_by_id:
            if cursor in visited:
                report.errors.append(f"{meta['path']}: supersedes cycle detected involving {cursor}")
                break
            visited.add(cursor)
            cursor = v2_records_by_id[cursor].get("supersedes")

    return report


# ---------------------------------------------------------------------------
# Built-in G1 self-test suite (--self-test)
# ---------------------------------------------------------------------------

def _sign_pae(private_key: Any, pae: bytes) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec, ed25519

    if isinstance(private_key, ed25519.Ed25519PrivateKey):
        return private_key.sign(pae)
    if isinstance(private_key, ec.EllipticCurvePrivateKey):
        if isinstance(private_key.curve, ec.SECP256R1):
            return private_key.sign(pae, ec.ECDSA(hashes.SHA256()))
        if isinstance(private_key.curve, ec.SECP384R1):
            return private_key.sign(pae, ec.ECDSA(hashes.SHA384()))
    raise ValueError(f"unsupported private key type: {type(private_key).__name__}")


def _build_signed_v2_fixture(
    root: Path,
    private_key: Any,
    key_id: str,
    record_id: str,
    doc_rel: str,
    doc_content: str,
    approver_login: str = "oahcom",
    change_type: str = "INITIAL",
    supersedes: str | None = None,
    write_sidecar: bool = True,
    extra_signers: list[tuple[Any, str]] | None = None,
) -> tuple[Path, Path]:
    doc_path = root / doc_rel
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(doc_content, encoding="utf-8", newline="\n")
    doc_bytes = doc_path.read_bytes()

    records_dir = root / RECORDS_DIR
    records_dir.mkdir(parents=True, exist_ok=True)
    yaml_path = records_dir / f"{record_id}.yaml"
    lines = [
        "schema_version: 2",
        f'record_id: "{record_id}"',
        f'document_path: "{doc_rel}"',
        'decision: "APPROVED"',
        f'approver: "{approver_login}"',
        f'change_type: "{change_type}"',
    ]
    if supersedes:
        lines.append(f'supersedes: "{supersedes}"')
    yaml_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    statement = {
        "_type": INTOTO_STATEMENT_TYPE,
        "subject": [
            {
                "name": doc_rel,
                "digest": {
                    "sha256": raw_sha256(doc_bytes),
                    "aimba_canonical_body_sha256": canonical_body_sha256(doc_content),
                    "gitBlob": git_blob_sha1(doc_bytes),
                },
            },
            {
                "name": yaml_path.relative_to(root).as_posix(),
                "digest": {"sha256": raw_sha256(yaml_path.read_bytes())},
            },
        ],
        "predicateType": APR_V2_PREDICATE_TYPE,
        "predicate": {
            "record_id": record_id,
            "document_path": doc_rel,
            "decision": "APPROVED",
            "change_type": change_type,
            "supersedes": supersedes,
            "approver_identity": {
                "oidc_issuer": "https://github.com/login/oauth",
                "subject_uri": f"https://github.com/{approver_login}",
                "github_login": approver_login,
            },
        },
    }
    payload_bytes = json.dumps(statement, sort_keys=True, separators=(",", ":")).encode("utf-8")
    pae = dsse_pae(DSSE_PAYLOAD_TYPE, payload_bytes)
    all_signers: list[tuple[Any, str]] = [(private_key, key_id)]
    if extra_signers:
        all_signers.extend(extra_signers)
    sig_entries = [
        {"keyid": kid, "sig": base64.b64encode(_sign_pae(pk, pae)).decode("ascii")}
        for pk, kid in all_signers
    ]
    bundle = {
        "mediaType": "application/vnd.dev.sigstore.bundle+json;version=0.3",
        "verificationMaterial": {"publicKey": {"hint": key_id}},
        "dsseEnvelope": {
            "payloadType": DSSE_PAYLOAD_TYPE,
            "payload": base64.b64encode(payload_bytes).decode("ascii"),
            "signatures": sig_entries,
        },
    }
    sidecar_path = yaml_path.with_suffix(".sigstore.json")
    if write_sidecar:
        sidecar_path.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    return yaml_path, sidecar_path


def self_test() -> int:
    """Run G1 self-test vectors covering all Issue #3334 §7.1 assertions (2-of-N distinct roles)."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519

    priv_owner = ed25519.Ed25519PrivateKey.generate()
    pub_owner_pem = priv_owner.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    priv_gov = ed25519.Ed25519PrivateKey.generate()
    pub_gov_pem = priv_gov.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    priv_owner_dup = ed25519.Ed25519PrivateKey.generate()
    pub_owner_dup_pem = priv_owner_dup.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    roots_payload = {
        "required_v2_signatures": 2,
        "distinct_roles_required": True,
        "signers": [
            {
                "key_id": "kms-owner-1",
                "role": "Owner-I",
                "github_login": "oahcom",
                "algorithm": "Ed25519",
                "status": "ACTIVE",
                "public_key_pem": pub_owner_pem,
            },
            {
                "key_id": "kms-arch-gov-1",
                "role": "Architecture-Governance",
                "github_login": "arch-reviewer",
                "algorithm": "Ed25519",
                "status": "ACTIVE",
                "public_key_pem": pub_gov_pem,
            },
            {
                "key_id": "kms-owner-2",
                "role": "Owner-I",
                "github_login": "oahcom-backup",
                "algorithm": "Ed25519",
                "status": "ACTIVE",
                "public_key_pem": pub_owner_dup_pem,
            },
        ],
    }
    doc_v1 = "---\ndocument_metadata:\n  decision_status: Approved\n---\n\nCanonical body.\n"
    draft_doc = "---\ndocument_metadata:\n  decision_status: Draft\n---\n\nDraft body.\n"

    def _run_case(name: str, expect_ok: bool, setup_fn: Any) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots_path = root / DEFAULT_TRUSTED_ROOTS
            roots_path.parent.mkdir(parents=True, exist_ok=True)
            roots_path.write_text(json.dumps(roots_payload), encoding="utf-8")
            setup_fn(root)
            rep = validate_repository(root, mode="strict", trusted_roots_path=roots_path)
            if rep.ok != expect_ok:
                raise SystemExit(
                    f"SELF-TEST FAILED [{name}]: expected ok={expect_ok}, got ok={rep.ok}, errors={rep.errors}"
                )
            print(f"G1 self-test PASS: {name} -> {'ACCEPT' if rep.ok else 'REJECT'}")

    _run_case(
        "valid v2 2-of-N distinct-role signed record",
        True,
        lambda r: _build_signed_v2_fixture(
            r,
            priv_owner,
            "kms-owner-1",
            "APR-2026-0048",
            "09-security-governance/demo.md",
            doc_v1,
            extra_signers=[(priv_gov, "kms-arch-gov-1")],
        ),
    )

    _run_case(
        "single signature rejected under 2-of-N quorum",
        False,
        lambda r: _build_signed_v2_fixture(
            r, priv_owner, "kms-owner-1", "APR-2026-0048", "09-security-governance/demo.md", doc_v1
        ),
    )

    _run_case(
        "two same-role signatures rejected under distinct_roles_required",
        False,
        lambda r: _build_signed_v2_fixture(
            r,
            priv_owner,
            "kms-owner-1",
            "APR-2026-0048",
            "09-security-governance/demo.md",
            doc_v1,
            extra_signers=[(priv_owner_dup, "kms-owner-2")],
        ),
    )

    def _tamper_frontmatter(r: Path) -> None:
        _build_signed_v2_fixture(
            r,
            priv_owner,
            "kms-owner-1",
            "APR-2026-0048",
            "09-security-governance/demo.md",
            doc_v1,
            extra_signers=[(priv_gov, "kms-arch-gov-1")],
        )
        p = r / "09-security-governance/demo.md"
        p.write_text(doc_v1.replace("Approved", "ApproveX"), encoding="utf-8")

    _run_case("frontmatter 1-char tamper rejected", False, _tamper_frontmatter)

    _run_case(
        "missing sigstore sidecar rejected",
        False,
        lambda r: _build_signed_v2_fixture(
            r,
            priv_owner,
            "kms-owner-1",
            "APR-2026-0048",
            "09-security-governance/demo.md",
            doc_v1,
            write_sidecar=False,
        ),
    )

    _run_case(
        "forged approver with untrusted key rejected",
        False,
        lambda r: _build_signed_v2_fixture(
            r,
            ed25519.Ed25519PrivateKey.generate(),
            "kms-forged",
            "APR-2026-0048",
            "09-security-governance/demo.md",
            doc_v1,
            extra_signers=[(priv_gov, "kms-arch-gov-1")],
        ),
    )

    def _dup_initial(r: Path) -> None:
        _build_signed_v2_fixture(
            r,
            priv_owner,
            "kms-owner-1",
            "APR-2026-0048",
            "09-security-governance/demo.md",
            doc_v1,
            extra_signers=[(priv_gov, "kms-arch-gov-1")],
        )
        _build_signed_v2_fixture(
            r,
            priv_owner,
            "kms-owner-1",
            "APR-2026-0049",
            "09-security-governance/demo.md",
            doc_v1,
            extra_signers=[(priv_gov, "kms-arch-gov-1")],
        )

    _run_case("duplicate INITIAL rejected", False, _dup_initial)

    def _tampered_draft(r: Path) -> None:
        _build_signed_v2_fixture(
            r,
            priv_owner,
            "kms-owner-1",
            "APR-2026-0048",
            "09-security-governance/draft.md",
            draft_doc,
            extra_signers=[(priv_gov, "kms-arch-gov-1")],
        )
        (r / "09-security-governance/draft.md").write_text(draft_doc + "tampered\n", encoding="utf-8")

    _run_case("corrupted Draft document APR not skipped", False, _tampered_draft)

    print("ALL G1 SELF-TESTS PASSED (8/8)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="APR-2026 v2 DSSE / Sigstore anti-tamper gate (SEC12-06)")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--mode", choices=("ratchet", "strict"), default="ratchet")
    parser.add_argument("--strict", action="store_true", help="Alias for --mode strict")
    parser.add_argument("--trusted-roots", type=Path, default=None)
    parser.add_argument("--base-ref", type=str, default=None, help="Git ref to enforce zero in-place APR mutation")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()

    mode = "strict" if args.strict else args.mode
    report = validate_repository(
        root=args.root.resolve(),
        mode=mode,
        trusted_roots_path=args.trusted_roots,
        base_ref=args.base_ref,
    )

    if args.json:
        print(
            json.dumps(
                {
                    "ok": report.ok,
                    "mode": report.mode,
                    "total_records": report.total_records,
                    "v2_verified": report.v2_verified,
                    "grandfathered_v1_count": len(report.grandfathered_v1),
                    "grandfathered_v1": report.grandfathered_v1,
                    "errors": report.errors,
                    "warnings": report.warnings,
                },
                indent=2,
            )
        )
    else:
        for warn in report.warnings:
            print(f"WARN\t{warn}")
        for err in report.errors:
            print(f"FAIL\t{err}")
        status = "PASS" if report.ok else "FAIL"
        print(
            f"{status}\tmode={report.mode} total={report.total_records} "
            f"v2_verified={report.v2_verified} grandfathered_v1={len(report.grandfathered_v1)} "
            f"errors={len(report.errors)}"
        )

    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
