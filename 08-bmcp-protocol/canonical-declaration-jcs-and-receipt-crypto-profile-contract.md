---
document_metadata:
  domain: "protocol"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3630 (PG6-03): CanonicalDeclarationJcsProfileV1, IdempotencyKeyProfileAndReceiptCryptoV1, and SinglePathReplayDispositionAdjudicationV1"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Architecture Stage-1 normative contract resolving Issue #3630 (PG6-03); cross-runtime production conformance remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Canonical"
    canonical_scope: "RFC 7493 I-JSON / RFC 8785 JCS canonicalization, 128-bit CSPRNG idempotency key floor, Ed25519 domain-separated receipts, and single-path C/H replay adjudication"
    canonical_scope_id: "protocol/canonical-declaration-jcs-receipt-crypto-profile"
    canonical_scope_keywords:
      - "jcs-canonicalization"
      - "idempotency-entropy"
      - "ed25519-receipt"
      - "single-path-replay"
      - "pg6-03"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md"
  steward: "Owner H (Primary: BMCP Protocol), Owner A, Owner C, Owner D, Owner G, Owner I"
---

# Canonical Declaration JCS/I-JSON Profile, 128-Bit Idempotency Entropy, and Ed25519 Domain-Separated Receipt Contract (`PG6-03`)

> **Status**: `Under-Review` / `Unverified` (`[TO_VALIDATE]` per `I-22`; Pure-Architecture Stage-1 Normative Contract for Issue `#3630` / `PG6-03`).
> **Owners**: **Owner H** (Primary, BMCP Protocol); Co-signers: **Owner A, Owner C, Owner D, Owner G, Owner I**.
> **Non-Claims**: This Stage-1 contract establishes normative wire/cryptographic/adjudication rules and a Python conformance reference model only. It does **not** touch `crates/**`, and does **not** claim production Rust or cross-runtime graduation.

## 1. Scope, Boundaries, and Invariant Bindings

### 1.1 Stage-1 Delivery and Deferred Stage-2 Back-Links
- **Stage 1 (this PR, zero collision)**: Adds this canonical root specification, its 1:1 `docs/en/` and `docs/zh-CN/` mirrors, and the conformance reference-model test suite.
- **Deferred Stage 2 (minimal back-links after overlapping PRs integrate)**:
  - `07-agent-integration/delivery-replay-and-currentness.md` (L59, L67–71; note: Issue `#3630` originally cited `08-bmcp-protocol/delivery-replay-and-currentness.md`, whereas the repository path is `07-agent-integration/delivery-replay-and-currentness.md`).
  - `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` (L115, L178, L250).
  - `07-agent-integration/adapter-capability-tiers.md` (L218–225).

### 1.2 Non-Overlapping Delegation Boundaries
- **6D `HIdempotencyIdentity` (`PG4-02`)**: The authoritative six-dimensional tuple `(tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` (Owner ruling `#3324`; superseding legacy 5D/8D tuples) and its unambiguous length-delimited canonical tuple encoding remain owned by `PG4-02` (`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` §3.5). This contract consumes `identity_6d_digest = hex_lower(SHA-256(PG4_02_CANONICAL_TUPLE_BYTES))` (64 lowercase hex characters). Agent identity and Session identity MUST NOT be added as implicit identity dimensions.
- **Compiler `CandidateEnvelope` (`CM17-04`)**: Owned by `CM17-04`; not redefined here.
- **ForgetFence & `Applied` Authority**: ForgetFence currentness proof semantics belong to Owner D (`I-20`), authorization rechecks belong to Owner I (`I-13`), and `Applied` ledger advancement requires explicit Adapter ACK under Owner G (`I-10`). A valid H-layer Ed25519 receipt proves H receipt authenticity only and NEVER substitutes for I authorization, D ForgetFence currentness, or G `Applied`.

