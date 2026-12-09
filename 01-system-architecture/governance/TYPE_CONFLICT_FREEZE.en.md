---
document_metadata:
  steward: "Architecture Governance"
  domain: "architecture"
  role: "reference"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: null
    usage_status: "Active"
    modification_status: "Modified"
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
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

# Public Type Conflict Freeze Register

- Document ID: ARCH-TYPE-CONFLICT-FREEZE-001
- Version: 1.0
- Status: DECIDED (Pure-Architecture Logical Ownership Frozen; Crate Migration `planned`; frontmatter `Draft` pending formal provenance record)
- English counterpart of: TYPE_CONFLICT_FREEZE.md

## 1. Freeze Declaration

From the time this document is merged, the public type names, OWNER assignments, handling on the other side, and rename targets for R01–R10 are frozen in a single decision.

Any subsequent change involving the following must first obtain a written Owner ruling:

- Type OWNER.
- Type name.
- re-export or rename resolution.
- Target name after renaming.
- Serde compatibility.
- Public API compatibility.
- Atomic commit boundaries.

This registry must not be changed independently without approval.

This freeze does not mean implementation has occurred.

All R01–R10 groups are currently `planned`. The freeze establishes constraints for future implementation; it does not mean production code has already been unified.

Upon integration of this document, the public type names and ownership decisions for R01–R10 are frozen. Subsequent changes require written Owner approval. This freeze does not mean implementation has occurred. All ten groups remain `planned`.

## 2. Retained Names

**Cross-Document Authority Precedence (`#3141` / `#3097`):** This register and `01-system-architecture/governance/TYPE_OWNERSHIP.md` (`ARCH-TYPE-OWNERSHIP-001`) are the **sole authoritative source for `R01–R10` logical type ownership** (including `R08 IndexWatermark -> 05-memory-runtime / memory-runtime` and `R09 PermissionEpoch -> 09-security-governance / memory-authorization`), superseding historical reference-workspace crate-table notes in `13-engineering-decisions/architecture-freeze-v3-contract.en.md` §3 (`#2180`).

The following paths are the final retained public names.

| Group | Retained Path | Reason for Retention |
|---|---|---|
| R01 | `memory-domain::CanonicalFenceTargetKind`, `memory-storage-sqlite::CanonicalFenceTargetKind`, `memory-event-store-sqlite::CanonicalFenceTargetKind` | Both SQLite paths are unified through re-export to the domain OWNER type identity |
| R02 | `memory-context::ContextEntry` | OWNER-side 12-field rendering DTO |
| R03 | `memory-context::DeliveryRecord` | OWNER-side delivery lifecycle record |
| R04 | `memory-context::DeliveryState` | OWNER-side delivery lifecycle state |
| R05 | `bmcp-protocol::evidence::EvidenceKind` | Protocol wire event type |
| R06 | `memory-authorization::ForgetFence` | OWNER-side in-memory policy object |
| R07 | `memory-authorization::ForgetFenceError` | OWNER-side policy error type |
| R08 | `memory-runtime::IndexWatermark` | OWNER-side runtime watermark |
| R09 | `memory-authorization::PermissionEpoch`, `memory-runtime::PermissionEpoch` | The runtime path points to the authorization OWNER type through re-export |
| R10 | `memory-domain::Provenance` | OWNER-side domain provenance entity |

The paths above describe the final target. The current implementation may still be in its pre-migration state.

The retained paths define the intended public API after implementation. R01 and R09 retain both sides' public paths through re-export. Other groups retain the OWNER-side name and rename the semantically different non-owner type.

## 3. Rename Register

| Group | Old Name | New Name | Crate | Is the Old Name Retained After Migration? |
|---|---|---|---|---|
| R02 | `ContextEntry` | `ContextEntryIdentity` | `memory-domain` | No |
| R03 | `DeliveryRecord` | `DeliveryEvidenceRecord` | `agent-integration` | No |
| R04 | `DeliveryState` | `DeliveryEvidenceState` | `agent-integration` | No |
| R05 | `EvidenceKind` | `EvidenceSourceKind` | `memory-domain` | No |
| R06 | `ForgetFence` | `SqliteForgetFenceStore` | `memory-event-store-sqlite` | No |
| R07 | `ForgetFenceError` | `SqliteForgetFenceStoreError` | `memory-event-store-sqlite` | No |
| R08 | `IndexWatermark` | `Fts5PersistedIndexWatermark` | `memory-storage-sqlite` | No |
| R10 | `Provenance` | `CompilerStageProvenance` | `memory-compiler` | No |

