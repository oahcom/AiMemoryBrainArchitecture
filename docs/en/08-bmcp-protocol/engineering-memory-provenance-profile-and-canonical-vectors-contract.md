---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: normative-standard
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
    source: "08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md"
---
- Source: [`08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md`](../../../08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md)
- Source revision: 1c4796e465e04681ff45dab5eeea94986baf20a0

# Engineering Memory Provenance Profile & Canonical Vectors Contract (PG5-05)

## 1. Scope, Closure & Authority
- **Closure**: Resolves the provenance profile, temporal/conflict/forget lineage, and cross-language canonicalization gaps in `08-bmcp-protocol/engineering-memory-data-contract.md` (§2–§3.3) as a standalone zero-collision contract (`#3479`).
- **Owners**: **Owner H** (primary), **Owner B** (engineering memory schema & provenance), **Owner D** (ForgetFence lineage & erasure dominance).
- **Invariants**: `I-04` (deterministic canonicalization), `I-05` (non-empty provenance XOR justification), `I-14` (acyclic conflict resolution), `I-15` (orthogonal temporal axes), `I-20` (ForgetFence ancestor dominance), `I-23` (governed audit fail-closed), `I-24` (protocol purity; zero physical code bindings).

## 2. Closed Root & Reserved `metadata["aimba.provenance.v1"]` Schema
- **Closed 9-Field MA Root**: The 9-field MA root schema is unchanged; any 10th root key MUST fail with `ERR_ROOT_UNKNOWN_FIELD`. All provenance fields live strictly inside `metadata["aimba.provenance.v1"]`; any unknown sub-field MUST fail with `ERR_PROV_UNKNOWN_FIELD`.
- **Mandatory Header Fields & Closed Enums**: `schema_version: "aimba.provenance.v1"`, `canon_profile: "aimba-eng-mem-canon-v1"`, `scope_governance_tier ∈ { governed, ungoverned_ephemeral }`, `derivation_kind ∈ { direct_capture, extraction, normalization, summarization, consolidation, inference, human_correction, migration }` (strictly aligned with canonical `02-domain-model/core-entities.md` §9; `verification` from non-canonical `relationships-and-provenance.md` §5 is a `change_reason`/attestation act and is excluded from `derivation_kind`). Any unlisted enum value MUST fail closed with `ERR_PROV_INVALID_ENUM`.
- **`I-05` Strict XOR Provenance**: Exactly one of (violations fail closed with `ERR_PROV_I05_XOR_VIOLATION`):
  1. `source_evidence_refs` (`1..64` items; `[]` forbidden), each `{ ref_id, ref_kind ∈ { event_record, commit_artifact, issue_or_pr, document_span, tool_output, test_artifact, attestation_record }, content_digest_sha256, ref_canon_profile, captured_at }`; **XOR**
  2. `provenance_unavailable_reason`: `{ reason_code ∈ { legacy_pre_provenance_migration, external_source_expired, redacted_by_policy, ephemeral_ungoverned_capture, upstream_locator_unavailable }, justification_note (non-empty after Unicode 12.1.0 25-codepoint White_Space trim) }`.
- **`I-15` Orthogonal `temporal`**: `{ event_time, event_time_status ∈ { exact, bounded_estimate, unknown }, recording_time, validity_window: { valid_from, valid_to } }`. `event_time` MAY be `null` ONLY when `event_time_status == "unknown"` and MUST NOT copy `created_at`; `recording_time` is non-null and MUST NOT alias `last_accessed`; `valid_from` MUST be a non-null RFC 3339 UTC timestamp; when `valid_to != null`, `valid_from <= valid_to` MUST hold, whereas `valid_to == null` denotes a valid open-ended window `[valid_from, +infinity)` (missing `valid_from`, inverted, or malformed intervals MUST fail closed with `ERR_PROV_I15_TEMPORAL_INVALID`).
- **`I-14` `conflict_resolution_ref`**: `{ conflict_set_id, supersedes_id, superseded_digest_sha256, resolution_state ∈ { ACCEPTED, REJECTED, SUPERSEDED, UNRESOLVED, DISPUTED }, audit_log_ref }`; `supersedes_id == root.id` MUST fail with `ERR_PROV_I14_SELF_SUPERSEDE`. Cross-record multi-node cycles (e.g. `A -> B -> A` along `supersedes_id`/`conflict_set_id`) MUST fail with `ERR_PROV_I14_CYCLE_DETECTED`, and unverifiable chains, `UNRESOLVED`/`DISPUTED` states, or `superseded_digest_sha256` mismatches MUST fail closed (`ERR_PROV_I14_UNVERIFIABLE_CHAIN`).
- **`I-20` `forget_fence_lineage_tag`**: `{ authoritative_forget_fence_generation, source_tombstone_checked_at, derived_forget_status ∈ { active, tombstoned_by_ancestor, re_derived_post_fence }, ancestor_fence_digests[], retention_policy_id, retention_basis }`. Ancestor forget status MUST be independently verified against the authoritative Owner D `ForgetFence` generation and ancestor lineage (`ancestor_fence_digests[]`); trusting self-asserted `derived_forget_status` alone, `UNKNOWN`/`UNAVAILABLE` Owner D `ForgetFence` authority, or `re_derived_post_fence` without `authoritative_forget_fence_generation` strictly exceeding ancestor fence generation MUST fail closed (`ERR_PROV_I20_UNVERIFIED_LINEAGE`). When `derived_forget_status == "tombstoned_by_ancestor"`, `retention_basis` MUST be `post_forget_redacted_stub` or `compliance_audit_hold` and MUST NOT be `active_engineering_context` (`ERR_PROV_I20_RETENTION_MISMATCH`).
- **Governed Audit Fail-Closed**: Any `governed` record missing `metadata["aimba.provenance.v1"]` MUST fail with `ERR_AUDIT_MISSING_PROVENANCE`.

