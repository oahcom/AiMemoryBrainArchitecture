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
        - "Issue #3630 (PG6-03): English mirror of CanonicalDeclarationJcsProfileV1, IdempotencyKeyProfileAndReceiptCryptoV1, and SinglePathReplayDispositionAdjudicationV1"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3630 (PG6-03); cross-runtime production conformance remains OPEN/Unverified."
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
    canonical_status: "Non-Canonical"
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
    source: "08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md"
  steward: "Owner H (Primary: BMCP Protocol), Owner A, Owner C, Owner D, Owner G, Owner I"
---

# Canonical Declaration JCS/I-JSON Profile, 128-Bit Idempotency Entropy, and Ed25519 Domain-Separated Receipt Contract (`PG6-03`)

- Source: [Canonical root contract](../../../08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md)
- Source revision: e263cfeb02a64861e6f49984c4fd81dfdf89472b
- Chinese counterpart: [Canonical Declaration JCS/I-JSON 规范化、128-bit 幂等键熵值与 Ed25519 域分离回执契约](../../zh-CN/08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md)
- Status: `Under-Review` / `Unverified` (`[TO_VALIDATE]` per `I-22`; Stage-1 Pure-Architecture Contract for Issue `#3630` / `PG6-03`; Owner H primary, co-signers Owner A, C, D, G, I; binds `I-10`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; zero `crates/**` edits).

## 1. Scope, Boundaries, and Invariant Bindings

### 1.1 Stage-1 Delivery and Deferred Stage-2 Back-Links
- **Stage 1 (this PR, zero collision)**: Adds the canonical root contract, its 1:1 `docs/en/` and `docs/zh-CN/` mirrors, and the conformance reference-model test suite.
- **Deferred Stage 2 (minimal back-links after overlapping PRs integrate)**:
  - `07-agent-integration/delivery-replay-and-currentness.md` (L59, L67–71; Issue `#3630` originally cited `08-bmcp-protocol/delivery-replay-and-currentness.md`, whereas the repository path is `07-agent-integration/delivery-replay-and-currentness.md`).
  - `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` (L115, L178, L250).
  - `07-agent-integration/adapter-capability-tiers.md` (L218–225).

### 1.2 Non-Overlapping Delegation Boundaries
- **6D `HIdempotencyIdentity` (`PG4-02`)**: The authoritative six-dimensional tuple `(tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` (Owner ruling `#3324`; superseding legacy 5D/8D tuples) and length-delimited canonical tuple encoding remain owned by `PG4-02` (§3.5). This contract consumes `identity_6d_digest = hex_lower(SHA-256(PG4_02_CANONICAL_TUPLE_BYTES))` (64 lowercase hex chars). Agent and Session identities MUST NOT be added as implicit identity dimensions.
- **Compiler `CandidateEnvelope` (`CM17-04`)**: Delegated to `CM17-04`.
- **ForgetFence & `Applied` Authority**: Owner D owns ForgetFence (`I-20`), Owner I owns authorization (`I-13`), and Owner G owns `Applied` (`I-10`). A valid H Ed25519 receipt proves H receipt authenticity only and NEVER substitutes for I authorization, D ForgetFence currentness, or G `Applied`.

### 1.3 Invariant Bindings
| Invariant | Binding in `PG6-03` |
|---|---|
| `I-10` | H admission/replay receipt MUST NOT be promoted to `Applied`; explicit Adapter ACK remains mandatory. |
| `I-13` | `tenant_or_scope_ref` participates in the canonical digest and `identity_6d_digest`; cross-scope receipt replay fails closed. |
| `I-16` | Deterministic JCS digest + 128-bit CSPRNG key + single-path `NEW \| DUPLICATE \| CONFLICT` guarantees retry idempotency. |
| `I-20` | `target_set_binding` and optional `forget_fence_binding` participate in the canonical declaration digest; replay disclosure rechecks D ForgetFence. |
| `I-22` | Cross-runtime parity and production conformance remain `[TO_VALIDATE]` / `Unverified` until graduation gates close. |
| `I-23` / `I-24` | 1:1 EN and zh-CN mirrors pin the canonical Git blob SHA and maintain 100% parity across schemas, error codes, and golden vectors. |

---

## 2. `CanonicalDeclarationJcsProfileV1`

**Profile Identifier**: `aimba-canon-decl-jcs-v1`.