### 1.3 Invariant Bindings
| Invariant | Binding in `PG6-03` |
|---|---|
| `I-10` | H admission/replay receipt MUST NOT be promoted to `Applied`; explicit Adapter ACK remains mandatory. |
| `I-13` | `tenant_or_scope_ref` participates in the canonical digest and `identity_6d_digest`; cross-scope receipt replay fails closed. |
| `I-16` | Deterministic JCS digest + 128-bit CSPRNG key + single-path `NEW \| DUPLICATE \| CONFLICT` guarantees retry idempotency. |
| `I-20` | `target_set_binding` and optional `forget_fence_binding` participate in the canonical declaration digest; replay disclosure rechecks D ForgetFence. |
| `I-22` | Cross-runtime parity and production conformance remain explicitly `[TO_VALIDATE]` / `Unverified` until graduation gates close. |
| `I-23` / `I-24` | 1:1 EN and zh-CN mirrors pin this file's Git blob SHA and maintain 100% parity across schemas, error codes, and golden vectors. |

---

## 2. `CanonicalDeclarationJcsProfileV1`

**Profile Identifier**: `aimba-canon-decl-jcs-v1`.

### 2.1 Strict I-JSON / JCS Ingress Validation (Fail-Closed)
Every incoming declaration envelope MUST pass all six checks BEFORE projection or digest computation; silent repair, normalization, or last-write-wins coercion is strictly forbidden:

1. **UTF-8 without BOM (RFC 8259 §8.1)**: Input bytes MUST be valid UTF-8 and MUST NOT start with UTF-8 BOM (`0xEF 0xBB 0xBF`). Violation -> `ERR_CANON_REPLAY_UNICODE_INVALID`.
2. **Lexer-Level Duplicate-Key Rejection (RFC 7493 §2.3)**: Any duplicate member key within the same JSON object at ANY nesting depth (evaluated on decoded Unicode strings, including `\uXXXX` escape equivalents such as `"a"` and `"\u0061"`) MUST fail closed -> `ERR_CANON_REPLAY_DUPLICATE_KEY`.
3. **Unicode NFC & Lone Surrogate Rejection**:
   - Any lone surrogate code point (`U+D800..U+DFFF`, raw or unpaired `\uD800`..`\uDFFF` escape) in any key or string value MUST fail closed -> `ERR_CANON_REPLAY_UNICODE_INVALID`.
   - Every decoded key and string value MUST already satisfy Unicode Normalization Form C (`NFC`, i.e., `NFC(s) == s`). Non-NFC strings (e.g., decomposed `"cafe\u0301"` instead of `"caf\u00e9"`) MUST fail closed -> `ERR_CANON_REPLAY_UNICODE_INVALID`.
4. **Strict IEEE-754 Numeric Bounds (RFC 7493 §2.2, RFC 8785 §3.2.2.3)**:
   - Non-finite tokens (`NaN`, `Infinity`, `-Infinity`) MUST fail closed -> `ERR_CANON_REPLAY_NUMBER_INVALID`.
   - Negative zero (`-0`, `-0.0`, `-0e0`, or any numeric token evaluating to IEEE-754 `-0.0`) MUST fail closed -> `ERR_CANON_REPLAY_NUMBER_INVALID`.
   - Every integer MUST lie within the IEEE-754 binary64 exact safe integer range `[-(2^53 - 1), +(2^53 - 1)]` (`[-9007199254740991, +9007199254740991]`). Any integer with `|n| > 9007199254740991` (including `9007199254740992` = `2^53`) MUST fail closed -> `ERR_CANON_REPLAY_NUMBER_INVALID`.
   - Finite non-integer numbers (where schema-permitted inside `effect_payload`) MUST serialize using RFC 8785 §3.2.2.3 ES6 `Number.prototype.toString()`; overflow to `±Infinity` fails closed -> `ERR_CANON_REPLAY_NUMBER_INVALID`.
