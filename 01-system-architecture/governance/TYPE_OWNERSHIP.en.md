---
document_metadata:
  steward: "Architecture Governance"
  domain: "architecture"
  role: "reference"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: "content-hash"
        value: "be9785fc601377066a82081a77b467d0adbfe03c87a5bfd85edafd861ef49e79"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Verified"
      last_verified_date: "2026-12-09"
      last_verification_note: "Architecture contract and governance baseline document verified on 2026-12-09 under Issue #3116; document verification covers contract and metadata consistency only and does not conflict with the R01–R10 implementation status remaining planned."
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
    canonical_scope: "Public Type Ownership Registry"
    canonical_scope_id: "architecture/public-type-ownership"
    canonical_scope_keywords:
      - "public-types"
      - "type-ownership"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

# Public Type Ownership Registry

- Document ID: ARCH-TYPE-OWNERSHIP-001
- Version: 1.0
- Status: DECIDED
- English informative mirror of: [TYPE_OWNERSHIP.md](TYPE_OWNERSHIP.md) (Canonical Normative Authority)

## 1. Purpose, Scope, and Conclusion

**Conclusion: Public type ownership decisions for R01–R10 are frozen as the sole governance baseline, but the unified work for all ten groups is currently in `planned` status and has not yet been implemented.**

`DECIDED` means only that the governance rulings have been determined; it does not mean implementation, migration or acceptance is complete. All R01–R10 groups remain `planned`. This registry, a P3 gate PASS or a frozen design must not be represented as completed production type unification.

This document is the informative English mirror of the canonical Public Type Ownership Registry ([TYPE_OWNERSHIP.md](TYPE_OWNERSHIP.md)) for AiMemoryBrainArchitecture (§A.2). It determines the unique authoritative definition location for duplicate types across crates, the handling of the other side, public API migration requirements, and atomic commit constraints.

Scope includes:

- Ten public type conflicts, R01–R10.
- Responsibility allocation across five OWNER crates.
- Two resolution methods: re-export and rename.
- Serde wire formats, public APIs, and risk levels.
- Atomic commit groups, global commit order, and dependency topology.
- Acceptance criteria for P5 controlled-unfreeze implementation.

Non-goals:

- This document does not implement any Rust production-code changes.
- This document does not create, copy, or wrap types.
- This document does not modify serde fields, variants, wire renames, or schemas.
- This document does not authorize additional internal dependency edges.
- This document does not interpret design decisions as already completed implementation.

OWNER distribution for this ruling:

| OWNER crate | Number of groups |
|---|---:|
| `memory-context` | 3 |
| `memory-authorization` | 3 |
| `memory-domain` | 2 |
| `bmcp-protocol` | 1 |
| `memory-runtime` | 1 |

This informative English mirror reflects the canonical authoritative ownership registry ([TYPE_OWNERSHIP.md](TYPE_OWNERSHIP.md)) for ten public type conflicts; in any discrepancy, `TYPE_OWNERSHIP.md` prevails. It freezes ownership, resolution, compatibility requirements, dependency changes, and atomic commit constraints. It does not implement production changes. All ten groups remain `planned`. A complete ownership registry does not mean production code has been unified.

## 2. Ownership Summary

| Group | Type Name | OWNER crate | Other-side crate | Resolution | Renamed Target | Serde Wire-Format Decision | Public API Breaking? | Risk Level | Atomic Commit Group | Current Status |
|---|---|---|---|---|---|---|---|---|---|---|
| R01 | `CanonicalFenceTargetKind` | `memory-domain` | `memory-storage-sqlite`, `memory-event-store-sqlite` | re-export | — | This type has no serde | No | Low | R01 | planned |
| R02 | `ContextEntry` | `memory-context` | `memory-domain` | rename | `ContextEntryIdentity` | No | Yes | Medium | R02 | planned |
| R03 | `DeliveryRecord` | `memory-context` | `agent-integration` | rename | `DeliveryEvidenceRecord` | This type has no serde | Yes | Medium | R03+R04 | planned |
| R04 | `DeliveryState` | `memory-context` | `agent-integration` | rename | `DeliveryEvidenceState` | This type has no serde | Yes | Medium | R03+R04 | planned |
| R05 | `EvidenceKind` | `bmcp-protocol` | `memory-domain` | rename | `EvidenceSourceKind` | No | Yes | Medium | R05 | planned |
| R06 | `ForgetFence` | `memory-authorization` | `memory-event-store-sqlite` | rename | `SqliteForgetFenceStore` | This type has no serde | Yes | Medium | R06+R07 | planned |
| R07 | `ForgetFenceError` | `memory-authorization` | `memory-event-store-sqlite` | rename | `SqliteForgetFenceStoreError` | This type has no serde | Yes | Medium | R06+R07 | planned |
| R08 | `IndexWatermark` | `memory-runtime` | `memory-storage-sqlite` | rename | `Fts5PersistedIndexWatermark` | No | Yes | Medium | R08 | planned |
| R09 | `PermissionEpoch` | `memory-authorization` | `memory-runtime` | re-export | — | This type has no serde | Yes | High | R09 | planned |
| R10 | `Provenance` | `memory-domain` | `memory-compiler` | rename | `CompilerStageProvenance` | No | Yes | Medium | R10 | planned |

