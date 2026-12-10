---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: "Approved"
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: "content-hash"
        value: "d8f1814e8ba71d13f5b19036e41ab48ce45c563f18e1653cd121ff7632bc464a"
      approval_scope:
        type: Full-document
      approval_applicability: "Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #1873"
        - "Issue #1849"
        - "PR #1854"
    evidence_verification:
      verification_status: "Verified"
      last_verified_date: "2026-12-09"
      last_verification_note: "Issue #3122: approved English counterpart synced with 08-bmcp-protocol/engineering-memory-data-contract.md on 2026-12-09."
    usage_status: "Active"
    modification_status: "Unchanged"
    supersession:
      supersedes: []
      supersession_reason: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "Engineering Memory"
      - "MA MemoryEntry compatibility"
      - "BMCP data contract"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: "Informative"
---

# BMCP Engineering Memory Data Contract

## 1. Objective and Scope

This document defines the public data contract for BMCP Engineering Memory and its compatibility boundary with the MA `MemoryEntry` data model.

This contract defines the serializable data structure, strict parsing, field constraints, and deterministic digest semantics.

This contract does not define storage backends, network transport, memory retrieval, indexing strategy, runtime scheduling, or production deployment.

MUST and MUST NOT in this document reflect the normative requirements of the canonical Chinese specification (`08-bmcp-protocol/engineering-memory-data-contract.md`). This English counterpart is currently Approved, Non-Canonical, Informative, and Verified (Applicable-To-Current-Version) under Architecture Governance.

## 2. Engineering Memory Data Model

Engineering Memory is a pure-data record.

Its fields are compatible with MA `MemoryEntry`:

| Field | Data meaning | Contract requirement |
|---|---|---|
| `id` | Memory-record identifier | MUST be a canonical lowercase, non-nil UUID |
| `session_id` | Owning session identifier | After trimming the Unicode White_Space characters defined below from both ends, MUST contain at least one remaining character |
| `work_item_id` | Owning work-item identifier | Optional; absence MUST be interpreted as `None`; when present, after the same trimming, MUST contain at least one remaining character |
| `content` | Memory content | After the same trimming, MUST contain at least one remaining character |
| `embedding` | Vector representation | Optional; when present, MUST be non-empty and contain only finite binary32 values |
| `metadata` | Extension metadata | JSON value; numbers MUST comply with the numeric domain and type-preservation rules in Section 3.1 |
| `created_at` | Creation timestamp | MUST satisfy the strict RFC3339 UTC format |
| `access_count` | Access counter | MUST be an integer in the inclusive range `0..=2147483647`; values outside this range make the record invalid |
| `last_accessed` | Last-access timestamp | MUST satisfy the strict RFC3339 UTC format |

`created_at` and `last_accessed` MUST use uppercase `T` and `Z`, permit 1 to 9 fractional-second digits, and reject timezone offsets.

An absent `work_item_id` MUST be interpreted as `None` under the MA compatibility rule.

This compatibility rule MUST NOT be generalized to other required fields.

## 3. Strict Parsing and Data Integrity

### 3.1 Strict Parsing

Engineering Memory JSON input MUST use fail-closed semantics.

Parsing MUST reject:

- Invalid JSON;
- Duplicate keys in the root object;
- Duplicate keys at any nested level;
- Unknown root-object fields;
- Missing required fields;
- Values that violate field types;
- Values that violate field constraints.

`metadata` is an explicitly permitted extension-data region.

Business extension fields inside `metadata` are not subject to the Engineering Memory root object's unknown-field restriction.

However, duplicate JSON keys inside `metadata` MUST still be rejected.

Every JSON number in `metadata` MUST belong to one of these categories: an integer in the inclusive range `-9223372036854775808..=18446744073709551615`, or a finite IEEE-754 binary64 floating-point value. An integer token outside that range MUST be rejected; it MUST NOT be rounded or converted to floating point. A number containing a fraction or exponent MUST be parsed as binary64 and MUST be rejected if it is not finite. A nonzero decimal token that underflows to zero MUST be rejected. Integer tokens MUST remain integers; fraction or exponent tokens MUST remain floating-point values, including values such as `1.0` and `1e0`. Implementations MUST preserve the resulting integer or binary64 value and MUST NOT silently coerce between these categories. Arbitrary-precision numeric values outside these limits are not supported by this contract.

### 3.2 Field Validation

Successful parsing does not imply successful field validation.

The following constraints MUST hold before a record is accepted:

- `id` satisfies the canonical UUID format.
- `session_id` MUST contain at least one character after trimming the Unicode White_Space set specified below.
- A missing `work_item_id` is represented as `None`; when present, its value MUST contain at least one character after the same trimming.
- `content` MUST contain at least one character after the same trimming.

