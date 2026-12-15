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
        - "Issue #1159"
        - "14-ai-development/work-items/AID-2027-1065/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Records Owner Decision D-1 for Issue #1159 as a standalone domain-model contract; formal post-PR Owner ratification pending."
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
      - "relation-revision-identity"
      - "historical-reference"
      - "relation-revision-ref"
      - "domain-model"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/relation-revision-identity-and-historical-reference-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/relation-revision-identity-and-historical-reference-contract.md"
    mirrors: []
---

# Relation Revision Identity and Exact Historical Reference Contract

- Work Item: `AID-2027-1065` (Issue `#1159`, Owner Decision `D-1`, Frame `#1099`)
- Source: [Canonical source](../../../02-domain-model/relation-revision-identity-and-historical-reference-contract.md)
- Source revision: d49fbf54daeb7d1a04933a430713e3e2314529dd
- Owner: B — Domain Model Architect
- Status: PROPOSED — pure domain-model architecture specification; no Rust code or DDL change authorized
- Baseline: `6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`
- Language pair: this document, `docs/en/02-domain-model/relation-revision-identity-and-historical-reference-contract.md`, and `docs/zh-CN/02-domain-model/relation-revision-identity-and-historical-reference-contract.md` are normative semantic peers

## 1. Purpose, Scope, and Authority Boundary

This specification defines the normative domain-model contract for immutable `Relation` revision identity, expected-version head advancement, exact historical reference pinning, and canonical version-shape reconciliation across versioned domain objects. It records Owner Decision `D-1` (`DECIDED`, Issue `#1159`, Frame `#1099`) and is normatively synchronized with `02-domain-model/relationships-and-provenance.md`, `02-domain-model/core-entities.md`, and `02-domain-model/domain-model-overview.md`.

- **In scope**: Logical identity versus immutable revision state for `Relation`; parented revision lineage and expected-version concurrency; exact `RelationRevisionRef` pinning in `MemoryVersion` versus explicit live-head references; reconciliation of the canonical versioned object list (`Entity`, `Relation`, `Provenance`, `ConflictSet` alongside `Memory`, `Context`, `Claim`, `Fact`); participation of `RelationRevisionRef` in provenance, authorization, and Forget traversal; and binding conformance invariants.
- **Out of scope**: Prescribing Rust struct/enum/field names, physical database schemas, SQL DDL, storage indexes, or runtime wire encodings. No `crates/**` change is authorized by this specification.
- **Cross-Owner authority boundary**:
  - **Owner B (Domain Model Architect)** retains sole authority over domain-semantic identity, revision immutability, reference pinning semantics, and canonical object invariants.
  - **Owner D (Memory Brain Architect)** retains sole decision authority over D-owned canonical memory lifecycle execution, Forget execution (`ForgetOperationId` / `ForgetFence` and dependency inventory contract), logical Fence and Cursor semantics, and visibility publication gates (`03-memory-brain/**`), per `02-domain-model/relationships-and-provenance.md` §13 and `09-security-governance/forget-retention-backup-and-erasure-policy.md` §2.
  - **Cross-Owner Physical Consistency Layer (`10-storage-consistency/**`)** governs cross-owner physical persistence, physical transaction/commit execution, CAS/MVCC storage enforcement, and recovery mechanics; its mechanisms MUST respect each logical Owner's independent authority (Owner B's domain semantics, Owner D's canonical lifecycle and logical Fence/Cursor, Owner G's `ContextVersion`, and Owner I's authorization and Forget/retention policy) without replacing or transferring logical Owner authority.
  - **Owner G (Memory Context Architect)** retains sole authority over `06-memory-context/context-versioning.md` and the established `ContextVersion` (`context_version_id`, `parent_version_id`) contract.
  - **Owner I (Security / Authorization & Forget Policy)** retains sole authority over access-control policy evaluation, tenant/scope enforcement, and Forget/erasure retention policy.

## 2. Unified Version Shape Principle

Every versioned domain object in the AiMemoryBrainArchitecture canonical domain model MUST follow one uniform version shape, matching the established `ClaimRevision` pattern (`revision_ref`, `<object>_ref`, `parent_revision_ref`):

