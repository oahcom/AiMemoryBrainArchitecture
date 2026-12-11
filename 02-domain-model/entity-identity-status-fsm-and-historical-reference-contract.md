---
document_metadata:
  steward: "B Owner / Domain Model Architect"
  domain: "domain-model"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #1167"
        - "14-ai-development/work-items/AID-2027-1068/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Records Owner Decision for Issue #1167 (applying D-1 to Entity identity status FSM and historical reference resolution) as a standalone domain-model contract; formal post-PR Owner ratification pending."
    usage_status: "Active"
    modification_status: "Unchanged"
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "entity-identity-status"
      - "identity-fsm"
      - "historical-reference"
      - "domain-model"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/02-domain-model/entity-identity-status-fsm-and-historical-reference-contract.md"
    zh-CN: "docs/zh-CN/02-domain-model/entity-identity-status-fsm-and-historical-reference-contract.md"
    mirrors: []
---

# Entity Identity Status FSM and Historical Reference Resolution Contract

- Work Item: `AID-2027-1068` (Issue `#1167`, Owner Decision applying `D-1` to `Entity`, Frame `#1099`)
- Owner: B — Domain Model Architect (reconciling B / D / I cross-owner boundaries)
- Scope: Pure architecture domain-model specification; authorizes zero Rust/DDL implementation changes (`0 crates/**`).

## 1. Purpose and Cross-Issue Reconciliation

This contract records the Owner's binding decision on Issue `#1167` (`2026-11-25`) as a standalone domain-model normative specification, reconciling Owner B's `Entity` model (`02-domain-model/core-entities.md` §6, `02-domain-model/phase-2-domain-extension.md` §3.3) with Owner D's entity lifecycle proposal (`docs/en/03-memory-brain/entity-and-relationship-manager.md` §7) and closing the shared structural absence across `#1108`, `#1112`, `#1115`, and `#1116`:

1. **Unified D-1 Revision Shape for Entity**: `Entity` adopts the `D-1` versioned object shape: stable `EntityRef` (`entity_id`), immutable `EntityRevision`, exact immutable `EntityRevisionRef`, and monotonic `parent_revision_ref`.
2. **Reconciliation with `#1108` / `#1112` / `#1115` / `#1116`**:
   - `#1112` (base/extension binding): every identity extension record binds to an exact `EntityRevisionRef`, eliminating detached mutable sidecars.
   - `#1116` (identity evidence): `identity_evidence_refs` is a **required, non-empty** field on every `EntityRevision` and every identity status transition record.
   - `#1115` (alias Scope/time): entity aliases and their Scope/valid-time qualifiers are frozen per `EntityRevision` so alias changes never mutate historical identity meaning.
   - `#1108` (split reference allocation): a `Split` transition writes explicit immutable `predecessor -> successor` edges and governed allocation records; dependent references are never silently reallocated.

## 2. Entity Identity Status State Machine (FSM)

`Entity.identity_status` has five exhaustive states: `Provisional`, `Resolved`, `Merged`, `Split`, and `Retired`.

### 2.1 Allowed Transitions

| From | To | Required Artifacts |
| --- | --- | --- |
| `Provisional` | `Resolved` | New `EntityRevision` with `parent_revision_ref`, non-empty `identity_evidence_refs`, `reason`, authorized `actor`, and `Scope`/`Permission` check. |
| `Resolved` | `Merged` | Immutable `EntityMergeRecord` (`source_entity_ref`, `merged_into_entity_id` survivor in `Resolved` state, redirect edge), `identity_evidence_refs`, `reason`, `actor`, `Scope`/`Permission`. |
| `Resolved` | `Split` | Immutable `EntitySplitRecord` (`predecessor_entity_ref`, non-empty `successor_entity_refs[]`, explicit governed allocation manifest per `#1108`), `identity_evidence_refs`, `reason`, `actor`, `Scope`/`Permission`. |
| `Resolved` | `Retired` | Immutable retirement `EntityRevision` with `identity_evidence_refs`, `reason`, `actor`, and `Scope`/`Permission`. |

### 2.2 Forbidden Transitions (Fail-Closed)

All transitions not listed in §2.1 MUST be rejected fail-closed with deterministic error codes:

- **No exit from terminal states**: any transition leaving `Merged`, `Split`, or `Retired` MUST fail (`ERR_ENTITY_TERMINAL_STATUS`).
- **No merging provisional entities**: `Provisional -> Merged` MUST fail (`ERR_PROVISIONAL_MERGE_FORBIDDEN`); an unresolved identity cannot be a merge source or merge survivor.
- **No bypassing resolution**: `Provisional -> Split` and `Provisional -> Retired` MUST fail (`ERR_PROVISIONAL_TRANSITION_FORBIDDEN`).
- **No in-place status reversal**: `Resolved -> Provisional` and any in-place resurrection of `Retired`, `Merged`, or `Split` MUST fail (`ERR_ENTITY_REINSTATEMENT_FORBIDDEN`).