### 2.1 Strict I-JSON / JCS Ingress Validation (Fail-Closed)
1. **UTF-8 without BOM (RFC 8259 §8.1)**: Valid UTF-8 with no leading BOM (`0xEF 0xBB 0xBF`); otherwise `ERR_CANON_REPLAY_UNICODE_INVALID`.
2. **Lexer-Level Duplicate-Key Rejection (RFC 7493 §2.3)**: Duplicate object keys at any nesting depth (including decoded `\uXXXX` equivalents such as `"a"` and `"\u0061"`) fail closed -> `ERR_CANON_REPLAY_DUPLICATE_KEY`.
3. **Unicode NFC & Lone Surrogate Rejection**: Any lone surrogate (`U+D800..U+DFFF`) or non-NFC string (`NFC(s) != s`, e.g., `"cafe\u0301"`) fails closed -> `ERR_CANON_REPLAY_UNICODE_INVALID`. Silent re-normalization is forbidden.
4. **Strict IEEE-754 Numeric Bounds (RFC 7493 §2.2, RFC 8785 §3.2.2.3)**: Reject `NaN`, `±Infinity`, negative zero (`-0`, `-0.0`, `-0e0`), and integers outside `[-(2^53 - 1), +(2^53 - 1)]` (`[-9007199254740991, +9007199254740991]`) -> `ERR_CANON_REPLAY_NUMBER_INVALID`.
5. **RFC 8785 JCS UTF-16 Code-Unit Key Ordering**: Sort object keys lexicographically by UTF-16BE code units (`U+1F600` sorts before `U+E000`).
6. **Compact Canonical Serialization**: Zero insignificant whitespace, shortest RFC 8785 §3.2.2.2 string escapes, UTF-8 bytes (`JCS_BYTES`).

### 2.2 Explicit Allowlist and Mandatory Exclusion Set
| Classification | Fields | Digest Participation |
|---|---|---|
| **Required Allowlist** | `schema_version`, `authority_ref`, `tenant_or_scope_ref`, `operation_kind`, `target_set_binding`, `effect_payload` | **INCLUDED** verbatim |
| **Optional Allowlist** | `forget_fence_binding` | **INCLUDED** when present |
| **Mandatory Excluded** | `["correlation_id", "traceparent", "message_id", "attempt_number", "transport_sent_at", "receipt"]` | **EXCLUDED** before JCS serialization (still validated by §2.1) |

Unrecognized top-level fields or missing required allowlist fields fail closed with `ERR_CANON_REPLAY_SCHEMA_VIOLATION`.

### 2.3 Domain-Separated Digest Formula (NIST FIPS 180-4)
```text
DOMAIN_PREFIX = ASCII("AIMBA:CANON_DECL:V1") || 0x00   (20 bytes)
canonical_declaration_digest = hex_lower(SHA-256(DOMAIN_PREFIX || JCS_BYTES))   (64 lowercase hex chars)
```

---

## 3. `IdempotencyKeyProfileAndReceiptCryptoV1`

### 3.1 128-Bit CSPRNG Entropy Floor and Key Profiles
- **`min_csprng_entropy_bits`**: `128`.
- **Rejected (`ERR_CANON_REPLAY_KEY_ENTROPY_LOW`)**: Raw UUIDv4 (122 random bits), raw UUIDv7 (`<= 74` random bits, RFC 9562), any hyphenated UUID, any UUID `key_profile`, or any key with `< 16` CSPRNG bytes.
- **Permitted `key_profile` Enum**:
  - `b64url_csprng_128_plus`: `^[A-Za-z0-9_-]{22,86}$` (unpadded canonical Base64url, `16..64` bytes).
  - `hex_csprng_128_plus`: `^[0-9a-f]{32,128}$` (even length lowercase hex, `16..64` bytes).
  - `time_ordered_prefixed_csprng`: `^t[0-9a-f]{12}_[A-Za-z0-9_-]{22,64}$` (48-bit Unix-ms hex prefix + `16..48` CSPRNG bytes).
- **Key-vs-Message-ID Isolation**: `idempotency_key == message_id` fails closed with `ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY`.

### 3.2 Ed25519 Domain-Separated Receipt Signatures (RFC 8032)
- **Profiles**: `ed25519-domsep-v1` (mandatory baseline: `SIGNING_INPUT = ASCII("AIMBA:ED25519_DOMSEP:V1") || 0x00 || uint8(len(ctx_bytes)) || ctx_bytes || uint32_be(len(receipt_jcs_bytes)) || receipt_jcs_bytes`) and optional `ed25519ctx-v1`.
- **Context**: `AIMBA:BMCP:RECEIPT:V1|<env_id>|<identity_6d_digest>|<operation_kind>` (`<= 255` UTF-8 bytes; non-empty printable ASCII without `|`; `<identity_6d_digest>` matches `^[0-9a-f]{64}$`).
- **Fail-Closed Verification**: Verifier MUST reconstruct `domain_separation_context` from local authoritative state (`local_env_id`, `local_identity_6d_digest`, `local_operation_kind`). Any verification failure, cross-context replay, unknown/revoked key, or `len(ctx) > 255` fails closed with `ERR_CANON_REPLAY_RECEIPT_SIG_INVALID`.