## 3. `aimba-eng-mem-canon-v1` vs RFC 8785 Deviation Matrix & Vectors (`CV-01..CV-16`)
| Dimension | `aimba-eng-mem-canon-v1` Normative Rule (vs RFC 8785) | Covered Vectors |
| :--- | :--- | :--- |
| Float Formatting | Aligned with `engineering-memory-data-contract.md` §3.3 (deliberate signed-zero & fixed-point deviation from RFC 8785): `binary32` fixed-point exponent range `[-6..12]` (`1e-6`/`1e-7`/`1e12`/`1e13`); `binary64` range `[-5..15]` (`1e-5`/`1e-6`/`1e15`/`1e16`); `+0.0` MUST serialize as `0.0` and `-0.0` MUST serialize as `-0.0`; `NaN`/`Inf` rejected. | `CV-01..CV-04` |
| Integer Bounds | Full `i64::MIN..=u64::MAX` exact serialization; `u64::MAX + 1` rejected; `access_count` strictly `i32`. | `CV-05..CV-07` |
| Key Ordering & Duplicates | UTF-8 byte order (deliberate deviation from RFC 8785 UTF-16 code-unit sort: `U+E000` < `U+10000` in UTF-8); nested or escaped duplicate keys rejected fail-closed. | `CV-08..CV-10` |
| Whitespace & Trimming | Strict Unicode 12.1.0 25-codepoint `White_Space` trim; zero-width `U+200B` and BOM `U+FEFF` are NOT whitespace and MUST NOT be stripped. | `CV-11..CV-12` |
| Root & Invariant Compliance | Closed 9-field MA root (`ERR_ROOT_UNKNOWN_FIELD`), `I-05` XOR, `I-15` temporal orthogonality, `I-14` self/multi-node cycle & unverifiable-chain checks, and `I-20` independent ancestor `ForgetFence` verification. | `CV-13..CV-16` |