5. **RFC 8785 JCS UTF-16 Code-Unit Key Ordering**: Object member keys at every nesting level MUST be sorted lexicographically by **UTF-16BE code-unit sequence** (RFC 8785 §3.2.3), NOT UTF-8 byte order and NOT Unicode scalar code-point order. For example, `U+1F600` (`D83D DE00` in UTF-16) sorts **before** `U+E000` (`E000` in UTF-16).
6. **Compact Canonical Serialization**: Zero insignificant whitespace, shortest RFC 8785 §3.2.2.2 string escapes, UTF-8 output bytes (`JCS_BYTES`).

### 2.2 Explicit Allowlist and Mandatory Exclusion Set
Top-level envelope keys MUST belong to either the **Allowlist** or the **Mandatory Exclusion Set**; any unrecognized top-level field or missing required allowlist field MUST fail closed with `ERR_CANON_REPLAY_SCHEMA_VIOLATION`.

| Classification | Fields | Digest Participation |
|---|---|---|
| **Required Allowlist** | `schema_version`, `authority_ref`, `tenant_or_scope_ref`, `operation_kind`, `target_set_binding`, `effect_payload` | **INCLUDED** verbatim in projected object |
| **Optional Allowlist** | `forget_fence_binding` | **INCLUDED** when present; omitted when absent |
| **Mandatory Excluded** | `["correlation_id", "traceparent", "message_id", "attempt_number", "transport_sent_at", "receipt"]` | **EXCLUDED** before JCS serialization (still validated by §2.1 lexer/Unicode/number rules) |

### 2.3 Domain-Separated Digest Formula (NIST FIPS 180-4)
```text
DOMAIN_PREFIX = 0x41 0x49 0x4D 0x42 0x41 0x3A 0x43 0x41 0x4E 0x4F 0x4E 0x5F 0x44 0x45 0x43 0x4C 0x3A 0x56 0x31 0x00
              = ASCII("AIMBA:CANON_DECL:V1") || 0x00   (20 bytes)
canonical_declaration_digest = hex_lower(SHA-256(DOMAIN_PREFIX || JCS_BYTES))   (64 lowercase hex chars)
```
Mutating any subset of the 6 excluded fields MUST preserve a byte-identical `canonical_declaration_digest`. Mutating any allowlisted field MUST produce a distinct digest and trigger `ERR_CANON_REPLAY_DIGEST_CONFLICT` when reused under the same 6D `HIdempotencyIdentity`.

---

## 3. `IdempotencyKeyProfileAndReceiptCryptoV1`

### 3.1 128-Bit CSPRNG Entropy Floor and Key Profiles
- **`min_csprng_entropy_bits`**: `128` (strict lower bound; non-negotiable).
- **Explicitly Rejected Formats** (`ERR_CANON_REPLAY_KEY_ENTROPY_LOW`):
  - Raw **UUIDv4** (RFC 9562 §5.4): only **122 random bits** (6 fixed version/variant bits).
  - Raw **UUIDv7** (RFC 9562 §5.7): at most **74 random bits** (48-bit Unix ms timestamp + 6 fixed version/variant bits).
  - Any hyphenated UUID (`^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$`), regardless of declared `key_profile`.
  - Any `key_profile` naming UUID (`uuid`, `uuidv4`, `uuidv7`) or any key encoding `< 16` CSPRNG bytes (`< 128` bits), sequential counters, timestamps alone, or keys derived from mutable attributes (`session_id`, `attempt_number`, `message_id`, `agent_name`).
- **Closed Enum of Permitted `key_profile` Values**:

| `key_profile` | Canonical Syntax | Decoded CSPRNG Bytes | Notes |
|---|---|---|---|
| `b64url_csprng_128_plus` | `^[A-Za-z0-9_-]{22,86}$` (unpadded RFC 4648 §5; canonical zero pad bits) | `16..64` bytes (`128..512` bits) | Recommended compact default |
| `hex_csprng_128_plus` | `^[0-9a-f]{32,128}$` (even length, lowercase) | `16..64` bytes (`128..512` bits) | Hexadecimal CSPRNG bytes |
| `time_ordered_prefixed_csprng` | `^t[0-9a-f]{12}_[A-Za-z0-9_-]{22,64}$` | `16..48` bytes (`128..384` bits) after `_` | 48-bit Unix-ms hex prefix + `>= 128`-bit CSPRNG suffix |

