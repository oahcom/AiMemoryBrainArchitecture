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
      last_verification_note: null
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
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md"
---

- Source: [04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md](../../../04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md)
- Source revision: c11ad0610dd68476efa8e76bfdc154dc6d618c25

# Candidate Serialization Profile (JCS/Unicode) & 16-Class Redacted ValidationReport Contract (CM15-04)

## 1. Scope, Owners, Invariants & Non-Overlap
- **Scope**: Closes `#3420` (`CM15-04`) and forward-fixes the 3 P1 contract gaps identified after `#3616` (`88ec0983d2d39b085fe346dda07566c610d26a84`), freezing the deterministic candidate serialization profile (`aimba.cm.candidate-ser.v1.jcs`), dual-track Unicode normalization & UTS #39 confusable profile, exhaustive canonical collection & extension-bag ordering, and zero-echo caller-scoped redacted `ValidationReport` strictly aligned to the 16 canonical top-level error classes in `04-memory-compiler/compiler-overview.md` (§20.3, L316). Zero overlap with `CM14` (`#3391`) and `#3398`.
- **Owners**: Primary `Owner E` (Memory Compiler); co-sign `Owner B` (Domain Model, dual-track text & unknown metadata) and `Owner H` (Security, zero-echo redaction, scoped fingerprints & Unicode confusables), with `Owner I` governing scope-bound key lifecycle (`K_scope`).
- **Invariants**: Enforces `I-05` (source-evidence provenance via `surface_form_raw` and `raw_surface_digest`), `I-13` (explicit caller-scope isolation via zero-echo redaction and `scfp1:` scoped HMAC), `I-16` (idempotent retry determinism via frozen NFC, canonical collection ordering, and deterministic `canonical_candidate_digest`), and `I-23`/`I-24` (bilingual parity and traceable source revisions), strictly aligned with `00-governance/architecture-invariants.md`. Stage-2 back-pointers into `04-memory-compiler/compiler-overview.md` are deferred until overlapping Open PRs merge.

## 2. `CandidateSerializationProfileV1` (`aimba.cm.candidate-ser.v1.jcs`)
- **Canonical Encoding (RFC 8785 JCS + RFC 7493 I-JSON)**:
  - Accepts ONLY valid BOM-free UTF-8. UTF-8 BOM, lone surrogates, duplicate object keys, non-finite numbers (`NaN`, `Infinity`, `-Infinity`), integers outside IEEE 754 safe bounds `[-(2^53 - 1), 2^53 - 1]`, or JSON nesting depth exceeding `32` (normatively closed at `32` to bound recursive parser/canonicalizer stack frames and prevent serialization resource exhaustion while accommodating bounded `CandidateEnvelope` schemas; mapped fail-closed to `SERIALIZATION_PROFILE_UNSUPPORTED/MAX_DEPTH_EXCEEDED`) MUST be hard-rejected.
