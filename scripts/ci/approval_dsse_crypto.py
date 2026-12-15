"""Cryptographic & trust-root primitives for APR-2026 v2 DSSE gate (SEC12-06).

Split from ``scripts/ci/check_approval_dsse.py`` to keep all CI modules under
the 1000-line maintainability threshold while preserving full compatibility.
"""

from __future__ import annotations

import base64
import datetime as dt
import hashlib
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore[import-untyped]
except Exception:  # pragma: no cover - fail closed when PyYAML is absent
    yaml = None  # type: ignore[assignment]


if yaml is not None:
    class DuplicateKeySafeLoader(yaml.SafeLoader):
        """Safe YAML loader that rejects aliases, non-string keys, and duplicate keys."""

        def compose_node(self, parent, index):
            if self.check_event(yaml.AliasEvent):
                event = self.get_event()
                raise yaml.composer.ComposerError(
                    None,
                    None,
                    f"YAML aliases are forbidden (found alias {event.anchor!r})",
                    event.start_mark,
                )
            return super().compose_node(parent, index)

        def construct_mapping(self, node, deep=False):
            if not isinstance(node, yaml.MappingNode):
                raise yaml.constructor.ConstructorError(
                    None, None, "expected a mapping node", node.start_mark
                )
            mapping = {}
            for key_node, value_node in node.value:
                if key_node.tag == "tag:yaml.org,2002:merge":
                    raise yaml.constructor.ConstructorError(
                        "while constructing a mapping",
                        node.start_mark,
                        "YAML merge key '<<' is forbidden",
                        key_node.start_mark,
                    )
                key = self.construct_object(key_node, deep=deep)
                if not isinstance(key, str):
                    raise yaml.constructor.ConstructorError(
                        "while constructing a mapping",
                        node.start_mark,
                        f"YAML mapping keys must be strings, got {type(key).__name__} ({key!r})",
                        key_node.start_mark,
                    )
                if key in mapping:
                    raise yaml.constructor.ConstructorError(
                        "while constructing a mapping",
                        node.start_mark,
                        f"found duplicate key {key!r}",
                        key_node.start_mark,
                    )
                mapping[key] = self.construct_object(value_node, deep=deep)
            return mapping
else:  # pragma: no cover - PyYAML is a required validation dependency
    DuplicateKeySafeLoader = None  # type: ignore[assignment,misc]


def strict_yaml_load(raw_text: str) -> Any:
    """Parse YAML safely and reject duplicate keys at top-level and nested levels."""
    if yaml is None or DuplicateKeySafeLoader is None:
        raise RuntimeError("PyYAML is required for duplicate-key-safe YAML validation")
    return yaml.load(raw_text, Loader=DuplicateKeySafeLoader)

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
    normalized = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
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
    return year == LEGACY_V1_MAX_YEAR and 1 <= seq <= LEGACY_V1_MAX_SEQ


def _load_yaml_file(path: Path) -> dict[str, Any]:
    raw_text = path.read_text(encoding="utf-8")
    parsed = strict_yaml_load(raw_text)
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



def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """object_pairs_hook that rejects duplicate keys at every nesting level."""
    obj: dict[str, Any] = {}
    for key, val in pairs:
        if key in obj:
            raise ValueError(f"Duplicate JSON key {key!r} is forbidden")
        obj[key] = val
    return obj


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON constant {token!r} is forbidden")


def strict_json_loads(raw: str | bytes, *, context: str = "JSON") -> Any:
    """Parse JSON fail-closed, rejecting duplicate keys recursively and NaN/Infinity."""
    if isinstance(raw, (bytes, bytearray)):
        raw = bytes(raw).decode("utf-8", errors="strict")
    try:
        return json.loads(
            raw,
            object_pairs_hook=_reject_duplicate_json_keys,
            parse_constant=_reject_json_constant,
        )
    except ValueError as exc:
        raise ValueError(f"{context}: {exc}") from exc


