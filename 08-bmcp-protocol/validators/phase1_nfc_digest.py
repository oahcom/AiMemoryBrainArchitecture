"""Phase 1 NFC Canonicalization Profile and 4 Domain-Separated Digests.

Strictly implements UAX #15 NFC (Unicode 15.0.0 via Python stdlib ``unicodedata``)
without NFKC compatibility folding, case folding, or implicit trimming.
Produces byte-for-byte identical canonical JSON and SHA-256 digests with
``crates/bmcp-protocol/src/phase1_nfc_digest.rs``.
"""
from __future__ import annotations

import hashlib
import json
import unicodedata
from dataclasses import dataclass
from enum import Enum
from typing import Any

PHASE1_NFC_PROFILE_ID = "BMCP-PHASE1-NFC-V1"
PHASE1_NFC_PINNED_UNICODE_VERSION = "15.0.0"
RUNTIME_UNICODE_VERSION = unicodedata.unidata_version
PHASE1_NFC_UNICODE_VERSION = PHASE1_NFC_PINNED_UNICODE_VERSION

# Exact 64-bit integer range matching Rust serde_json::Number (i64 | u64)
PHASE1_INT_MIN = -(1 << 63)
PHASE1_INT_MAX = (1 << 64) - 1


class Phase1Mode(str, Enum):
    STRICT_VERIFY = "strict_verify"
    CANONICALIZE = "canonicalize"


class DigestDomain(str, Enum):
    TARGET_SET_DIGEST = "target_set_digest"
    LINEAGE_MANIFEST_DIGEST = "lineage_manifest_digest"
    MANAGED_REGION_HASH = "managed_region_hash"
    FINAL_REQUEST_HASH = "final_request_hash"

    @property
    def prefix_bytes(self) -> bytes:
        return f"{PHASE1_NFC_PROFILE_ID}\x00{self.value}\x00".encode("ascii")


class Phase1CanonicalError(ValueError):
    """Base error for Phase 1 NFC canonicalization violations."""

    def __init__(self, code: str, path: str, message: str) -> None:
        super().__init__(f"{path}: {message}")
        self.code = code
        self.path = path
        self.message = message


Phase1NfcDigestError = Phase1CanonicalError


def assert_unicode_version_compatible() -> None:
    """Assert Python's runtime Unicode database matches the pinned Phase 1 NFC version."""
    if RUNTIME_UNICODE_VERSION != PHASE1_NFC_PINNED_UNICODE_VERSION:
        raise Phase1NfcDigestError(
            "unicode_version_mismatch",
            "$",
            (
                f"runtime Unicode version {RUNTIME_UNICODE_VERSION!r} does not match "
                f"pinned Phase 1 NFC Unicode version {PHASE1_NFC_PINNED_UNICODE_VERSION!r}"
            ),
        )


def is_nfc(text: str) -> bool:
    if text.isascii():
        return True
    return unicodedata.is_normalized("NFC", text)


def normalize_nfc(text: str) -> str:
    if text.isascii():
        return text
    return unicodedata.normalize("NFC", text)


def _check_no_control_chars(text: str, path: str) -> None:
    for ch in text:
        cp = ord(ch)
        if cp <= 0x1F or cp == 0x7F:
            raise Phase1CanonicalError(
                "control_character",
                path,
                f"control character U+{cp:04X} is forbidden in Phase 1",
            )


def _process_string(text: str, path: str, mode: Phase1Mode) -> str:
    _check_no_control_chars(text, path)
    if mode == Phase1Mode.STRICT_VERIFY:
        if not is_nfc(text):
            raise Phase1CanonicalError(
                "non_nfc_string",
                path,
                "string is not in Unicode NFC form",
            )
        return text
    normalized = normalize_nfc(text)
    _check_no_control_chars(normalized, path)
    return normalized


