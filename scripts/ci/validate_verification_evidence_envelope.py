#!/usr/bin/env python3
"""Fail-closed validator for Layer-12 verification-evidence-envelope.schema.yaml.

Enforces Draft 2020-12 JSON Schema validation, six normative cross-field
invariants (CFI-01..CFI-06), and real DSSE-v1 + RFC 8785 JCS + Ed25519
cryptographic verification (DSSE-01..DSSE-03):
  - CFI-01: Every statement.subject[*].digest.gitCommit == layer12_evidence.subject_commit_sha
  - CFI-02: acceptance_envelope.subject_commit_sha == layer12_evidence.subject_commit_sha
  - CFI-03: case_counts.executed == passed + failed and total == executed + skipped
  - CFI-04: case_counts.executed == execution_metrics.executed_test_count and
            case_counts.skipped == execution_metrics.skipped_test_count
  - CFI-05: When axis_2_execution_integrity == PASS, passed == executed == total >= 1
  - CFI-06: buildDefinition.externalParameters.git_commit_sha == layer12_evidence.subject_commit_sha
  - DSSE-01: dsse_envelope.payload strictly Base64/Base64url-decodes to exact
             RFC 8785 JCS canonical UTF-8 bytes of statement
  - DSSE-02: Every dsse_envelope.signatures[*].sig strictly Base64/Base64url-decodes
             to an exact 64-byte raw Ed25519 signature
  - DSSE-03: In full cryptographic mode (default), at least one signature with a
             trusted keyid verifies over DSSEv1 PAE(payloadType, decoded_payload)
             using Ed25519, and no trusted keyid carries a failing/tampered signature.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import json
import math
import re
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator, FormatChecker

try:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey,
        Ed25519PublicKey,
    )
except ImportError:  # pragma: no cover - fail closed when cryptography unavailable
    InvalidSignature = Exception  # type: ignore[assignment,misc]
    serialization = None  # type: ignore[assignment]
    Ed25519PrivateKey = None  # type: ignore[assignment,misc]
    Ed25519PublicKey = None  # type: ignore[assignment,misc]

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SCHEMA_PATH = REPO_ROOT / "00-governance" / "schemas" / "verification-evidence-envelope.schema.yaml"
_STD_B64_RE = re.compile(r"^[A-Za-z0-9+/]+={0,2}$")
_URL_B64_RE = re.compile(r"^[A-Za-z0-9_-]+={0,2}$")
_HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
_ZERO_SHA40 = "0" * 40
_HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")
ED25519_SIG_LEN = 64
ED25519_PUB_LEN = 32
JCS_MAX_SAFE_INT = (1 << 53) - 1


class _StrictUniqueKeySafeLoader(yaml.SafeLoader):
    """YAML SafeLoader that rejects duplicate or unhashable mapping keys."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        mapping: dict[Any, Any] = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            try:
                is_dup = key in mapping
            except TypeError as exc:
                raise yaml.constructor.ConstructorError(
                    "while constructing a mapping",
                    node.start_mark,
                    f"unhashable mapping key {key!r}",
                    key_node.start_mark,
                ) from exc
            if is_dup:
                raise yaml.constructor.ConstructorError(
                    "while constructing a mapping",
                    node.start_mark,
                    f"duplicate key {key!r} is forbidden",
                    key_node.start_mark,
                )
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key!r} is forbidden")
        obj[key] = value
    return obj


def parse_envelope_str(raw: str) -> dict[str, Any]:
    data = yaml.load(raw, Loader=_StrictUniqueKeySafeLoader)
    if not isinstance(data, dict):
        raise ValueError("envelope root must be a mapping")
    return data


def load_envelope_file(envelope_path: Path) -> dict[str, Any]:
    return parse_envelope_str(envelope_path.read_text(encoding="utf-8"))


def load_schema(schema_path: Path = DEFAULT_SCHEMA_PATH) -> dict[str, Any]:
    with schema_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Schema at {schema_path} must be a YAML mapping")
    Draft202012Validator.check_schema(data)
    return data


