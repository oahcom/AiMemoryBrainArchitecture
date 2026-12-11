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
    canonical_status: Canonical
    canonical_scope: "Normative domain-model contract for memory Source provenance, immutable snapshots, transformation lineage, and common-ancestry independence."
    canonical_scope_id: "domain-model/memory-source-provenance-contract"
    canonical_scope_keywords:
      - "memory-source-provenance"
      - "common-ancestry-independence"
      - "source-snapshot-immutability"
      - "issue-1168"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/02-domain-model/memory-source-provenance-contract.md"
    zh-CN: "docs/zh-CN/02-domain-model/memory-source-provenance-contract.md"
---
# MemorySource vs. Provenance Source Edges Canonical Authority Contract (`#1168`)

- **Tracking Issue**: `#1168` (`arch-core`, Domain Model)
- **Work Item**: `AID-2027-1090`
- **Zero-Overlap Delivery Boundary**: Standalone domain-model contract defining semantic authority, identity mapping, cardinality, consistency invariants, authorization, and Forget closure between `MemorySource` and `Provenance.source_edges`. Does not modify `02-domain-model/core-entities.md`, `02-domain-model/relationships-and-provenance.md`, `02-domain-model/phase-2-domain-extension.md`, or `crates/**` (Rust field completeness remains tracked in `#1105`).

## 1. Semantic Relationship and Authoritative Source of Truth

1. **`Provenance` (`Provenance.source_edges[]`) is the sole canonical derivation-lineage authority** for every `source -> derived_target` relationship across `MemoryVersion`, `ClaimRevision`, `RelationRevision`, `FactRevision`, and `ContextVersion`.
2. **`MemorySource` is a canonical constrained specialization (bound attribution projection and typed locator anchor)** over a single backing `Provenance.source_edges[]` entry. It is **not** an independent competing lineage graph.
3. Every `MemorySource` MUST carry an immutable `provenance_edge_ref = (provenance_id, edge_index)` binding it to its authoritative `Provenance.source_edges[]` entry.

## 2. Authoritative Field Ownership Matrix

| Field Group | Authoritative Carrier | Mirror / Specialized Carrier | Conflict Resolution Rule |
| --- | --- | --- | --- |
| Lineage identity (`provenance_id`, `target_ref`, `derivation_kind`, `method_version`, `derived_at`, `input_digests`, `parent_provenance_refs`) | `Provenance` | Referenced via `MemorySource.provenance_edge_ref` | `Provenance` is authoritative; divergent copies fail closed |
| Edge identity (`source_ref` exact versioned ID, `source_role`, `edge_order`) | `Provenance.source_edges[edge_index]` | Denormalized read-through fields on `MemorySource` | `Provenance.source_edges` wins; mismatch rejects write/read with `MEMORY_SOURCE_PROVENANCE_DIVERGENCE` |
| Attribution anchor (`memory_source_id`, `locator_spans[]`, `locator_uri`, `created_at`) | `MemorySource` | Not required on `Provenance` | Owned by `MemorySource` subject to `provenance_edge_ref` binding |
| Visibility & availability (`scope_refs`, `availability_state`) | Jointly constrained by `Provenance` target/source Scope and `ForgetOperation` state | Enforced on `MemorySource` read/query paths | `MemorySource.scope_refs` MUST be a subset of authorized target/source Scopes; Forget state cascades atomically from `Provenance` |

## 3. Normative Invariants (`MSP-01` .. `MSP-06`)

- **`MSP-01` (No Orphan `MemorySource`)**: Creating or persisting a `MemorySource` without a verified, immutable backing `Provenance` and valid `edge_index` MUST fail closed (`ORPHAN_MEMORY_SOURCE_REJECTED`).
- **`MSP-02` (Exact Field Parity)**: `MemorySource.source_ref` (exact versioned ref), `MemorySource.target_ref`, and `MemorySource.source_role` MUST equal `Provenance.source_edges[edge_index]`. Any divergence fails closed (`MEMORY_SOURCE_PROVENANCE_DIVERGENCE`) and MUST NOT silently overwrite `Provenance`.
- **`MSP-03` (Bounded Cardinality & Anti-Duplication)**: Each `Provenance.source_edges[edge_index]` maps to `0..1` canonical `MemorySource` record. Multiple byte/line/span anchors within the same `(source_ref, target_ref, source_role)` MUST be represented in `MemorySource.locator_spans[]` rather than spawning duplicate `MemorySource` rows.
- **`MSP-04` (Immutability & Correction Lineage)**: Neither `Provenance` nor `MemorySource` is mutated in place after commit. Correcting source attribution creates a new `Provenance` revision (referencing prior `parent_provenance_refs`) and a new bound `MemorySource`; historical replay resolves the exact `(Provenance, MemorySource)` revision pair.
- **`MSP-05` (Duplicate-Source Independence)**: Epistemic independence and echo-chamber anti-inflation checks MUST evaluate canonical `Provenance` ancestor DAG roots (`source_ref` + `parent_provenance_refs`), never raw `MemorySource` row counts.
- **`MSP-06` (Authorization & Global Forget Closure)**:
  - **Authorization**: Read paths MUST enforce caller `Scope` authorization against both `MemorySource.scope_refs` and the underlying `Provenance` target/source Scopes; unauthorized `MemorySource` entries fail closed without leaking existence.
  - **Forget Closure**: Global Forget (`ForgetOperation`) traverses `Provenance.source_edges` as the authoritative dependency graph and transitions all bound `MemorySource` records to `availability_state = forgotten` (or tombstone/erasure) atomically within the same `fence_generation`.

## 4. Verification and Conformance Gates (`GATE-MSP-01` .. `GATE-MSP-04`)

| Gate ID | Required Verification Scenario | Expected Fail-Closed Outcome |
| --- | --- | --- |
| `GATE-MSP-01` | Attempt to persist `MemorySource` with missing or out-of-range `provenance_edge_ref` | Rejected with `ORPHAN_MEMORY_SOURCE_REJECTED` |
| `GATE-MSP-02` | Attempt to persist or read `MemorySource` whose `source_ref` or `source_role` diverges from `Provenance.source_edges[edge_index]` | Rejected with `MEMORY_SOURCE_PROVENANCE_DIVERGENCE`; `Provenance` unchanged |
| `GATE-MSP-03` | Two `MemorySource` records or multi-span locators referencing the same `Provenance` ancestor root | Independence score counts one canonical source root; duplicate `MemorySource` for same edge rejected |
| `GATE-MSP-04` | Execute `ForgetOperation` on an underlying source within `fence_generation = G` | `Provenance` traversal marks all bound `MemorySource` entries `forgotten` atomically before fence `G` completes |