For these three fields, trimming MUST remove only leading and trailing code points in this exact set: U+0009–U+000D, U+0020, U+0085, U+00A0, U+1680, U+2000–U+200A, U+2028–U+2029, U+202F, U+205F, and U+3000. Implementations MUST use this same set; they MUST NOT substitute a language-runtime-specific or locale-dependent whitespace definition. Internal characters MUST NOT be removed or normalized by this rule.
- A missing `embedding` is allowed; a present embedding MUST NOT be empty or contain non-finite values.
- Both `created_at` and `last_accessed` MUST satisfy the strict UTC timestamp format.
- `access_count` MUST be an integer in the inclusive range `0..=2147483647`. A value below `0` or above `2147483647` makes the record invalid.

A record violating any constraint MUST be rejected and MUST NOT be silently repaired or converted into a default successful record.

### 3.3 Deterministic Digest

Engineering Memory MUST support a deterministic SHA-256 data digest over a precisely defined normalized byte representation.

Before digest calculation, the complete record MUST pass field validation.

The normalized JSON object MUST contain exactly the following fields, in this order:

1. `id`
2. `session_id`
3. `work_item_id`
4. `content`
5. `embedding`
6. `metadata`
7. `created_at`
8. `access_count`
9. `last_accessed`

All nine fields MUST be serialized. Optional fields `work_item_id` and `embedding` MUST be represented as JSON `null` when absent; they MUST NOT be omitted.

The `metadata` object MUST serialize its keys in ascending lexicographical order of their UTF-8 byte sequences. Nested objects MUST follow the same ordering recursively. Array element order MUST be preserved.

Serialization MUST use compact JSON without insignificant whitespace. Within JSON strings, quotation mark (U+0022) MUST be encoded as `\"`, and reverse solidus (U+005C) MUST be encoded as `\\`. Control characters U+0008, U+0009, U+000A, U+000C, and U+000D MUST use the short escapes `\b`, `\t`, `\n`, `\f`, and `\r`, respectively. Every other control character in U+0000–U+001F MUST use `\u00xx`, where `xx` consists of exactly two lowercase hexadecimal digits. Solidus (U+002F) MUST NOT be escaped. All other Unicode scalar values MUST be emitted directly as UTF-8.

Integer values MUST use base-10 notation without leading zeros. Each floating-point value MUST use the shortest decimal significand that round-trips to the same IEEE-754 value at its declared precision. If multiple shortest candidates exist, the candidate nearest to the exact binary value MUST be selected; an exact tie MUST be resolved by choosing the candidate whose final significand digit is even.

For nonzero floating-point values, let `k` be the base-10 exponent of the value in normalized scientific notation. For IEEE-754 binary32 values, fixed-point notation MUST be used when `-6 <= k <= 12`; for IEEE-754 binary64 values, fixed-point notation MUST be used when `-5 <= k <= 15`. Scientific notation MUST be used outside the corresponding range. Scientific notation MUST use lowercase `e`, an explicit sign for nonnegative exponents, and no leading zeros in the exponent. Fixed-point notation MUST include a fractional digit when needed to preserve the floating-point type. Positive zero MUST be serialized as `0.0`; negative zero MUST be serialized as `-0.0`.

`embedding` elements MUST be formatted and round-tripped as IEEE-754 binary32 values. Floating-point values in `metadata` MUST be formatted and round-tripped as IEEE-754 binary64 values. The precision of one category MUST NOT be substituted for the other.

The serialized input MUST be UTF-8 without a BOM and MUST NOT contain a trailing newline.

The SHA-256 algorithm MUST operate on exactly these serialized bytes, without additional prefixes, suffixes, or separators.

The resulting digest MUST be encoded as exactly 64 lowercase hexadecimal characters.

Independent implementations MUST produce byte-identical normalized JSON and identical digest values for the same validated record.

The digest MUST equal the SHA-256 value computed over the normalized bytes defined above. For any fixed normalized byte sequence, this mapping MUST be deterministic. Distinct normalized byte sequences MAY produce the same digest; the security expectation that finding such a collision is computationally infeasible relies on the SHA-256 collision-resistance assumption and is not an absolute uniqueness guarantee. Implementations MUST NOT use digest equality alone as proof that two records or byte sequences are identical.

The digest is an auxiliary data-integrity identifier. It is not a digital signature, authentication credential, authorization proof, or proof of production authenticity.

An identical digest alone MUST NOT establish that data originates from a trusted source or remains eligible for reading.

## 4. Data-Contract and Runtime Responsibility Boundaries

### 4.1 Engineering Memory Contract Responsibilities

The contract owns only the data model, MA compatibility, parsing, validation, and digest semantics defined in Sections 2–3. It does not own storage or retrieval authority.

### 4.2 Storage Responsibilities

The Storage layer is responsible for:

- Persistence;
- Data transactions;
- Data lifecycle;
- Data retention and deletion;
- Index persistence;
- Storage consistency and recovery.

The Engineering Memory data structure MUST NOT itself be interpreted as implementation of these capabilities.

### 4.3 Network Responsibilities

The Network layer is responsible for:

- Transport protocols;
- Message-frame delimitation;
- Session management;
- Authentication;
- Request dispatch;
- Network-failure semantics.

The Engineering Memory data structure MUST NOT itself be interpreted as a network message type, MCP tool method, or network endpoint.

### 4.4 Retrieval Responsibilities