The table is the authoritative summary of the ten ownership decisions. `re-export` means both sides resolve to one owner-defined type identity. `rename` means the semantically different type on the non-owner side receives its designated new name. Every group remains `planned`.

## 3. R01 — CanonicalFenceTargetKind

### 3.1 Semantic Decision

OWNER: `memory-domain`

Other side:

- `memory-storage-sqlite`
- `memory-event-store-sqlite`

The two SQLite definitions express the same concept and have identical `Memory` and `Version` variants. They should therefore be unified under one public type identity rather than retained as two independent definitions.

`memory-domain` does not currently define this type. Its OWNER-side definition must be added in P5.

Resolution:

- Add the authoritative definition to `memory-domain`.
- Change `memory-storage-sqlite` to re-export it.
- Change `memory-event-store-sqlite` to re-export it.

Using a type alias, copied definition, or wrapper type to simulate unification is prohibited.

### 3.2 Consumer Impact

Consumers on both sides should ultimately reference the same `memory-domain` type identity.

Both SQLite paths remain valid, but they will no longer own separate definitions.

This type has no serde, so no serde wire-format migration is involved.

### 3.3 Dependency Changes

No internal dependency edge is added.

### 3.4 Atomic Commit Constraint

R01 should be committed separately, with all three crates completed together:

- `memory-domain`
- `memory-storage-sqlite`
- `memory-event-store-sqlite`

### 3.5 Acceptance Criteria

- A single authoritative definition exists in `memory-domain`.
- Neither SQLite crate retains an independent definition.
- Both sides use the same type identity defined by the owner.
- `cargo check --workspace` passes.
- No copied struct/enum, type alias, or wrapper type is used to simulate unification.
- The R01 status may be changed from `planned` only after actual completion and verification.

## 4. R02 — ContextEntry

### 4.1 Semantic Decision

OWNER: `memory-context`

Other side: `memory-domain`

The identically named types on the two sides have different semantics:

- `memory-context::ContextEntry` is a 12-field rendering DTO.
- `memory-domain::ContextEntry` is an identity triple consisting of three `OpaqueId` values.

They cannot be aliased or merged through re-export.

The `memory-domain` side must be renamed to:

`ContextEntryIdentity`

`memory-context::ContextEntry` retains its original name and identity.

### 4.2 Consumer Impact

`memory-context` consumers continue using `ContextEntry`.

`memory-domain` consumers migrate to `ContextEntryIdentity`.

This rename does not change the serde wire format, but it is a breaking public API change.

### 4.3 Dependency Changes

No internal dependency edge is added.

### 4.4 Atomic Commit Constraint

R02 is committed independently.

### 4.5 Acceptance Criteria

- `memory-context::ContextEntry` is retained.
- `memory-domain::ContextEntryIdentity` exists.
- `memory-domain` no longer defines this type under its old name.
- The two semantics are not combined through an alias or wrapper type.
- The serde wire format remains unchanged.
- `cargo check --workspace` passes.

## 5. R03 — DeliveryRecord

### 5.1 Semantic Decision

OWNER: `memory-context`

Other side: `agent-integration`

The identically named types on the two sides cannot be treated as objects with the same lifecycle.

The `memory-context` side belongs to the delivery lifecycle state machine.

The `agent-integration` side belongs to evidence progression at the inference boundary.

The `agent-integration` side must be renamed to:

