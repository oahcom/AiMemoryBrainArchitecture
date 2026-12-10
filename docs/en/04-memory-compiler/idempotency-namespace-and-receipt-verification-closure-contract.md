---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative source; owner ratification and implementation conformance are separate evidence gates."
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Idempotency Namespace and Receipt Verification Closure Contract"
    canonical_scope_id: "memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract"
    canonical_scope_keywords:
      - "idempotency-namespace-and-receipt-verification-closure-contract"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md"
---
# Idempotency Namespace and Receipt Verification Closure Contract
- Source: [`04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md`](../../../04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md)
- Source revision: 9a52199934d6751e5d0f2aa23bac2bac98b32daf

- Contract ID: H-IDEMPOTENCY-SSOT-001; version: 1.0.0.
- Authority: Draft / Candidate closure companion proposing provisions for Issue `#3119`; it has no current normative authority and does not supersede or override `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` unless and until formal Owner E approval with Owner B/H/I co-sign, followed by consolidation and ratification.
- Boundary: H owns protocol idempotency identity and replay disposition; E owns compiler/accepted-receipt evidence; B owns typed scope semantics; I owns identity, authorization, retention, and global Forget policy. Storage owns durable atomicity.
- Cryptography boundary: Layer-04 is a consumer only. It requires a `crypto_profile_id` resolver interface returning key ID/version, algorithm ID/version, `kid` binding, and key lifecycle state; undefined, unresolvable, unavailable, or revoked profiles/keys MUST be rejected Fail-Closed. Layer-04 does not copy or own Layer-09 cryptographic policy; formal upstream registration and definition of `crypto_profile_id` is an external prerequisite dependent on closure of Layer-09 Issue `#2915`.

## 1. Authority and precedence

### Draft Closure Proposal (Not Yet Effective)

`04-memory-compiler/accepted-receipt-and-idempotency-contract.md` remains the existing normative Layer-04 SSOT for the idempotency provisions designated under Owner E with B/H/I co-sign. `H-IDEMPOTENCY-SSOT-001` is only a Draft / Candidate closure companion proposing additional closure provisions for Issue `#3119`; it does not supersede, override, close, or take precedence over the existing SSOT while `decision_status: Draft` and `approver: null`. Any proposed overlap or conflict remains governed by the existing accepted-receipt contract unless and until this companion receives formal Owner E approval with Owner B/H/I co-sign and is consolidated and ratified through the applicable decision process. The existing contract is intentionally untouched. Every MUST/SHOULD statement in this Draft is a proposed closure requirement only and is not operative until the formal approval, co-sign, consolidation, and ratification conditions above are met. This proposal does not assert Storage durability or runtime conformance; those remain separate evidence gates.

### 1.1 Layer-09 `crypto_profile_id` consumer dependency boundary

Layer-04 acts only as a consumer and declares the required resolver interface: resolve a registered `crypto_profile_id` and return key ID/version, algorithm ID/version, the binding of `kid` to the selected profile/key set, and key lifecycle state. If `crypto_profile_id` is undefined, unregistered, unresolvable, or its resolver is unavailable, the consumer MUST reject Fail-Closed with `CRYPTO_PROFILE_UNAVAILABLE`. If `kid` is absent/mismatched, lifecycle state is unknown, or the key/profile is revoked or unavailable, it MUST reject Fail-Closed with `SIGNATURE_INVALID`; Stage 1 MUST NOT open the Ledger for mutation.

Layer-04 does not copy, own, select, or amend Layer-09 cryptographic policy, algorithms, trust roots, key management, rotation, or the acceptance window for `RETIRING` keys. All such policy semantics and authoritative state remain Layer-09-owned. Formal upstream registration and definition of `crypto_profile_id`, including its identifier and resolver-data contract, have not yet been delivered by Layer-09; their completion is an external prerequisite dependent on closure of Layer-09 Issue `#2915`. Until that prerequisite is formally closed, the consumer MUST NOT infer, embed, or fall back to a local Profile definition and MUST reject inputs it cannot resolve under the rules above.

