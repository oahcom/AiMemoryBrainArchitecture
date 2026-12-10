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
      archived_reason: null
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
- Source revision: 5406619156742ef014d50382c36d37d475a2a342

# Candidate Serialization Profile (JCS/Unicode) & 16-Class Redacted ValidationReport Contract (CM15-04)

## 1. Scope, Owners, Invariants & Non-Overlap
- **Scope**: Closes `#3420` (`CM15-04`) and forward-fixes the 3 P1 contract gaps identified after `#3616` (`88ec0983d2d39b085fe346dda07566c610d26a84`), freezing the deterministic candidate serialization profile (`aimba.cm.candidate-ser.v1.jcs`), dual-track Unicode normalization & confusable profile, canonical collection & extension-bag ordering, and zero-echo caller-scoped redacted `ValidationReport` strictly aligned to the 16 canonical top-level error classes in `04-memory-compiler/compiler-overview.md` (§20.3, L316). Zero overlap with `CM14` (`#3391`) and `#3398`.
- **Owners**: Primary `Owner E` (Memory Compiler); co-sign `Owner B` (Domain Model, dual-track text & unknown metadata) and `Owner H` (Security, zero-echo redaction, scoped fingerprints & Unicode confusables), with `Owner I` governing scope-bound key lifecycle (`K_scope`).
- **Invariants**: Enforces `I-05`, `I-12`, `I-13`, `I-16`, `I-22`, and `I-23`/`I-24`. Stage-2 back-pointers into `04-memory-compiler/compiler-overview.md` are deferred until overlapping Open PRs merge.

## 2. `CandidateSerializationProfileV1` (`aimba.cm.candidate-ser.v1.jcs`)
- **Canonical Encoding (RFC 8785 JCS + RFC 7493 I-JSON)**:
  - Accepts ONLY valid BOM-free UTF-8. UTF-8 BOM, lone surrogates, duplicate object keys, non-finite numbers (`NaN`, `Infinity`, `-Infinity`), integers outside IEEE 754 safe bounds `[-(2^53 - 1), 2^53 - 1]`, or JSON nesting depth exceeding `32` (`[TO_VALIDATE]`) MUST be hard-rejected.