`DeliveryEvidenceRecord`

### 5.2 Consumer Impact

`memory-context::DeliveryRecord` is retained.

`agent-integration` consumers migrate to `DeliveryEvidenceRecord`.

This type has no serde. The public API undergoes a breaking change.

### 5.3 Dependency Changes

No internal dependency edge is added.

### 5.4 Atomic Commit Constraint

**R03 MUST be completed in the same commit as R04. They must not be split.**

### 5.5 Acceptance Criteria

- `memory-context::DeliveryRecord` is retained.
- `agent-integration::DeliveryEvidenceRecord` replaces the old name.
- The semantics on the two sides remain independent.
- R04 is completed in the same commit.
- `cargo check --workspace` passes.

## 6. R04 — DeliveryState

### 6.1 Semantic Decision

OWNER: `memory-context`

Other side: `agent-integration`

The state enums on the two sides represent different state-progression models.

The `memory-context` side is a delivery lifecycle state machine with five states:

- `Pending`
- `Acknowledged`
- `Abandoned`
- The other two existing states

The `agent-integration` side represents evidence progression at the inference boundary, with states including:

- `Received`
- `Accepted`
- `Applied`
- `Rejected`
- `Delivered`
- `Superseded`

Only `Delivered` and `Superseded` have identical literal names on both sides. This does not establish that they are the same state machine.

The `agent-integration` side must be renamed to:

`DeliveryEvidenceState`

### 6.2 Consumer Impact

`memory-context::DeliveryState` is retained.

`agent-integration` consumers migrate to `DeliveryEvidenceState`.

This type has no serde. The public API undergoes a breaking change.

### 6.3 Dependency Changes

No internal dependency edge is added.

### 6.4 Atomic Commit Constraint

**R04 MUST be completed in the same commit as R03. They must not be split.**

### 6.5 Acceptance Criteria

- `memory-context::DeliveryState` is retained.
- `agent-integration::DeliveryEvidenceState` replaces the old name.
- The two state models are not incorrectly merged.
- R03 is completed in the same commit.
- `cargo check --workspace` passes.

## 7. R05 — EvidenceKind

### 7.1 Semantic Decision

OWNER: `bmcp-protocol`

Other side: `memory-domain`

The two types express different concepts:

- `bmcp-protocol::EvidenceKind` consists of four fixed wire event types and carries the protocol contract.
- The variants of `memory-domain::EvidenceKind` include `Document`, `Message`, `Dataset`, and `Other(String)`.

The protocol side must retain the sole authoritative name.

The `memory-domain` side must be renamed to:

`EvidenceSourceKind`

### 7.2 Consumer Impact

Protocol consumers continue using `bmcp-protocol::evidence::EvidenceKind`.

Domain consumers migrate to `EvidenceSourceKind`.

This rename is a breaking public API change.

The following protocol properties must remain unchanged:

- Wire names.
- `Serialize` behavior.
- Schema version.
- Artifact revision.

### 7.3 Dependency Changes

No internal dependency edge is added.

### 7.4 Atomic Commit Constraint

R05 is committed independently.

### 7.5 Acceptance Criteria

- The protocol side retains the original type.
- The domain side uses `EvidenceSourceKind`.
- The four wire event types and their serialization behavior remain unchanged.
- The schema version and artifact revision remain unchanged.
- `cargo check --workspace` passes.

## 8. R06 — ForgetFence

### 8.1 Semantic Decision

OWNER: `memory-authorization`

Other side: `memory-event-store-sqlite`

The types on the two sides have different semantics:

`memory-authorization::ForgetFence` is an in-memory policy object involving:

- Authorization resource state.
- Parent-child relationships.
- Legal retention.
- Data-source unavailability state.

The identically named SQLite-side type is merely a persistence handle holding a file path.

Therefore, the SQLite side must be renamed to:

`SqliteForgetFenceStore`

### 8.2 Consumer Impact

`memory-authorization::ForgetFence` is retained.

`memory-event-store-sqlite` consumers migrate to `SqliteForgetFenceStore`.

This type has no serde. The public API undergoes a breaking change.

### 8.3 Dependency Changes

No internal dependency edge is added.

### 8.4 Atomic Commit Constraint

R06 and R07 should preferably be completed in the same commit.

### 8.5 Acceptance Criteria