def _jcs_encode_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def _jcs_encode_number(value: int | float) -> str:
    if isinstance(value, bool):
        raise TypeError("bool must be handled before numeric JCS serialization")
    if isinstance(value, int):
        if abs(value) <= JCS_MAX_SAFE_INT:
            return str(value)
        try:
            fval = float(value)
        except OverflowError as exc:
            raise ValueError(
                f"RFC 8785 JCS integer exceeds IEEE 754 binary64 range: {value}"
            ) from exc
        if not math.isfinite(fval) or int(fval) != value:
            raise ValueError(
                f"RFC 8785 JCS requires integers exactly representable in IEEE 754 binary64, got {value}"
            )
        value = fval
    if not math.isfinite(value):
        raise ValueError("RFC 8785 JCS forbids NaN and Infinity")
    if value == 0.0:
        return "0"
    sign = "-" if value < 0 else ""
    raw = repr(abs(value))
    if "e" in raw or "E" in raw:
        mantissa_str, exp_str = raw.lower().split("e", 1)
        exp = int(exp_str)
    else:
        mantissa_str, exp = raw, 0
    if "." in mantissa_str:
        int_part, frac_part = mantissa_str.split(".", 1)
        raw_digits = int_part + frac_part
        exp -= len(frac_part)
    else:
        raw_digits = mantissa_str
    stripped_leading = raw_digits.lstrip("0")
    digits = stripped_leading.rstrip("0")
    trailing_zeros = len(stripped_leading) - len(digits)
    k = len(digits)
    # ECMA-262 Number::toString (radix 10) / RFC 8785 Section 3.2.2.3:
    # abs(value) == int(digits) * 10^(n - k), where n = exp + trailing_zeros + k
    n = exp + trailing_zeros + k
    if k <= n <= 21:
        return f"{sign}{digits}{'0' * (n - k)}"
    if 0 < n <= 21:
        return f"{sign}{digits[:n]}.{digits[n:]}"
    if -6 < n <= 0:
        return f"{sign}0.{'0' * (-n)}{digits}"
    sci_exp = n - 1
    sci_sign = "+" if sci_exp >= 0 else "-"
    if k == 1:
        return f"{sign}{digits}e{sci_sign}{abs(sci_exp)}"
    return f"{sign}{digits[0]}.{digits[1:]}e{sci_sign}{abs(sci_exp)}"