The Retrieval layer is responsible for:

- Memory-candidate retrieval;
- Ranking and filtering;
- Query execution;
- Tenant and user-scope constraints;
- Authorized reads;
- Trust and integrity verification of read results.

The parseability of Engineering Memory MUST NOT be interpreted as memory-retrieval capability.

The existence of a data record MUST NOT automatically grant read permission.

## 5. Public Integration Surface and Production-Consumer Status

### 5.1 Public Contract Status

Engineering Memory is a public data-level integration surface provided by `bmcp-protocol`.

This contract is public to external adapters and consumers capable of using BMCP data types, parsing, and digest functionality.

Its public status originates from the data contract itself, not from any storage backend, network endpoint, or retrieval service.

This contract does not create a new BMCP `message_type`, a new `DispatchMessage` variant, or an automatically registered MCP tool.

### 5.2 Normative Status When No Production Consumer Exists

When the Engineering Memory data structure and parsing API exist but no verified production consumer exists, its normative status MUST be explicitly identified as:

`PUBLIC-CONTRACT-ONLY / NO-PRODUCTION-CONSUMER`

This status has the following determinate meaning:

1. Engineering Memory is a public data contract, not a private temporary structure.
2. Its serialization, parsing, validation, and digest capabilities belong to the data-contract scope.
3. It does not yet constitute a complete production memory-read/write capability.
4. It does not establish completed integration with the MA production runtime.
5. It does not establish a production loop spanning Storage, Network, and Retrieval.

The absence of a production consumer MUST NOT permit this public data contract to be described as deployed, wired, used in production, or end-to-end available.

Conversely, the absence of a production consumer MUST NOT downgrade an existing public data contract into a nonexistent or undefined data structure.

### 5.3 Conditions for Establishing a Production Consumer

Engineering Memory MAY be described as having a production consumer only when all of the following conditions hold:

- At least one non-test production component actually consumes the data contract.
- The component has an identifiable production call path.
- Consumption complies with this contract's parsing, field, and digest requirements.
- Auditable verification evidence exists for the exact integrated revision.

The existence of a data structure, public parsing function, unit tests, integration tests, or test fixtures alone MUST NOT establish the existence of a production consumer.

## 6. NON-NORMATIVE EVIDENCE

Evidence baseline: `40afc35eb83761aa0f64dac893198bb064542a49`.

- `crates/bmcp-protocol/src/engineering_memory.rs:18-54`: EngineeringMemory fields and error classifications.
- `crates/bmcp-protocol/src/engineering_memory.rs:191-315`: Strict parsing, field validation, and SHA-256 digest.
- `crates/bmcp-protocol/src/engineering_memory.rs:281-301`: The reference digest implementation validates the record, serializes the complete structure using `serde_json::to_vec`, computes SHA-256 over those bytes, and produces lowercase hexadecimal output.
- `Cargo.lock` at the evidence baseline pins `serde_json` to version `1.0.154`. The reference structure declaration establishes the serialized field order. The default JSON map representation provides ordered metadata keys. The byte-vector serializer emits no trailing newline.
- The proposed metadata-number rules in Section 3.1 are stricter than the baseline parser. With the default `serde_json` feature set, integer tokens that overflow `u64`, or negative integer tokens below `i64::MIN`, are parsed through the `f64` path. Decimal and exponent tokens are also parsed as `f64`. The baseline `StrictValue` visitor receives only `i64`, `u64`, or `f64`, not the original numeric token text. Consequently, the visitor alone cannot reliably reject every out-of-range integer token or detect a nonzero token that underflows to `0.0`. These Section 3.1 requirements are proposed normative constraints, not behavior established by the baseline implementation. Implementation requires preserving or validating numeric lexemes, or an equivalent pre-parse check, together with boundary regression tests.
- `crates/bmcp-protocol/src/lib.rs:3144`: Public module declaration.
- `crates/bmcp-protocol/tests/engineering_memory.rs`: Parsing, compatibility, and digest tests.
- `crates/bmcp-protocol/tests/engineering_memory_negative_matrix.rs`: Strict-parsing negative-case matrix.
- `crates/bmcp-server/src/memory_read.rs`: Separate memory-read port contract.

Reference serializer behavior, dependency versions, and implementation-comparison golden vectors are NON-NORMATIVE EVIDENCE only. The normative serialization obligations are defined exclusively by the observable properties in Section 3.3; compliance MUST NOT depend on a particular formatting library or algorithm.

At this baseline, repository-wide production-source reference inspection under `crates/**` establishes:

- The Engineering Memory data structure and parsing API exist.
- The parsing API is publicly exposed by its own module.
- Test code consumes the API.
- No production component in `bmcp-server` or another production crate was found calling the Engineering Memory parsing API.

Issue #1849 and the original scope of PR #1854 explicitly excluded SQLite, network, asynchronous-runtime, and runtime integration from the Engineering Memory data-contract implementation.

Therefore, the current status is `PUBLIC-CONTRACT-ONLY / NO-PRODUCTION-CONSUMER`.

This evidence does not assert that an external MA adapter has completed production integration.