- The authorization side retains the policy object.
- The SQLite side uses `SqliteForgetFenceStore`.
- No independent SQLite-side policy object with the same name remains.
- R07 is completed in the same commit as recommended.
- `cargo check --workspace` passes.

## 9. R07 — ForgetFenceError

### 9.1 Semantic Decision

OWNER: `memory-authorization`

Other side: `memory-event-store-sqlite`

The error types on the two sides do not belong to the same error domain:

- The authorization-side `ForgetFenceError` has nine policy variants.
- The SQLite-side `ForgetFenceError` has six variants, including `rusqlite::Error`, `std::io::Error`, and schema/integrity errors.

The SQLite side must be renamed to:

`SqliteForgetFenceStoreError`

### 9.2 Consumer Impact

`memory-authorization::ForgetFenceError` is retained.

SQLite consumers migrate to `SqliteForgetFenceStoreError`.

This type has no serde. The public API undergoes a breaking change.

### 9.3 Dependency Changes

No internal dependency edge is added.

### 9.4 Atomic Commit Constraint

R07 and R06 should preferably be completed in the same commit.

### 9.5 Acceptance Criteria

- The authorization side retains the policy error type.
- The SQLite side uses `SqliteForgetFenceStoreError`.
- The error domain of the six SQLite error variants remains independent.
- R06 is completed in the same commit as recommended.
- `cargo check --workspace` passes.

## 10. R08 — IndexWatermark

### 10.1 Semantic Decision

OWNER: `memory-runtime`

Other side: `memory-storage-sqlite`

The identically named types on the two sides have different semantics:

- `memory-runtime::IndexWatermark` uses `CanonicalCommitCursor` and expresses `has_gap`.
- `memory-storage-sqlite::IndexWatermark` is an FTS5 persisted watermark with generation, canonical/lifecycle cursors, and schema version; it has five fields and uses serde.

The SQLite side must be renamed to:

`Fts5PersistedIndexWatermark`

### 10.2 Consumer Impact

Runtime consumers continue using `IndexWatermark`.

SQLite consumers migrate to `Fts5PersistedIndexWatermark`.

The serde wire format remains unchanged. The public API undergoes a breaking change.

### 10.3 Dependency Changes

No internal dependency edge is added.

### 10.4 Atomic Commit Constraint

R08 is committed independently.

### 10.5 Acceptance Criteria

- Runtime retains the original type.
- The SQLite side changes to `Fts5PersistedIndexWatermark`.
- The five fields and existing serde wire format remain unchanged.
- `cargo check --workspace` passes.

## 11. R09 — PermissionEpoch

### 11.1 Semantic Decision

OWNER: `memory-authorization`

Other side: `memory-runtime`

This group must be unified under the type identity defined on the authorization side.

Current state:

- `memory-authorization::PermissionEpoch` has private fields.
- The authorization side provides `new(u64)` and `value()`.
- The original runtime-side definition is a bare tuple struct, `PermissionEpoch(pub u64)`.

Runtime must not retain an independent definition.

### 11.2 Consumer Impact

Ultimately, both public paths point to the authorization type:

- `memory-authorization::PermissionEpoch`
- `memory-runtime::PermissionEpoch`

Runtime re-exports it through `pub use`.

The public API change is breaking.

### 11.3 Dependency Changes

The only new internal dependency edge is:

`memory-runtime -> memory-authorization`

The final dependency direction is:

`memory-runtime -> memory-authorization -> memory-domain`

This graph is acyclic.

### 11.4 Atomic Commit Constraint

**All seven R09 work items MUST be completed in the same commit and must not be split:**

1. Add the `memory-runtime -> memory-authorization` dependency.
2. Delete the local runtime `PermissionEpoch` definition.
3. Make runtime use the authorization type consistently.
4. Use the unified type for `RetrievalPlan.permission_epoch`.
5. Change tests in `retrieval_suppression.rs` to use `PermissionEpoch::new(value)`.
6. Add the `Hash` derive to the authorization type.
7. Re-export through `pub use` in runtime.

None of these items may be committed early or deferred, thereby creating a partially unified state.

### 11.5 Acceptance Criteria

- There is only one authoritative definition on the authorization side.
- Runtime no longer owns an independent bare tuple definition.
- The runtime public path re-exports the same type identity.
- All seven work items are completed in the same commit.
- `cargo check --workspace` passes.
- The dependency graph is acyclic.
- The `Hash` derive exists.