R01 and R09 are not rename groups; they use re-export:

- R01: Both SQLite paths are unified with the `memory-domain` OWNER definition.
- R09: The runtime path is unified with the `memory-authorization` OWNER definition.

Except for the retained public paths created by the re-exports above, rename groups must not retain the old non-owner name as an independent definition after migration.

Eight groups use rename. The old non-owner name is not retained as an independent definition. R01 and R09 are the only re-export groups and retain both public access paths.

## 4. Wire Name Freeze

This table covers only the four fixed wire event types of `bmcp-protocol::EvidenceKind`.

| Variant | Wire Name (serde rename) | Freeze Decision |
|---|---|---|
| `FinalRequestSubmitted` | `FINAL_REQUEST_SUBMITTED` | Unchanged |
| `AppliedContextObserved` | `APPLIED_CONTEXT_OBSERVED` | Unchanged |
| `ExecutionStarted` | `EXECUTION_STARTED` | Unchanged |
| `ReconciliationObserved` | `RECONCILIATION_OBSERVED` | Unchanged |

**Freeze declaration: Wire names, `Serialize` behavior, schema version, and artifact revision remain unchanged.**

The four wire strings above are part of the protocol contract. R05 changes only the type name on the `memory-domain` side. It must not touch the `bmcp-protocol::EvidenceKind` enum or its `serde(rename)` attributes.

Do not conceal the domain-side type rename by modifying the protocol wire definition.

The four existing fixed protocol wire event types retain their wire names. Serialization behavior, schema version, and artifact revision remain unchanged. The four wire strings are part of the protocol contract. R05 changes only the type name on the `memory-domain` side and must not modify the `bmcp-protocol::EvidenceKind` enum or its `serde(rename)` attributes. The ownership migration must not modify the protocol contract.

## 5. No Serde Break Declaration

These ten decisions do not authorize any serde wire-format break.

Each group must comply with the following decisions:

| Group | Serde Decision | Permitted Wire-Format Changes |
|---|---|---|
| R01 | This type has no serde | None |
| R02 | No break | None |
| R03 | This type has no serde | None |
| R04 | This type has no serde | None |
| R05 | No break | None |
| R06 | This type has no serde | None |
| R07 | This type has no serde | None |
| R08 | No break | None |
| R09 | This type has no serde | None |
| R10 | No break | None |

Unified constraints:

- `serde break = false`.
- Do not modify existing serde field names.
- Do not modify existing serde variant names.
- Do not add or modify wire renames to conceal type renames.
- Do not change existing schema versions.
- Do not change existing artifact revisions.
- Do not interpret a public Rust type-name rename as permission to modify the serialized wire format.

### 5.1 Machine-Checkable Criteria

The gate must be able to distinguish Rust type-name migration from serialization-protocol migration.

The following conditions must hold:

1. `serde_break` is `false` for all ten groups.
2. R01, R03, R04, R06, R07, and R09 have no serde wire-format migration introduced by this ruling.
3. The four protocol wire event type names and `Serialize` behavior of R05 remain unchanged.
4. The schema version and artifact revision of R05 remain unchanged.
5. The five existing persisted fields and serde wire format of R08 remain unchanged.
6. Renames in R02 and R10 must not cause changes to the existing serde wire format.

If any unapproved serde field, variant, wire rename, or version change is found, the gate must FAIL.

All ten groups have `serde_break = false`. No type rename authorizes serialization changes. The four protocol wire event types and their serialization behavior remain unchanged. R08 retains its five existing persisted fields. Schema version and artifact revision remain unchanged.

## 6. Conflict Resolution Rules

The P3 gate must reject the following six categories of conflict.

| ID | Conflict Category | Gate Requirement |
|---|---|---|
| C01 | Two OWNERs exist for the same logical type | FAIL |
| C02 | A type has no OWNER | FAIL |
| C03 | Independent same-name definitions are retained on both sides | FAIL |
| C04 | Ownership unification is simulated by copying a struct/enum | FAIL |
| C05 | Unapproved modification of serde fields or wire renames | FAIL |
| C06 | `planned` or `approved` is treated as `implemented` | FAIL |