1. **Stable Logical Identity (`<Object>Ref`)**: A permanent, immutable identifier representing the logical object across its entire lifecycle.
2. **Immutable Revision Record (`<Object>Revision`)**: A write-once snapshot capturing the object's semantic state at a specific point in its lineage.
3. **Immutable Revision Reference (`<Object>RevisionRef`)**: A unique, content- or version-addressable reference pointing to one exact `<Object>Revision`.
4. **Explicit Parent Pointer (`parent_revision_ref`, or pre-existing canonical alias `parent_version_id` on `MemoryVersion` and `ContextVersion`)**: Every versioned object revision MUST declare an explicit nullable parent-revision pointer (`null`/absent exclusively for the initial revision `revision = 1`, and referencing the immediately preceding `<Object>RevisionRef` for every subsequent revision). New and reconciled revision contracts (including `RelationRevision`) MUST name this field `parent_revision_ref`; pre-existing `MemoryVersion` (`02-domain-model/core-entities.md` §4) and Owner G's `ContextVersion` (`06-memory-context/context-versioning.md`) satisfy this invariant via their established `parent_version_id` field without silent field renaming.

No newly introduced or reconciled versioned object revision contract in the canonical domain model may omit an explicit parent-revision pointer (`parent_revision_ref`, or preserved `parent_version_id` on pre-existing `MemoryVersion` and Owner G's `ContextVersion`); peer objects marked as `target alignment` in §6 remain governed by their respective canonical specs until formally migrated.

## 3. Relation Identity vs. Immutable Revision State

A `Relation` MUST separate stable identity from immutable revision state:

- **`RelationRef` (Stable Identity)**: Permanently identifies the logical relation. Any semantic modification to a single logical relation MUST create a new `RelationRevision` under the same `RelationRef`; the alternative design of minting a new `RelationRef` identity on every semantic change is explicitly rejected. The sole bounded exception where new `RelationRef` identities are minted is an atomic endpoint-lifecycle topology transition (an Entity endpoint `split`, multi-edge replacement, or an Entity endpoint `merge` creating a new consolidated successor edge per `02-domain-model/relationships-and-provenance.md` §3), where each affected active `Relation` appends a terminal `superseded` `RelationRevision` on its own linear chain and links explicitly to its successor `RelationRef`(s).
- **`RelationRevision` & `RelationRevisionRef` (Immutable Revision)**: Each semantic or lifecycle change on a `RelationRef` produces a new immutable `RelationRevision` addressed by a distinct `RelationRevisionRef`.

### 3.1 Field Partition Matrix

| Partition | Mutability | Canonical Logical Attributes |
| --- | --- | --- |
| **Stable Identity** (`RelationRef`) | Immutable for life of relation | `RelationRef`, `relation_type` name, `scope_refs` owner scope |
| **Immutable State per Revision** (`RelationRevision`) | Frozen at revision creation; never mutated in place | Endpoints (typed source/target referents), relation type-definition version (`relation_type_version`: `RegistrySnapshotRef` authoritative when supplied; bare `SemVer` MUST resolve uniquely to an immutable registry snapshot or fail closed), directionality, qualifiers, valid time (`valid_from`, `valid_to`), epistemic status, evidence/provenance refs, lifecycle state |

Nothing semantic in a `RelationRevision` is mutable in place. Changing an endpoint, upgrading the type-definition version, altering directionality or qualifiers, adjusting valid time, updating epistemic status, attaching or withdrawing evidence/provenance refs, or transitioning lifecycle state MUST emit a new `RelationRevision`.

## 4. Lineage, Expected-Version Concurrency, and Lifecycle Transitions

### 4.1 Parented Lineage and Monotonic Revision Numbers

- Every `RelationRevision` MUST carry `parent_revision_ref` and a strictly monotonic integer `revision` (`1, 2, 3, ...`) scoped to its `RelationRef`.
- Revision `1` has `parent_revision_ref = null`. For every revision `k > 1`, `parent_revision_ref` MUST equal the `RelationRevisionRef` of revision `k - 1`.

### 4.2 Expected-Version Head Advancement

- A relation's current head pointer tracks the latest committed `RelationRevisionRef` and `revision` for that `RelationRef`.
- Consistent with optimistic expected-version concurrency (`#1109`), every head advance MUST supply an explicit expected head (`expected_head_revision_ref` / `expected_revision`).
- If the supplied expectation does not match the current head at commit time, the head advance MUST fail closed and reject the stale expectation without mutating the current head or prior revisions. Silent last-writer-wins overwrites are forbidden.

### 4.3 Correction, Supersession, Retraction, and Reinstatement

- **Correction**: Correcting any semantic attribute (endpoints, qualifiers, valid time, epistemic status, or evidence refs) MUST append a new `RelationRevision` whose `parent_revision_ref` points to the prior head.
- **Supersession (including Endpoint Merge/Split Alignment with `02-domain-model/relationships-and-provenance.md` §3)**: Superseding a relation state MUST append a new `RelationRevision` (`lifecycle_state = superseded`, chained via `parent_revision_ref` on the existing `RelationRef`) rather than overwriting or mutating prior snapshots. When an Entity endpoint `merge` or `split` affects an active `Relation`, that `Relation` appends a `superseded` `RelationRevision` in the same atomic transaction recording explicit successor reference(s) and an unambiguous endpoint-to-successor mapping; where an endpoint `split` requires multiple replacement relations (1-to-N topology), each replacement edge is created as a distinct `RelationRef` (initial `revision = 1`, `parent_revision_ref = null`) carrying explicit predecessor lineage back to the superseded `RelationRevisionRef`; where an endpoint `merge` consolidates or replaces an active `Relation` (N-to-1 or 1-to-1 topology), each superseded `Relation` appends a terminal `superseded` `RelationRevision` on its own chain pointing to either an existing surviving `RelationRef` (which advances with a new `RelationRevision` recording the merged endpoint and predecessor lineage) or a newly minted successor `RelationRef` (`revision = 1`, `parent_revision_ref = null`) carrying explicit predecessor lineage back to every superseded `RelationRevisionRef`.
- **Retraction**: Retracting a relation MUST be recorded as a new lifecycle `RelationRevision` (e.g., `retracted`) chained to the prior head so historical audits can reconstruct both pre-retraction and post-retraction states.
- **No In-Place Reinstatement**: In-place mutation to clear a retraction flag or restore an earlier revision is strictly forbidden. Any policy-permitted reinstatement MUST be represented as a new parented `RelationRevision` chained to the current head, preserving the full retraction interval in lineage history.

### 4.4 Cross-Identity Topology Lineage (`RelationTopologyTransition`)

Because `parent_revision_ref` strictly links consecutive revisions within a **single** `RelationRef` linear chain (and any newly minted successor `RelationRef` has `parent_revision_ref = null` at `revision = 1`), cross-identity Entity `merge` (N-to-1 / 1-to-1) and `split` (1-to-N) lineage MUST NOT be overloaded onto `parent_revision_ref`. Instead, every cross-`RelationRef` endpoint topology transition MUST emit an immutable logical **`RelationTopologyTransition`** record committed atomically in the same CAS transaction as the terminal `superseded` predecessor revision(s) and the successor revision(s):

- **`transition_id`**: Stable immutable transition identity (`OpaqueId`), used for audit indexing and idempotent retry deduplication.
- **`transition_kind`**: Controlled enum (`merge`, `split`, `replace`).
- **`predecessor_revision_refs`**: Non-empty `RelationRevisionRef[]` pinning every terminal `superseded` predecessor revision participating in the transition.
- **`successor_revision_refs`**: Non-empty `RelationRevisionRef[]` pinning every surviving or newly minted successor revision created by the transition.
- **`endpoint_successor_mapping`**: Explicit, unambiguous mapping from each superseded endpoint reference to its successor `Entity` endpoint reference(s) and corresponding successor `RelationRevisionRef`(s).
- **`reason` & `provenance_ref`**: Auditable transition rationale and triggering Entity merge/split provenance reference, plus commit timestamp (`committed_at`).
- **Fail-Closed & Traversal Binding**: If any predecessor head expectation is stale, or if any successor reference or `endpoint_successor_mapping` entry cannot be deterministically validated, the entire transition MUST fail closed with zero partial writes and an auditable failure record. Committed `RelationTopologyTransition` records are immutable, participate in Provenance traversal and **Owner D / Owner I** Forget dependency traversal so cross-identity lineage remains deterministically auditable and erasable.

## 5. Exact Historical References vs. Live-Head References

### 5.1 Pinning Rule for `MemoryVersion`

- `MemoryVersion` MUST pin the **exact `RelationRevisionRef`** for every relation whose interpretation, validity, epistemic weight, or derivation depends on the relation's state at that version.
- Pinning an exact `RelationRevisionRef` guarantees deterministic historical replay: subsequent corrections, supersessions, or retractions of the same `RelationRef` cannot retroactively alter the semantics of an already-committed `MemoryVersion`.

### 5.2 Separate Field Rule for Live-Head Consumers

- Referencing a bare `RelationRef` is ONLY permitted where the consumer explicitly intends to read the relation's **current** head state (for example, live navigation or current-graph projection).
- Any contract or schema that permits a bare `RelationRef` MUST expose it under a **separate, explicitly distinct field name** (such as `current_relation_ref` or `live_relation_ref`), NEVER by overloading a historical revision pin field (`relation_revision_ref`) to accept either a revision reference or a bare logical identity.

### 5.3 Legacy Reference Migration and Unresolvable Historical References

- Pre-`D-1` historical `MemoryVersion.relation_refs` records written under the legacy bare `OpaqueId[]` model MUST NOT be silently bound to a relation's current live head (`RelationRef` head) during migration, backfill, or historical replay.
- A legacy `OpaqueId` reference may be upgraded to an exact `RelationRevisionRef` ONLY when the exact `RelationRevision` active at the `MemoryVersion` commit point can be deterministically and verifiably reconstructed (for example, a single immutable revision existed or an authoritative audit/temporal proof uniquely identifies the revision).
- Whenever a legacy reference's exact historical `RelationRevisionRef` cannot be deterministically reconstructed (for example, the underlying relation underwent multiple unversioned semantic mutations prior to `D-1`), historical replay and migration MUST preserve it as explicitly unresolvable (`UNKNOWN` / `UNRESOLVABLE_LEGACY_REF`) with auditable provenance rather than fabricating a precise revision pin or falling back to live head.

## 6. Canonical Versioned Object Reconciliation

To eliminate split versioning models across the domain corpus (complementing `02-domain-model/relationships-and-provenance.md` and `02-domain-model/domain-extension-boundary.md`), the table below records the canonical revision-shape alignment for all eight versioned domain objects. `Relation` is normatively defined in full by this contract (`D-1`); pre-existing field names in `02-domain-model/core-entities.md` (such as `MemoryVersion.parent_version_id`) are preserved without silent renaming, Owner G's pre-existing `ContextVersion` (`06-memory-context/context-versioning.md`, with `context_version_id` and `parent_version_id`) is preserved under Owner G's authority without silent renaming, and peer Owner B object types (`Entity`, `Provenance`, `ConflictSet`) remain governed by their respective canonical specs (with target revision shapes below tracked for subsequent dedicated contract alignment rather than silently overriding existing definitions such as `ConflictSet(..., aggregate_revision)`):

| Canonical Object | Stable Identity | Immutable Revision | Revision Reference | Parent Pointer | Status after `D-1` |
| --- | --- | --- | --- | --- | --- |
| `Memory` | `MemoryRef` (`memory_id`) | `MemoryVersion` | `MemoryVersionRef` (`memory_version_id`) | `parent_version_id` (parent-pointer role aligned) | Pre-existing (`core-entities.md` §4) |
| `Context` | `ContextRef` (`context_id`) | `ContextVersion` | `ContextVersionRef` (`context_version_id`) | `parent_version_id` (parent-pointer role aligned, Owner G) | Pre-existing (`06-memory-context/context-versioning.md`) |
| `Claim` | `ClaimRef` | `ClaimRevision` | `ClaimRevisionRef` | `parent_revision_ref` | Aligned (pre-existing) |
| `Fact` | `FactRef` | `FactRevision` | `FactRevisionRef` | `parent_revision_ref` | Aligned (pre-existing) |
| `Entity` | `EntityRef` | `EntityRevision` | `EntityRevisionRef` | `parent_revision_ref` (target alignment) | Target shape aligned by `D-1` |
| `Relation` | `RelationRef` (`relation_id`) | `RelationRevision` | `RelationRevisionRef` (`relation_revision_ref`) | `parent_revision_ref` | Normatively defined by `D-1` |
| `Provenance` | `ProvenanceRef` | `ProvenanceRevision` | `ProvenanceRevisionRef` | `parent_revision_ref` (target alignment) | Target shape aligned by `D-1` |
| `ConflictSet` | `ConflictSetRef` | `ConflictSetRevision` (target) | `ConflictSetRevisionRef` (target) | `parent_revision_ref` (target alignment) | Target shape (deferred to dedicated Owner B migration; current spec retains `aggregate_revision`) |

## 7. Provenance, Authorization, and Forget Traversal Integration

Exact `RelationRevisionRef` identifiers participate as first-class nodes in cross-cutting governance and lifecycle traversals:

- **Provenance traversal**: Derivation records and evidence chains cite exact `RelationRevisionRef` values so lineage inspection binds to the exact endpoints, qualifiers, valid time, and epistemic status that held when a conclusion was derived.
- **Authorization traversal**: Owner I's scope and principal authorization checks evaluate both the relation's stable `scope_refs` owner scope and the target `RelationRevisionRef`'s immutable endpoints and evidence refs; widening or narrowing scope requires an authorized new relation or policy-governed boundary transition rather than silent mutation of `scope_refs`.
- **Forget and erasure traversal**: Exact `RelationRevisionRef` dependency identification participates in **Owner D**'s canonical Forget target/dependency inventory contract and logical Forget execution/fencing path (`09-security-governance/forget-retention-backup-and-erasure-policy.md` §2), governed by **Owner I**'s authorization, target inventory policy, and Forget/retention policy (with physical storage/backup erasure executed under the cross-owner `10-storage-consistency/**` layer and storage/backup operators), so tombstoning or erasure applies deterministically at revision granularity without silently corrupting unrelated historical references.

## 8. Binding Conformance Invariants and Red Cases

Under the repository's current pure-architecture documentation phase (`crates/**` frozen; no executable Rust test edits authorized in this PR), this contract normatively binds the five conformance invariants below—covering Issue `#1159`'s historical reproducibility criteria across endpoints, qualifiers, evidence, vocabulary, and lifecycle—as mandatory acceptance gates for downstream specifications and future implementation test suites once `crates/**` implementation is authorized:

1. **`relation_revision_rejects_stale_expected_head` (Mandatory Red Case)**: Given a `RelationRef` at head `revision = k` (`RelationRevisionRef = R_k`), any attempt to commit a new `RelationRevision` with `expected_revision < k` or `expected_head_revision_ref != R_k` MUST be rejected fail-closed; head MUST remain `R_k` and no partial revision may become visible.
2. **`all_versioned_objects_declare_parent_revision_ref` (Mandatory Conformance Assertion)**: Every aligned versioned canonical object type (`Memory`, `Context`, `Claim`, `Fact`, `Relation`) and any newly introduced or migrated revision contract (`Entity`, `Provenance`, `ConflictSet` upon dedicated peer-spec migration) MUST declare an explicit parent-revision pointer (`parent_revision_ref`, or the preserved canonical alias `parent_version_id` on `MemoryVersion` and Owner G's `ContextVersion`); any aligned or new versioned revision contract omitting a parent-revision pointer MUST fail conformance validation.
3. **`relation_semantic_change_preserves_stable_relation_ref`**: Updating endpoints, type-definition version, directionality, qualifiers, valid time, epistemic status, evidence/provenance refs, or lifecycle state MUST keep `RelationRef`, `relation_type`, and `scope_refs` invariant while allocating a new `RelationRevisionRef` with `revision = k + 1` and `parent_revision_ref = R_k`.
4. **`relation_revision_immutable_no_in_place_reinstatement`**: Retracted or superseded `RelationRevision` snapshots MUST remain bit-for-bit semantically immutable; reinstatement MUST append a new parented revision rather than mutating a historical revision.
5. **`memory_version_pins_exact_relation_revision_ref_distinct_from_live_ref`**: Historical `MemoryVersion` relation references MUST bind exclusively to `RelationRevisionRef`; bare `RelationRef` pointers MUST only appear in explicitly separated live-head fields.