- **Key-vs-Message-ID Isolation**: `idempotency_key` MUST NOT equal `message_id`. Equality (`idempotency_key == message_id`) MUST fail closed immediately with `ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY`.

### 3.2 Ed25519 Domain-Separated Receipt Signatures (RFC 8032)
- **Supported `receipt_signature_profile` Values**:
  - `ed25519-domsep-v1` (**mandatory baseline**): Standard PureEd25519 (RFC 8032 §5.1.6) over an explicit length-prefixed signing input:
    ```text
    SIGNING_INPUT = ASCII("AIMBA:ED25519_DOMSEP:V1") || 0x00
                    || uint8(len(ctx_bytes)) || ctx_bytes
                    || uint32_be(len(receipt_jcs_bytes)) || receipt_jcs_bytes
    ```
  - `ed25519ctx-v1` (**optional**): RFC 8032 §5.1.6 Ed25519ctx with `context = ctx_bytes` (`1 <= len(ctx_bytes) <= 255`) and `message = receipt_jcs_bytes`.
- **Domain Separation Context (`domain_separation_context`)**:
  ```text
  AIMBA:BMCP:RECEIPT:V1|<env_id>|<identity_6d_digest>|<operation_kind>
  ```
  - Strict byte length: `len(ctx_bytes) <= 255` UTF-8 bytes (aligned with RFC 8032 Ed25519ctx maximum context length). Exceeding 255 bytes MUST fail closed with `ERR_CANON_REPLAY_RECEIPT_SIG_INVALID`.
  - Delimiter hygiene: `<env_id>`, `<identity_6d_digest>`, and `<operation_kind>` MUST be non-empty printable ASCII (`0x21..0x7E`), MUST NOT contain `|` (`0x7C`), and `<identity_6d_digest>` MUST match `^[0-9a-f]{64}$`.
- **Fail-Closed Verification Rules**:
  1. Verifier MUST reconstruct `domain_separation_context` from **local authoritative request/environment state** (`local_env_id`, `local_identity_6d_digest`, `local_operation_kind`), NEVER trusting an untrusted context string copied from the receipt.
  2. Public keys MUST be exact 32-byte Ed25519 keys resolved from an active, non-revoked `key_ref`; signatures MUST be exact 64-byte canonical RFC 8032 signatures (`S < L`).
  3. Any verification failure, profile mismatch, cross-`env_id` replay, cross-`identity_6d_digest` replay, cross-`operation_kind` replay, or context `> 255` bytes MUST fail closed with `ERR_CANON_REPLAY_RECEIPT_SIG_INVALID`.

---

## 4. `SinglePathReplayDispositionAdjudicationV1`

- **`forbid_h_side_bypass_branch`**: `true` (mandatory normative invariant).
- **Single Authoritative Pipeline**: Both Owner C (Adapter/Delivery negotiation) and Owner H (BMCP protocol ledger) MUST execute the exact same ordered pre-checks (§2.1 -> §3.1 key isolation & entropy -> §2.2/§2.3 canonical digest) followed by one shared authoritative 6D `HIdempotencyIdentity` ledger lookup producing `NEW | DUPLICATE | CONFLICT`.
- **Zero H-Side Bypass**: H MUST NOT bypass this table using `message_id`, `correlation_id`, in-memory caches, or transport-only receipt shortcuts.