- **Dual-Track Unicode Fidelity & Frozen Normalization Profile (`I-05`)**:
  - `surface_form_raw`: Preserved code-point-exact as UTF-8; implicit NFKC/NFKD/NFD rewriting is strictly FORBIDDEN.
  - `normalized_form_versioned`: `{ text, norm_profile, unicode_version, uts39_profile, confusable_flag }` with every parameter frozen:
    - **Allowed Normalization Form**: `norm_profile` is strictly frozen to `"aimba.unicode.nfc.v1"` (Unicode UAX #15 **NFC** only; NFD/NFKC/NFKD are FORBIDDEN in `v1`). Any unknown or unsupported `norm_profile` MUST be hard-rejected (`SERIALIZATION_PROFILE_UNSUPPORTED/UNKNOWN_PROFILE`).
    - **Unicode Version Pinning & Compatibility**: `unicode_version` MUST declare an exact pinned Unicode Standard version (`MAJOR.MINOR.PATCH`, e.g., `"15.1.0"`, pinned per profile revision); silent fallback to host-OS locale/ICU defaults is FORBIDDEN. Artifacts normalized under different `unicode_version` values MUST NOT be silently treated as equivalent without explicit re-normalization under the target pinned version; unsupported or unpinned versions MUST be hard-rejected (`SERIALIZATION_PROFILE_UNSUPPORTED/UNSUPPORTED_UNICODE_VERSION`).
    - **UTS #39 Confusable Profile & Deterministic `confusable_flag`**: Confusable detection is frozen to `"aimba.uts39.skeleton-mixed-script.v1"` using UTS #39 `confusables.txt` pinned to the exact same `unicode_version`. `confusable_flag` MUST be derived deterministically as a pure function of `(text, unicode_version, uts39_profile)`: `true` iff (1) `skeleton(text)` collides with a distinct canonical identifier/reference in the candidate's declared namespace, OR (2) `text` violates UTS #39 Moderately Restrictive mixed-script rules or contains `Default_Ignorable_Code_Point` / Bidi override/isolate controls (`U+202A..U+202E`, `U+2066..U+2069`); otherwise `false`. Heuristic or model-guessed `confusable_flag` values are FORBIDDEN.
    - **Pre- vs. Post-Normalization Digest Participation**: Two domain-separated digests are frozen so byte-exact provenance (`I-05`) and equivalence determinism coexist unambiguously:
      1. `raw_surface_digest`: Computed over pre-normalization `surface_form_raw` UTF-8 bytes (domain prefix `"aimba.cm.raw-surface.v1\0"`) solely for provenance, byte-span verification, and lossless round-trip auditing.
      2. `canonical_candidate_digest`: Computed over the RFC 8785 JCS canonical byte stream (domain prefix `"aimba.cm.canonical-candidate.v1\0"`) in which every dual-track text field contributes its **post-normalization** `normalized_form_versioned` tuple (excluding unnormalized `surface_form_raw` variance). Canonically NFC-equivalent inputs (e.g., `U+00E9` vs. `U+0065 U+0301`) MUST therefore yield one unique deterministic `canonical_candidate_digest`, while `surface_form_raw` and `raw_surface_digest` remain preserved losslessly alongside it.
- **Canonical Collection Ordering (Beyond RFC 8785 Array Preservation)**:
  - Because RFC 8785 sorts object keys (UTF-16 code unit order) but preserves array order verbatim, every JSON array in the candidate schema MUST be explicitly classified as either:
    - **Ordered Array (`@order: preserved`)**: Element order is semantically significant (e.g., token sequences, ordered provenance chains, span offset lists). Serializers MUST preserve input order verbatim; re-sorting is FORBIDDEN.
    - **Logically Unordered Set (`@order: canonical-set`)**: Element order carries no semantics (e.g., tags, scope refs, qualifier sets, unresolved-reason sets, entity mention sets). Before JCS emission and `canonical_candidate_digest` computation, serializers MUST recursively canonicalize each element and sort elements deterministically:
      1. **Primary Sort Key**: Where the schema declares an explicit scalar key tuple (e.g., `(ref_kind, ref_id)`), sort ascending by UTF-8 byte lexicographical order of each key component; otherwise sort ascending by UTF-8 byte lexicographical order of the element's full JCS-canonicalized UTF-8 byte string (`jcs_bytes`).
      2. **Deterministic Tie-Breaking & Deduplication**: When primary key components are equal, break ties strictly by ascending UTF-8 byte lexicographical order of full `jcs_bytes`, and deduplicate exact canonical byte duplicates for pure sets (or hard-reject where schema forbids duplicate keys). Runtime hash-map iteration order or unstable sorts are FORBIDDEN.
- **Forward-Compatible Extension Bag (`preserved_unknown_metadata`, `I-16`)**:
  - `preserved_unknown_metadata` is immutable and MUST be included in `canonical_candidate_digest`; silent dropping of unknown fields is FORBIDDEN.
  - Inside `preserved_unknown_metadata`, all nested JSON objects (at arbitrary depth `<= 32` `[TO_VALIDATE]`) MUST be recursively key-sorted per RFC 8785 JCS with duplicate keys hard-rejected (`MALFORMED_SOURCE/DUPLICATE_KEY`). All nested JSON arrays inside `preserved_unknown_metadata` MUST default to order-preserving (`@order: preserved`) unless an explicit future extension descriptor declares `@order: canonical-set`; silent re-ordering of unknown arrays is FORBIDDEN.

## 3. `ValidationReportContract` (16 Canonical Error Classes, Zero-Echo Redaction & Scoped Fingerprints)
- **Six Dispositions**: `ACCEPTED | ACCEPTED_WITH_WARNINGS | REJECTED_PERMANENT | REJECTED_RETRYABLE | QUARANTINED | DEFERRED`.
- **16 Canonical Top-Level Error Classes** (strictly bound to `compiler-overview.md:316`; parallel top-level error codes are FORBIDDEN):
  1. `EMPTY_INPUT`
  2. `MALFORMED_SOURCE` (sub-reasons: `MALFORMED_SOURCE/UTF8_BOM`, `MALFORMED_SOURCE/LONE_SURROGATE`, `MALFORMED_SOURCE/DUPLICATE_KEY`, `MALFORMED_SOURCE/INVALID_JSON`)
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
  15. `SERIALIZATION_PROFILE_UNSUPPORTED` (sub-reasons: `SERIALIZATION_PROFILE_UNSUPPORTED/UNSAFE_INTEGER`, `SERIALIZATION_PROFILE_UNSUPPORTED/NON_FINITE_NUMBER`, `SERIALIZATION_PROFILE_UNSUPPORTED/UNKNOWN_PROFILE`, `SERIALIZATION_PROFILE_UNSUPPORTED/UNSUPPORTED_UNICODE_VERSION`, `SERIALIZATION_PROFILE_UNSUPPORTED/MAX_DEPTH_EXCEEDED`)
  16. `RETRYABLE_DEPENDENCY_UNAVAILABLE`
- **Zero-Echo Redaction (`I-12`/`I-13`)**: Every report MUST set `redacted_for_caller_scope: true` and emit ONLY JSON Pointer field paths, canonical error class, sub-reason, and a caller-scoped `digest_fingerprint`; echoing raw payload fragments or cross-scope identifiers is strictly FORBIDDEN.
- **Caller-Scope Domain-Separated Digest Fingerprint & Offline-Guessing Resistance (`compiler-overview.md` §20.3)**:
  - Emitting bare, unkeyed, or globally cross-scope linkable digest fingerprints (such as raw `SHA-256(payload)` or raw `canonical_candidate_digest`) in `ValidationReport` is strictly FORBIDDEN.
  - Every `digest_fingerprint` emitted in `ValidationReport` MUST be derived via a keyed PRF (`HMAC-SHA-256`) bound to the authenticated `caller_scope_id` and a non-exportable, server-held, per-scope secret key `K_scope` (minimum 256-bit entropy, derived/rotated under `Owner I` / `Owner H` KMS):
    `digest_fingerprint = "scfp1:" || hex(HMAC-SHA-256(K_scope, "aimba.validation.fingerprint.v1\0" || len(caller_scope_id) || caller_scope_id || "\0" || digest_kind || "\0" || raw_digest))`
  - **Security Guarantees**: (1) Identical underlying payloads across distinct `caller_scope_id` values produce cryptographically unlinkable fingerprints; (2) because `K_scope` is secret and non-exportable, offline dictionary/existence probing against low-entropy payloads (e.g., short strings, dates, enums, identifiers) is computationally infeasible; (3) `digest_fingerprint` is diagnostic-only (never a canonical identity key) so `K_scope` rotation does not break candidate identity.
  - **Fail-Closed on Missing Scope/Key**: If `caller_scope_id` is unverified or `K_scope` is unavailable, the compiler MUST NEVER fall back to an unkeyed hash; it MUST emit `digest_fingerprint: null` or fail closed with `SCOPE_MISMATCH` / `RETRYABLE_DEPENDENCY_UNAVAILABLE`.

## 4. Falsifiable Verification Gates (`GATE-CM-SER-01..06`)
| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-CM-SER-01` | `aimba.cm.candidate-ser.v1.jcs` hard-rejects | Rejects UTF-8 BOM, lone surrogates, duplicate keys, `NaN`/`Inf`, unsafe integers outside `[-(2^53-1), 2^53-1]`, unknown `norm_profile`, unsupported `unicode_version`, and nesting depth `> 32` (`[TO_VALIDATE]`). |
| `GATE-CM-SER-02` | Frozen dual-track Unicode & digest determinism (`I-05`) | Preserves `surface_form_raw` (no implicit NFKC, `raw_surface_digest`); enforces `aimba.unicode.nfc.v1`, pinned `unicode_version`, deterministic UTS #39 `confusable_flag` (`aimba.uts39.skeleton-mixed-script.v1`), and identical `canonical_candidate_digest` for NFC-equivalent inputs. |
| `GATE-CM-SER-03` | Canonical collection ordering & extension bag (`I-16`) | Enforces `@order: preserved` vs. `@order: canonical-set` (primary key + JCS-byte tie-breaking); `preserved_unknown_metadata` is immutable, recursively JCS-sorted for objects, order-preserving for unknown arrays, and hashed into `canonical_candidate_digest`. |
| `GATE-CM-SER-04` | 16-class error alignment | `100%` 1:1 alignment with `compiler-overview.md:316`; all serialization/Unicode/depth errors nested strictly as sub-reasons. |
| `GATE-CM-SER-05` | Zero-echo redaction & scoped fingerprint (`I-12`/`I-13`, §20.3) | `redacted_for_caller_scope: true` mandatory; `0` raw payload fragments echoed; `0` bare/unkeyed global digests; `digest_fingerprint` strictly `scfp1:` HMAC-SHA-256 keyed by `K_scope` + `caller_scope_id` (fail-closed on missing scope/key). |
| `GATE-CM-SER-06` | Bilingual parity (`I-23`/`I-24`) | `100%` semantic, identifier, and `Source revision` / `源版本` blob SHA alignment across `docs/en/` and `docs/zh-CN/`. |