- **Dual-Track Unicode Fidelity & Frozen Normalization Profile (`I-05`/`I-16`)**:
  - `surface_form_raw`: Preserved code-point-exact as UTF-8; implicit NFKC/NFKD/NFD rewriting is strictly FORBIDDEN.
  - `normalized_form_versioned`: `{ text, norm_profile, unicode_version, uts39_profile, intrinsic_confusable_flag }` (strictly context-free and digest-participating) with every parameter normatively pinned in the v1 registry:
    - **Authoritative Version Registry (`v1`)**:
      - `norm_profile`: strictly `"aimba.unicode.nfc.v1"` (Unicode UAX #15 **NFC** only; NFD/NFKC/NFKD are FORBIDDEN).
      - `unicode_version`: strictly pinned to **`"15.1.0"`** (Unicode Standard `15.1.0`, UAX #15 NFC tables).
      - `uts39_profile`: strictly pinned to **`"aimba.uts39.v15.1.0.moderately-restrictive"`** (UTS #39 Revision `28` data files `confusables.txt`, `IdentifierStatus.txt`, and `IdentifierType.txt` for Unicode `15.1.0`; strictly bound to the UAX #31 Table 5 Recommended Scripts / UTS #39 default identifier profile with zero implementation-defined script or character exceptions).
      - **Version Compatibility & Upgrade Rule**: Silent fallback to host-OS locale/ICU defaults is FORBIDDEN. Future Unicode upgrades MUST allocate a new versioned profile ID (e.g., `aimba.unicode.nfc.v2`) and require explicit re-normalization; payloads normalized under different `unicode_version` values MUST NOT be silently treated as equivalent. Any unknown `norm_profile` or any `unicode_version`/`uts39_profile` not matching the v1 registry MUST be hard-rejected fail-closed (`SERIALIZATION_PROFILE_UNSUPPORTED/UNKNOWN_PROFILE` or `SERIALIZATION_PROFILE_UNSUPPORTED/UNSUPPORTED_UNICODE_VERSION`).
    - **Deterministic Two-Part `confusable_flag` Derivation**: Context-free character-policy evaluation and namespace-dependent collision evaluation are strictly separated as two pure functions:
      1. `intrinsic_confusable_flag = intrinsic_confusable(nfc_text, unicode_version="15.1.0", uts39_profile="aimba.uts39.v15.1.0.moderately-restrictive")`: evaluates `true` iff `nfc_text` (a) violates UTS #39 Revision `28` §5.2 **Moderately Restrictive** mixed-script rules evaluated strictly against Unicode `15.1.0` `Identifier_Status=Allowed`, `Script_Extensions`, and the UAX #31 Table 5 Recommended Scripts / default identifier profile with **zero implementation-defined exceptions**, OR (b) contains any `Default_Ignorable_Code_Point` or Bidi override/isolate control (`U+202A..U+202E`, `U+2066..U+2069`); otherwise `false`.
      2. `namespace_collision_flag = namespace_skeleton_collision(nfc_text, namespace_id, canonical_identifier_set, unicode_version="15.1.0")`: when `namespace_id` is non-null, computes UTS #39 §4 `skeleton(nfc_text)` (using Unicode `15.1.0` `confusables.txt`) and evaluates `true` iff there exists `existing_id` in the pre-sorted NFC `canonical_identifier_set(namespace_id)` such that `skeleton(nfc_text) == skeleton(existing_id)` and `nfc_text != existing_id`; when `namespace_id` is null or no collision exists, evaluates `false`.
      3. **Digest-Exclusion, Contextual Separation & Internal-Only Boundary**: `contextual_confusable_assessment = { namespace_id, namespace_snapshot_version, namespace_collision_flag, confusable_flag }` (where `confusable_flag = intrinsic_confusable_flag OR namespace_collision_flag`) is a separately versioned contextual validation output **strictly confined to independently authenticated internal admission metadata**; it MUST NOT be emitted in caller-visible `ValidationReport` (nor may any `namespace_id`, `namespace_snapshot_version`, `namespace_collision_flag`, or cross-scope collision signal be exposed to callers, preserving the §3 zero-echo non-disclosure boundary under `compiler-overview.md` §20.3 and `I-13`), and it is **strictly EXCLUDED from `normalized_form_versioned` and `canonical_candidate_digest`**. Consequently, mutating `canonical_identifier_set(namespace_id)` MUST NOT alter `canonical_candidate_digest`. Heuristic or model-guessed values are FORBIDDEN.
    - **Underlying Digest Algorithm & Pre- vs. Post-Normalization Digest Participation**: Both digests use **SHA-256** (exact 32-byte raw binary output; serialized in internal metadata as `"sha256:" || lowercase_hex(32 bytes)`):
      1. `raw_surface_digest = SHA-256(b"aimba.cm.raw-surface.v1\x00" || surface_form_raw_utf8_bytes)`: computed over pre-normalization UTF-8 bytes solely for provenance (`I-05`), pre-normalization raw byte-span verification (`raw_span_start_byte`/`raw_span_end_byte`), and lossless round-trip auditing.
      2. `canonical_candidate_digest = SHA-256(b"aimba.cm.canonical-candidate.v1\x00" || jcs_canonical_utf8_bytes)`: computed over the RFC 8785 JCS UTF-8 canonical byte stream in which every dual-track text field contributes ONLY its context-free **post-normalization** `normalized_form_versioned` tuple (`{ text, norm_profile, unicode_version, uts39_profile, intrinsic_confusable_flag }`), strictly excluding unnormalized `surface_form_raw` variance, `raw_surface_digest`, pre-normalization raw byte offsets (`raw_span_start_byte`/`raw_span_end_byte`), and mutable `contextual_confusable_assessment`. Canonically NFC-equivalent inputs (e.g., `U+00E9` vs. `U+0065 U+0301`) MUST therefore yield one unique deterministic `canonical_candidate_digest` independent of mutable namespace state, while `surface_form_raw` and `raw_surface_digest` remain preserved losslessly alongside it.
    - **Byte-Span Coordinate Basis (`span_start_byte` / `span_end_byte` vs. Pre-Normalization Raw Offsets)**:
      - All canonical byte-span fields participating in `canonical_candidate_digest` — specifically `span_start_byte` and `span_end_byte` in `entity_mentions[]` and `evidence_drafts[]` (both `@order: canonical-set`, where these coordinates also participate in canonical sort keys) as well as nested `evidence_drafts[*].segment_spans[]` (which strictly retains `@order: preserved` input order verbatim per the ordering table below and `GATE-CM-SER-03`, never sorted) — MUST be 0-based half-open `[start, end)` UTF-8 byte offsets over the **post-normalization NFC** text (`normalized_form_versioned.text` under `aimba.unicode.nfc.v1`, Unicode `15.1.0`), satisfying `0 <= span_start_byte <= span_end_byte <= len(utf8(nfc_text))` and aligned to UTF-8 code-point boundaries. Consequently, canonically NFC-equivalent inputs with differing raw UTF-8 byte lengths (e.g., `"caf\u00e9 latte"` 11 bytes vs. `"cafe\u0301 latte"` 12 bytes) MUST map to identical canonical `(span_start_byte, span_end_byte)` coordinates, identical `@order: canonical-set` sort order, and byte-identical `canonical_candidate_digest`.
      - Pre-normalization raw byte offsets over `surface_form_raw` (when retained for source provenance and lossless round-trip auditing alongside `raw_surface_digest`) MUST be carried in separate provenance-only fields (`raw_span_start_byte`/`raw_span_end_byte`), strictly bound to `surface_form_raw_utf8_bytes` and **strictly EXCLUDED** from `canonical_candidate_digest` and `@order: canonical-set` sort keys.
      - Any canonical `span_start_byte`/`span_end_byte` that is out of bounds for `utf8(nfc_text)`, inverted (`span_start_byte > span_end_byte`), non-UTF-8-boundary, or uses unnormalized NFD raw offsets that disagree with the NFC slice MUST be hard-rejected fail-closed with `DIGEST_OR_SPAN_MISMATCH`.
- **Canonical Collection Ordering (Beyond RFC 8785 Array Preservation)**:
  - Because RFC 8785 sorts object keys (UTF-16 code unit order) but preserves array order verbatim, every JSON array in `CandidateEnvelope` (`compiler-overview.md` §6.2) and its nested structures is normatively classified as either `@order: preserved` (input order preserved verbatim; re-sorting FORBIDDEN) or `@order: canonical-set` (recursively canonicalized and deterministically sorted before JCS emission and `canonical_candidate_digest` computation):

| Array Path (`CandidateEnvelope` §6.2 & Nested) | Classification | Canonical Sort-Key Tuple | Duplicate Policy |
| --- | --- | --- | --- |
| `source_event_refs[]` | `@order: canonical-set` | `(kind, id, version)` | `dedup-exact`; reject conflicting version on same `(kind, id)` (`MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`) |
| `scope_refs[]` | `@order: canonical-set` | `(scope_kind, scope_id)` | `dedup-exact`; reject conflicting payload on same `(scope_kind, scope_id)` (`MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`) |
| `propositions[]` | `@order: canonical-set` | `(proposition_id)` | `reject-duplicate-id` (`MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`); silent dedup FORBIDDEN |
| `entity_mentions[]` | `@order: canonical-set` | `(span_start_byte, span_end_byte, mention_id)` *(NFC byte offsets)* | `dedup-exact`; reject conflicting `mention_id` (`MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`) |
| `relation_proposals[]` | `@order: canonical-set` | `(subject_ref, predicate, object_ref, proposal_id)` | `dedup-exact`; reject conflicting `proposal_id` (`MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`) |
| `evidence_drafts[]` | `@order: canonical-set` | `(source_ref, span_start_byte, span_end_byte, evidence_id)` *(NFC byte offsets)* | `dedup-exact`; reject conflicting `evidence_id` (`MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`) |
| `temporal_qualifications[]` | `@order: canonical-set` | `(qualifier_kind, interval_start, interval_end, precision)` | `dedup-exact` |
| `uncertainty[]` | `@order: canonical-set` | `(target_path, uncertainty_kind)` | `dedup-exact` |
| `unresolved_questions[]` | `@order: canonical-set` | `(nfc_text)` | `dedup-exact` |
| `provenance_draft.stage_chain[]` | `@order: preserved` | N/A (preserve verbatim) | Preserve verbatim |
| `evidence_drafts[*].segment_spans[]` | `@order: preserved` | N/A (preserve verbatim) | Preserve verbatim |
| `propositions[*].ordered_arguments[]` | `@order: preserved` | N/A (preserve verbatim) | Preserve verbatim |
| `preserved_unknown_metadata.**[*]` | `@order: preserved` (default) | N/A unless pinned descriptor | Preserve verbatim |

  - **Deterministic Sort-Key Tuple Encoding & Tie-Breaking**: For `@order: canonical-set`, every sort-key component (scalar or structured) is encoded with a 1-byte type tag establishing a universal total order (`0x00 < 0x01 < 0x02 < 0x03 < 0x04 < 0x05`):
    - `0x00` = missing field (0 payload bytes); `0x01` = JSON `null` (0 payload bytes); `0x02` = boolean (`0x00` false < `0x01` true); `0x03` = RFC 8785 finite IEEE 754 `binary64` number (equivalent JSON spellings such as `1`, `1.0`, `1e0` parse to identical `binary64` bits; `-0.0` canonicalized to `+0.0`), serialized as exact 8-byte order-preserving big-endian `u64_be(encoded)` where `bits = to_be_u64(f64)` and `encoded = (~bits & 0xFFFFFFFFFFFFFFFF)` if `bits >> 63 == 1` (negative) else `(bits ^ 0x8000000000000000)` (non-negative), compared strictly by unsigned byte lexicographical order; `0x04` = NFC UTF-8 string (`u32_be(utf8_byte_len) || utf8_bytes`, unsigned byte lexicographical order); `0x05` = structured JSON object or array (including typed reference components such as `subject_ref`, `object_ref`, and `source_ref` in `relation_proposals[]` / `evidence_drafts[]`), recursively canonicalized (NFC strings, §2 collection ordering, and RFC 8785 JCS key sorting) and encoded as `u32_be(len(jcs_utf8_bytes)) || jcs_utf8_bytes` compared by unsigned byte lexicographical order.
    - Composite tuples compare lexicographically component-by-component: first by 1-byte `type_tag` (`0x00..0x05`), then by the type-specific payload order above. Equal primary key tuples tie-break strictly by ascending unsigned byte order of the element's full RFC 8785 JCS UTF-8 bytes (`jcs_bytes`). Runtime hash-map iteration order or unstable sorts are FORBIDDEN.
  - **Duplicate Handling**: `dedup-exact` removes elements with identical full `jcs_bytes`; `reject-duplicate-id` and conflicting-key rules hard-reject with `MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`.
- **Forward-Compatible Extension Bag (`preserved_unknown_metadata`, `I-05`/`I-16`)**:
  - `preserved_unknown_metadata` is the serialization-layer top-level optional JSON object member (`"preserved_unknown_metadata"`, defaulting to `{}` when absent; Stage-2 back-pointer addition to `compiler-overview.md` §6.2 deferred per §1) on the serialized `CandidateEnvelope` wire/JCS representation. It is immutable, enters the canonical JCS serialization boundary verbatim as a top-level key, and MUST be included in `canonical_candidate_digest`; silent dropping of unknown fields is FORBIDDEN.
  - Inside `preserved_unknown_metadata`, all nested JSON objects (within the normative total JSON nesting depth bound `<= 32` enforced for bounded recursion/stack-frame safety and serialization resource-exhaustion protection; depth `> 32` hard-rejected with `SERIALIZATION_PROFILE_UNSUPPORTED/MAX_DEPTH_EXCEEDED`) MUST be recursively key-sorted per RFC 8785 JCS with duplicate keys hard-rejected (`MALFORMED_SOURCE/DUPLICATE_KEY`).
  - All nested JSON arrays inside `preserved_unknown_metadata` MUST default to `@order: preserved`; opting an extension array into `@order: canonical-set` is permitted ONLY via a versioned, integrity-pinned extension descriptor `(extension_id, extension_version, descriptor_sha256)` registered in the active serialization profile. Any unregistered or digest-mismatched descriptor MUST be hard-rejected fail-closed (`SERIALIZATION_PROFILE_UNSUPPORTED/UNREGISTERED_EXTENSION_DESCRIPTOR`).

## 3. `ValidationReportContract` (16 Canonical Error Classes, Zero-Echo Redaction & Scoped Fingerprints)
- **Six Dispositions**: `ACCEPTED | ACCEPTED_WITH_WARNINGS | REJECTED_PERMANENT | REJECTED_RETRYABLE | QUARANTINED | DEFERRED`.
- **16 Canonical Top-Level Error Classes** (strictly bound to `compiler-overview.md:316`; parallel top-level error codes are FORBIDDEN):
  1. `EMPTY_INPUT`
  2. `MALFORMED_SOURCE` (sub-reasons: `MALFORMED_SOURCE/UTF8_BOM`, `MALFORMED_SOURCE/LONE_SURROGATE`, `MALFORMED_SOURCE/DUPLICATE_KEY`, `MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`, `MALFORMED_SOURCE/INVALID_JSON`)
  3. `UNSUPPORTED_CONTENT_TYPE/SCHEMA_VERSION`
  4. `MISSING_REQUIRED_FIELD`
  5. `DIGEST_OR_SPAN_MISMATCH`
  6. `INVALID_TYPED_REFERENCE`
  7. `SCOPE_MISMATCH`
  8. `AMBIGUOUS_OR_UNRESOLVED`
  9. `MISSING_EVIDENCE_OR_PROVENANCE`
  10. `IDEMPOTENCY_CONFLICT`
  11. `STALE_PERMISSION_EPOCH`
  12. `FORGET_FENCE_BLOCKED`
  13. `CANONICAL_VERSION_CONFLICT`
  14. `ADR_MAPPING_BLOCKED`
  15. `SERIALIZATION_PROFILE_UNSUPPORTED` (sub-reasons: `SERIALIZATION_PROFILE_UNSUPPORTED/UNSAFE_INTEGER`, `SERIALIZATION_PROFILE_UNSUPPORTED/NON_FINITE_NUMBER`, `SERIALIZATION_PROFILE_UNSUPPORTED/UNKNOWN_PROFILE`, `SERIALIZATION_PROFILE_UNSUPPORTED/UNSUPPORTED_UNICODE_VERSION`, `SERIALIZATION_PROFILE_UNSUPPORTED/UNREGISTERED_EXTENSION_DESCRIPTOR`, `SERIALIZATION_PROFILE_UNSUPPORTED/MAX_DEPTH_EXCEEDED`)
  16. `RETRYABLE_DEPENDENCY_UNAVAILABLE`
- **Zero-Echo Redaction (`I-13`)**: Every caller-visible `ValidationReport` MUST set `redacted_for_caller_scope: true` and emit ONLY JSON Pointer field paths, canonical error class, sub-reason, and a caller-scoped `digest_fingerprint`. Echoing raw payload fragments, cross-scope identifiers, or any internal `contextual_confusable_assessment` field (`namespace_id`, `namespace_snapshot_version`, `namespace_collision_flag`, or cross-scope collision signals — all strictly confined to independently authenticated internal admission metadata) is strictly FORBIDDEN, maintaining strict alignment with `compiler-overview.md` §20.3 and `I-13`.
- **Caller-Scope Domain-Separated Digest Fingerprint & Offline-Guessing Resistance**:
  - **Authority Alignment**: `compiler-overview.md` §20.3 establishes the normative non-disclosure boundary (error details MUST NOT disclose protected content or object existence beyond caller authority). This contract (`CM15-04`) defines the concrete cryptographic fingerprint profile implementing that boundary for `ValidationReport`.
  - **Prohibition on Bare Digests**: Emitting bare, unkeyed, or globally cross-scope linkable digests (such as raw `SHA-256(payload)` or raw `canonical_candidate_digest`) in `ValidationReport` is strictly FORBIDDEN.
  - **Unambiguous Byte-Level HMAC-SHA-256 Construction**: Every `digest_fingerprint` emitted in `ValidationReport` MUST be computed using `HMAC-SHA-256(K_scope, M)` where `M` uses unambiguous **4-byte unsigned big-endian (`u32_be`) UTF-8 byte lengths**:
    `M = u32_be(byte_len(domain_tag)) || domain_tag || u32_be(byte_len(key_version_id)) || utf8(key_version_id) || u32_be(byte_len(caller_scope_id)) || utf8(caller_scope_id) || u32_be(byte_len(digest_kind)) || utf8(digest_kind) || u32_be(32) || raw_digest_bytes`
    - `domain_tag`: exact ASCII bytes `b"aimba.validation.fingerprint.v1"` (31 bytes).
    - `key_version_id`: ASCII key-epoch token matching `^[a-z0-9._-]{1,32}$` (e.g., `"kv1"`), cryptographically bound into `M`.
    - `caller_scope_id`: authenticated non-empty UTF-8 scope identifier from ingress/security context (`Owner I`), UTF-8 byte length `1..=256`.
    - `digest_kind`: closed ASCII registry — ONLY `"canonical_candidate_digest"`, `"raw_surface_digest"`, or `"evidence_span_digest"` (any unknown value MUST be rejected fail-closed).
    - `raw_digest_bytes`: exact 32-byte raw binary `SHA-256` output (NOT hex ASCII) of the referenced digest.
    - **Output Encoding**: `digest_fingerprint = "scfp1:" || key_version_id || ":" || lowercase_hex(HMAC-SHA-256(K_scope, M))` (full 256-bit / 64 lowercase hex chars; truncation is FORBIDDEN).
  - **Scope-Key Lifecycle (`K_scope`) & Security Guarantees**:
    - `K_scope` is a non-exportable, server-held secret key (`>= 256`-bit entropy) uniquely bound to `(caller_scope_id, key_version_id)` under `Owner I` / `Owner H` KMS, never derived from caller-supplied material or shared across scopes.
    - Identical payloads across distinct `caller_scope_id` values yield cryptographically unlinkable fingerprints; because `K_scope` is secret, offline dictionary/existence probing of low-entropy payloads is computationally infeasible.
    - `digest_fingerprint` is diagnostic-only (never a canonical identity key); key rotation allocates a new `key_version_id` without breaking candidate identity.
    - **Fail-Closed on Missing Scope/Key**: If `caller_scope_id` is unverified or `K_scope` is missing/revoked/unavailable, the compiler MUST NOT fall back to an unkeyed hash or shared key; it MUST emit `digest_fingerprint: null` or fail closed with `SCOPE_MISMATCH` / `RETRYABLE_DEPENDENCY_UNAVAILABLE`.

## 4. Falsifiable Verification Gates (`GATE-CM-SER-01..06`) & Conformance Assertions
| Gate ID | Verification Target | Normative Pass Criterion & Falsifiable Test Vector |
| --- | --- | --- |
| `GATE-CM-SER-01` | `aimba.cm.candidate-ser.v1.jcs` hard-rejects | Rejects UTF-8 BOM (`EF BB BF`), lone surrogates (`\uD800`), duplicate object keys, `NaN`/`Inf`, integers outside `[-(2^53-1), 2^53-1]`, unknown `norm_profile`, `unicode_version != "15.1.0"`, `uts39_profile != "aimba.uts39.v15.1.0.moderately-restrictive"` (`SERIALIZATION_PROFILE_UNSUPPORTED/UNKNOWN_PROFILE`), unregistered extension descriptors, and JSON nesting depth `> 32` (depth `= 32` passes; depth `= 33` MUST hard-reject with `SERIALIZATION_PROFILE_UNSUPPORTED/MAX_DEPTH_EXCEEDED`). |
| `GATE-CM-SER-02` | Frozen Unicode `15.1.0` provenance, NFC span basis & digest determinism (`I-05`/`I-16`) | Input pair `"caf\u00e9"` (NFC) vs. `"cafe\u0301"` (NFD) MUST preserve distinct `surface_form_raw` & `raw_surface_digest` while producing byte-identical `canonical_candidate_digest`. **Span-Bearing `CandidateEnvelope` Vector**: NFC input `"caf\u00e9 latte"` (11 UTF-8 bytes) vs. NFD input `"cafe\u0301 latte"` (12 UTF-8 bytes) carrying `entity_mentions[]`, `evidence_drafts[]`, and nested `evidence_drafts[*].segment_spans[]` spans over `"caf\u00e9"` and `"latte"` MUST both canonicalize to NFC byte offsets `[0, 5)` and `[6, 11)` (preserving distinct `raw_span_start_byte`/`raw_span_end_byte` `[0, 5)`/`[6, 11)` vs. `[0, 6)`/`[7, 12)` exclusively outside the canonical digest), produce identical `@order: canonical-set` ordering for `entity_mentions[]`/`evidence_drafts[]` while strictly preserving input order (`@order: preserved`) for nested `evidence_drafts[*].segment_spans[]`, and yield byte-identical `canonical_candidate_digest`; submitting unnormalized NFD offsets (e.g., `[7, 12)` against the 11-byte NFC text) or non-UTF-8-boundary offsets MUST hard-reject fail-closed with `DIGEST_OR_SPAN_MISMATCH`. Input `"p\u0430ypal"` (Cyrillic `U+0430` mixed with Latin) MUST yield `intrinsic_confusable_flag=true` and `confusable_flag=true`; Bidi override `U+202E` MUST yield `intrinsic_confusable_flag=true`. Mutating `canonical_identifier_set(namespace_id)` to add a skeleton-colliding ID MUST flip internal admission metadata `contextual_confusable_assessment.namespace_collision_flag` (`false -> true`) while keeping `canonical_candidate_digest` byte-identical and omitting all `contextual_confusable_assessment` fields from caller-visible `ValidationReport`. |
| `GATE-CM-SER-03` | Exhaustive collection ordering & extension bag determinism (`I-05`/`I-16`) | Reversing ANY of the 9 `@order: canonical-set` paths (`source_event_refs[]`, `scope_refs[]`, `propositions[]`, `entity_mentions[]`, `relation_proposals[]`, `evidence_drafts[]`, `temporal_qualifications[]`, `uncertainty[]`, `unresolved_questions[]`) MUST yield byte-identical `canonical_candidate_digest`; reversing ANY of the 3 explicit `@order: preserved` nested paths (`provenance_draft.stage_chain[]`, `evidence_drafts[*].segment_spans[]`, `propositions[*].ordered_arguments[]`) or `preserved_unknown_metadata.ext_list[]` MUST yield distinct `canonical_candidate_digest`; exact duplicates on every `dedup-exact` path MUST deduplicate to byte-identical `canonical_candidate_digest`, while duplicate `proposition_id` (`reject-duplicate-id`) or conflicting versions/payloads on `source_event_refs[]`, `scope_refs[]`, `entity_mentions[]`, `relation_proposals[]`, or `evidence_drafts[]` MUST reject with `MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`. Sort-key comparator conformance vector MUST assert byte-for-byte encoded equality and strict ascending unsigned byte lexicographical order across all six type tags (`0x00..0x05`): `missing (00) < null (01) < false (0200) < true (0201) < -1e308 (03001e330c7a14375f) < -1.5 (034007ffffffffffff) < -1 (03400fffffffffffff) < -0.0 == 0.0 (038000000000000000) < 0.5 (03bfe0000000000000) < 1 == 1.0 == 1e0 (03bff0000000000000) < 1e308 (03ffe1ccf385ebc8a0) < "a" (040000000161) < {"id":"r1","kind":"entity"} (050000001b7b226964223a227231222c226b696e64223a22656e74697479227d) < {"id":"r2","kind":"entity"} (050000001b7b226964223a227232222c226b696e64223a22656e74697479227d)`. |
| `GATE-CM-SER-04` | 16-class error alignment | `100%` 1:1 alignment with `compiler-overview.md:316`; zero parallel top-level error classes; all serialization/Unicode/duplicate/extension/depth errors nested strictly as sub-reasons. |
| `GATE-CM-SER-05` | Zero-echo redaction & `scfp1:` scoped HMAC (`I-13`, §20.3) | `redacted_for_caller_scope: true` mandatory; `0` raw payload fragments echoed; `0` bare SHA-256 digests emitted; identical 32-byte `raw_digest_bytes` under `caller_scope_id="scope-a"` vs. `"scope-b"` MUST produce distinct `scfp1:<kv>:<64-hex>` values; missing `K_scope` MUST fail closed (`digest_fingerprint: null` / `RETRYABLE_DEPENDENCY_UNAVAILABLE`). **Zero-Echo Negative Assertion**: when a candidate triggers a namespace skeleton collision (`contextual_confusable_assessment.namespace_collision_flag=true` in internal admission metadata), caller-visible `ValidationReport` MUST contain `0` occurrences of `contextual_confusable_assessment`, `namespace_id`, `namespace_snapshot_version`, `namespace_collision_flag`, or any cross-scope collision signal, and MUST expose an identical caller-visible report surface regardless of whether a colliding identifier exists in another namespace. **Known-Answer Vector (KAT)**: test `K_scope=0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef` (32B), `key_version_id="kv1"`, `caller_scope_id="scope-a"`, `digest_kind="canonical_candidate_digest"`, `raw_digest_bytes=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` (`SHA-256(b"")`, 32B) MUST serialize exact 119-byte `M=0000001f61696d62612e76616c69646174696f6e2e66696e6765727072696e742e7631000000036b76310000000773636f70652d610000001a63616e6f6e6963616c5f63616e6469646174655f64696765737400000020e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` and produce exact `digest_fingerprint="scfp1:kv1:03c03ce5ed2c2ea54765a74757f3ea97fea1611650aa75483af60615b0d24702"`. |
| `GATE-CM-SER-06` | Bilingual parity (`I-23`/`I-24`) | `100%` semantic, identifier, metadata-key (`archival_reason`), and `Source revision` / `源版本` blob SHA alignment across `docs/en/` and `docs/zh-CN/`. |