### 4.1 Authoritative C/H Shared State Transition Table
| Existing 6D Ledger Record | Digest Comparison | Stored Lifecycle State | Authoritative Disposition | Required Action & Error Code |
|---|---|---|---|---|
| None | N/A | N/A | **`NEW`** | Durably reserve 6D tuple + `canonical_declaration_digest`; admit logical operation; issue domain-separated Ed25519 receipt. |
| Exists | Equal (`d_in == d_stored`) | `SUCCEEDED` or `FAILED` | **`DUPLICATE`** | Verify receipt signature (§3.2); recheck current I authz & D ForgetFence before protected disclosure; return original immutable receipt; ZERO second side effect. |
| Exists | Equal (`d_in == d_stored`) | `PENDING` (in-flight) | **`DUPLICATE` (in-flight)** | Do NOT start a second logical operation; return `ERR_CANON_REPLAY_IN_FLIGHT_RETRYABLE` (or existing `PENDING` receipt per caller contract). |
| Exists | Unequal (`d_in != d_stored`) | Any (`PENDING`/`SUCCEEDED`/`FAILED`/tombstone) | **`CONFLICT`** | Fail closed with `ERR_CANON_REPLAY_DIGEST_CONFLICT`; preserve evidence of both declarations; NEVER mutate original binding. |
| Different 6D tuple (same `message_id` / `correlation_id`) | N/A | N/A | Evaluated independently under its own 6D tuple | Repeated `message_id` or `correlation_id` across distinct 6D tuples is NOT by itself a conflict (subject to `idempotency_key != message_id`). |

---

## 5. Standard Fail-Closed Error Code Catalog

| Error Code | Trigger Condition | Retryable? | Ledger Side Effect |
|---|---|---|---|
| `ERR_CANON_REPLAY_DUPLICATE_KEY` | Duplicate JSON object key at any nesting depth (RFC 7493 §2.3) | No (fix payload) | None |
| `ERR_CANON_REPLAY_UNICODE_INVALID` | Invalid UTF-8, UTF-8 BOM, lone surrogate (`U+D800..U+DFFF`), or non-NFC string | No (fix encoding) | None |
| `ERR_CANON_REPLAY_NUMBER_INVALID` | `-0.0`/`-0`, `NaN`/`±Infinity`, or integer outside `±(2^53 - 1)` | No (fix numbers) | None |
| `ERR_CANON_REPLAY_SCHEMA_VIOLATION` | Missing required allowlist field, unknown top-level field, or invalid type/profile enum | No (fix schema) | None |
| `ERR_CANON_REPLAY_KEY_ENTROPY_LOW` | `< 128` CSPRNG bits, raw UUIDv4 (122-bit), raw UUIDv7 (`<= 74`-bit), or invalid key grammar | No (mint new key) | None |
| `ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY` | `idempotency_key == message_id` | No (separate key) | None |
| `ERR_CANON_REPLAY_DIGEST_CONFLICT` | Same 6D `HIdempotencyIdentity` bound to a different `canonical_declaration_digest` | No (preserve binding) | Conflict audit only |
| `ERR_CANON_REPLAY_IN_FLIGHT_RETRYABLE` | Same 6D tuple and same digest while original operation is `PENDING` | Yes (same key, fresh `message_id`/`attempt_number`) | None |
| `ERR_CANON_REPLAY_RECEIPT_SIG_INVALID` | Invalid Ed25519 signature, cross-context replay, revoked/unknown key, or `len(ctx) > 255` | No (fail closed) | None |

---