def _transform_value(value: Any, path: str, mode: Phase1Mode) -> Any:
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        if value < PHASE1_INT_MIN or value > PHASE1_INT_MAX:
            raise Phase1NfcDigestError(
                "integer_out_of_range",
                path,
                (
                    f"integer {value} is outside supported 64-bit range "
                    f"[{PHASE1_INT_MIN}, {PHASE1_INT_MAX}]"
                ),
            )
        return value
    if isinstance(value, float):
        raise Phase1CanonicalError(
            "floating_point_not_allowed",
            path,
            "floating-point numbers are forbidden in Phase 1",
        )
    if isinstance(value, str):
        return _process_string(value, path, mode)
    if isinstance(value, list):
        return [
            _transform_value(item, f"{path}[{idx}]", mode)
            for idx, item in enumerate(value)
        ]
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for raw_key, child in value.items():
            if not isinstance(raw_key, str):
                raise Phase1CanonicalError(
                    "non_string_key",
                    path,
                    f"object key must be a string, got {type(raw_key).__name__}",
                )
            key = _process_string(raw_key, f"{path}.<key:{raw_key}>", mode)
            if key in result:
                raise Phase1CanonicalError(
                    "nfc_key_collision",
                    path,
                    f"object keys collide after NFC normalization: {key!r}",
                )
            result[key] = _transform_value(child, f"{path}.{key}", mode)
        return result
    raise Phase1CanonicalError(
        "unsupported_type",
        path,
        f"unsupported JSON type: {type(value).__name__}",
    )


def canonicalize_phase1_json(
    value: Any, mode: Phase1Mode = Phase1Mode.STRICT_VERIFY
) -> bytes:
    """Serialize a JSON-compatible value into Phase 1 deterministic canonical UTF-8 bytes."""
    assert_unicode_version_compatible()
    transformed = _transform_value(value, "$", mode)
    text = json.dumps(
        transformed,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    return text.encode("utf-8")


def verify_value_phase1_nfc(value: Any) -> None:
    """Verify every string/key is NFC and free of Phase 1 forbidden control chars or floats."""
    assert_unicode_version_compatible()
    _transform_value(value, "$", Phase1Mode.STRICT_VERIFY)


def compute_domain_digest(
    domain: DigestDomain,
    value: Any,
    mode: Phase1Mode = Phase1Mode.STRICT_VERIFY,
) -> str:
    canonical_bytes = canonicalize_phase1_json(value, mode=mode)
    return hashlib.sha256(domain.prefix_bytes + canonical_bytes).hexdigest()


@dataclass(frozen=True)
class TargetSetDigest:
    hex_digest: str
    domain: DigestDomain = DigestDomain.TARGET_SET_DIGEST

    @classmethod
    def compute(
        cls, value: Any, mode: Phase1Mode = Phase1Mode.STRICT_VERIFY
    ) -> "TargetSetDigest":
        return cls(compute_domain_digest(DigestDomain.TARGET_SET_DIGEST, value, mode))


@dataclass(frozen=True)
class LineageManifestDigest:
    hex_digest: str
    domain: DigestDomain = DigestDomain.LINEAGE_MANIFEST_DIGEST

    @classmethod
    def compute(
        cls, value: Any, mode: Phase1Mode = Phase1Mode.STRICT_VERIFY
    ) -> "LineageManifestDigest":
        return cls(
            compute_domain_digest(DigestDomain.LINEAGE_MANIFEST_DIGEST, value, mode)
        )


@dataclass(frozen=True)
class ManagedRegionHash:
    hex_digest: str
    domain: DigestDomain = DigestDomain.MANAGED_REGION_HASH

    @classmethod
    def compute(
        cls, value: Any, mode: Phase1Mode = Phase1Mode.STRICT_VERIFY
    ) -> "ManagedRegionHash":
        return cls(compute_domain_digest(DigestDomain.MANAGED_REGION_HASH, value, mode))


@dataclass(frozen=True)
class FinalRequestHash:
    hex_digest: str
    domain: DigestDomain = DigestDomain.FINAL_REQUEST_HASH

    @classmethod
    def compute(
        cls, value: Any, mode: Phase1Mode = Phase1Mode.STRICT_VERIFY
    ) -> "FinalRequestHash":
        return cls(compute_domain_digest(DigestDomain.FINAL_REQUEST_HASH, value, mode))