## 12. R10 — Provenance

### 12.1 Semantic Decision

OWNER: `memory-domain`

Other side: `memory-compiler`

The identically named types on the two sides have different responsibilities:

- `memory-domain::Provenance` is a persistable domain provenance entity containing source references, actor, creation time, and parent provenance.
- `memory-compiler::Provenance` is a compiler stage pipeline snapshot with `Identity`, `StageName`, parameter digest, and attempt generation; it has ten fields and depends on compiler-specific types.

The compiler stage snapshot must not be moved down into the domain layer.

The `memory-compiler` side must be renamed to:

`CompilerStageProvenance`

### 12.2 Consumer Impact

Domain consumers continue using `memory-domain::Provenance`.

Compiler consumers migrate to `CompilerStageProvenance`.

The serde wire format remains unchanged. The public API undergoes a breaking change.

### 12.3 Dependency Changes

No internal dependency edge is added.

### 12.4 Atomic Commit Constraint

R10 is committed independently.

### 12.5 Acceptance Criteria

- The domain side retains the domain provenance entity.
- The compiler side changes to `CompilerStageProvenance`.
- Compiler-specific type dependencies are not moved down into the domain layer.
- The existing serde wire format remains unchanged.
- `cargo check --workspace` passes.

## 13. Summary of Atomic Commit Constraints

### 13.1 Atomic Groups

| Atomic Group | Included Groups | Constraint | Nature |
|---|---|---|---|
| R01 | R01 | SHOULD be one commit, with all three crates completed together | SHOULD |
| R02 | R02 | Independent commit | DECIDED |
| R05 | R05 | Independent commit | DECIDED |
| R06+R07 | R06, R07 | SHOULD be completed in the same commit | SHOULD |
| R03+R04 | R03, R04 | MUST be completed in the same commit | MUST |
| R08 | R08 | Independent commit | DECIDED |
| R09 | R09 | All seven work items MUST be completed in the same commit; they must not be split | MUST |
| R10 | R10 | Independent commit | DECIDED |

### 13.2 Global Commit Order

| Order | Commit Unit | Groups Involved | Constraint |
|---:|---|---|---|
| 1 | R01 | R01 | All three crates completed together |
| 2 | R02 | R02 | Independent commit |
| 3 | R05 | R05 | Independent commit |
| 4 | R06+R07 | R06, R07 | Same commit recommended |
| 5 | R03+R04 | R03, R04 | Same commit required |
| 6 | R08 | R08 | Independent commit |
| 7 | R09 | R09 | Seven work items must not be split |
| 8 | R10 | R10 | Independent commit |

Every commit unit must pass:

`cargo check --workspace`

A commit unit that does not pass this check must not be considered complete.

The global order contains eight commit units. R03/R04 and R09 have mandatory atomicity constraints. R01 and R06/R07 have recommended grouping constraints. Every commit unit must pass `cargo check --workspace`.

## 14. Dependency Topology

The type-ownership crates involved in this ruling are:

- `memory-domain`
- `memory-storage-sqlite`
- `memory-event-store-sqlite`
- `memory-context`
- `agent-integration`
- `bmcp-protocol`
- `memory-authorization`
- `memory-runtime`
- `memory-compiler`

Existing dependency edges are retained according to the current workspace dependency relationships and are not changed by type renames.

The only new internal dependency edge is:

`memory-runtime -> memory-authorization`

The final target dependency direction is:

`memory-runtime -> memory-authorization -> memory-domain`

The Mermaid graph expresses only the dependency directions and new edge explicitly covered by this ruling. Dependency edges not explicitly determined by the ruling are not inferred in the graph.

```mermaid
flowchart BT
    memory_domain["memory-domain"]
    memory_context["memory-context"]
    agent_integration["agent-integration"]
    bmcp_protocol["bmcp-protocol"]
    memory_authorization["memory-authorization"]
    memory_runtime["memory-runtime"]
    memory_compiler["memory-compiler"]
    memory_storage_sqlite["memory-storage-sqlite"]
    memory_event_store_sqlite["memory-event-store-sqlite"]

    memory_runtime --> memory_authorization
    memory_authorization --> memory_domain

    memory_storage_sqlite -. "R01 re-export" .-> memory_domain
    memory_event_store_sqlite -. "R01 re-export" .-> memory_domain
```

