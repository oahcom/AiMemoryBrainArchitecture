---
title: Engineering Memory Provenance Profile & Canonical Vectors Contract
status: Active
owner: Owner H
version: 1.0.0
last_updated: 2026-12-10
domain: protocol
role: normative-standard
lifecycle:
  archival:
    archived_date: null
    archival_reason: null
    archival_reference: null
authority:
  canonical_status: Non-Canonical
  canonical_conflict_status: None
  normative_status: Normative
bilingual_counterpart:
  source: 08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md
  en: docs/en/08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md
  zh-CN: docs/zh-CN/08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md
---

- Source: [Normative source specification](../../../08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md)
- Source revision: e9b5b4d16f6c8e00dfa842adbc734b532697c96b

# Engineering Memory Provenance Profile & Canonical Vectors Contract (PG5-05)

## 1. Scope, Closure & Authority
- **Closure**: Resolves the provenance profile, temporal/conflict/forget lineage, and cross-language canonicalization gaps in `08-bmcp-protocol/engineering-memory-data-contract.md` (§2–§3.3) as a standalone zero-collision contract.
- **Owners**: **Owner H** (primary), **Owner B** (engineering memory schema & provenance), **Owner D** (ForgetFence lineage & erasure dominance).
- **Invariants**: `I-04` (deterministic canonicalization), `I-05` (non-empty provenance XOR justification), `I-14` (acyclic conflict resolution), `I-15` (orthogonal temporal axes), `I-20` (ForgetFence ancestor dominance), `I-23` (governed audit fail-closed), `I-24` (protocol purity; zero physical code bindings).

## 2. Closed Root & Reserved `metadata["aimba.provenance.v1"]` Schema
- **Closed 9-Field MA Root**: The 9-field MA root schema is unchanged; any 10th root key MUST fail with `ERR_ROOT_UNKNOWN_FIELD`. All provenance fields live strictly inside `metadata["aimba.provenance.v1"]`; any unknown sub-field MUST fail with `ERR_PROV_UNKNOWN_FIELD`.
- **Mandatory Header Fields**: `schema_version: "aimba.provenance.v1"`, `canon_profile: "aimba-eng-mem-canon-v1"`, `scope_governance_tier ∈ { governed, ungoverned_ephemeral }`, `derivation_kind`.
- **`I-05` Strict XOR Provenance**: Exactly one of:
  1. `source_evidence_refs` (`1..64` items; `[]` forbidden), each `{ ref_id, ref_kind, content_digest_sha256, ref_canon_profile, captured_at }`; **XOR**
  2. `provenance_unavailable_reason`: `{ reason_code (closed enum), justification_note (non-empty after Unicode 12.1.0 25-codepoint White_Space trim) }`.
- **`I-15` Orthogonal `temporal`**: `{ event_time, event_time_status ∈ { exact, bounded_estimate, unknown }, recording_time, validity_window: { valid_from, valid_to } }`. `event_time` may be `null` ONLY when `event_time_status == "unknown"` and MUST NEVER copy `created_at`; `recording_time` is non-null and MUST NEVER alias `last_accessed`; `valid_from <= valid_to`.
- **`I-14` `conflict_resolution_ref`**: `{ conflict_set_id, supersedes_id, superseded_digest_sha256, resolution_state, audit_log_ref }`; `supersedes_id == root.id` MUST fail with `ERR_PROV_I14_SELF_SUPERSEDE`.
- **`I-20` `forget_fence_lineage_tag`**: `{ authoritative_forget_fence_generation, source_tombstone_checked_at, derived_forget_status ∈ { active, tombstoned_by_ancestor, re_derived_post_fence }, ancestor_fence_digests[], retention_policy_id, retention_basis }`. When `derived_forget_status == "tombstoned_by_ancestor"`, `retention_basis` MUST be `post_forget_redacted_stub` or `compliance_audit_hold` and NEVER `active_engineering_context` (`ERR_PROV_I20_RETENTION_MISMATCH`).
- **Governed Audit Fail-Closed**: Any `governed` record missing `metadata["aimba.provenance.v1"]` MUST fail with `ERR_AUDIT_MISSING_PROVENANCE`.

## 3. `aimba-eng-mem-canon-v1` vs RFC 8785 Deviation Matrix & Vectors (`CV-01..CV-16`)
| Dimension | `aimba-eng-mem-canon-v1` Normative Rule (vs RFC 8785) | Covered Vectors |
| :--- | :--- | :--- |
| Float Formatting | Deliberate deviation: `binary32` fixed-point exponent range `[-6..12]` (`1e-6`/`1e-7`/`1e12`/`1e13`); `binary64` range `[-5..15]` (`1e-5`/`1e-6`/`1e15`/`1e16`); `-0.0` normalizes to `0.0`; `NaN`/`Inf` rejected. | `CV-01..CV-04` |
| Integer Bounds | Full `i64::MIN..=u64::MAX` exact serialization; `u64::MAX + 1` rejected; `access_count` strictly `i32`. | `CV-05..CV-07` |
| Key Ordering & Duplicates | UTF-8 byte order (deliberate deviation from RFC 8785 UTF-16 code-unit sort: `U+E000` < `U+10000` in UTF-8); nested or escaped duplicate keys rejected fail-closed. | `CV-08..CV-10` |
| Whitespace & Trimming | Strict Unicode 12.1.0 25-codepoint `White_Space` trim; zero-width `U+200B` and BOM `U+FEFF` are NOT whitespace and MUST NOT be stripped. | `CV-11..CV-12` |
| Root & Invariant Compliance | Closed 9-field MA root (`ERR_ROOT_UNKNOWN_FIELD`), `I-05` XOR, `I-15` temporal orthogonality, `I-14` non-self-supersede, and `I-20` ancestor tombstone retention checks. | `CV-13..CV-16` |

## 4. Falsifiable Verification Gates
| Gate ID | Falsifiable Acceptance Criterion |
| :--- | :--- |
| `GATE-PG5-05-01` | 10th root field returns `ERR_ROOT_UNKNOWN_FIELD`; unknown key in `metadata["aimba.provenance.v1"]` returns `ERR_PROV_UNKNOWN_FIELD`. |
| `GATE-PG5-05-02` | `I-05` XOR rejects both-present, both-absent, `source_evidence_refs: []`, `>64` refs, or 25-codepoint-whitespace-only `justification_note`. |
| `GATE-PG5-05-03` | `I-15` rejects `event_time: null` unless `event_time_status == "unknown"`, rejects `created_at`/`last_accessed` aliasing, and enforces `valid_from <= valid_to`. |
| `GATE-PG5-05-04` | `I-14` rejects `supersedes_id == root.id` with `ERR_PROV_I14_SELF_SUPERSEDE`; `I-20` rejects `tombstoned_by_ancestor` + `active_engineering_context` with `ERR_PROV_I20_RETENTION_MISMATCH`. |
| `GATE-PG5-05-05` | `governed` record without `metadata["aimba.provenance.v1"]` fails closed with `ERR_AUDIT_MISSING_PROVENANCE`. |
| `GATE-PG5-05-06` | All 16 cross-language canonical vectors (`CV-01..CV-16`) produce bit-identical digests and exact error codes across runtimes. |