---

## 4. `SinglePathReplayDispositionAdjudicationV1`

- **`forbid_h_side_bypass_branch`**: `true`. Both C and H MUST share one authoritative `NEW | DUPLICATE | CONFLICT` adjudication pipeline after §2.1 + §3.1 + §2.2/§2.3 pre-checks, with zero H-side bypasses.

| Existing 6D Ledger Record | Digest Comparison | Stored Lifecycle State | Authoritative Disposition | Required Action & Error Code |
|---|---|---|---|---|
| None | N/A | N/A | **`NEW`** | Durably reserve 6D tuple + digest; admit logical operation; issue domain-separated Ed25519 receipt. |
| Exists | Equal (`d_in == d_stored`) | `SUCCEEDED` or `FAILED` | **`DUPLICATE`** | Verify receipt sig (§3.2); recheck I authz & D ForgetFence before disclosure; return original receipt; ZERO second side effect. |
| Exists | Equal (`d_in == d_stored`) | `PENDING` (in-flight) | **`DUPLICATE` (in-flight)** | Do NOT start second execution; return `ERR_CANON_REPLAY_IN_FLIGHT_RETRYABLE`. |
| Exists | Unequal (`d_in != d_stored`) | Any | **`CONFLICT`** | Fail closed with `ERR_CANON_REPLAY_DIGEST_CONFLICT`; preserve both declarations; NEVER mutate original binding. |
| Different 6D tuple (same `message_id` / `correlation_id`) | N/A | N/A | Independent evaluation under own 6D tuple | Repeated `message_id` or `correlation_id` across distinct 6D tuples is NOT a conflict (`idempotency_key != message_id` still enforced). |

---

## 5. Standard Fail-Closed Error Code Catalog

| Error Code | Trigger Condition | Retryable? | Ledger Side Effect |
|---|---|---|---|
| `ERR_CANON_REPLAY_DUPLICATE_KEY` | Duplicate JSON object key at any depth (RFC 7493 §2.3) | No | None |
| `ERR_CANON_REPLAY_UNICODE_INVALID` | Invalid UTF-8, BOM, lone surrogate (`U+D800..U+DFFF`), or non-NFC string | No | None |
| `ERR_CANON_REPLAY_NUMBER_INVALID` | `-0.0`/`-0`, `NaN`/`±Infinity`, or integer outside `±(2^53 - 1)` | No | None |
| `ERR_CANON_REPLAY_SCHEMA_VIOLATION` | Missing required allowlist field, unknown top-level field, or invalid type/enum | No | None |
| `ERR_CANON_REPLAY_KEY_ENTROPY_LOW` | `< 128` CSPRNG bits, raw UUIDv4 (122-bit), raw UUIDv7 (`<= 74`-bit), or invalid syntax | No | None |
| `ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY` | `idempotency_key == message_id` | No | None |
| `ERR_CANON_REPLAY_DIGEST_CONFLICT` | Same 6D `HIdempotencyIdentity` with different `canonical_declaration_digest` | No | Conflict audit only |
| `ERR_CANON_REPLAY_IN_FLIGHT_RETRYABLE` | Same 6D tuple + same digest while original operation is `PENDING` | Yes (fresh `message_id`/`attempt_number`) | None |
| `ERR_CANON_REPLAY_RECEIPT_SIG_INVALID` | Invalid Ed25519 sig, cross-context replay, revoked/unknown key, or `len(ctx) > 255` | No | None |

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
| `GV-PG6-03-02` | Excluded-field invariance across all 6 excluded fields on `GV-PG6-03-01` | Byte-identical digest `278e2dcc412eac83bd57f9b1a29aec6c8f0c2b2e1e99ce658abda98489ddb28a` |
| `GV-PG6-03-03` | UTF-16 code-unit sort order (`effect_payload={"\uE000":2,"\U0001F600":1}`, `target_set_digest="b"*64`) | `\U0001F600` precedes `\uE000`; digest `7109e14041bb35a3ca69cff70b31999ecc061a299febc2bb5e8d4d441bd69f61` |
| `GV-PG6-03-04` | Allowlist mutation (`effect_payload.priority` `1 -> 2` on `GV-PG6-03-01`) | Distinct digest `1c959260f0b26e37325318b778d7a8a05e762c0519c8437102a6961e342821b5` -> `ERR_CANON_REPLAY_DIGEST_CONFLICT` |
| `GV-PG6-03-05` | Malicious I-JSON: duplicate key, non-NFC (`"cafe\u0301"`), lone surrogate (`"\uD800"`), `-0.0`, `9007199254740992` (`2^53`) | `ERR_CANON_REPLAY_DUPLICATE_KEY` / `ERR_CANON_REPLAY_UNICODE_INVALID` / `ERR_CANON_REPLAY_NUMBER_INVALID` |
| `GV-PG6-03-06` | Entropy & isolation: raw UUIDv4, raw UUIDv7, or `idempotency_key == message_id` | `ERR_CANON_REPLAY_KEY_ENTROPY_LOW` / `ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY` |
| `GV-PG6-03-07` | Ed25519 `ed25519-domsep-v1` (seed `00..1f`, pub `03a107bff3ce10be1d70dd18e74bc09967e4d6309ba50d5f1ddc8664125531b8`, `env_id="prod-jp-1"`, `id6d=a4fe4fca5d83e23de8fa063ede45cb1e032dda52f3a0d740f702746deab8bbf8`, `ctx_len=110`) | Valid sig `1d0709592d0443a7d1f77ecd71640efa132d5e4b941f59b3047bec20a9dfea8324c4e18cff1445d6df40e8564e798a6052a23bcb3fbc455870148403df611a00`; cross-context or `len(ctx) > 255` -> `ERR_CANON_REPLAY_RECEIPT_SIG_INVALID` |