## 6. Machine-Readable Draft 2020-12 JSON Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://aimba.oahcom.dev/schemas/protocol/canonical-declaration-jcs-receipt-crypto-v1.schema.json",
  "title": "PG6-03 CanonicalDeclarationJcsProfileV1 Envelope",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "schema_version",
    "authority_ref",
    "tenant_or_scope_ref",
    "operation_kind",
    "target_set_binding",
    "effect_payload"
  ],
  "properties": {
    "schema_version": { "type": "string", "minLength": 1, "maxLength": 32 },
    "authority_ref": { "type": "string", "minLength": 1, "maxLength": 128 },
    "tenant_or_scope_ref": { "type": "string", "minLength": 1, "maxLength": 256 },
    "operation_kind": { "type": "string", "pattern": "^[A-Za-z0-9._:-]{1,64}$" },
    "target_set_binding": {
      "type": "object",
      "additionalProperties": false,
      "required": ["target_set_digest"],
      "properties": {
        "target_set_digest": { "type": "string", "pattern": "^[0-9a-f]{64}$" }
      }
    },
    "effect_payload": { "type": "object" },
    "forget_fence_binding": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "forget_fence_namespace_ref",
        "forget_fence_generation_high_water",
        "forget_fence_currentness_proof_ref",
        "forget_fence_currentness_proof_digest"
      ],
      "properties": {
        "forget_fence_namespace_ref": { "type": "string", "minLength": 1 },
        "forget_fence_generation_high_water": {
          "type": "integer",
          "minimum": 0,
          "maximum": 9007199254740991
        },
        "forget_fence_currentness_proof_ref": { "type": "string", "minLength": 1 },
        "forget_fence_currentness_proof_digest": { "type": "string", "pattern": "^[0-9a-f]{64}$" }
      }
    },
    "correlation_id": { "type": "string" },
    "traceparent": { "type": "string" },
    "message_id": { "type": "string" },
    "attempt_number": { "type": "integer", "minimum": 1, "maximum": 9007199254740991 },
    "transport_sent_at": { "type": "string" },
    "receipt": { "type": "object" }
  }
}
```

---

## 7. Golden Test Vectors

| Vector ID | Case | Expected Result / Exact Digest or Error Code |
|---|---|---|
| `GV-PG6-03-01` | Baseline allowlist (`schema_version="1.2.17"`, `authority_ref="auth.h.prod"`, `tenant_or_scope_ref="scope:tenant-alpha/ns-01"`, `operation_kind="memory.commit"`, `target_set_digest="a"*64`, `effect_payload={"op":"upsert","priority":1,"z":true,"a":"café"}`) | `canonical_declaration_digest = 278e2dcc412eac83bd57f9b1a29aec6c8f0c2b2e1e99ce658abda98489ddb28a` |
| `GV-PG6-03-02` | Excluded-field invariance: add/mutate all 6 excluded fields (`correlation_id`, `traceparent`, `message_id`, `attempt_number`, `transport_sent_at`, `receipt`) on `GV-PG6-03-01` | Byte-identical digest `278e2dcc412eac83bd57f9b1a29aec6c8f0c2b2e1e99ce658abda98489ddb28a` |
| `GV-PG6-03-03` | UTF-16 code-unit sort order (`effect_payload={"\uE000":2,"\U0001F600":1}`, `target_set_digest="b"*64`) | `\U0001F600` (`D83D DE00`) precedes `\uE000` (`E000`); digest `7109e14041bb35a3ca69cff70b31999ecc061a299febc2bb5e8d4d441bd69f61` |
| `GV-PG6-03-04` | Allowlist mutation (`effect_payload.priority` changed `1 -> 2` on `GV-PG6-03-01`) | Distinct digest `1c959260f0b26e37325318b778d7a8a05e762c0519c8437102a6961e342821b5` -> `ERR_CANON_REPLAY_DIGEST_CONFLICT` on same 5D key |
| `GV-PG6-03-05` | Malicious I-JSON inputs: duplicate key (`{"a":1,"a":2}` / `{"a":1,"\u0061":2}`), non-NFC (`"cafe\u0301"`), lone surrogate (`"\uD800"`), `-0.0`, or `9007199254740992` (`2^53`) | Reject fail-closed: `ERR_CANON_REPLAY_DUPLICATE_KEY` / `ERR_CANON_REPLAY_UNICODE_INVALID` / `ERR_CANON_REPLAY_NUMBER_INVALID` |
| `GV-PG6-03-06` | Entropy & key isolation: raw UUIDv4 (`550e8400-e29b-41d4-a716-446655440000`), raw UUIDv7 (`0193a8b0-7c4d-7e2f-8a1b-2c3d4e5f6a7b`), or `idempotency_key == message_id` | Reject fail-closed: `ERR_CANON_REPLAY_KEY_ENTROPY_LOW` / `ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY` |
| `GV-PG6-03-07` | Ed25519 `ed25519-domsep-v1` (test seed `00..1f`, pub `03a107bff3ce10be1d70dd18e74bc09967e4d6309ba50d5f1ddc8664125531b8`, `env_id="prod-jp-1"`, `id6d=a4fe4fca5d83e23de8fa063ede45cb1e032dda52f3a0d740f702746deab8bbf8`, `ctx_len=110`) | Valid sig `1d0709592d0443a7d1f77ecd71640efa132d5e4b941f59b3047bec20a9dfea8324c4e18cff1445d6df40e8564e798a6052a23bcb3fbc455870148403df611a00`; cross-`env_id`/cross-`ns5d` replay or `len(ctx) > 255` -> `ERR_CANON_REPLAY_RECEIPT_SIG_INVALID` |

---

## 8. Falsifiable Acceptance Gates (`GATE-PG6-03-01`..`06`) and Graduation Criteria

| Gate ID | Falsifiable Verification Requirement | Current Status |
|---|---|---|
| `GATE-PG6-03-01` | Inject duplicate key, non-NFC Unicode, lone surrogate, `-0.0`, and `2^53` integer into canonicalization vector suite; MUST trigger `ERR_CANON_REPLAY_DUPLICATE_KEY` / `ERR_CANON_REPLAY_UNICODE_INVALID` / `ERR_CANON_REPLAY_NUMBER_INVALID`. | Reference-model tested (`OPEN` for production runtime) |
| `GATE-PG6-03-02` | Mutate only `correlation_id`, `traceparent`, `message_id`, `attempt_number`, `transport_sent_at`, `receipt` -> byte-identical `SHA-256`; mutate any allowlisted field -> `ERR_CANON_REPLAY_DIGEST_CONFLICT`. | Reference-model tested (`OPEN` for production runtime) |
| `GATE-PG6-03-03` | Submit raw UUIDv4 / UUIDv7 or `idempotency_key == message_id` -> `ERR_CANON_REPLAY_KEY_ENTROPY_LOW` / `ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY`. | Reference-model tested (`OPEN` for production runtime) |
| `GATE-PG6-03-04` | Replay valid Ed25519 receipt across `env_id` or `identity_6d_digest`, or pass `domain_separation_context > 255` bytes -> `ERR_CANON_REPLAY_RECEIPT_SIG_INVALID`. | Reference-model tested (`OPEN` for production runtime) |
| `GATE-PG6-03-05` | Static & model check verifies C and H share `SinglePathReplayDispositionAdjudicationV1` (`forbid_h_side_bypass_branch: true`) with zero H-side bypass branches. | Reference-model tested (`OPEN` for production runtime) |
| `GATE-PG6-03-06` | `docs/en/` and `docs/zh-CN/` mirrors match 100% on schema, all 9 error codes, all 7 golden vectors, and `GATE-PG6-03-01..06` (`I-23`/`I-24`). | Automated CI verified |

**Graduation Prerequisites (`[TO_VALIDATE]`, `I-22`)**: Production graduation requires (1) cross-language byte-identical parity across >= 2 independent runtimes (including Rust) on all golden vectors, (2) Stage-2 back-links integrated, and (3) formal sign-off by Owner H and co-signers A, C, D, G, I.

---

## 9. Primary External Standards References
- [RFC 8785 — JSON Canonicalization Scheme (JCS)](https://www.rfc-editor.org/info/rfc8785/)
- [RFC 7493 — The I-JSON Message Format](https://www.rfc-editor.org/info/rfc7493/)
- [RFC 8259 — The JavaScript Object Notation (JSON) Data Interchange Format](https://www.rfc-editor.org/info/rfc8259/)
- [RFC 8032 — Edwards-Curve Digital Signature Algorithm (EdDSA)](https://www.rfc-editor.org/info/rfc8032/)
- [NIST FIPS 180-4 — Secure Hash Standard (SHS)](https://csrc.nist.gov/pubs/fips/180-4/upd1/final)
- [IETF draft-ietf-httpapi-idempotency-key-header](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/)
- [RFC 9562 — Universally Unique IDentifiers (UUIDs)](https://www.rfc-editor.org/info/rfc9562/)