## 3. Serving and Query Semantics

| `identity_status` | Current / Live Serving | Authoritative for Joins | Historical Ref Resolution (`EntityRevisionRef`) |
| --- | --- | --- | --- |
| `Provisional` | Readable and rankable | **No** (non-authoritative; MUST NOT serve as canonical join key or merge source) | Exact immutable revision |
| `Resolved` | Served as active canonical entity | **Yes** | Exact immutable revision |
| `Merged` | Redirects via immutable redirect edge to `merged_into_entity_id` survivor | Redirects to survivor (not independent) | Exact historical revision (never rewritten) |
| `Split` | Resolves **only** through explicit `predecessor -> successor` edges | Only via explicit successor allocation | Exact historical revision (never rewritten) |
| `Retired` | **Not served** in active/live queries | **No** | **Resolvable** by exact historical ref for audit/replay |

## 4. Mandatory Transition Guards and Authority Boundaries

1. **Four-Part Guard**: Every status transition MUST validate all four fields before commit:
   - `identity_evidence_refs` (non-empty verifiable evidence pointers, per `#1116`);
   - `reason` (non-empty structured transition rationale);
   - `actor` (verified principal with authority for the transition class);
   - `Scope` and `Permission` authorization verdict (fail-closed if missing, expired, or out of scope).
2. **B / D / I Authority Boundary**:
   - **Owner B (Domain Model)**: owns `Entity` / `EntityRevision` schema, FSM transition legality, serving semantics, and historical reference invariants.
   - **Owner D (Memory Brain)**: owns canonical commit execution, immutable merge/split operation records, redirect index maintenance, and governed reference-migration execution.
   - **Owner I (Security & Governance)**: owns `Scope` / `Permission` authorization evaluation and audit-trail enforcement.

## 5. Redirect, Never Rewrite and No In-Place Reinstatement

1. **Redirect, Never Rewrite**:
   - When `Entity A` merges into `Entity B`, live-identity resolution for `A` follows an explicit immutable redirect edge `A -> B` (with cycle detection and bounded hop resolution).
   - Historical `MemoryVersion`, `ClaimRevision`, `FactRevision`, `RelationRevision`, and audit records referencing `EntityRevisionRef` of `A` MUST remain bit-for-bit unchanged and MUST NOT be rewritten to `B`.
   - When `Entity A` splits into `{B, C}`, `A` records explicit `predecessor -> successor` edges and governed allocation metadata; dependent references MUST NOT be silently reallocated.
2. **No In-Place Reinstatement**:
   - A `Retired` (or `Merged`/`Split`) entity MUST NEVER be resurrected in place by flipping `identity_status` back to `Resolved`.
   - If a retired entity returns to active use, the system MUST mint a **new `EntityRef`** carrying an explicit lineage pointer (`lineage_parent_entity_ref` / `supersedes_retired_entity_ref`) to the retired entity, preserving verifiable historical state.

## 6. Concurrency, Idempotent Replay, and Atomicity

- **Optimistic Concurrency**: Every transition MUST specify `expected_parent_revision_ref`. If the current head revision differs, the transition MUST fail closed (`ERR_STALE_ENTITY_REVISION`) without partial mutation.
- **Idempotent Replay**: Merge, split, and retirement transitions MUST carry a deterministic `transition_idempotency_key` so retries return the already-committed `EntityRevisionRef` and operation record without minting duplicate redirect or successor edges.
- **Atomic Coordination with Owner D**: Status transition, `EntityRevision` commit, and immutable redirect/split operation record publication MUST commit atomically under Owner D's canonical commit cursor.

## 7. Binding Conformance Invariants and Red Cases

Every conforming implementation and domain validator MUST enforce the following testable invariants:

1. `entity_merge_redirects_without_rewriting_history`: Merging `Resolved` entity `A` into `Resolved` entity `B` resolves live queries for `A` to `B` via redirect edge while preserving pre-merge `EntityRevisionRef` and historical `MemoryVersion` snapshots unchanged.
2. `provisional_entity_cannot_be_merge_source`: Attempting `Provisional -> Merged` (as source or survivor) MUST fail closed with `ERR_PROVISIONAL_MERGE_FORBIDDEN`.
3. `terminal_entity_status_rejects_reinstatement_in_place`: Attempting to transition out of `Retired`, `Merged`, or `Split` MUST fail closed; return of a retired entity MUST mint a new `EntityRef` with explicit lineage.
4. `entity_split_requires_explicit_successor_edges`: Attempting `Resolved -> Split` without non-empty `successor_entity_refs` and explicit allocation metadata MUST fail closed; dependent historical references remain unrewritten.
5. `entity_transition_rejects_missing_evidence_or_authority`: Any transition missing `identity_evidence_refs`, `reason`, authorized `actor`, or valid `Scope`/`Permission` verdict MUST fail closed.