---

## 8. Falsifiable Acceptance Gates (`GATE-PG6-03-01`..`06`) and Graduation Criteria

| Gate ID | Falsifiable Verification Requirement | Current Status |
|---|---|---|
| `GATE-PG6-03-01` | Malicious I-JSON/JCS inputs trigger `ERR_CANON_REPLAY_DUPLICATE_KEY` / `ERR_CANON_REPLAY_UNICODE_INVALID` / `ERR_CANON_REPLAY_NUMBER_INVALID`. | Reference-model tested (`OPEN` for production runtime) |
| `GATE-PG6-03-02` | Mutating only the 6 excluded fields preserves byte-identical `SHA-256`; mutating any allowlisted field triggers `ERR_CANON_REPLAY_DIGEST_CONFLICT`. | Reference-model tested (`OPEN` for production runtime) |
| `GATE-PG6-03-03` | Raw UUIDv4 / UUIDv7 or `idempotency_key == message_id` triggers `ERR_CANON_REPLAY_KEY_ENTROPY_LOW` / `ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY`. | Reference-model tested (`OPEN` for production runtime) |
| `GATE-PG6-03-04` | Cross-`env_id` / cross-`identity_6d_digest` receipt replay or `> 255`-byte context triggers `ERR_CANON_REPLAY_RECEIPT_SIG_INVALID`. | Reference-model tested (`OPEN` for production runtime) |
| `GATE-PG6-03-05` | Static & model check verifies C and H share `SinglePathReplayDispositionAdjudicationV1` (`forbid_h_side_bypass_branch: true`) with zero H-side bypasses. | Reference-model tested (`OPEN` for production runtime) |
| `GATE-PG6-03-06` | `docs/en/` and `docs/zh-CN/` mirrors match 100% on schema, 9 error codes, 7 golden vectors, and `GATE-PG6-03-01..06` (`I-23`/`I-24`). | Automated CI verified |

**Graduation Prerequisites (`[TO_VALIDATE]`, `I-22`)**: Cross-language byte-identical parity across >= 2 independent runtimes, Stage-2 back-links integrated, and formal sign-off by Owner H and co-signers A, C, D, G, I.

---

## 9. Primary External Standards References
- [RFC 8785 — JSON Canonicalization Scheme (JCS)](https://www.rfc-editor.org/info/rfc8785/)
- [RFC 7493 — The I-JSON Message Format](https://www.rfc-editor.org/info/rfc7493/)
- [RFC 8259 — The JavaScript Object Notation (JSON) Data Interchange Format](https://www.rfc-editor.org/info/rfc8259/)
- [RFC 8032 — Edwards-Curve Digital Signature Algorithm (EdDSA)](https://www.rfc-editor.org/info/rfc8032/)
- [NIST FIPS 180-4 — Secure Hash Standard (SHS)](https://csrc.nist.gov/pubs/fips/180-4/upd1/final)
- [IETF draft-ietf-httpapi-idempotency-key-header](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/)
- [RFC 9562 — Universally Unique IDentifiers (UUIDs)](https://www.rfc-editor.org/info/rfc9562/)
