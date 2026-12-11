---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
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
      last_verification_note: "English mirror for #3417 (PR #3598); verified against root blob c170cdfafe5f18b45505d54004b0fc382afeb771."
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
    source: "02-domain-model/resolution-lifecycle-and-typed-identity-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/resolution-lifecycle-and-typed-identity-contract.md"
---

- Source: [02-domain-model/resolution-lifecycle-and-typed-identity-contract.md](../../../02-domain-model/resolution-lifecycle-and-typed-identity-contract.md)
- Source revision: c170cdfafe5f18b45505d54004b0fc382afeb771

# Resolution Lifecycle, TypedObjectRef, Monotonic Opaque UUIDv7 & Precision-Preserving Timestamp Contract (CM15-01)

## 1. Scope, Owners, Invariants & Non-Overlap
- **Scope**: Closes `#3417` (`CM15-01`) covering four foundational contracts for `02-domain-model/core-entities.md`: append-only `ResolutionRecord` lifecycle, `TypedObjectRef` versioned references, `MonotonicOpaqueId` (RFC 9562 UUIDv7 + privacy boundary), and `PrecisionPreservingTimestamp` (RFC 3339 / RFC 9557). Zero overlap with `CM13` (`#3341`) and `CM14` (`#3389`).
- **Owners**: Primary `Owner B` (Domain Model); co-sign `Owner I` (Auth & Attestation, boundary vs `AttestationRecord`) and `Owner D` (Governance, audit chain & pseudonymization).
- **Invariants**: Enforces `I-04`, `I-05`, `I-06`, `I-13`, `I-14`, `I-15`, and `I-23`/`I-24`. Stage-2 minimal back-pointers into `02-domain-model/core-entities.md` are deferred until overlapping Open PRs merge.

## 2. `ResolutionRecord` (Append-Only Immutable Lifecycle)
- **Required Fields**: `resolution_id` (`TypedObjectRef`), `scope_id`, `subject_ref` (`TypedObjectRef`), `candidate_refs[]` (`TypedObjectRef[]`), `status` (`ACCEPTED | REJECTED | SUPERSEDED | UNRESOLVED`), `supersedes_resolution_ref` (`TypedObjectRef | null`), `evidence_refs[]`, `decided_by_actor`, `recorded_at` (`PrecisionPreservingTimestamp`), and `rationale_digest`.
- **Anti-Fields (Hard Reject)**: `ResolutionRecord` MUST NOT contain `fact_id`, `is_verified_fact`, `attestation_signature`, or `promoted_to_fact: true`. It represents entity/claim disambiguation only and is strictly isolated from `Fact` (`I-06`) and Owner I's `AttestationRecord`.
- **Unidirectional Append-Only Evolution, Immutability & Concurrency**: Every `ResolutionRecord` is strictly immutable once written (in-place `UPDATE`/`DELETE` is FORBIDDEN); `SUPERSEDED` is NEVER mutated onto a prior record—instead, a new record either chains via `supersedes_resolution_ref` (making the prior record superseded by projection) or appends a terminal `status: SUPERSEDED` record pointing to it (`I-14`). Concurrent appends MUST use atomic compare-and-append on `(scope_id, subject_ref, supersedes_resolution_ref, rationale_digest)`: identical retries are idempotent, while conflicting forks MUST fail closed (`ERR_RESOLUTION_CONFLICT`).

## 3. `TypedObjectRef`
- **Mandatory Tuple & Type Definitions**: `{ object_type: Enum[Event | Memory | Fact | Entity | Relation | Evidence | Resolution | ConflictSet], object_id: OpaqueId, version_id: VersionToken }`, where `OpaqueId` is a canonical 128-bit RFC 9562 UUIDv7 (or pseudonymized token on sensitive scopes) and `VersionToken` is a non-empty, immutable, monotonically ordered version string (`1..128` ASCII `[A-Za-z0-9._:-]`, e.g., `uint64` sequence or SHA-256 content version).
- Any cross-object reference missing `object_type`, omitting `version_id`, or violating type constraints is contract-invalid.

## 4. `MonotonicOpaqueId` (RFC 9562 UUIDv7 & Privacy Boundary)
- **Storage Locality & Monotonicity Concurrency**: Internal primary keys default to server-generated monotonic RFC 9562 UUIDv7 (avoiding UUIDv4 B-Tree fragmentation, 0.62–0.69x write degradation, and 1.5–1.9x write-ahead log bloat at 100M-row scale). Generators MUST enforce strict monotonicity per generator node using an atomic `(last_ms, seq)` counter; on OS clock rollback (`now_ms < last_ms`), generators MUST hold `last_ms` and increment `seq`, and on `seq` overflow or generator failure MUST fail closed (`ERR_ID_GENERATION_FAILED`) rather than emitting non-monotonic or duplicate IDs.
- **Semantic & Security Rules**:
  1. **Strictly Non-Semantic (`I-15`)**: Decoding embedded UUIDv7 timestamps to substitute for `event_time`, `recorded_time`, or `valid_time` is FORBIDDEN.
  2. **Never a Capability Token (`I-13`)**: Every read MUST independently authorize `scope_id` and principal permissions.
  3. **Time-Sensitive Scope Pseudonymization**: Externalized or privacy-sensitive scopes MUST pseudonymize raw UUIDv7 IDs to block 48-bit millisecond/sub-millisecond creation-time side-channel leakage.

## 5. `PrecisionPreservingTimestamp`
- **Required Fields**: `utc_instant` (normalized RFC 3339 UTC instant at microsecond/nanosecond resolution), `source_precision` (`SECOND | MILLISECOND | MICROSECOND | NANOSECOND`), optional `iana_timezone` (RFC 9557 extension), and `tz_critical_conflict_policy` (MUST hard-reject rather than silently normalize when an RFC 9557 `!` critical flag conflicts with the IANA timezone offset).

## 6. Falsifiable Verification Gates (`GATE-CM-RES-01..06`)
| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-CM-RES-01` | `ResolutionRecord` schema & anti-fields | All required fields present; `fact_id`, `is_verified_fact`, `attestation_signature`, `promoted_to_fact` trigger hard reject. |
| `GATE-CM-RES-02` | Append-only 4-state FSM | Covers `ACCEPTED | REJECTED | SUPERSEDED | UNRESOLVED` + `supersedes_resolution_ref`; `0` in-place overwrites. |
| `GATE-CM-RES-03` | `TypedObjectRef` enforcement | `100%` cross-entity references enforce `(object_type, object_id, version_id)`. |
| `GATE-CM-RES-04` | UUIDv7 monotonicity & privacy (`I-13`/`I-15`) | Explicitly bans capability-token use, domain-time substitution, and raw external exposure on sensitive scopes. |
| `GATE-CM-RES-05` | `PrecisionPreservingTimestamp` | Declares `source_precision` and hard-rejects RFC 9557 `!` critical offset/IANA conflicts. |
| `GATE-CM-RES-06` | Bilingual parity (`I-23`/`I-24`) | `100%` identifier, enum, and state alignment across `docs/en/` and `docs/zh-CN/`. |