### C01 — Dual OWNER

A logical type may have only one authoritative OWNER.

A re-export does not constitute a second OWNER.

### C02 — Missing OWNER

Every group must have exactly one OWNER crate.

The OWNER must agree with this document and `TYPE_OWNERSHIP.md`.

### C03 — Independent Same-Name Definitions

For R01 and R09, both sides must be unified under the same type identity.

For R02–R08 and R10, the types must be renamed according to the ruling.

Semantically different types must not continue to be retained as independent same-name definitions on both sides.

### C04 — Simulated Unification by Copying Types

Do not create a false unification result by copying a struct, copying an enum, using a type alias, or using a wrapper type.

### C05 — Unapproved Serde Changes

Any change to fields, variants, wire renames, or protocol versions requires a separate written ruling.

This document does not authorize such changes.

### C06 — Falsification of Implementation Status

`planned` means implementation is planned.

`approved` means approval has been granted; it does not mean implementation is complete.

Only after actual implementation and successful completion of the required acceptance checks may the status be recorded as `implemented`.

The P3 gate must reject duplicate ownership, missing ownership, independent duplicate definitions, copied types that simulate unification, unauthorized serialization changes, and status misrepresentation.

## 7. Gate Interface Contract

**Current Materialization Disclosure (`#3141`):** The machine-checkable file `architecture/type-ownership.yaml` does not yet exist in the repository (subject to the `scripts/ci/check_repository_hygiene.py` new-file allowlist and pending a dedicated CI-lane PR). Until materialized and wired into CI, it MUST NOT be cited as an active gate; `01-system-architecture/governance/TYPE_OWNERSHIP.md` and this register remain the sole verifiable authoritative baseline.

The P3 lane is responsible for establishing:

`architecture/type-ownership.yaml`

This YAML is the machine-check input.

This document is the human-readable frozen view.

The two must remain consistent.

Each YAML group must carry the following fields:

| Field | Meaning | Constraint |
|---|---|---|
| `group` | Group identifier | R01–R10 |
| `type_name` | Original type name | Must match the ruling |
| `owner_crate` | OWNER crate | Unique |
| `resolution` | Resolution method | `re-export` or `rename` |
| `target_name` | Rename target | Must match the ruling when resolution is rename |
| `serde_break` | Whether the serde wire format is broken | `false` for all groups |
| `api_break` | Whether the public API is broken | Must match the ownership summary |
| `risk` | Risk level | low, medium, or high |
| `atomic_group` | Atomic commit group | Must match the ownership summary |
| `status` | Implementation status | Currently `planned` for all groups |

Field semantics:

- `group` identifies the unique ruling group.
- `type_name` identifies the original type under review.
- `owner_crate` specifies the unique authoritative definition location.
- `resolution` determines whether the other side uses re-export or rename.
- `target_name` specifies the new name for a rename.
- `serde_break` identifies whether a breaking serialization wire-format change is permitted; all groups in this ruling are `false`.
- `api_break` records whether the public API is broken.
- `risk` records the risk level.
- `atomic_group` records the commit atomicity constraint.
- `status` records the actual implementation status.

### 7.1 Consistency Requirements

The following items must match individually between the YAML and this document:

1. Group identifiers R01–R10.
2. The ten original type names.
3. OWNER crates.
4. Resolution methods.
5. Target names.
6. Serde-break values.
7. API-break values.
8. Risk levels.
9. Atomic groups.
10. Status values.

Any missing field, additional conflict, incorrect ownership assignment, or premature status upgrade must cause the P3 gate to FAIL.

The YAML must not override or silently change the rulings in this document.

If a ruling needs to change, written Owner approval must first be obtained, after which both files must be updated together.

The P3 lane establishes `architecture/type-ownership.yaml`. The YAML is the machine-readable input; this document is the human-readable view. Every group and every required field must agree. Neither representation may silently override the other.

## 8. Atomic Commit Freeze