def _load_trusted_root_config(path: Path | None) -> TrustedRootConfig:
    if path is None:
        raise FileNotFoundError(
            f"trusted-roots path is required (expected {DEFAULT_TRUSTED_ROOTS})"
        )
    if not path.is_file():
        raise FileNotFoundError(f"trusted-roots file not found: {path}")
    data = strict_json_loads(path.read_text(encoding="utf-8"), context=f"trusted-roots {path.name}")
    if not isinstance(data, dict):
        raise ValueError("trusted-roots file must be a JSON object")
    signers = data.get("signers")
    if not isinstance(signers, list) or not signers:
        raise ValueError("trusted-roots 'signers' must be a non-empty list")

    req_sigs = data.get("required_v2_signatures", DEFAULT_REQUIRED_V2_SIGNATURES)
    if isinstance(req_sigs, bool) or not isinstance(req_sigs, int) or req_sigs < 1:
        raise ValueError(f"trusted-roots required_v2_signatures must be an integer >= 1, got {req_sigs!r}")

    distinct_roles = data.get("distinct_roles_required", DEFAULT_DISTINCT_ROLES_REQUIRED)
    if not isinstance(distinct_roles, bool):
        raise ValueError(f"trusted-roots distinct_roles_required must be a boolean, got {distinct_roles!r}")

    indexed: dict[str, dict[str, Any]] = {}
    for idx, entry in enumerate(signers):
        if not isinstance(entry, dict):
            raise ValueError(f"trusted-roots signers[{idx}] must be a JSON object")
        raw_key_id = entry.get("key_id")
        if not isinstance(raw_key_id, str) or not raw_key_id.strip():
            raise ValueError(f"trusted-roots signers[{idx}] missing non-empty string 'key_id'")
        key_id = raw_key_id.strip()
        if key_id in indexed:
            raise ValueError(f"trusted-roots contains duplicate key_id {key_id!r}")
        norm = dict(entry)
        norm["key_id"] = key_id
        if not norm.get("public_key_pem") and isinstance(norm.get("public_key_pem_b64"), str):
            norm["public_key_pem"] = base64.b64decode(norm["public_key_pem_b64"]).decode("utf-8")
        indexed[key_id] = norm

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


def _verify_crypto_sig(
    public_key: Any,
    signature: bytes,
    data: bytes,
    *,
    expected_algorithm: str | None = None,
) -> None:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec, ed25519

    if expected_algorithm is not None:
        if expected_algorithm == "Ed25519":
            if not isinstance(public_key, ed25519.Ed25519PublicKey):
                raise ValueError(
                    f"public key type {type(public_key).__name__} does not match declared algorithm Ed25519"
                )
        elif expected_algorithm == "ECDSA-P256-SHA256":
            if not (isinstance(public_key, ec.EllipticCurvePublicKey) and isinstance(public_key.curve, ec.SECP256R1)):
                raise ValueError(
                    f"public key type {type(public_key).__name__} does not match declared algorithm ECDSA-P256-SHA256"
                )
        else:
            raise ValueError(f"unsupported declared algorithm: {expected_algorithm}")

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
            body_obj = strict_json_loads(body_bytes, context="tlogEntries[0].canonicalizedBody")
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
    exp_issuer = expected_identity.get("oidc_issuer")
    exp_subject = expected_identity.get("subject_uri")
    exp_login = expected_identity.get("github_login")
    valid_key_ids: set[str] = set()
    valid_roles: set[str] = set()
    primary_matched = False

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
        if not isinstance(signer_issuer, str) or not signer_issuer.strip() or _is_forbidden_identity(signer_issuer):
            errors.append(f"trusted signer {keyid!r} has missing or forbidden oidc_issuer {signer_issuer!r}")
            continue
        signer_subject = signer.get("subject_uri")
        if not isinstance(signer_subject, str) or not signer_subject.strip() or _is_forbidden_identity(signer_subject):
            errors.append(f"trusted signer {keyid!r} has missing or forbidden subject_uri {signer_subject!r}")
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
            _verify_crypto_sig(pub, sig_bytes, pae, expected_algorithm=alg)
        except Exception as exc:
            errors.append(f"DSSE PAE signature verification failed for keyid {keyid!r}: {exc}")
            continue

        valid_key_ids.add(keyid)
        if isinstance(role, str) and role.strip():
            valid_roles.add(role.strip())
        if (
            signer_issuer.strip() == exp_issuer
            and signer_subject.strip() == exp_subject
            and pinned_login.strip() == exp_login
        ):
            primary_matched = True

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
    if not primary_matched:
        errors.append(
            f"no verified ACTIVE KMS signer matches predicate approver_identity "
            f"({exp_issuer!r}, {exp_subject!r}, github_login={exp_login!r})"
        )
    return errors
