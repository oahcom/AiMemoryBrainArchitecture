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
- Source revision: b5d74a73d3fc3de1299a7133c96157d61c9c8c93

# Candidate Serialization Profile (JCS/Unicode) & 16-Class Redacted ValidationReport Contract (CM15-04)

## 1. Scope, Owners, Invariants & Non-Overlap
- **Scope**: Closes `#3420` (`CM15-04`) freezing the deterministic candidate serialization profile (`aimba.cm.candidate-ser.v1.jcs`), dual-track Unicode preservation, and zero-echo redacted `ValidationReport` strictly aligned to the 16 canonical top-level error classes in `04-memory-compiler/compiler-overview.md` (L316). Zero overlap with `CM14` (`#3391`) and `#3398`.
- **Owners**: Primary `Owner E` (Memory Compiler); co-sign `Owner B` (Domain Model, dual-track text & unknown metadata) and `Owner H` (Security, zero-echo redaction & Unicode confusables).
- **Invariants**: Enforces `I-05`, `I-12`, `I-13`, `I-16`, and `I-23`/`I-24`. Stage-2 back-pointers into `04-memory-compiler/compiler-overview.md` are deferred until overlapping Open PRs merge.

## 2. `CandidateSerializationProfileV1` (`aimba.cm.candidate-ser.v1.jcs`)
- **Canonical Encoding (RFC 8785 JCS + RFC 7493 I-JSON)**:
  - Accepts ONLY valid BOM-free UTF-8. UTF-8 BOM, lone surrogates, duplicate object keys, non-finite numbers (`NaN`, `Infinity`, `-Infinity`), or integers outside IEEE 754 safe bounds `[-(2^53 - 1), 2^53 - 1]` MUST be hard-rejected.
- **Dual-Track Unicode Fidelity (`I-05`)**:
  - `surface_form_raw`: preserved code-point-exact; implicit NFKC rewriting is strictly FORBIDDEN.
  - `normalized_form_versioned`: `{ text, norm_profile, unicode_version, confusable_flag }` per Unicode UAX #15 and UTS #39 (used strictly for indexing, comparison, and confusable alerting).
- **Forward-Compatible Extension Bag**: `preserved_unknown_metadata` is immutable and MUST be included in canonical digest computation (`I-16`); silent dropping of unknown fields is FORBIDDEN.

## 3. `ValidationReportContract` (16 Canonical Error Classes & Zero-Echo Redaction)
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
  15. `SERIALIZATION_PROFILE_UNSUPPORTED` (sub-reasons: `SERIALIZATION_PROFILE_UNSUPPORTED/UNSAFE_INTEGER`, `SERIALIZATION_PROFILE_UNSUPPORTED/NON_FINITE_NUMBER`, `SERIALIZATION_PROFILE_UNSUPPORTED/UNKNOWN_PROFILE`)
  16. `RETRYABLE_DEPENDENCY_UNAVAILABLE`
- **Zero-Echo Redaction (`I-12`/`I-13`)**: Every report MUST set `redacted_for_caller_scope: true` and emit ONLY JSON Pointer field paths, canonical error class, sub-reason, and digest fingerprint; echoing raw payload fragments or cross-scope identifiers is strictly FORBIDDEN.

## 4. Falsifiable Verification Gates (`GATE-CM-SER-01..06`)
| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-CM-SER-01` | `aimba.cm.candidate-ser.v1.jcs` hard-rejects | Rejects UTF-8 BOM, lone surrogates, duplicate keys, `NaN`/`Inf`, and unsafe integers outside `[-(2^53-1), 2^53-1]`. |
| `GATE-CM-SER-02` | Dual-track Unicode fidelity (`I-05`) | Distinguishes `surface_form_raw` (no implicit NFKC) from `normalized_form_versioned` (`norm_profile`/`unicode_version`/`confusable_flag`). |
| `GATE-CM-SER-03` | Unknown metadata digest inclusion (`I-16`) | `preserved_unknown_metadata` is immutable and hashed into canonical digest. |
| `GATE-CM-SER-04` | 16-class error alignment | `100%` 1:1 alignment with `compiler-overview.md:316`; serialization errors nested strictly as sub-reasons. |
| `GATE-CM-SER-05` | Zero-echo redaction (`I-12`/`I-13`) | `redacted_for_caller_scope: true` mandatory; `0` raw payload fragments echoed. |
| `GATE-CM-SER-06` | Bilingual parity (`I-23`/`I-24`) | `100%` semantic and identifier alignment across `docs/en/` and `docs/zh-CN/`. |
