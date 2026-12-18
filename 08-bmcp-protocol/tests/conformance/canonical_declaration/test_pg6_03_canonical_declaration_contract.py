"""PG6-03 (#3630) conformance reference-model tests for GATE-PG6-03-01..06.

Not a production BMCP transport or Rust runtime implementation.
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import re
import struct
import subprocess
import unicodedata
import unittest
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
import jsonschema

REPO_ROOT = Path(__file__).resolve().parents[4]
ROOT_DOC = REPO_ROOT / "08-bmcp-protocol" / "canonical-declaration-jcs-and-receipt-crypto-profile-contract.md"
EN_DOC = REPO_ROOT / "docs" / "en" / "08-bmcp-protocol" / "canonical-declaration-jcs-and-receipt-crypto-profile-contract.md"
ZH_DOC = REPO_ROOT / "docs" / "zh-CN" / "08-bmcp-protocol" / "canonical-declaration-jcs-and-receipt-crypto-profile-contract.md"

MAX_SAFE_INT = (1 << 53) - 1
REQUIRED_ALLOWLIST = frozenset({
    "schema_version",
    "authority_ref",
    "tenant_or_scope_ref",
    "operation_kind",
    "target_set_binding",
    "effect_payload",
})
OPTIONAL_ALLOWLIST = frozenset({"forget_fence_binding"})
EXCLUDED_FIELDS = frozenset({
    "correlation_id",
    "traceparent",
    "message_id",
    "attempt_number",
    "transport_sent_at",
    "receipt",
})
ALLOWED_TOP_LEVEL = REQUIRED_ALLOWLIST | OPTIONAL_ALLOWLIST | EXCLUDED_FIELDS

UUID_HYPHEN_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
B64URL_RE = re.compile(r"^[A-Za-z0-9_-]{22,86}$")
HEX_RE = re.compile(r"^[0-9a-f]{32,128}$")
TIME_PREFIXED_RE = re.compile(r"^t[0-9a-f]{12}_([A-Za-z0-9_-]{22,64})$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
ASCII_COMP_RE = re.compile(r"^[\x21-\x7B\x7D-\x7E]+$")

ALL_ERROR_CODES = (
    "ERR_CANON_REPLAY_DUPLICATE_KEY",
    "ERR_CANON_REPLAY_UNICODE_INVALID",
    "ERR_CANON_REPLAY_NUMBER_INVALID",
    "ERR_CANON_REPLAY_SCHEMA_VIOLATION",
    "ERR_CANON_REPLAY_KEY_ENTROPY_LOW",
    "ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY",
    "ERR_CANON_REPLAY_DIGEST_CONFLICT",
    "ERR_CANON_REPLAY_IN_FLIGHT_RETRYABLE",
    "ERR_CANON_REPLAY_RECEIPT_SIG_INVALID",
)


class CanonReplayError(ValueError):
    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code


def _extract_json_schema(md_path: Path) -> str:
    text = md_path.read_text(encoding="utf-8")
    match = re.search(r"```json\n(.*?)\n```", text, flags=re.DOTALL)
    if not match:
        raise AssertionError(f"Missing JSON schema block in {md_path}")
    return match.group(1)


def _check_string_unicode(s: str) -> None:
    for ch in s:
        cp = ord(ch)
        if 0xD800 <= cp <= 0xDFFF:
            raise CanonReplayError("ERR_CANON_REPLAY_UNICODE_INVALID", "lone surrogate")
    if unicodedata.normalize("NFC", s) != s:
        raise CanonReplayError("ERR_CANON_REPLAY_UNICODE_INVALID", "non-NFC string")


def _validate_tree(node: Any) -> None:
    if isinstance(node, str):
        _check_string_unicode(node)
    elif isinstance(node, bool) or node is None:
        return
    elif isinstance(node, int):
        if abs(node) > MAX_SAFE_INT:
            raise CanonReplayError("ERR_CANON_REPLAY_NUMBER_INVALID", f"unsafe integer {node}")
    elif isinstance(node, float):
        if not math.isfinite(node):
            raise CanonReplayError("ERR_CANON_REPLAY_NUMBER_INVALID", "non-finite float")
        if node == 0.0 and math.copysign(1.0, node) < 0:
            raise CanonReplayError("ERR_CANON_REPLAY_NUMBER_INVALID", "negative zero")
        if node.is_integer() and abs(node) > MAX_SAFE_INT:
            raise CanonReplayError("ERR_CANON_REPLAY_NUMBER_INVALID", "unsafe float integer")
    elif isinstance(node, list):
        for item in node:
            _validate_tree(item)
    elif isinstance(node, dict):
        for k, v in node.items():
            _check_string_unicode(k)
            _validate_tree(v)


def parse_strict_ijson(raw: bytes | str) -> dict[str, Any]:
    if isinstance(raw, bytes):
        if raw.startswith(b"\xef\xbb\xbf"):
            raise CanonReplayError("ERR_CANON_REPLAY_UNICODE_INVALID", "UTF-8 BOM forbidden")
        try:
            text = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise CanonReplayError("ERR_CANON_REPLAY_UNICODE_INVALID", str(exc)) from exc
    else:
        if raw.startswith("\ufeff"):
            raise CanonReplayError("ERR_CANON_REPLAY_UNICODE_INVALID", "UTF-8 BOM forbidden")
        text = raw

    def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for k, v in pairs:
            if k in out:
                raise CanonReplayError("ERR_CANON_REPLAY_DUPLICATE_KEY", k)
            out[k] = v
        return out

    def _parse_int(token: str) -> int:
        if token == "-0":
            raise CanonReplayError("ERR_CANON_REPLAY_NUMBER_INVALID", "-0 forbidden")
        val = int(token)
        if abs(val) > MAX_SAFE_INT:
            raise CanonReplayError("ERR_CANON_REPLAY_NUMBER_INVALID", token)
        return val

    def _parse_float(token: str) -> float:
        val = float(token)
        if not math.isfinite(val):
            raise CanonReplayError("ERR_CANON_REPLAY_NUMBER_INVALID", token)
        if val == 0.0 and (token.startswith("-") or math.copysign(1.0, val) < 0):
            raise CanonReplayError("ERR_CANON_REPLAY_NUMBER_INVALID", token)
        if val.is_integer() and abs(val) > MAX_SAFE_INT:
            raise CanonReplayError("ERR_CANON_REPLAY_NUMBER_INVALID", token)
        return val

    def _parse_const(token: str) -> Any:
        raise CanonReplayError("ERR_CANON_REPLAY_NUMBER_INVALID", token)

    try:
        parsed = json.loads(
            text,
            object_pairs_hook=_pairs,
            parse_int=_parse_int,
            parse_float=_parse_float,
            parse_constant=_parse_const,
        )
    except CanonReplayError:
        raise
    except json.JSONDecodeError as exc:
        raise CanonReplayError("ERR_CANON_REPLAY_SCHEMA_VIOLATION", str(exc)) from exc

    if not isinstance(parsed, dict):
        raise CanonReplayError("ERR_CANON_REPLAY_SCHEMA_VIOLATION", "root must be object")
    _validate_tree(parsed)
    return parsed


def _es_number_to_string(val: float) -> str:
    """RFC 8785 §3.2.2.3 / ECMAScript Number::toString(m, 10) finite float serializer."""
    if not math.isfinite(val):
        raise CanonReplayError("ERR_CANON_REPLAY_SCHEMA_VIOLATION", "non-finite float")
    if val == 0.0:
        return "0"
    if val < 0.0:
        return "-" + _es_number_to_string(-val)
    raw = repr(val)
    if "e" in raw or "E" in raw:
        mant, exp_s = raw.lower().split("e")
        exp = int(exp_s)
    else:
        mant, exp = raw, 0
    if "." in mant:
        int_part, frac_part = mant.split(".")
        digits = int_part + frac_part
        exp -= len(frac_part)
    else:
        digits = mant
    digits = digits.lstrip("0")
    stripped = digits.rstrip("0")
    exp += len(digits) - len(stripped)
    digits = stripped
    k = len(digits)
    n = k + exp
    if k <= n <= 21:
        return digits + ("0" * (n - k))
    if 0 < n <= 21:
        return digits[:n] + "." + digits[n:]
    if -6 < n <= 0:
        return "0." + ("0" * (-n)) + digits
    e_val = n - 1
    sign = "+" if e_val >= 0 else "-"
    if k == 1:
        return f"{digits}e{sign}{abs(e_val)}"
    return f"{digits[0]}.{digits[1:]}e{sign}{abs(e_val)}"


def jcs_serialize(obj: Any) -> str:
    if obj is None:
        return "null"
    if isinstance(obj, bool):
        return "true" if obj else "false"
    if isinstance(obj, int):
        return str(obj)
    if isinstance(obj, float):
        return _es_number_to_string(obj)
    if isinstance(obj, str):
        return json.dumps(obj, ensure_ascii=False)
    if isinstance(obj, list):
        return "[" + ",".join(jcs_serialize(x) for x in obj) + "]"
    if isinstance(obj, dict):
        items = sorted(obj.items(), key=lambda kv: kv[0].encode("utf-16-be"))
        return "{" + ",".join(f"{json.dumps(k, ensure_ascii=False)}:{jcs_serialize(v)}" for k, v in items) + "}"
    raise TypeError(type(obj))


def canonical_declaration_digest(raw: bytes | str, schema: dict[str, Any]) -> tuple[str, str]:
    obj = parse_strict_ijson(raw)
    unknown = set(obj.keys()) - ALLOWED_TOP_LEVEL
    missing = REQUIRED_ALLOWLIST - set(obj.keys())
    if unknown or missing:
        raise CanonReplayError("ERR_CANON_REPLAY_SCHEMA_VIOLATION", f"unknown={unknown} missing={missing}")
    try:
        jsonschema.validate(instance=obj, schema=schema)
    except jsonschema.ValidationError as exc:
        raise CanonReplayError("ERR_CANON_REPLAY_SCHEMA_VIOLATION", exc.message) from exc

    projected = {k: v for k, v in obj.items() if k not in EXCLUDED_FIELDS}
    jcs = jcs_serialize(projected)
    digest = hashlib.sha256(b"AIMBA:CANON_DECL:V1\x00" + jcs.encode("utf-8")).hexdigest()
    return jcs, digest


def _decode_unpadded_b64url(token: str) -> bytes:
    pad_len = (-len(token)) % 4
    if pad_len == 3:
        raise CanonReplayError("ERR_CANON_REPLAY_KEY_ENTROPY_LOW", "invalid b64url length")
    raw = base64.urlsafe_b64decode(token + "=" * pad_len)
    if base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=") != token:
        raise CanonReplayError("ERR_CANON_REPLAY_KEY_ENTROPY_LOW", "non-canonical b64url padding bits")
    return raw


def validate_idempotency_key(key_profile: str, idempotency_key: str, message_id: str | None) -> None:
    if message_id is not None and idempotency_key == message_id:
        raise CanonReplayError("ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY", "idempotency_key == message_id")
    if key_profile.lower() in {"uuid", "uuidv4", "uuidv7"} or UUID_HYPHEN_RE.match(idempotency_key):
        raise CanonReplayError("ERR_CANON_REPLAY_KEY_ENTROPY_LOW", "raw UUID forbidden")
    if key_profile == "b64url_csprng_128_plus":
        if not B64URL_RE.match(idempotency_key):
            raise CanonReplayError("ERR_CANON_REPLAY_KEY_ENTROPY_LOW", "invalid b64url syntax")
        raw = _decode_unpadded_b64url(idempotency_key)
        if not (16 <= len(raw) <= 64):
            raise CanonReplayError("ERR_CANON_REPLAY_KEY_ENTROPY_LOW", "entropy < 128 bits")
    elif key_profile == "hex_csprng_128_plus":
        if not HEX_RE.match(idempotency_key) or len(idempotency_key) % 2 != 0:
            raise CanonReplayError("ERR_CANON_REPLAY_KEY_ENTROPY_LOW", "invalid hex syntax")
        if not (32 <= len(idempotency_key) <= 128):
            raise CanonReplayError("ERR_CANON_REPLAY_KEY_ENTROPY_LOW", "entropy < 128 bits")
    elif key_profile == "time_ordered_prefixed_csprng":
        m = TIME_PREFIXED_RE.match(idempotency_key)
        if not m:
            raise CanonReplayError("ERR_CANON_REPLAY_KEY_ENTROPY_LOW", "invalid time_ordered syntax")
        raw = _decode_unpadded_b64url(m.group(1))
        if not (16 <= len(raw) <= 48):
            raise CanonReplayError("ERR_CANON_REPLAY_KEY_ENTROPY_LOW", "suffix entropy < 128 bits")
    else:
        raise CanonReplayError("ERR_CANON_REPLAY_SCHEMA_VIOLATION", f"unknown key_profile {key_profile}")


def build_domain_context(env_id: str, identity_6d_digest: str, operation_kind: str) -> bytes:
    if not ASCII_COMP_RE.match(env_id) or not HEX64_RE.match(identity_6d_digest) or not ASCII_COMP_RE.match(operation_kind):
        raise CanonReplayError("ERR_CANON_REPLAY_RECEIPT_SIG_INVALID", "invalid domain separation component")
    ctx = f"AIMBA:BMCP:RECEIPT:V1|{env_id}|{identity_6d_digest}|{operation_kind}".encode("utf-8")
    if len(ctx) > 255:
        raise CanonReplayError("ERR_CANON_REPLAY_RECEIPT_SIG_INVALID", f"ctx length {len(ctx)} > 255")
    return ctx


def verify_receipt_domsep_v1(
    pub_bytes: bytes,
    sig_bytes: bytes,
    receipt: dict[str, Any],
    *,
    local_env_id: str,
    local_identity_6d_digest: str,
    local_operation_kind: str,
) -> None:
    ctx = build_domain_context(local_env_id, local_identity_6d_digest, local_operation_kind)
    receipt_jcs = jcs_serialize(receipt).encode("utf-8")
    signing_input = b"AIMBA:ED25519_DOMSEP:V1\x00" + bytes([len(ctx)]) + ctx + struct.pack(">I", len(receipt_jcs)) + receipt_jcs
    try:
        Ed25519PublicKey.from_public_bytes(pub_bytes).verify(sig_bytes, signing_input)
    except (InvalidSignature, ValueError) as exc:
        raise CanonReplayError("ERR_CANON_REPLAY_RECEIPT_SIG_INVALID", str(exc)) from exc


class SinglePathReplayAdjudicator:
    """Shared authoritative C/H replay adjudication pipeline (forbid_h_side_bypass_branch=True)."""

    forbid_h_side_bypass_branch: bool = True

    def __init__(self, schema: dict[str, Any]) -> None:
        self.schema = schema
        self.ledger: dict[str, dict[str, Any]] = {}

    def adjudicate(self, *, identity_6d_digest: str, key_profile: str, idempotency_key: str, raw_envelope: bytes | str) -> tuple[str, str]:
        env = parse_strict_ijson(raw_envelope)
        validate_idempotency_key(key_profile, idempotency_key, env.get("message_id"))
        _, digest = canonical_declaration_digest(raw_envelope, self.schema)
        existing = self.ledger.get(identity_6d_digest)
        if existing is None:
            self.ledger[identity_6d_digest] = {"digest": digest, "state": "PENDING"}
            return "NEW", digest
        if existing["digest"] != digest:
            raise CanonReplayError("ERR_CANON_REPLAY_DIGEST_CONFLICT", "digest mismatch")
        if existing["state"] == "PENDING":
            raise CanonReplayError("ERR_CANON_REPLAY_IN_FLIGHT_RETRYABLE", "operation in-flight")
        return "DUPLICATE", digest


class TestPG603CanonicalDeclarationContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.schema_text = _extract_json_schema(ROOT_DOC)
        cls.schema = json.loads(cls.schema_text)
        cls.gv01_obj = {
            "schema_version": "1.2.17",
            "authority_ref": "auth.h.prod",
            "tenant_or_scope_ref": "scope:tenant-alpha/ns-01",
            "operation_kind": "memory.commit",
            "target_set_binding": {"target_set_digest": "a" * 64},
            "effect_payload": {"op": "upsert", "priority": 1, "z": True, "a": "caf\u00e9"},
        }

    def test_gate_01_malicious_ijson_inputs(self) -> None:
        cases = [
            (b"\xef\xbb\xbf" + json.dumps(self.gv01_obj).encode("utf-8"), "ERR_CANON_REPLAY_UNICODE_INVALID"),
            ('{"schema_version":"1.2.17","schema_version":"1.2.17"}', "ERR_CANON_REPLAY_DUPLICATE_KEY"),
            ('{"a":1,"\\u0061":2}', "ERR_CANON_REPLAY_DUPLICATE_KEY"),
            (json.dumps({**self.gv01_obj, "effect_payload": {"x": "cafe\u0301"}}), "ERR_CANON_REPLAY_UNICODE_INVALID"),
            ('{"schema_version":"1.2.17","effect_payload":{"x":"\\uD800"}}', "ERR_CANON_REPLAY_UNICODE_INVALID"),
            ('{"schema_version":"1.2.17","effect_payload":{"x":-0.0}}', "ERR_CANON_REPLAY_NUMBER_INVALID"),
            ('{"schema_version":"1.2.17","effect_payload":{"x":-0}}', "ERR_CANON_REPLAY_NUMBER_INVALID"),
            ('{"schema_version":"1.2.17","effect_payload":{"x":9007199254740992}}', "ERR_CANON_REPLAY_NUMBER_INVALID"),
            ('{"schema_version":"1.2.17","effect_payload":{"x":-9007199254740992}}', "ERR_CANON_REPLAY_NUMBER_INVALID"),
            ('{"schema_version":"1.2.17","effect_payload":{"x":NaN}}', "ERR_CANON_REPLAY_NUMBER_INVALID"),
        ]
        for raw, expected_code in cases:
            with self.subTest(expected=expected_code):
                with self.assertRaises(CanonReplayError) as ctx:
                    canonical_declaration_digest(raw, self.schema)
                self.assertEqual(ctx.exception.code, expected_code)

    def test_gate_02_exclusion_invariance_utf16_and_conflict(self) -> None:
        _, d1 = canonical_declaration_digest(json.dumps(self.gv01_obj), self.schema)
        self.assertEqual(d1, "278e2dcc412eac83bd57f9b1a29aec6c8f0c2b2e1e99ce658abda98489ddb28a")

        with_excluded = {
            **self.gv01_obj,
            "correlation_id": "corr-999",
            "traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01",
            "message_id": "msg-888",
            "attempt_number": 3,
            "transport_sent_at": "2026-12-10T12:00:00Z",
            "receipt": {"id": "rcpt-prev"},
        }
        _, d2 = canonical_declaration_digest(json.dumps(with_excluded), self.schema)
        self.assertEqual(d2, d1)

        gv03 = {
            **self.gv01_obj,
            "target_set_binding": {"target_set_digest": "b" * 64},
            "effect_payload": {"\uE000": 2, "\U0001F600": 1},
        }
        jcs3, d3 = canonical_declaration_digest(json.dumps(gv03), self.schema)
        self.assertLess(jcs3.index("\U0001F600"), jcs3.index("\uE000"))
        self.assertEqual(d3, "7109e14041bb35a3ca69cff70b31999ecc061a299febc2bb5e8d4d441bd69f61")

        mutated = json.loads(json.dumps(self.gv01_obj))
        mutated["effect_payload"]["priority"] = 2
        _, d4 = canonical_declaration_digest(json.dumps(mutated), self.schema)
        self.assertEqual(d4, "1c959260f0b26e37325318b778d7a8a05e762c0519c8437102a6961e342821b5")
        self.assertNotEqual(d4, d1)

    def test_gate_03_entropy_and_key_isolation(self) -> None:
        valid_b64 = base64.urlsafe_b64encode(b"\x01" * 16).decode("ascii").rstrip("=")
        validate_idempotency_key("b64url_csprng_128_plus", valid_b64, "msg-other")
        validate_idempotency_key("hex_csprng_128_plus", "ab" * 16, "msg-other")
        validate_idempotency_key("time_ordered_prefixed_csprng", f"t0193a8b07c4d_{valid_b64}", "msg-other")

        with self.assertRaises(CanonReplayError) as c1:
            validate_idempotency_key("b64url_csprng_128_plus", "550e8400-e29b-41d4-a716-446655440000", "msg-1")
        self.assertEqual(c1.exception.code, "ERR_CANON_REPLAY_KEY_ENTROPY_LOW")

        with self.assertRaises(CanonReplayError) as c2:
            validate_idempotency_key("uuidv7", "0193a8b0-7c4d-7e2f-8a1b-2c3d4e5f6a7b", "msg-1")
        self.assertEqual(c2.exception.code, "ERR_CANON_REPLAY_KEY_ENTROPY_LOW")

        with self.assertRaises(CanonReplayError) as c3:
            validate_idempotency_key("b64url_csprng_128_plus", valid_b64, valid_b64)
        self.assertEqual(c3.exception.code, "ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY")

    def test_gate_04_ed25519_domain_separation(self) -> None:
        pub = bytes.fromhex("03a107bff3ce10be1d70dd18e74bc09967e4d6309ba50d5f1ddc8664125531b8")
        ns5d = "a4fe4fca5d83e23de8fa063ede45cb1e032dda52f3a0d740f702746deab8bbf8"
        sig = bytes.fromhex(
            "1d0709592d0443a7d1f77ecd71640efa132d5e4b941f59b3047bec20a9dfea83"
            "24c4e18cff1445d6df40e8564e798a6052a23bcb3fbc455870148403df611a00"
        )
        receipt = {
            "receipt_id": "rcpt-pg6-03-gv04",
            "identity_6d_digest": ns5d,
            "canonical_declaration_digest": "278e2dcc412eac83bd57f9b1a29aec6c8f0c2b2e1e99ce658abda98489ddb28a",
            "disposition": "NEW",
            "lifecycle_state": "PENDING",
        }
        verify_receipt_domsep_v1(pub, sig, receipt, local_env_id="prod-jp-1", local_identity_6d_digest=ns5d, local_operation_kind="memory.commit")

        with self.assertRaises(CanonReplayError) as cross_env:
            verify_receipt_domsep_v1(pub, sig, receipt, local_env_id="staging-us-1", local_identity_6d_digest=ns5d, local_operation_kind="memory.commit")
        self.assertEqual(cross_env.exception.code, "ERR_CANON_REPLAY_RECEIPT_SIG_INVALID")

        with self.assertRaises(CanonReplayError) as cross_ns:
            verify_receipt_domsep_v1(pub, sig, receipt, local_env_id="prod-jp-1", local_identity_6d_digest="0" * 64, local_operation_kind="memory.commit")
        self.assertEqual(cross_ns.exception.code, "ERR_CANON_REPLAY_RECEIPT_SIG_INVALID")

        with self.assertRaises(CanonReplayError) as too_long:
            build_domain_context("e" * 200, ns5d, "memory.commit")
        self.assertEqual(too_long.exception.code, "ERR_CANON_REPLAY_RECEIPT_SIG_INVALID")

    def test_gate_05_single_path_replay_adjudication(self) -> None:
        adj = SinglePathReplayAdjudicator(self.schema)
        self.assertTrue(adj.forbid_h_side_bypass_branch)
        key = "ab" * 16
        ns1 = "1" * 64
        env1 = json.dumps({**self.gv01_obj, "message_id": "msg-1", "attempt_number": 1})
        disp, d1 = adj.adjudicate(identity_6d_digest=ns1, key_profile="hex_csprng_128_plus", idempotency_key=key, raw_envelope=env1)
        self.assertEqual(disp, "NEW")

        env1_retry = json.dumps({**self.gv01_obj, "message_id": "msg-2", "attempt_number": 2})
        with self.assertRaises(CanonReplayError) as inflight:
            adj.adjudicate(identity_6d_digest=ns1, key_profile="hex_csprng_128_plus", idempotency_key=key, raw_envelope=env1_retry)
        self.assertEqual(inflight.exception.code, "ERR_CANON_REPLAY_IN_FLIGHT_RETRYABLE")

        adj.ledger[ns1]["state"] = "SUCCEEDED"
        disp2, d2 = adj.adjudicate(identity_6d_digest=ns1, key_profile="hex_csprng_128_plus", idempotency_key=key, raw_envelope=env1_retry)
        self.assertEqual((disp2, d2), ("DUPLICATE", d1))

        conflict_env = json.loads(json.dumps(self.gv01_obj))
        conflict_env["effect_payload"]["priority"] = 99
        with self.assertRaises(CanonReplayError) as conflict:
            adj.adjudicate(identity_6d_digest=ns1, key_profile="hex_csprng_128_plus", idempotency_key=key, raw_envelope=json.dumps(conflict_env))
        self.assertEqual(conflict.exception.code, "ERR_CANON_REPLAY_DIGEST_CONFLICT")
        self.assertEqual(adj.ledger[ns1]["digest"], d1)

    def test_gate_06_bilingual_mirror_and_vector_parity(self) -> None:
        root_blob = subprocess.check_output(["git", "hash-object", str(ROOT_DOC)], cwd=REPO_ROOT, text=True).strip()
        en_text = EN_DOC.read_text(encoding="utf-8")
        zh_text = ZH_DOC.read_text(encoding="utf-8")
        root_text = ROOT_DOC.read_text(encoding="utf-8")

        self.assertIn(f"Source revision: {root_blob}", en_text)
        self.assertIn(f"源文件版本：{root_blob}", zh_text)
        self.assertEqual(_extract_json_schema(EN_DOC), self.schema_text)
        self.assertEqual(_extract_json_schema(ZH_DOC), self.schema_text)

        for code in ALL_ERROR_CODES:
            self.assertIn(code, root_text)
            self.assertIn(code, en_text)
            self.assertIn(code, zh_text)
        for idx in range(1, 8):
            gv = f"GV-PG6-03-0{idx}"
            self.assertIn(gv, root_text)
            self.assertIn(gv, en_text)
            self.assertIn(gv, zh_text)
        for idx in range(1, 7):
            gate = f"GATE-PG6-03-0{idx}"
            self.assertIn(gate, root_text)
            self.assertIn(gate, en_text)
            self.assertIn(gate, zh_text)


if __name__ == "__main__":
    unittest.main()


def test_rfc8785_es_number_serialization_boundaries() -> None:
    assert jcs_serialize(0.0) == "0"
    assert jcs_serialize(-0.0) == "0"
    assert jcs_serialize(1e-6) == "0.000001"
    assert jcs_serialize(1e-5) == "0.00001"
    assert jcs_serialize(1e-7) == "1e-7"
    assert jcs_serialize(1.5e-7) == "1.5e-7"
    assert jcs_serialize(1e20) == "100000000000000000000"
    assert jcs_serialize(1e21) == "1e+21"
    assert jcs_serialize(1e-30) == "1e-30"
    assert jcs_serialize(1e30) == "1e+30"
    assert jcs_serialize(-1e-7) == "-1e-7"
    assert jcs_serialize(3.14) == "3.14"
    assert jcs_serialize(100.0) == "100"