def _jcs_serialize(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return _jcs_encode_number(value)
    if isinstance(value, str):
        return _jcs_encode_string(value)
    if isinstance(value, list):
        return "[" + ",".join(_jcs_serialize(item) for item in value) + "]"
    if isinstance(value, dict):
        items: list[tuple[str, Any]] = []
        for key, val in value.items():
            if not isinstance(key, str):
                raise TypeError(f"RFC 8785 JCS requires string object keys, got {type(key).__name__}")
            items.append((key, val))
        items.sort(key=lambda kv: kv[0].encode("utf-16-be"))
        return "{" + ",".join(f"{_jcs_encode_string(k)}:{_jcs_serialize(v)}" for k, v in items) + "}"
    raise TypeError(f"Unsupported type for RFC 8785 JCS: {type(value).__name__}")


def canonicalize_jcs(value: Any) -> bytes:
    """Serialize JSON-compatible value to RFC 8785 JCS canonical UTF-8 bytes."""
    return _jcs_serialize(value).encode("utf-8")


def decode_base64_strict(encoded: str) -> bytes:
    """Strictly decode standard Base64 or Base64url without whitespace or non-canonical bits."""
    if not isinstance(encoded, str) or not encoded:
        raise ValueError("must be a non-empty Base64/Base64url string")
    if any(ch.isspace() for ch in encoded):
        raise ValueError("whitespace is forbidden in Base64/Base64url encoding")
    is_std = bool(_STD_B64_RE.fullmatch(encoded))
    is_url = bool(_URL_B64_RE.fullmatch(encoded))
    if not (is_std or is_url):
        raise ValueError("contains non-Base64/Base64url characters")
    if len(encoded) % 4 == 1:
        raise ValueError("invalid Base64/Base64url length")

    use_url = ("-" in encoded) or ("_" in encoded)
    padded = encoded
    if "=" in encoded:
        if len(encoded) % 4 != 0:
            raise ValueError("invalid Base64/Base64url padding length")
    else:
        rem = len(encoded) % 4
        if rem:
            padded = encoded + ("=" * (4 - rem))

    try:
        if use_url:
            raw = base64.urlsafe_b64decode(padded.encode("ascii"))
            canonical = base64.urlsafe_b64encode(raw).decode("ascii")
        else:
            raw = base64.b64decode(padded.encode("ascii"), validate=True)
            canonical = base64.b64encode(raw).decode("ascii")
    except (binascii.Error, ValueError) as exc:
        raise ValueError(f"Base64 decoding failed: {exc}") from exc

    expected = canonical if "=" in encoded else canonical.rstrip("=")
    if encoded != expected:
        raise ValueError("non-canonical Base64/Base64url encoding (trailing unused bits or invalid padding)")
    return raw


def dsse_pae(payload_type: str, payload_bytes: bytes) -> bytes:
    """Compute DSSE v1 Pre-Authentication Encoding (PAE)."""
    pt_bytes = payload_type.encode("utf-8")
    return (
        b"DSSEv1 "
        + str(len(pt_bytes)).encode("ascii")
        + b" "
        + pt_bytes
        + b" "
        + str(len(payload_bytes)).encode("ascii")
        + b" "
        + payload_bytes
    )


def load_ed25519_public_key(key_material: Any) -> Any:
    """Parse an Ed25519PublicKey from key object, PEM, 32-byte raw bytes, hex, or Base64."""
    if Ed25519PublicKey is None or serialization is None:
        raise RuntimeError("cryptography package is required for Ed25519 signature verification")
    if isinstance(key_material, Ed25519PublicKey):
        return key_material
    if isinstance(key_material, bytes):
        if key_material.startswith(b"-----BEGIN "):
            loaded = serialization.load_pem_public_key(key_material)
            if not isinstance(loaded, Ed25519PublicKey):
                raise ValueError("PEM public key is not Ed25519")
            return loaded
        if len(key_material) == ED25519_PUB_LEN:
            return Ed25519PublicKey.from_public_bytes(key_material)
        raise ValueError(f"Raw Ed25519 public key must be {ED25519_PUB_LEN} bytes, got {len(key_material)}")
    if isinstance(key_material, str):
        text = key_material.strip()
        if text.startswith("-----BEGIN "):
            loaded = serialization.load_pem_public_key(text.encode("utf-8"))
            if not isinstance(loaded, Ed25519PublicKey):
                raise ValueError("PEM public key is not Ed25519")
            return loaded
        if _HEX64_RE.fullmatch(text):
            return Ed25519PublicKey.from_public_bytes(bytes.fromhex(text))
        raw = decode_base64_strict(text)
        if len(raw) != ED25519_PUB_LEN:
            raise ValueError(f"Decoded Ed25519 public key must be {ED25519_PUB_LEN} bytes, got {len(raw)}")
        return Ed25519PublicKey.from_public_bytes(raw)
    raise TypeError(f"Unsupported Ed25519 public key material type: {type(key_material).__name__}")


def load_trust_root(trust_root_path: Path) -> dict[str, Any]:
    """Load keyid -> Ed25519PublicKey trust root from a JSON or YAML file."""
    with trust_root_path.open("r", encoding="utf-8") as fh:
        data = yaml.load(fh, Loader=_StrictUniqueKeySafeLoader)
    if not isinstance(data, dict):
        raise ValueError(f"Trust root at {trust_root_path} must be a mapping")
    keys: dict[str, Any] = {}
    if isinstance(data.get("keys"), list):
        for entry in data["keys"]:
            if not isinstance(entry, dict):
                raise ValueError("Trust root keys[] entries must be mappings")
            keyid = entry.get("keyid")
            alg = entry.get("alg", "Ed25519")
            pub = entry.get("public_key")
            if not isinstance(keyid, str) or not keyid:
                raise ValueError("Trust root keys[] entry missing non-empty keyid")
            if alg != "Ed25519":
                raise ValueError(f"Unsupported trust root key alg {alg!r}; only Ed25519 is permitted")
            keys[keyid] = load_ed25519_public_key(pub)
    else:
        for keyid, pub in data.items():
            if not isinstance(keyid, str) or not keyid:
                raise ValueError("Trust root keyid must be a non-empty string")
            keys[keyid] = load_ed25519_public_key(pub)
    if not keys:
        raise ValueError(f"Trust root at {trust_root_path} contains zero trusted Ed25519 keys")
    return keys


def sign_statement_dsse(
    statement: dict[str, Any],
    private_key: Any,
    keyid: str,
    payload_type: str = "application/vnd.in-toto+json",
    *,
    urlsafe: bool = False,
) -> dict[str, Any]:
    """Build a genuine DSSE-v1 + RFC 8785 JCS + Ed25519 envelope for a statement."""
    if Ed25519PrivateKey is None:
        raise RuntimeError("cryptography package is required for Ed25519 signing")
    if not isinstance(private_key, Ed25519PrivateKey):
        raise TypeError("private_key must be an Ed25519PrivateKey")
    payload_bytes = canonicalize_jcs(statement)
    pae = dsse_pae(payload_type, payload_bytes)
    sig_bytes = private_key.sign(pae)
    encoder = base64.urlsafe_b64encode if urlsafe else base64.b64encode
    return {
        "envelope_version": "DSSE-v1",
        "payloadType": payload_type,
        "payload": encoder(payload_bytes).decode("ascii"),
        "canonicalization": "RFC-8785-JCS",
        "signatures": [
            {
                "keyid": keyid,
                "alg": "Ed25519",
                "sig": encoder(sig_bytes).decode("ascii"),
            }
        ],
    }


def validate_dsse_envelope(
    instance: dict[str, Any],
    trusted_keys: Mapping[str, Any] | None = None,
    *,
    require_signature_verification: bool = True,
) -> list[str]:
    errors: list[str] = []
    dsse = instance.get("dsse_envelope")
    statement = instance.get("statement")
    if not isinstance(dsse, dict) or not isinstance(statement, dict):
        return errors

    payload_b64 = dsse.get("payload")
    payload_type = dsse.get("payloadType")
    decoded_payload: bytes | None = None

    if isinstance(payload_b64, str):
        try:
            decoded_payload = decode_base64_strict(payload_b64)
        except ValueError as exc:
            errors.append(f"DSSE-01: dsse_envelope.payload invalid Base64/Base64url: {exc}")
        else:
            try:
                decoded_text = decoded_payload.decode("utf-8")
                decoded_obj = json.loads(decoded_text, object_pairs_hook=_reject_duplicate_json_keys)
                if not isinstance(decoded_obj, dict):
                    raise ValueError("decoded DSSE payload root must be a JSON object")
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                errors.append(f"DSSE-01: dsse_envelope.payload is not valid UTF-8 JSON without duplicate keys: {exc}")
            else:
                try:
                    expected_jcs = canonicalize_jcs(statement)
                except (TypeError, ValueError) as exc:
                    errors.append(f"DSSE-01: statement failed RFC 8785 JCS canonicalization: {exc}")
                else:
                    if decoded_obj != statement:
                        errors.append(
                            "DSSE-01: decoded dsse_envelope.payload JSON does not match statement content"
                        )
                    elif decoded_payload != expected_jcs:
                        errors.append(
                            "DSSE-01: decoded dsse_envelope.payload bytes are not RFC 8785 JCS canonical for statement"
                        )

    signatures = dsse.get("signatures")
    if not isinstance(signatures, list):
        return errors

    normalized_keys: dict[str, Any] = {}
    if trusted_keys is not None:
        for keyid, material in trusted_keys.items():
            try:
                normalized_keys[keyid] = load_ed25519_public_key(material)
            except Exception as exc:
                errors.append(f"DSSE-03: invalid trusted public key for keyid {keyid!r}: {exc}")

    pae_bytes = (
        dsse_pae(payload_type, decoded_payload)
        if isinstance(payload_type, str) and decoded_payload is not None
        else None
    )

    verified_trusted_count = 0
    for idx, sig_entry in enumerate(signatures):
        if not isinstance(sig_entry, dict):
            continue
        keyid = sig_entry.get("keyid")
        sig_b64 = sig_entry.get("sig")
        if not isinstance(sig_b64, str):
            continue
        try:
            sig_bytes = decode_base64_strict(sig_b64)
        except ValueError as exc:
            errors.append(f"DSSE-02: dsse_envelope.signatures[{idx}].sig invalid Base64/Base64url: {exc}")
            continue
        if len(sig_bytes) != ED25519_SIG_LEN:
            errors.append(
                f"DSSE-02: dsse_envelope.signatures[{idx}].sig decoded length {len(sig_bytes)} "
                f"!= {ED25519_SIG_LEN} bytes required for Ed25519"
            )
            continue

        if isinstance(keyid, str) and keyid in normalized_keys and pae_bytes is not None:
            try:
                normalized_keys[keyid].verify(sig_bytes, pae_bytes)
                verified_trusted_count += 1
            except InvalidSignature:
                errors.append(
                    f"DSSE-03: Ed25519 signature verification failed for trusted keyid {keyid!r} "
                    f"at signatures[{idx}]"
                )
            except Exception as exc:
                errors.append(
                    f"DSSE-03: unexpected signature verification error for keyid {keyid!r} "
                    f"at signatures[{idx}]: {exc}"
                )

    if require_signature_verification:
        if Ed25519PublicKey is None:
            errors.append("DSSE-03: cryptography package unavailable; cannot verify Ed25519 DSSE signatures")
        elif not normalized_keys:
            errors.append("DSSE-03: trust root / trusted_keys required for cryptographic DSSE signature verification")
        elif pae_bytes is not None and verified_trusted_count == 0:
            errors.append(
                "DSSE-03: no valid Ed25519 signature verified against trusted_keys over DSSE PAE(payloadType, payload)"
            )

    return errors


def _normalize_nonzero_sha40(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip().lower()
    if not _HEX40_RE.fullmatch(cleaned) or cleaned == _ZERO_SHA40:
        return None
    return cleaned


def _resolve_git_blob_sha(repo_root: Path, commit_sha: str, spec_path: str) -> tuple[str | None, str]:
    if not spec_path or spec_path.startswith("/") or ".." in Path(spec_path).parts:
        return None, f"unsafe spec_path {spec_path!r}"
    rev_spec = f"{commit_sha}:{spec_path}"
    try:
        type_proc = subprocess.run(
            ["git", "cat-file", "-t", rev_spec],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if type_proc.returncode != 0 or type_proc.stdout.strip() != "blob":
            return None, f"git object {rev_spec!r} is not a resolvable blob"
        sha_proc = subprocess.run(
            ["git", "rev-parse", "--verify", rev_spec],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return None, f"git blob lookup failed for {rev_spec!r}: {exc}"
    if sha_proc.returncode != 0:
        return None, f"git rev-parse failed for {rev_spec!r}"
    resolved = _normalize_nonzero_sha40(sha_proc.stdout.strip())
    if resolved is None:
        return None, f"git rev-parse returned invalid blob SHA for {rev_spec!r}"
    return resolved, ""


def validate_cross_field_invariants(
    instance: dict[str, Any],
    *,
    expected_subject_commit_sha: str | None = None,
    expected_spec_commit_sha: str | None = None,
    expected_spec_blob_sha: str | None = None,
    repo_root: Path | None = None,
    require_external_sha_binding: bool = True,
) -> list[str]:
    errors: list[str] = []
    statement = instance.get("statement")
    if not isinstance(statement, dict):
        return errors
    predicate = statement.get("predicate")
    if not isinstance(predicate, dict):
        return errors
    l12 = predicate.get("layer12_evidence")
    if not isinstance(l12, dict):
        return errors

    l12_sha = l12.get("subject_commit_sha")
    spec_sha = l12.get("spec_commit_sha")
    if isinstance(l12_sha, str) and l12_sha == _ZERO_SHA40:
        errors.append("CFI-07: layer12_evidence.subject_commit_sha must not be all-zero SHA")
    if isinstance(spec_sha, str) and spec_sha == _ZERO_SHA40:
        errors.append("CFI-08: layer12_evidence.spec_commit_sha must not be all-zero SHA")

    if expected_subject_commit_sha is not None:
        norm_expected_subject = _normalize_nonzero_sha40(expected_subject_commit_sha)
        if norm_expected_subject is None:
            errors.append(
                f"CFI-07: expected_subject_commit_sha ({expected_subject_commit_sha!r}) is not a valid non-zero 40-hex SHA"
            )
        elif l12_sha != norm_expected_subject:
            errors.append(
                f"CFI-07: layer12_evidence.subject_commit_sha ({l12_sha!r}) "
                f"!= expected_subject_commit_sha ({norm_expected_subject!r})"
            )
    elif require_external_sha_binding:
        errors.append(
            "CFI-07: expected_subject_commit_sha is required in fail-closed mode "
            "(pass --expected-subject-commit-sha or opt in to --structure-only)"
        )

    av_checks = l12.get("anti_vacuous_checks")
    exec_metrics = l12.get("execution_metrics")
    if isinstance(av_checks, dict) and isinstance(exec_metrics, dict):
        av06 = av_checks.get("AV-06_spec_commit_sha_fresh")
        metric_fresh = exec_metrics.get("spec_sha_fresh")
        if isinstance(av06, bool) and isinstance(metric_fresh, bool) and av06 != metric_fresh:
            errors.append(
                f"CFI-08: anti_vacuous_checks.AV-06_spec_commit_sha_fresh ({av06}) "
                f"!= execution_metrics.spec_sha_fresh ({metric_fresh})"
            )

    if expected_spec_commit_sha is not None:
        norm_expected_spec = _normalize_nonzero_sha40(expected_spec_commit_sha)
        if norm_expected_spec is None:
            errors.append(
                f"CFI-08: expected_spec_commit_sha ({expected_spec_commit_sha!r}) is not a valid non-zero 40-hex SHA"
            )
        elif spec_sha != norm_expected_spec:
            errors.append(
                f"CFI-08: layer12_evidence.spec_commit_sha ({spec_sha!r}) "
                f"!= expected_spec_commit_sha ({norm_expected_spec!r})"
            )
    elif require_external_sha_binding:
        errors.append(
            "CFI-08: expected_spec_commit_sha is required in fail-closed mode "
            "(pass --expected-spec-commit-sha or opt in to --structure-only)"
        )

    subjects = statement.get("subject")
    if isinstance(subjects, list) and isinstance(l12_sha, str):
        for idx, subj in enumerate(subjects):
            if not isinstance(subj, dict):
                continue
            digest = subj.get("digest")
            if isinstance(digest, dict):
                subj_sha = digest.get("gitCommit")
                if subj_sha != l12_sha:
                    errors.append(
                        f"CFI-01: statement.subject[{idx}].digest.gitCommit ({subj_sha!r}) "
                        f"!= layer12_evidence.subject_commit_sha ({l12_sha!r})"
                    )

    build_def = predicate.get("buildDefinition")
    if isinstance(build_def, dict):
        ext_params = build_def.get("externalParameters")
        if isinstance(ext_params, dict) and isinstance(l12_sha, str):
            prov_sha = ext_params.get("git_commit_sha")
            if prov_sha != l12_sha:
                errors.append(
                    f"CFI-06: statement.predicate.buildDefinition.externalParameters.git_commit_sha "
                    f"({prov_sha!r}) != layer12_evidence.subject_commit_sha ({l12_sha!r})"
                )

    acc = l12.get("acceptance_envelope")
    if isinstance(acc, dict):
        acc_sha = acc.get("subject_commit_sha")
        if isinstance(l12_sha, str) and acc_sha != l12_sha:
            errors.append(
                f"CFI-02: acceptance_envelope.subject_commit_sha ({acc_sha!r}) "
                f"!= layer12_evidence.subject_commit_sha ({l12_sha!r})"
            )

        counts = acc.get("case_counts")
        if isinstance(counts, dict):
            total = counts.get("total")
            executed = counts.get("executed")
            passed = counts.get("passed")
            failed = counts.get("failed")
            skipped = counts.get("skipped")
            if all(isinstance(v, int) and not isinstance(v, bool) for v in (total, executed, passed, failed, skipped)):
                if executed != passed + failed:
                    errors.append(
                        f"CFI-03: case_counts.executed ({executed}) != passed ({passed}) + failed ({failed})"
                    )
                if total != executed + skipped:
                    errors.append(
                        f"CFI-03: case_counts.total ({total}) != executed ({executed}) + skipped ({skipped})"
                    )

                metrics = l12.get("execution_metrics")
                if isinstance(metrics, dict):
                    m_exec = metrics.get("executed_test_count")
                    m_skip = metrics.get("skipped_test_count")
                    if m_exec != executed:
                        errors.append(
                            f"CFI-04: case_counts.executed ({executed}) != execution_metrics.executed_test_count ({m_exec})"
                        )
                    if m_skip != skipped:
                        errors.append(
                            f"CFI-04: case_counts.skipped ({skipped}) != execution_metrics.skipped_test_count ({m_skip})"
                        )

                axis_verdicts = l12.get("axis_verdicts")
                if isinstance(axis_verdicts, dict) and axis_verdicts.get("axis_2_execution_integrity") == "PASS":
                    if not (passed == executed == total and total >= 1):
                        errors.append(
                            f"CFI-05: PASS requires passed ({passed}) == executed ({executed}) == total ({total}) >= 1"
                        )

    formal_ref = l12.get("formal_proof_ref")
    if isinstance(formal_ref, dict):
        blob_sha = formal_ref.get("spec_blob_sha")
        if isinstance(blob_sha, str) and blob_sha == _ZERO_SHA40:
            errors.append("CFI-09: formal_proof_ref.spec_blob_sha must not be all-zero SHA")
        if expected_spec_blob_sha is not None:
            norm_expected_blob = _normalize_nonzero_sha40(expected_spec_blob_sha)
            if norm_expected_blob is None:
                errors.append(
                    f"CFI-09: expected_spec_blob_sha ({expected_spec_blob_sha!r}) is not a valid non-zero 40-hex SHA"
                )
            elif blob_sha != norm_expected_blob:
                errors.append(
                    f"CFI-09: formal_proof_ref.spec_blob_sha ({blob_sha!r}) "
                    f"!= expected_spec_blob_sha ({norm_expected_blob!r})"
                )
        if repo_root is not None:
            spec_path = formal_ref.get("spec_path")
            norm_spec_commit = _normalize_nonzero_sha40(spec_sha)
            if norm_spec_commit is None or not isinstance(spec_path, str):
                errors.append(
                    "CFI-09: cannot verify formal_proof_ref.spec_blob_sha against repo_root without valid spec_commit_sha and spec_path"
                )
            else:
                actual_blob, reason = _resolve_git_blob_sha(Path(repo_root), norm_spec_commit, spec_path)
                if actual_blob is None:
                    errors.append(f"CFI-09: {reason}")
                elif blob_sha != actual_blob:
                    errors.append(
                        f"CFI-09: formal_proof_ref.spec_blob_sha ({blob_sha!r}) "
                        f"!= git blob SHA ({actual_blob!r}) at {norm_spec_commit[:12]}:{spec_path}"
                    )
        elif expected_spec_blob_sha is None and require_external_sha_binding:
            errors.append(
                "CFI-09: expected_spec_blob_sha or repo_root is required to independently verify "
                "formal_proof_ref.spec_blob_sha in fail-closed mode "
                "(pass --expected-spec-blob-sha / --repo-root or opt in to --structure-only)"
            )

    dst_ref = l12.get("dst_simulation_ref")
    if isinstance(dst_ref, dict):
        dst_sha = dst_ref.get("commit_sha")
        if isinstance(dst_sha, str) and dst_sha == _ZERO_SHA40:
            errors.append("CFI-10: dst_simulation_ref.commit_sha must not be all-zero SHA")
        elif isinstance(l12_sha, str) and dst_sha != l12_sha:
            errors.append(
                f"CFI-10: dst_simulation_ref.commit_sha ({dst_sha!r}) "
                f"!= layer12_evidence.subject_commit_sha ({l12_sha!r})"
            )

    return errors


def validate_envelope(
    instance: dict[str, Any],
    schema_path: Path = DEFAULT_SCHEMA_PATH,
    *,
    trusted_keys: Mapping[str, Any] | None = None,
    require_signature_verification: bool = True,
    expected_subject_commit_sha: str | None = None,
    expected_spec_commit_sha: str | None = None,
    expected_spec_blob_sha: str | None = None,
    repo_root: Path | None = None,
    require_external_sha_binding: bool = True,
) -> list[str]:
    schema = load_schema(schema_path)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = [
        f"SCHEMA({'.'.join(str(p) for p in err.path) or '$'}): {err.message}"
        for err in sorted(validator.iter_errors(instance), key=lambda e: list(e.path))
    ]
    errors.extend(
        validate_cross_field_invariants(
            instance,
            expected_subject_commit_sha=expected_subject_commit_sha,
            expected_spec_commit_sha=expected_spec_commit_sha,
            expected_spec_blob_sha=expected_spec_blob_sha,
            repo_root=repo_root,
            require_external_sha_binding=require_external_sha_binding,
        )
    )
    errors.extend(
        validate_dsse_envelope(
            instance,
            trusted_keys=trusted_keys,
            require_signature_verification=require_signature_verification,
        )
    )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Layer-12 verification evidence envelope.")
    parser.add_argument("envelope_path", type=Path, help="Path to JSON/YAML evidence envelope")
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA_PATH, help="Path to schema YAML")
    parser.add_argument(
        "--trust-root",
        type=Path,
        default=None,
        help="Path to JSON/YAML trust root mapping keyids to Ed25519 public keys (required unless --structure-only)",
    )
    parser.add_argument(
        "--structure-only",
        action="store_true",
        help=(
            "Validate schema, internal CFI-01..06/CFI-10, DSSE-01 JCS payload binding, and DSSE-02 "
            "signature length without trust-root Ed25519 verification or mandatory external SHA binding"
        ),
    )
    parser.add_argument(
        "--expected-subject-commit-sha",
        default=None,
        help="Expected 40-hex target commit SHA bound to layer12_evidence.subject_commit_sha (CFI-07; required unless --structure-only).",
    )
    parser.add_argument(
        "--expected-spec-commit-sha",
        default=None,
        help="Expected 40-hex normative spec commit SHA bound to layer12_evidence.spec_commit_sha (CFI-08; required unless --structure-only).",
    )
    parser.add_argument(
        "--expected-spec-blob-sha",
        default=None,
        help="Expected 40-hex Git blob SHA bound to formal_proof_ref.spec_blob_sha (CFI-09; required with formal_proof_ref unless --repo-root or --structure-only).",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Git repository root to independently verify formal_proof_ref.spec_blob_sha at spec_commit_sha:spec_path (CFI-09).",
    )
    args = parser.parse_args(argv)
    try:
        instance = load_envelope_file(args.envelope_path)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1

    trusted_keys: dict[str, Any] | None = None
    if args.trust_root is not None:
        try:
            trusted_keys = load_trust_root(args.trust_root)
        except Exception as exc:
            print(f"INVALID: DSSE-03: failed to load trust root: {exc}", file=sys.stderr)
            return 1

    require_sig = not args.structure_only
    require_ext_binding = not args.structure_only
    errors = validate_envelope(
        instance,
        args.schema,
        trusted_keys=trusted_keys,
        require_signature_verification=require_sig,
        expected_subject_commit_sha=args.expected_subject_commit_sha,
        expected_spec_commit_sha=args.expected_spec_commit_sha,
        expected_spec_blob_sha=args.expected_spec_blob_sha,
        repo_root=args.repo_root,
        require_external_sha_binding=require_ext_binding,
    )
    if errors:
        for err in errors:
            print(f"INVALID: {err}", file=sys.stderr)
        return 1

    mode = "FULL_CRYPTOGRAPHIC_DSSE" if require_sig else "STRUCTURE_AND_PAYLOAD_ONLY"
    print(
        json.dumps(
            {
                "status": "VALID",
                "verification_mode": mode,
                "cryptographic_signature_verified": require_sig,
                "external_sha_binding_verified": require_ext_binding,
                "envelope": str(args.envelope_path),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