The solid `memory-runtime -> memory-authorization` edge is the only new internal dependency edge. The dashed lines indicate the R01 type-identity unification direction; they do not represent additional dependency-change decisions.

## 15. Prohibited Actions

The following actions are all MUST NOT:

1. Do not retain two OWNERs for the same logical type.
2. Do not simulate unified type ownership by copying a struct or enum.
3. Do not simulate unified ownership through a type alias or wrapper type.
4. Do not conceal type renames by modifying serde fields, variants, wire renames, schema versions, or artifact revisions.
5. Do not incorrectly merge semantically different types through aliases or re-exports.
6. Do not treat `planned` as `implemented`.
7. Do not treat `approved` in a document as `implemented`.
8. Do not claim R09 is unified before all seven R09 work items are complete.
9. Do not split R03 and R04 into different commits.
10. Do not change the ownership or names established by this registry without a new written Owner ruling.

No duplicate ownership, copied definitions, aliases or wrappers that simulate ownership, serialization changes that conceal renames, or unsupported status upgrades are permitted.

## 16. Relationship to P5

This document only freezes the decisions; it does not implement production-code changes.

Implementation is performed by P5 during controlled unfreeze window T1.

During the freeze period, the current status of all R01–R10 groups is:

`planned`

The special case of R01 must be explicitly recorded:

Although local definitions already exist in both SQLite crates, the `memory-domain` OWNER-side definition has not yet been added. Therefore, R01 has not yet been unified.

**A complete registry ≠ unified production code.**

A P3 gate PASS only means that the freeze registry satisfies the gate requirements. It does not mean that the ten type groups have been implemented, nor does it mean G3 PASS.

P5 implementation must comply with:

- The OWNER established by this document.
- The resolution established by this document.
- The target names established by this document.
- The atomic commit constraints established by this document.
- The global commit order established by this document.
- The `cargo check --workspace` acceptance requirement for every commit unit.

Any implementation deviation must first receive a written Owner ruling, after which the governance baseline must be updated.

P5 performs implementation during controlled unfreeze window T1. This document only freezes the decisions. All ten groups remain `planned`, including R01, whose owner-side definition does not yet exist. P3 gate PASS does not imply production unification or G3 PASS.

## 17. Status Definitions

| Status | Meaning |
|---|---|
| `DECIDED` | The governance ruling has been determined |
| `CANDIDATE` | A candidate proposal that has not yet become a final ruling |
| `OPEN` | A decision is still pending |
| `TO_VALIDATE` | Further validation is required |
| `planned` | Implementation is planned but not yet complete |
| `implemented` | Implementation has been completed and has passed the required acceptance checks |

The governance rulings for R01–R10 are DECIDED, but the implementation status of all groups is `planned`; production type unification must not be claimed until each group is implemented and passes its required acceptance checks.

Do not confuse governance decision status with production implementation status.

<!-- BEGIN PURE-ARCH-3116-C1:TYPE-OWNERSHIP-PHASE-SPLIT -->
## R01–R10 Phase 1 / Phase 2 Split (#3116 Alignment)

> Pure-architecture contract aligned with `#3077` and `02-domain-model/phase-1-domain-model-freeze.md` (zero `crates/**` authority). Governance ruling `Status: DECIDED`; `R01–R10` implementation remains `planned`.

| Rule | Phase Classification | Owning Scope | Phase 1 Runtime Gate |
| --- | --- | --- | --- |
| R01–R05 | Phase 1 architecture-blocking | 01 / 04 / 05 / 06 core single-node authority | Active in Phase 1 |
| R06-P1, R07-P1, R08-P1 | Phase 1 architecture-blocking | 07 single-session delivery, local ForgetFence, local applied evidence | Active in Phase 1 |
| R06-P2, R07-P2, R08-P2 | `deferred-phase-2` | Multi-gateway routing, external compliance co-sign, centralized audit | `PHASE_2_CAPABILITY_DISABLED` |
| R09–R10 | `deferred-phase-2` | Multi-active federation sync & external governance key rotation | `PHASE_2_CAPABILITY_DISABLED` |
<!-- END PURE-ARCH-3116-C1:TYPE-OWNERSHIP-PHASE-SPLIT -->