### 3.1 Executable Golden Test Vectors (`CV-01..CV-16`)
| ID | Input | Canonical UTF-8 Bytes | Expected SHA-256 / Exact Error Code |
| :--- | :--- | :--- | :--- |
| `CV-01` | `{"v":+0.0}` (binary64) | `{"v":0.0}` | `00cf0771ebfa14f2e5e9387f1f2d1fdf8fbfcc042830ae95519088ef8c2a8946` |
| `CV-02` | `{"v":-0.0}` (binary64) | `{"v":-0.0}` | `3804efdcecdab4b071c214185d5593cb6c3f0d386b6dd057bacd0e3740459dff` |
| `CV-03` | `{"f32_hi":1e13,"f32_lo":1e-6,"f64_hi":1e16,"f64_lo":1e-5}` | `{"f32_hi":1e+13,"f32_lo":0.000001,"f64_hi":1e+16,"f64_lo":0.00001}` | `4e19d3439f397cabcda053c481dacd990e4ab7e61b74a1d29eee6e2384732319` |
| `CV-04` | `{"v":NaN}` or `{"v":Infinity}` | `(rejected)` | `ERR_CANON_NON_FINITE` |
| `CV-05` | `{"max":18446744073709551615,"min":-9223372036854775808}` | `{"max":18446744073709551615,"min":-9223372036854775808}` | `cfe0eb53032eebf76ab409341ba8a6c618e9db2280a04e5ebdcbecdee12ef837` |
| `CV-06` | `{"n":18446744073709551616}` (`u64::MAX+1`) | `(rejected)` | `ERR_CANON_INT_OVERFLOW` |
| `CV-07` | `{"access_count":2147483648}` (`i32::MAX+1`) | `(rejected)` | `ERR_FIELD_RANGE` |
| `CV-08` | `{"\u{10000}":1,"\uE000":2}` (UTF-8 sort) | `EF 80 80` before `F0 90 80 80` (`{"\uE000":2,"\u{10000}":1}`) | `daec79d8b6582badd3b46bd783a72379bc0b5ae29f5d59f6133025aad69bc8d4` |
| `CV-09` | `{"a":{"k":1,"k":2}}` (nested duplicate) | `(rejected)` | `ERR_JSON_DUPLICATE_KEY` |
| `CV-10` | `{"a":1,"\u0061":2}` (escaped duplicate) | `(rejected)` | `ERR_JSON_DUPLICATE_KEY` |
| `CV-11` | `{"justification_note":"\u0009\u00A0\u2003ok\u3000 "}` | `{"justification_note":"ok"}` | `5c998d05d21659898aee1bebe8b8c0d466e913152c26756fbe0eb775b237ed75` |
| `CV-12` | `{"justification_note":"\u200B\uFEFFok"}` | `E2 80 8B EF BB BF` preserved (`{"justification_note":"\u200B\uFEFFok"}`) | `4c1600a9766ac924cef4a45cbe69068266820b0bebcfc2b9416d9161b11ab55c` |
| `CV-13` | 9-field MA root + `"extra_root_key":1` | `(rejected)` | `ERR_ROOT_UNKNOWN_FIELD` |
| `CV-14` | `source_evidence_refs:[]` or both XOR fields present | `(rejected)` | `ERR_PROV_I05_XOR_VIOLATION` |
| `CV-15` | `A.supersedes_id=B`, `B.supersedes_id=A` (self: `A->A`) | `(rejected)` | `ERR_PROV_I14_CYCLE_DETECTED` (`ERR_PROV_I14_SELF_SUPERSEDE`) |
| `CV-16` | `tombstoned_by_ancestor` + `active_engineering_context` (or `UNKNOWN` D fence) | `(rejected)` | `ERR_PROV_I20_RETENTION_MISMATCH` (`ERR_PROV_I20_UNVERIFIED_LINEAGE`) |

## 4. Falsifiable Verification Gates
| Gate ID | Falsifiable Acceptance Criterion |
| :--- | :--- |
| `GATE-PG5-05-01` | 10th root field returns `ERR_ROOT_UNKNOWN_FIELD`; unknown key in `metadata["aimba.provenance.v1"]` returns `ERR_PROV_UNKNOWN_FIELD`. |
| `GATE-PG5-05-02` | `I-05` XOR rejects both-present, both-absent, `source_evidence_refs: []`, `>64` refs, or 25-codepoint-whitespace-only `justification_note`. |
| `GATE-PG5-05-03` | `I-15` rejects `event_time: null` unless `event_time_status == "unknown"`, rejects `created_at`/`last_accessed` aliasing, enforces non-null `valid_from` with `valid_from <= valid_to` when `valid_to != null` and open-ended `[valid_from, +infinity)` when `valid_to == null` (`ERR_PROV_I15_TEMPORAL_INVALID`). |
| `GATE-PG5-05-04` | `I-14` rejects `supersedes_id == root.id` (`ERR_PROV_I14_SELF_SUPERSEDE`), `A->B->A` cycles (`ERR_PROV_I14_CYCLE_DETECTED`), and unverifiable/mismatched chains (`ERR_PROV_I14_UNVERIFIABLE_CHAIN`); `I-20` requires independent `ForgetFence`/lineage verification including `UNKNOWN` authority fail-closed (`ERR_PROV_I20_UNVERIFIED_LINEAGE`) and rejects `tombstoned_by_ancestor` + `active_engineering_context` (`ERR_PROV_I20_RETENTION_MISMATCH`). |
| `GATE-PG5-05-05` | `governed` record without `metadata["aimba.provenance.v1"]` fails closed with `ERR_AUDIT_MISSING_PROVENANCE`. |
| `GATE-PG5-05-06` | All 16 cross-language canonical vectors (`CV-01..CV-16`) produce bit-identical digests and exact error codes across runtimes. |