| Commit Unit | Groups | Constraint |
|---|---|---|
| 1 | R01 | One commit recommended, with all three crates completed together |
| 2 | R02 | Independent commit |
| 3 | R05 | Independent commit |
| 4 | R06+R07 | Same commit recommended |
| 5 | R03+R04 | Same commit required |
| 6 | R08 | Independent commit |
| 7 | R09 | The seven work items must not be split |
| 8 | R10 | Independent commit |

Global order:

`R01 → R02 → R05 → R06+R07 → R03+R04 → R08 → R09 → R10`

Every commit unit must pass:

`cargo check --workspace`

The seven R09 work items must be completed in the same commit:

1. Add the `memory-runtime -> memory-authorization` dependency.
2. Delete the local runtime definition.
3. Use the authorization type consistently.
4. Use the unified type for `RetrievalPlan.permission_epoch`.
5. Change the `retrieval_suppression.rs` tests to use `PermissionEpoch::new(value)`.
6. Add the `Hash` derive to the authorization type.
7. Re-export through `pub use` in runtime.

The eight commit units and their order are frozen. R03/R04 and all seven R09 changes must remain atomic. Every commit unit requires a successful workspace check.

## 9. Review Checklist

The review must verify each item individually:

### Ownership

- [ ] R01 OWNER is `memory-domain`.
- [ ] R02 OWNER is `memory-context`.
- [ ] R03 OWNER is `memory-context`.
- [ ] R04 OWNER is `memory-context`.
- [ ] R05 OWNER is `bmcp-protocol`.
- [ ] R06 OWNER is `memory-authorization`.
- [ ] R07 OWNER is `memory-authorization`.
- [ ] R08 OWNER is `memory-runtime`.
- [ ] R09 OWNER is `memory-authorization`.
- [ ] R10 OWNER is `memory-domain`.

### Names and Semantics

- [ ] Both sides of R01 use the same type identity.
- [ ] The domain identity type in R02 is renamed to `ContextEntryIdentity`.
- [ ] R03 is renamed to `DeliveryEvidenceRecord`.
- [ ] R04 is renamed to `DeliveryEvidenceState`.
- [ ] The domain type in R05 is renamed to `EvidenceSourceKind`.
- [ ] The SQLite type in R06 is renamed to `SqliteForgetFenceStore`.
- [ ] The SQLite error type in R07 is renamed to `SqliteForgetFenceStoreError`.
- [ ] The SQLite type in R08 is renamed to `Fts5PersistedIndexWatermark`.
- [ ] Runtime uses and re-exports the authorization type in R09.
- [ ] The compiler type in R10 is renamed to `CompilerStageProvenance`.

### Compatibility

- [ ] `serde_break` is `false` for all groups.
- [ ] R05 wire names are unchanged.
- [ ] R05 `Serialize` behavior is unchanged.
- [ ] R05 schema version is unchanged.
- [ ] R05 artifact revision is unchanged.
- [ ] The five existing R08 fields and wire format are unchanged.
- [ ] No unapproved serde field, variant, or wire rename modification exists.

### Atomic Commits

- [ ] All three R01 crates are completed together.
- [ ] R03/R04 are completed in the same commit.
- [ ] R06/R07 are completed in the same commit as recommended.
- [ ] All seven R09 work items are completed in the same commit.
- [ ] The global order conforms to the frozen order.
- [ ] Every commit unit passes `cargo check --workspace`.

### Status and Gates

- [ ] `planned` has not been recorded as `implemented`.
- [ ] `approved` has not been recorded as `implemented`.
- [ ] The YAML is consistent with this document.
- [ ] No dual OWNER exists.
- [ ] No OWNER is missing.
- [ ] No copied type is used to simulate unification.
- [ ] No independent same-name definitions remain on both sides.
- [ ] P3 PASS has not been interpreted as G3 PASS.

Reviewers must verify ownership, naming, compatibility, atomic commits, and implementation status. Passing this checklist does not itself prove production implementation. P3 PASS does not imply G3 PASS.

## 10. Current Status

| Metric | Current Value |
|---|---|
| Total ruling groups | 10 |
| Number of OWNER crates | 5 |
| Groups with implementation completed | 0 |
| `planned` groups | 10 |
| Current phase | Architecture freeze period |
| Implementation window | P5 / T1 |

**A complete freeze registry ≠ unified production code.**

This document does not grant permission to modify production code. Actual implementation must wait for the P5 controlled-unfreeze window T1.