This Draft / Candidate companion proposes closure provisions for the B/E/H/I idempotency namespace and receipt-verification boundary; it creates no currently effective normative rule. The existing `accepted-receipt-and-idempotency-contract.md` remains the normative SSOT for overlapping idempotency and receipt provisions until formal Owner E approval with Owner B/H/I co-sign and consolidation/ratification of this companion. The 08 H document is Informative only and MUST identify this text as a Draft proposal, not an effective authority. Layer-09 cryptographic algorithms and trust roots remain exclusively owned by [Issue #2915](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/2915).

## 2. Unique six-field identity

The complete lookup identity is exactly:

`HIdempotencyIdentity = (protocol_domain, authority_ref, tenant_or_scope_ref, operation_kind, key_profile, idempotency_key)`

No raw key, payload hash, session ID, attempt ID, caller display name, or tenant display string is a complete identity. Each tuple field is required, typed, canonical, and bound before ledger access.

| Tuple field | Layer-04 source mapping | Binding rule |
|---|---|---|
| `protocol_domain` | Authenticated BMCP protocol discriminator / endpoint contract family | Fixed registered domain value; never caller-selected free text. |
| `authority_ref` | `authenticated_issuer` + authenticated `Principal` + `ProducerIdentity` + typed `tool_ref` + `security_domain` | Exactly `canonical_tuple(authenticated_issuer, Principal, ProducerIdentity, tool_ref, security_domain)`; preserve each tagged component in versioned length-delimited encoding. |
| `tenant_or_scope_ref` | Authenticated tenant binding + validated `ScopeContext` | Tenant and canonical typed scope set must come from trusted authorization context, not extracted text. |
| `operation_kind` | `operation_family` | Stable operation-family enum; semantically different operations cannot share a namespace. |
| `key_profile` | Approved key-profile identifier/version | Binds accepted byte encoding, entropy-generation profile, and lifecycle policy. |
| `idempotency_key` | Exact `caller_key` bytes | Preserve exact bytes; do not trim, case-fold, truncate, Unicode-normalize, or re-encode. |

The tuple is the only namespace identity used for lookup, uniqueness, receipt binding, conflict detection, and replay. The mapping is a bijection at the contract boundary: every Layer-04 input above maps to exactly one tuple component or one explicitly typed subcomponent of `authority_ref`; no unbound identity input may influence the ledger key.

Every H-to-E handoff MUST apply the injective, domain-separated physical-key projection in §6.2.1; forwarding the raw unscoped client key to the Event Store is forbidden.

`authority_ref` MUST be exactly `canonical_tuple(authenticated_issuer, Principal, ProducerIdentity, tool_ref, security_domain)`. `tool_ref` is a typed, authenticated, registry-issued `ToolRef`, not a display name or caller-supplied claim. Its canonical representation MUST already be NFC UTF-8, 1–256 bytes, case-sensitive, non-empty, free of control characters and leading/trailing whitespace, and valid under the versioned registered `ToolRef` identifier grammar. The exact canonical bytes MUST resolve to an active registered tool and be bound to the authenticated issuer and `Principal`. Empty, malformed, non-NFC, unknown, unregistered, ambiguous, or unauthenticated `tool_ref` MUST be rejected; implementations MUST NOT silently trim, normalize, case-fold, alias, or substitute a display name. The signed canonical envelope MUST cover `tool_ref`; Stage 3 MUST verify its registry and Principal binding. Any failure in Stage 1 or 3 occurs before ledger access and therefore guarantees zero Ledger state writes. This explicitly satisfies Layer-08 checkpoints HIR-01 and HIR-03: tool identity is authoritative and explicit inside `authority_ref`, while the six-field outer tuple remains unchanged.

## 3. Key encoding and entropy profile

1. The caller key MUST contain 22 through 128 bytes inclusive (22 bytes is the mathematical minimum $\lceil 128 / \log_2(65) \rceil = 22$ required to carry at least 128 bits of entropy over the 65-character `[A-Za-z0-9._-]` alphabet; keys of 21 bytes or fewer MUST be rejected, and keys of 22 through 128 bytes inclusive are eligible for admission).
2. Every byte MUST be an ASCII character from `[A-Za-z0-9._-]`; no whitespace, Unicode, control character, or alternate encoding is accepted.
3. Key generation MUST use a cryptographically secure random number generator and provide at least 128 bits of generation entropy. Length alone is not evidence of entropy.
4. The registered `key_profile` MUST identify the generator/security profile and version. A verifier cannot infer entropy from the appearance of an arbitrary caller string; if the generation profile or its provenance is not trusted, reject rather than treating length as proof.
5. Invalid length, alphabet, encoding, or untrusted generation profile returns `IDEMPOTENCY_KEY_INVALID`.
6. Invalid keys MUST be rejected exactly as received. Silent truncation, padding, normalization, whitespace trimming, case conversion, or replacement characters are forbidden.

### 3.1 Legacy 16–21 byte key compatibility and migration boundary

1. **Ingress Fail-Closed rejection:** Any new request presenting a 16–21 byte caller key (including callers built against earlier draft 16–128 byte bounds) MUST be rejected Fail-Closed at Stage 2 with `IDEMPOTENCY_KEY_INVALID` and zero ledger writes.
2. **No silent admission:** Implementations MUST NOT silently admit, accept under a compatibility bypass, pad, or re-encode new requests whose caller key is shorter than 22 bytes, because a 65-character `[A-Za-z0-9._-]` key under 22 bytes cannot carry at least 128 bits of entropy ($\lceil 128 / \log_2(65) \rceil = 22$).
3. **Caller migration requirement:** Callers that previously generated 16–21 byte keys MUST upgrade to a registered CSPRNG `key_profile` emitting 22–128 byte ASCII keys with at least 128 bits of generation entropy before submitting new operations.
4. **Historical persisted receipts (read-only isolation boundary):** If an existing store already contains persisted historical receipts recorded with legacy 16–21 byte keys prior to adopting this contract, those records MUST remain strictly read-only and isolated from live Stage 2 admission. They MAY be read for audit, reconciliation, retention expiry, or Forget tombstone enforcement, but MUST NOT be mutated, extended, re-admitted as new live operations, or used to weaken Stage 2 ingress validation.

## 4. Mandatory serial validation order

The following four stages MUST execute serially in this exact order. No stage may be speculatively bypassed or reordered. Stages 1–3 MUST complete before any idempotency-ledger read or write. Any failure in stages 1–3 guarantees **zero ledger state writes**.

### Stage 1 — Auth and signature verification

- Resolve the registered `crypto_profile_id` from Layer-09 `#2915`. Unknown or unavailable profile returns `CRYPTO_PROFILE_UNAVAILABLE`.
- Verify the signature over the canonical byte serialization of the complete authenticated envelope and all identity-bearing fields. Canonicalization is versioned and length-delimited; ambiguous JSON/text reserialization is forbidden.
- `kid` MUST be present and bound to the selected `crypto_profile_id` key set. A key from another profile, missing `kid`, mismatched `kid`, or unregistered key is not accepted.
- Enforce key lifecycle: `ACTIVE` is accepted while valid; `RETIRING` is accepted only within the exact #2915-authorized overlap/freshness window; `REVOKED` is always rejected. Unknown lifecycle, stale revocation state, unavailable trust data, invalid signature, or expired/future evidence fails closed with `SIGNATURE_INVALID` (profile lookup failure remains `CRYPTO_PROFILE_UNAVAILABLE`).
- A valid signature proves envelope authenticity only; it does not by itself grant current operation or scope authorization.

### Stage 2 — Key encoding and entropy pre-check

Validate §3 against the exact caller-key bytes and the trusted key-profile generation policy. Failure returns `IDEMPOTENCY_KEY_INVALID`. No ledger read or write is permitted before this stage passes.

### Stage 3 — Tenant and ScopeContext namespace binding

Bind the authenticated issuer, Principal, ProducerIdentity, typed `tool_ref`, security_domain, tenant, operation_family, and validated `ScopeContext` into the six-field tuple. Canonical scope references MUST be typed, validated, deduplicated, and deterministically ordered. A missing or ambiguous tenant/scope, an untrusted `ScopeContext`, or an identity/authority mismatch MUST fail closed using the registered scope/authorization rejection (`SCOPE_INVALID` or `SCOPE_DENIED`). No scope may be inferred from model-extracted content, request prose, or a caller-supplied display label. No ledger read or write is permitted before this stage passes.

### Stage 4 — Idempotency ledger read/write

Only after stages 1–3 pass may the authoritative ledger be consulted. The full six-field tuple is the unique key and the payload digest is immutable for that key. The initial reservation/receipt is one atomic linearization point. Concurrent same-tuple contenders MUST resolve to one original receipt; no duplicate side effect is allowed.

| Ledger observation | Result | Mutation |
|---|---|---|
| No record and no tombstone; within the allowed window | Atomically reserve tuple + digest and issue the first receipt | One atomic insert/receipt commit. |
| Existing tuple + same digest | Return the original receipt and current policy-safe status | Read only; no new receipt or side effect. |
| Existing tuple + different digest | `IDEMPOTENCY_CONFLICT` | Read only; original record unchanged. |
| Existing record outside the retention lower bound | `IDEMPOTENCY_WINDOW_EXPIRED` | Read only; never silently re-append as a new operation. |
| Forget tombstone matches the identity | `FORGOTTEN_TOMBSTONE` | Read only; never reconstruct payload or receipt content. |

## 5. Payload digest coverage

The immutable payload digest MUST cover every field that changes the semantic operation or its authorization boundary:

- protocol domain and operation kind;
- canonical authority and tenant/scope namespace references;
- canonical target/resource identifier and operation method;
- canonical semantic request body, including all effect-bearing fields;
- schema/API version and content type where they affect interpretation;
- semantic preconditions such as expected revision, conditional version, or compare-and-set value;
- policy-relevant options that change the requested effect;
- the registered canonicalization/digest profile identifier and version.

The digest MUST exclude transport-only or attempt-local fields that do not change the logical operation: Attempt ID, retry count, connection/session ID, trace/span ID, arrival timestamp, network address, header ordering, and transport framing. Excluded fields MUST NOT be used to distinguish a new logical operation. The canonical byte representation and digest profile MUST be version-pinned; changing semantic payload requires a new caller key.

### 5.1 Canonical request-digest profile and version compatibility

This Draft / Candidate companion proposes the request-payload digest profile described here; the profile is not an effective normative authority or registry entry unless and until the approval, co-sign, consolidation, and ratification conditions in §1 are satisfied. Its registered Profile ID is `aimba:idempotency-request-digest:v1`, and its Profile version is `1`. Canonicalization MUST use RFC 8785 JSON Canonicalization Scheme (JCS); the canonical representation is the exact JCS output encoded as UTF-8 bytes. The digest MUST be `SHA-256(UTF8("aimba:idempotency-request-digest:v1") || 0x00 || canonical_bytes)`, rendered as lowercase hexadecimal. The explicit NUL separator is part of the domain-separated hash input. The JCS input MUST contain exactly the semantic coverage listed in §5, including the registered canonicalization/digest profile identifier and version; excluded transport/attempt-local fields MUST NOT be added.

The digest Profile ID and version MUST be persisted alongside every payload digest and bound by the immutable receipt. They are distinct from the six-field `HIdempotencyIdentity.key_profile` and from Layer-09 `crypto_profile_id`. Layer-04 owns this payload canonicalization/digest profile only; Layer-09 `crypto_profile_id` remains exclusively the cryptographic signature/key/trust profile resolver described in §1.1 and MUST NOT be substituted for, or treated as authority over, this request-digest profile.

A missing, unregistered, or unsupported digest Profile ID/version MUST cause deterministic Fail-Closed rejection before any idempotency-ledger read or write. No implicit default, legacy fallback, profile guessing, or silent re-canonicalization is permitted. Digests produced under different Profile IDs or versions MUST never compare equal, even when their decoded semantic values appear equal. Profile evolution is additive: each new version MUST have a distinct versioned definition and MUST NOT change the interpretation of an existing version. Existing persisted receipts MUST continue to be verifiable using the exact Profile ID/version recorded with their digest; verifiers MUST retain the required version support. If the recorded version is missing, unregistered, or unsupported, verification MUST reject/quarantine deterministically and MUST NOT reinterpret the digest using the current version. A semantic request change still requires a new caller key as required above.

**Frozen top-level and leaf-level JCS key map (`aimba:idempotency-request-digest:v1`, inline projection only — no external schema file):**

To guarantee byte-for-byte identical request digests across independent implementations, every §5 input field MUST map to the exact closed `snake_case` JCS key, value type, array ordering, and absence/`null` rule below:

| §5 Input Field | JCS Path | Presence | Type & Canonical Normalization | Missing / `null` & Ordering Rule |
|---|---|---|---|---|
| Registered digest profile ID | `$.profile_id` | Required | UTF-8 string, exact literal `"aimba:idempotency-request-digest:v1"` | Must be present and non-`null`; must match hash prefix and persisted receipt metadata or reject Fail-Closed. |
| Registered digest profile version | `$.profile_version` | Required | JSON integer, exact literal `1` | Must be present and non-`null`; mismatch rejects Fail-Closed. |
| Protocol domain | `$.protocol_domain` | Required | UTF-8 NFC string (registered BMCP protocol domain) | Must be present, non-empty, and non-`null`. |
| Operation kind | `$.operation_kind` | Required | UTF-8 NFC string (registered `operation_family` enum) | Must be present, non-empty, and non-`null`. |
| Canonical authority reference | `$.authority_ref` | Required | Closed JSON object with exact leaf keys: `authenticated_issuer` (UTF-8 NFC string), `principal` (UTF-8 NFC string), `producer_identity` (UTF-8 NFC string), `tool_ref` (exact canonical NFC `ToolRef` string per §2, 1–256 bytes), `security_domain` (UTF-8 NFC string) | All 5 leaf keys MUST be present, non-empty, and non-`null`; unknown leaf keys reject Fail-Closed. |
| Canonical tenant & scope namespace reference | `$.tenant_or_scope_ref` | Required | Closed JSON object with exact leaf keys: `tenant_id` (UTF-8 NFC string) and `canonical_scope_set` (JSON array of unique canonical typed scope strings) | Both leaf keys MUST be present and non-`null`; `canonical_scope_set` MUST be validated, non-empty, deduplicated, and sorted in ascending UTF-8 code-point (RFC 8785 JCS UTF-8 byte) lexicographical order. |
| Canonical target/resource identifier | `$.target_resource_ref` | Required | UTF-8 NFC string (canonical typed resource/target identifier) | Must be present, non-empty, and non-`null`. |
| Operation method | `$.operation_method` | Required | UTF-8 NFC string (registered canonical method identifier) | Must be present, non-empty, and non-`null`. |
| Schema / API version | `$.schema_api_version` | Required | UTF-8 NFC string (canonical schema/API version affecting interpretation) | Must be present, non-empty, and non-`null`. |
| Content type | `$.content_type` | Required | UTF-8 ASCII lowercase canonical media type (parameters sorted by lowercase key if present; no extraneous whitespace) | Must be present, non-empty, and non-`null`. |
| Canonical semantic request body | `$.semantic_request_body` | Required | Closed JSON object (`object<snake_case ASCII key -> CanonicalJcsValueV1>`, max nesting depth `8`) whose root value MUST be a JSON object and whose nested member values recursively conform to `CanonicalJcsValueV1` (`null \| boolean \| signed 64-bit integer in IEEE-754 safe range [-(2^53-1), 2^53-1] (floating-point numbers forbidden) \| UTF-8 NFC string \| array<CanonicalJcsValueV1> \| object<snake_case ASCII key -> CanonicalJcsValueV1>`), carrying all effect-bearing fields under RFC 8785 JCS, with business keys strictly bounded by the versioned operation contract uniquely bound to `(schema_api_version, operation_kind, operation_method)` | Must be present and MUST be a JSON object (any non-object root value—including `null`, boolean, integer, string, or array—rejects Fail-Closed); ordered sequences preserve element order, unordered set-valued arrays are deduplicated and sorted by RFC 8785 JCS UTF-8 byte order; any undeclared key, non-`CanonicalJcsValueV1` nested value, excess nesting depth, duplicate key, or undeclared/ambiguous array ordering rejects Fail-Closed before ledger access. |
| Semantic preconditions | `$.semantic_preconditions` | Optional | Closed JSON object \| `null` (when an object is supplied, closed allowlist of optional leaf keys: `expected_revision` (non-negative JSON integer), `conditional_version` (UTF-8 NFC string), `compare_and_set_value` (`CanonicalJcsValueV1`, permitting explicit `null`)) | Omit `$.semantic_preconditions` (or any absent leaf key) when not supplied; explicit `null` is valid and serializes as JSON `null` (distinct from omission); when supplied as an object, strictly constrained to the 3-key allowlist (preserving `compare_and_set_value` explicit `null` semantics under `CanonicalJcsValueV1`); any other type, unknown leaf key, or non-`CanonicalJcsValueV1` value rejects Fail-Closed before ledger access. |
| Policy-relevant options | `$.policy_options` | Optional | Closed JSON object \| `null` (when an object is supplied, `{}` or allowlist-only subset of these 5 `snake_case` keys and exact types): `dedup_mode` (UTF-8 NFC string enum: `"strict"` \| `"partition_scoped"`), `conflict_policy` (UTF-8 NFC string enum: `"reject"` \| `"quarantine"`), `retention_class` (UTF-8 NFC string enum: `"standard"` \| `"extended"` \| `"legal_hold"`), `durability_mode` (UTF-8 NFC string enum: `"sync"` \| `"quorum"`), `require_receipt` (JSON boolean) | Omit `$.policy_options` when not supplied; explicit `null` is valid and serializes as JSON `null` (distinct from omission); when supplied as an object, strictly constrained to `{}` or the 5-key allowlist; any other type, key outside this 5-key allowlist, wrong value type, or unknown enum literal triggers pre-ledger Fail-Closed rejection under the closed-schema rule below. |

- **Closed schema and excluded fields:** The top-level JCS object is strictly allowlist-only (the 13 keys above). Transport/attempt-local fields (`attempt_id`, `retry_count`, `connection_id`, `session_id`, `trace_id`, `span_id`, `arrival_timestamp`, `network_address`, header ordering, transport framing) and any unknown or unregistered key at any depth MUST trigger pre-ledger Fail-Closed rejection (zero ledger writes).
- **Closed recursive value grammar (`CanonicalJcsValueV1`) and closed `$.policy_options` allowlist:** `$.semantic_request_body` MUST have a JSON object root (`object<snake_case ASCII key (^[a-z][a-z0-9_]*$) -> CanonicalJcsValueV1>`); any non-object root value (`null`, boolean, integer, string, or array) MUST reject Fail-Closed before ledger access. Every nested value inside `$.semantic_request_body` and every `CanonicalJcsValueV1` value (including `$.semantic_preconditions.compare_and_set_value`) MUST recursively conform strictly to `null | boolean | signed 64-bit integer within IEEE-754 safe range [-(2^53-1), 2^53-1] (floating-point numbers forbidden) | UTF-8 NFC string | array<CanonicalJcsValueV1> | object<snake_case ASCII key (^[a-z][a-z0-9_]*$) -> CanonicalJcsValueV1>` with maximum nesting depth `8` (root value = depth `0`); duplicate keys, floating-point or out-of-range numbers, invalid UTF-8/unpaired surrogates, non-`snake_case` ASCII object keys, excess nesting depth, or undeclared operation-contract keys MUST reject Fail-Closed before ledger access. `$.policy_options` permits only `null`, `{}`, or a subset of the exact 5 enumerated keys above (no other types and no unenumerated option keys).
- **Absence vs `null` and serialization hygiene:** Every `Required` path MUST be present and non-`null` (and `$.semantic_request_body` MUST additionally have a JSON object root). For `Optional` object paths (`$.semantic_preconditions` and `$.policy_options`, typed as `Closed JSON object | null`), three cases apply: (1) when not supplied, the key MUST remain absent; (2) when explicitly supplied as `null`, it is valid and MUST serialize as JSON `null` (producing a distinct digest from omission); (3) when supplied as a JSON object, it MUST strictly obey its closed key allowlist (while preserving `$.semantic_preconditions.compare_and_set_value` explicit `null` semantics under `CanonicalJcsValueV1`). Any other type or undeclared key MUST trigger pre-ledger Fail-Closed rejection. Duplicate JSON object keys, non-finite numbers (`NaN`, `±Infinity`), invalid UTF-8, or unpaired surrogates MUST trigger pre-ledger Fail-Closed rejection.
- **Profile and metadata binding:** `$.profile_id` and `$.profile_version` MUST match the domain-separation hash prefix (`UTF8("aimba:idempotency-request-digest:v1") || 0x00`) and the persisted receipt metadata; any mismatch MUST reject Fail-Closed before ledger access.

This closes only the Layer-04 canonical semantic/request-digest and canonicalization-profile portion of `04-memory-compiler/decision-change-log.md:434` (`OPEN-REC-02`). B/H/I typed identity and `Scope` wire/line-protocol serialization remain owned and tracked by B/H/I under that OPEN item; the six-field identity mapping in §2 does not claim to freeze their external serialization.

## 6. Receipt, replay, retention, and Forget

A receipt binds the exact six-field identity, immutable payload digest, receipt ID, first attempt reference, admission result, and the authority/profile evidence used to verify it. Receipt identity and original digest are immutable. A retry may append a new attempt observation but MUST NOT replace the original receipt or rewrite a terminal result.

### 6.1 Replay horizon, admission-relative boundary, and fail-closed enforcement

The replay horizon is measured from the first successful H admission of the complete identity, not from request creation, first network transmission, last retry, receipt retrieval, or terminal completion.

- **Window start:** the instant at which the authoritative H replay ledger durably commits the unique reservation for the complete namespace tuple and binds the immutable payload digest and first Attempt ID (the H admission linearization point). The durable `admitted_at` timestamp records that instant.
- **Window key:** the complete canonical `HIdempotencyIdentity` encoding defined in §2, together with its immutable payload digest. The raw `idempotency_key` alone is never a replay-window key.
- **Window duration and retention lower bound:** the effective retention lower bound MUST cover the maximum declared retry, lease/recovery, operator replay, and receipt-audit horizons (the maximum of those policy horizons). The owning retention policy MUST explicitly publish a finite, enforceable duration and its authoritative time basis before admission. Neither H nor E may invent a default duration or derive one from cache TTL, transport timeout, receipt-body retention, or an implementation's incidental storage lifecycle.
- **In-window boundary:** a retry is within the replay horizon only when its authoritative admission-relative time is strictly earlier than `admitted_at + replay_horizon`, evaluated on the authoritative ledger's time basis rather than a caller-provided timestamp. At or after that instant, the request is outside the replay horizon.
- **Within-window semantics:** an exact full-tuple and same-digest request within the horizon resolves to the existing logical operation and receipt; it MUST NOT create a second logical operation or repeat a business side effect.
- **Beyond-window semantics:** a request carrying the same complete tuple and raw key at or after `admitted_at + replay_horizon` MUST be rejected as `IDEMPOTENCY_WINDOW_EXPIRED`, regardless of request digest or whether the full receipt still exists. It MUST NOT be treated as a new event, a fresh reservation, a Duplicate eligible for result disclosure, or an authorization to repeat the side effect. A new logical operation requires a new caller key and a new logical operation identity; an expired identity cannot be revived by changing the digest. This is aligned with the lower-bound and replay outcomes frozen by [Issue #3120](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3120).
- **Undefined or unavailable horizon:** if the owning policy does not define a finite safe horizon before admission, if its value cannot be verified, or if the authoritative time basis cannot be established, admission MUST fail closed and reject. If the horizon or its enforcement becomes unavailable after admission, the ledger MUST NOT assume expiry or admit a new event under the same tuple/key; it MUST retain the reservation/tombstone and return a non-disclosing Unknown/Pending or policy-unavailable result until authoritative resolution is possible.

### 6.2 Permanent non-reuse index, ordered compaction, and capacity constraints

The full receipt, payload material, and replay-protection tombstone MUST remain available for at least the entire published replay horizon. Expiry of response body, telemetry, payload material, or other non-identity data does not permit key reuse, and deletion or compaction of the full receipt MUST NOT remove protection against treating an expired identity as a new event. Absence of a full receipt or tombstone is never evidence that an identity is available for reuse; the permanent non-reuse index is the required positive evidence for both an existing unexpired reservation and an expired identity.

- **Permanent non-reuse index:** the authoritative ledger MUST maintain a durable, linearizable, non-evictable identity-occupancy entry for every admitted complete `HIdempotencyIdentity`. The entry MUST preserve the exact canonical tuple encoding (or a collision-resistant index value with mandatory full-tuple verification on every match) together with the immutable admission identity and `replay_expires_at`. A digest-only index that cannot verify the complete tuple is insufficient. This entry is not an expiring cache and has no TTL.
- **Ordered compaction:** after the published replay horizon, the ledger MAY compact the full receipt/tombstone into the permanent non-reuse index, but MUST NOT delete the identity-occupancy entry. Compaction MUST be ordered so that the permanent index entry is durably committed before the full tombstone or receipt is deleted. When storage cannot atomically perform the migration, the required order is: durably write and verify the permanent index entry first, then delete the larger record. If either step has an unknown outcome, retain the larger record and fail closed; never infer successful migration from absence.
- **Authoritative lookup and durability:** every admission and recovery lookup MUST consult the authoritative index before creating a reservation. An exact tuple match whose `replay_expires_at` has been reached or passed MUST be rejected as `IDEMPOTENCY_WINDOW_EXPIRED`, regardless of digest or full-receipt retention; an exact match before expiry resolves only to the original reservation/receipt; a non-matching tuple is a separate identity under §2 and MUST NOT disclose another entry. Permanent index entries MUST survive restart, replica replacement, backup/restore, ledger migration, and policy changes, and MUST NOT be evicted, expired, reset, partition-pruned, or deleted as a storage optimization. The index grows in proportion to the number of distinct identities ever admitted (this specification does not claim a finite global storage bound). Implementations MAY use a more compact equivalent representation while preserving exact identity matching and permanent non-reuse. If quota, capacity, corruption, replication lag, or index unavailability prevents reliable lookup or durable insertion, the system MUST fail closed and reject new admission or return non-disclosing Unknown/Pending; it MUST NOT evict an older entry or treat an unindexed identity as new.
- **Proposed capacity and continuous-operation policy (not an implementation claim):** the operator MUST continuously expose and retain, at minimum, the permanent-index entry count, entry growth rate over a defined measurement interval, available index capacity, and projected time to capacity exhaustion. These values MUST be monitored as operational metrics, with an alert when projected time to exhaustion is no greater than measured capacity-provisioning lead time plus the operator-defined safety margin. Capacity MUST be expanded before exhaustion; eviction, expiry, partition pruning, or deletion of older identity entries MUST NOT be used as a capacity-management or expansion mechanism. If capacity is exhausted, new admissions MUST fail closed and emit a distinct, actionable capacity-exhausted health/alert signal while preserving existing entries and non-disclosing Unknown/Pending behavior where applicable. Admission may resume only after capacity has been expanded, or after migration to a more compact equivalent representation that preserves durable exact-identity matching and permanent non-reuse and is verified complete, durable, and available for authoritative lookups before admission resumes. These are proposed operational constraints only and do not assert that metrics, alerts, automated expansion, or recovery procedures are currently implemented.

### 6.2.1 H/E retention-domain reconciliation (Draft / Candidate proposal)

The H Protocol Admission Replay Horizon and the E Event Store Physical Dedup Window are distinct identity/retention domains. Neither domain's index or clock substitutes for the other's:

- **H Protocol Admission Replay Horizon (Owner H + Owner I retention policy):** governs protocol-level receipt replay over the complete `HIdempotencyIdentity`. Its admission-relative boundary is `admitted_at + replay_horizon`, and its permanent non-evictable identity index preserves exact identity occupancy after the replay horizon. An expired H identity returns `IDEMPOTENCY_WINDOW_EXPIRED` and is never reusable; the H index is not an Event Store physical-dedup record.
- **E Event Store Physical Dedup Window (Owner E, `04-memory-compiler/phase-1-event-store-contract.md` §6):** governs physical Event Store submission deduplication using the persisted two-coordinate `dedup_retention_lower_bound = (commit_watermark_floor, origin_timestamp_utc_floor)`. The coordinates are independent and are compared only with their respective floors; cross-dimension comparisons are undefined. An entry is in-window only when both `entry.commit_watermark >= commit_watermark_floor` and `entry.origin_timestamp_utc >= origin_timestamp_utc_floor` (equality included). When an active entry is pruned below either floor, E retains the durable pruned-key tombstone `(producer_actor_ref, caller_idempotency_key, pruned_watermark)`, while the ingress gateway enforces non-reissuable attestation issuance per `(producer_actor_ref, caller_idempotency_key)`; it MUST NOT issue a second attestation for the same identity/key.

**Authoritative reconciliation and precedence rule (proposed):**

1. **Post-Forget precedence (Owner I):** after the required Scope authorization gate, once Forget is committed, `FORGOTTEN_TOMBSTONE` is the unconditional disposition across both domains. It overrides any H cached receipt or replay-horizon result and any E active entry, retention-floor result, or pruned-key tombstone; rejection is non-disclosing and MUST NOT resurrect data, re-execute work, or issue a receipt.
2. **Non-divergent expiry / floor alignment:** when an H-admitted submission maps to an E Event Store write, the H replay deadline `admitted_at + replay_horizon` MUST be bounded by the E dedup eligibility period derived from both corresponding coordinates of `dedup_retention_lower_bound`. Because `commit_watermark_floor` and `origin_timestamp_utc_floor` are independent dimensions, implementations MUST NOT compare or convert one coordinate into the other. At every mapped replay, E's original entry MUST still satisfy both `entry.commit_watermark >= commit_watermark_floor` and `entry.origin_timestamp_utc >= origin_timestamp_utc_floor`; H MUST NOT return a cached receipt beyond the point at which either coordinate makes that E entry ineligible. If the H deadline could outlive that eligibility, or either coordinate cannot be proven in-window, the flow MUST fall back to the durable pruned-key tombstone / non-reissuable attestation path and fail closed with `IDEMPOTENCY_WINDOW_EXPIRED`—never re-execute, silently re-append, or issue a duplicate effect. A pruned-key tombstone overrides any fresh timestamp or new `event_id`.
3. **Cross-boundary authority:** H owns protocol replay disposition (`IDEMPOTENCY_WINDOW_EXPIRED` versus a cached receipt); E owns Event Store physical deduplication and the pruned-key tombstone; Storage enforces atomic persistence of the mapped write and its dedup/receipt state. Any conflict between H replay state and an E pruned-key tombstone fails closed: E's tombstone prevents append, and H MUST NOT return a cached receipt or trigger re-execution. For an active E key, both retention coordinates are evaluated before digest comparison; for an absent key, the attested timestamp and next allocated watermark are checked against their respective floors before append.
4. **Draft status / co-sign:** this H/E reconciliation is a Draft / Candidate proposal only. It is not an operative cross-owner rule until Owner E and Owner H/I formally co-sign and the proposal is consolidated and ratified through the applicable governance process. Until then, the existing Owner E contract remains authoritative for E Event Store behavior, and this Draft MUST NOT claim to amend it.

**Injective H-to-E Physical Deduplication Key Projection Rule (Draft / Candidate):** H MUST NEVER forward the raw, unscoped client `idempotency_key` directly as the E Event Store physical deduplication key or pruned-key tombstone key. For every H-to-E handoff, the trusted boundary MUST derive `EPhysicalDedupKey` from the complete six-field `HIdempotencyIdentity` in its exact §2 tuple order, including all typed subcomponents of `authority_ref` (`authenticated_issuer`, authenticated `Principal`, `ProducerIdentity`, typed registry-issued `tool_ref`, and `security_domain`), the authenticated tenant and typed validated `ScopeContext`, `protocol_domain`, `operation_kind`, `key_profile`, and the exact raw `idempotency_key` bytes. The derivation MUST use the active Layer-09 canonical encoding and cryptographic profile, with an explicit H-to-E domain-separation tag and version; the E key MUST be the exact reversible encoding `EPhysicalDedupKey = "h2e:v1:" || base64url(UTF8(canonical_encode(HIdempotencyIdentity)))`, where `canonical_encode` is the active Layer-09 canonical, typed, length-delimited encoding in exact §2 tuple order; base64url encoding MUST preserve every byte without truncation or normalization and is injective. The active Layer-09 cryptographic profile MUST authenticate the gateway attestation binding this exact projected key to the complete original H tuple and immutable logical submission. Digest-only/truncated projections are forbidden, while E's authenticated `producer_actor_ref` remains independently authenticated under the Phase 1 Event Store contract. The gateway attestation MUST bind this projected key to the complete original H tuple and the immutable logical submission. Distinct six-field H tuples—including the same raw client key and same payload digest under different registered `tool_ref` values, tenant/scope bindings, protocol domains, operation kinds, or key profiles—MUST NEVER alias onto the same E reservation, physical dedup entry, cached receipt, or pruned-key tombstone. Projection/index matches MUST verify the complete canonical H tuple; a digest-only match without full-tuple verification is insufficient. If the full namespace cannot be preserved, the projection is unmapped or ambiguous, the active Layer-09 profile/encoding is unavailable, or a match cannot be verified exactly, the handoff MUST fail closed without E append, re-execution, duplicate effect, or cross-tool/cross-namespace receipt disclosure. This projection rule is part of this Draft / Candidate closure proposal only and remains pending formal Owner E + Owner H/I co-sign, consolidation, and ratification; it does not amend the existing Phase 1 Event Store contract before that process is complete.

### 6.3 Authorization re-evaluation and post-Forget tombstone

Before disclosing any existing receipt, status, result reference, or protected metadata, replay MUST re-evaluate current authorization, current issuer/key status, current tenant/scope permission, and the applicable current Forget Fence. A historically valid signature or receipt is not perpetual authorization. If current authorization or fence state is denied, stale, unknown, or unavailable, protected receipt content MUST NOT be disclosed.

After Forget, preserve only the minimum non-reconstructive tombstone required to prevent resurrection and unauthorized key reuse. A matching replay returns `FORGOTTEN_TOMBSTONE`, does not return payload bytes or protected receipt details, does not renew retention, and does not create a new ledger record. Tombstone retention follows the I-owned Forget/retention policy; physical erasure proof remains a separate Storage/Forget concern.

## 7. Deterministic error mapping

| Error code | Trigger | Required behavior |
|---|---|---|
| `CRYPTO_PROFILE_UNAVAILABLE` | `crypto_profile_id` unknown, unregistered, or profile service unavailable | Fail closed at Stage 1; zero ledger writes. |
| `SIGNATURE_INVALID` | Signature invalid; `kid` missing/mismatched; key revoked/expired; freshness or trust state invalid | Fail closed at Stage 1; zero ledger writes. |
| `IDEMPOTENCY_KEY_INVALID` | Key length/alphabet/profile/entropy-generation policy invalid | Fail closed at Stage 2; zero ledger writes. |
| `IDEMPOTENCY_CONFLICT` | Existing full tuple has a different immutable payload digest | Reject; preserve original receipt and zero ledger writes. |
| `IDEMPOTENCY_WINDOW_EXPIRED` | Replay falls outside the published retention lower bound | Reject; no re-append and zero ledger writes. |
| `FORGOTTEN_TOMBSTONE` | Matching idempotency identity has a Forget tombstone | Non-disclosing rejection; no resurrection and zero ledger writes. |

All unlisted authorization/scope failures remain fail-closed under the registered Layer-B/I error vocabulary; they MUST NOT be remapped to success or treated as an empty namespace.

## 8. Negative fail-closed test vectors

Every vector asserts the exact error code and the ledger write counter remains unchanged. For Stages 1–3, the test MUST additionally assert that the ledger was never opened for mutation.

| ID | Adversarial input | Expected result | Zero-write assertion |
|---|---|---|---|
| N-01 | Unknown `crypto_profile_id` or unavailable Layer-09 profile resolver | `CRYPTO_PROFILE_UNAVAILABLE` | Stage 1 rejects; ledger write count = 0. |
| N-02 | Invalid signature, absent/mismatched `kid`, or `REVOKED` key | `SIGNATURE_INVALID` | Stage 1 rejects; ledger write count = 0. |
| N-03 | Key shorter than 22 bytes (e.g., 21 bytes), longer than 128 bytes, invalid alphabet, or untrusted/non-CSPRNG generation profile | `IDEMPOTENCY_KEY_INVALID` | Stage 2 rejects; ledger write count = 0. |
| N-04 | Existing identical six-field tuple but different semantic payload digest | `IDEMPOTENCY_CONFLICT` | Stage 4 read-only conflict; no update/insert. |
| N-05 | Replay after published retention lower bound with no valid active record | `IDEMPOTENCY_WINDOW_EXPIRED` | Stage 4 read-only rejection; no re-append. |
| N-06 | Replay matching a forgotten identity/tombstone | `FORGOTTEN_TOMBSTONE` | Stage 4 read-only, non-disclosing rejection; no resurrection. |
| N-07 | Missing, unregistered, or unsupported request-digest Profile ID/version (`aimba:idempotency-request-digest:v1` mismatch/absent) | Fail-closed pre-ledger rejection (no default, fallback, or guessing) | Pre-ledger rejection; ledger never opened for mutation; ledger write count = 0. |
| N-08 | Cross-version request-digest comparison or persisted receipt referencing an unavailable digest Profile version | Fail-closed reject/quarantine; never compare equal or reinterpret under current version | Read-only rejection/quarantine; ledger write count = 0. |

## 9. Positive, race, and recovery checks

- Same authenticated `Principal` + same exact `idempotency_key` + different registered `tool_ref` values resolve to two independent full namespaces; neither request conflicts with, replays, discloses, nor mutates the other tool's receipt.
- Same tuple + same digest returns the original receipt and does not repeat the effect.
- Same raw caller key under a different authority, tenant/scope, operation kind, or key profile is a different six-field identity.
- Concurrent same-tuple/same-digest requests produce one reservation and one stable receipt; losers read the winner's receipt.
- Concurrent same-tuple/different-digest requests produce one winner and deterministic `IDEMPOTENCY_CONFLICT` for the other request.
- `ACTIVE` and policy-valid `RETIRING` keys follow the exact #2915 profile; `REVOKED` never succeeds.
- Replay after a permission change or Forget Fence advance is non-disclosing even if the original signature and receipt remain historically valid.
- An expired record or Forget tombstone never becomes a fresh insert through retry, recompile, new Attempt ID, or session rotation.

## 10. Informative 08 boundary and 7-question engineering gate

`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` remains Informative. It summarizes the six-field identity and validation sequence by reference only. It MUST NOT define a second namespace, digest profile, cryptographic authority, retention duration, or receipt schema. Layer-09 `#2915` remains the exclusive cryptographic authority; Layer-04 consumes its profile identifier and verification result.

Before acceptance, answer seven questions:

1. **Identity:** Is the exact six-field tuple complete and bound to all eight Layer-04 source inputs without omission?
2. **Trust:** Are issuer, Principal, ProducerIdentity, tool_ref, security_domain, tenant, and ScopeContext authenticated/validated before ledger access?
3. **Ordering:** Are all four stages serial, with no ledger mutation before stage 4?
4. **Fail-closed:** Do all negative fail-closed vectors (N-01 through N-08) return deterministic rejections and zero ledger writes?
5. **Integrity:** Does the payload digest cover all semantic effect fields and exclude attempt-only noise?
6. **Lifecycle:** Are receipt replay, retention expiry, current authorization, Forget Fence, and tombstone behavior consistent and non-reconstructive?
7. **Net complexity:** Does one tuple and one ordered pipeline replace scattered key comparisons, duplicated cryptographic policy, and independent replay rules?

## 11. Non-goals and acceptance

Non-goals: selecting cryptographic algorithms or trust roots; implementing key rotation; defining Storage DDL/WAL/replication; changing 09-security-governance; modifying Rust source; changing Layer-08 into a normative authority; or changing the separate compiler state machine.

Acceptance requires exact tuple mapping, key constraints, strict four-stage order, zero writes on all pre-ledger failures, all six error mappings and all negative fail-closed vectors (N-01 through N-08), payload digest coverage, retention lower bound, post-Forget tombstone rules, bilingual semantic parity, valid relative links, and no edits under `crates/**`, `scripts/ci/**`, or occupied files.
