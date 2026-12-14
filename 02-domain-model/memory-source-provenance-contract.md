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
    canonical_status: Candidate
    canonical_scope: "Normative domain-model contract for memory Source provenance, immutable snapshots, transformation lineage, and common-ancestry independence."
    canonical_scope_id: "domain-model/memory-source-provenance-contract"
    canonical_scope_keywords:
      - "memory-source-provenance"
      - "common-ancestry-independence"
      - "source-snapshot-immutability"
      - "issue-1168"
    canonical_conflict_status: Under-Review
    normative_status: Informative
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
2. **`MemorySource` is a canonical constrained specialization** over a single backing `Provenance.source_edges[]` entry, re-stating only `role`, `source_ref`, and `memory_source_id` (aligned with `#1168` Owner Decision C1 #4 and `crates/memory-domain/src/lib.rs:437-441`). It is **not** an independent competing lineage graph and does not own separate locator, Scope, time, availability, or digest authority.
3. Every `MemorySource` MUST be bound by an external immutable association `provenance_edge_ref = (provenance_id, edge_index)` to its authoritative `Provenance.source_edges[]` entry (preserving the current three-field Rust struct in `crates/memory-domain/src/lib.rs:437-441`; any future persisted-field evolution tracked in `#1105` MUST preserve exact 1-to-1 binding semantics).
4. **Candidate Precedence & Legacy Reconciliation**: Under `#1168` Owner Decision C1 #4, this Draft/Candidate contract specifies the target `MemorySource` vs. `Provenance.source_edges` field ownership and cardinality model. Legacy prose assigning `locator`, `Scope`, `time`, `availability`, or `digest` ownership to `MemorySource` in `02-domain-model/core-entities.md:225`, `02-domain-model/relationships-and-provenance.md:158`, and `02-domain-model/phase-2-domain-extension.md:161` remains under reconciliation (`canonical_conflict_status: Under-Review`); formal supersession and normative promotion take effect only after Owner B ratification and post-release follow-up sync of those legacy documents (left untouched here to preserve the Zero-Overlap Delivery Boundary). In alignment with `02-domain-model/relationships-and-provenance.md` §12.1 (Bug-03), source-level locator, acquisition/recording time, integrity digest, `Scope`, and source availability/revocation state remain exclusively owned by `Evidence` (source-level); `Provenance` (causal lineage) owns only derivation-lineage identity and direct `source_edges` references (with optional edge-local span selection) and MUST NOT duplicate or supersede `Evidence` source-level authority.

## 2. Authoritative Field Ownership Matrix

| Field Group | Authoritative Carrier | Mirror / Specialized Carrier | Conflict Resolution Rule |
| --- | --- | --- | --- |
| Lineage identity (`provenance_id`, `target_ref`, `derivation_kind`, `method_version`, `derived_at`, `input_digests`, `parent_provenance_refs`) | `Provenance` | Referenced via `MemorySource.provenance_edge_ref` | `Provenance` is authoritative; divergent copies fail closed |
| Edge identity & restated fields (`source_ref` exact versioned ID, `role` / `source_role`, `edge_order`) | `Provenance.source_edges[edge_index]` | `MemorySource` re-states only `role`, `source_ref`, and `memory_source_id` | `Provenance.source_edges` wins; mismatch rejects write/read with `MEMORY_SOURCE_PROVENANCE_DIVERGENCE` |
| Source-level locator, time & integrity digest (`locator_uri` / payload locator, acquisition/recording `time` / `created_at`, integrity `digest`) vs. edge-local span selection (`locator_spans[]`) | `Evidence` (source-level authoritative owner per `relationships-and-provenance.md` §12.1 for `locator_uri`, acquisition/recording times, and integrity digest); `Provenance.source_edges[edge_index]` carries only `source_ref` and optional edge-local span selection (`locator_spans[]`) referencing that `Evidence` | Not owned by `MemorySource` (`MemorySource` re-states only `role`, `source_ref`, `memory_source_id`) | `Evidence` is authoritative for source-level locator, time, and integrity digest; `Provenance.source_edges` MUST NOT redefine or overwrite source-level `Evidence` fields, and any divergent projection or unresolved `source_ref` fails closed |
| Source visibility & availability (`Scope` / `scope_refs`, `availability` / `availability_state` / revocation state) | `Evidence` (source-level authoritative owner per `relationships-and-provenance.md` §12.1 for source `Scope` and availability/revocation state), evaluated alongside `Provenance` target `Scope` and `ForgetOperation` state | Not independently owned by `MemorySource` or `Provenance.source_edges`; traversal, independence, authorization, replay, and Forget traverse `Provenance.source_edges` to resolve authoritative source `Evidence` | `Evidence` is authoritative for source-level `Scope` and `availability_state`, while `Provenance.source_edges` is the authoritative causal edge set for traversal and Forget dependency discovery; authorization enforcement belongs to Owner I and atomic Forget/commit semantics remain `PENDING CROSS-OWNER DECISION` (Owner D, `phase-2-domain-extension.md`) |

## 3. Normative Invariants (`MSP-01` .. `MSP-06`)

- **`MSP-01` (No Orphan `MemorySource`)**: Creating or persisting a `MemorySource` without a verified, immutable backing `Provenance` and valid `edge_index` MUST fail closed (`ORPHAN_MEMORY_SOURCE_REJECTED`).
- **`MSP-02` (Exact Field & Target Parity)**: `MemorySource` re-states only `role`, `source_ref` (exact versioned ref), and `memory_source_id`; its restated `source_ref` and `role` MUST equal `Provenance.source_edges[edge_index]`, and the parent `Provenance.target_ref` (sole target authority) MUST match the owning `MemoryVersion` or derived target. Any source, role, or target divergence fails closed (`MEMORY_SOURCE_PROVENANCE_DIVERGENCE`) and MUST NOT silently overwrite `Provenance`.
- **`MSP-03` (Conditional Cardinality & Anti-Duplication)**: Cardinality between `Provenance.source_edges[edge_index]` and `MemorySource` is strictly conditional on the derived target type: (a) every `Provenance.source_edges[edge_index]` whose target is a `Memory` / `MemoryVersion` MUST map to **exactly `1` (`1..1`)** canonical `MemorySource` record (`MISSING_MEMORY_SOURCE_FOR_MEMORY_TARGET` fails closed); (b) every `Provenance.source_edges[edge_index]` whose target is **not** a `Memory` / `MemoryVersion` (e.g., `ClaimRevision`, `RelationRevision`, `FactRevision`, `ContextVersion`) permits **`0` (`0..0`)** `MemorySource` records; and (c) zero `MemorySource` may exist without **exactly `1`** backing `Provenance.source_edges[edge_index]` entry (`ORPHAN_MEMORY_SOURCE_REJECTED`). Multiple byte/line/span anchors within the same `(source_ref, target_ref, role)` MUST be represented in the edge-local span selection (`Provenance.source_edges[edge_index].locator_spans[]`, referencing the authoritative source-level `Evidence` locator per `relationships-and-provenance.md` §12.1) rather than spawning duplicate `MemorySource` rows.
- **`MSP-04` (Immutability & Correction Lineage)**: Neither `Provenance` nor `MemorySource` is mutated in place after commit. Correcting source attribution creates a new `Provenance` revision (referencing prior `parent_provenance_refs`) and a new bound `MemorySource`; historical replay resolves the exact `(Provenance, MemorySource)` revision pair.
- **`MSP-05` (Duplicate-Source Independence & Cumulative Source Identity)**: Epistemic independence and echo-chamber anti-inflation checks MUST apply cumulatively with `02-domain-model/relationships-and-provenance.md` §6 across all three required dimensions: (1) canonical `Provenance` ancestor DAG roots (`source_ref` + `parent_provenance_refs`, with strict derivation-edge DAG acyclicity and cycle rejection governed by `02-domain-model/provenance-cycle-inverse-traversal-and-lineage-compaction-contract.md`), (2) the complete `CanonicalSourceIdentity` three-tuple `(identity_namespace, normalized_key, normalization_profile_version)`, and (3) `CanonicalSourceVersionIdentity` under a registered normalization profile (recognizing mirrors, reposts, and derived copies via registered alias mappings, and allowing cross-profile merging only via explicit, immutable, auditable profile mappings). Raw `MemorySource` row counts MUST NEVER be treated as independent support, and any unknown, unavailable, or unverifiable source identity, version key, or cross-profile mapping MUST fail closed as `UNKNOWN` rather than being counted as independent.
- **`MSP-06` (Authorization & Global Forget Closure)**:
  - **Authorization**: Traversal, independence, authorization, and historical replay MUST read `Provenance.source_edges` as the authoritative causal edge set and resolve source-level `Scope` and `availability_state` from the authoritative `Evidence` record (`02-domain-model/relationships-and-provenance.md` §12.1); caller `Scope` authorization enforcement and existence-hiding rules remain governed by Owner I security/governance contracts and are not unilaterally decided here (aligned with `02-domain-model/phase-2-domain-extension.md`).
  - **Forget Closure**: Global Forget (`ForgetOperation`) MUST register and traverse `Provenance.source_edges` as the authoritative dependency edge set while evaluating source availability/revocation state on the authoritative `Evidence` record (`02-domain-model/relationships-and-provenance.md` §12.1); whether source-level availability transitions and bound `MemorySource` projection updates commit atomically within the same `fence_generation` remains `PENDING CROSS-OWNER DECISION` for Owner D (`02-domain-model/phase-2-domain-extension.md`) and MUST NOT be treated as a unilaterally frozen runtime guarantee in this contract.

## 4. Verification and Conformance Gates (`GATE-MSP-01` .. `GATE-MSP-04`)
> **Stage 1 Boundary Note**: `GATE-MSP-01` .. `GATE-MSP-04` define **Stage 1 Pure-Architecture normative acceptance criteria**; executable runtime conformance tests are deferred to Stage 2/3 Rust implementation work items (tracked in `#1105`), and no runtime tests are claimed or required in this pure-documentation PR.

| Gate ID | Required Verification Scenario | Expected Fail-Closed Outcome |
| --- | --- | --- |
| `GATE-MSP-01` | Attempt to persist `MemorySource` with missing or out-of-range `provenance_edge_ref` | Rejected with `ORPHAN_MEMORY_SOURCE_REJECTED` |
| `GATE-MSP-02` | Attempt to persist or read `MemorySource` whose `source_ref` or `source_role` diverges from `Provenance.source_edges[edge_index]`, or whose owning target diverges from `Provenance.target_ref` | Rejected with `MEMORY_SOURCE_PROVENANCE_DIVERGENCE`; `Provenance` unchanged |
| `GATE-MSP-03` | Two `MemorySource` records or multi-span locators referencing the same `Provenance` ancestor root, OR distinct `Provenance` IDs / different locators resolving to the same `CanonicalSourceIdentity` / `CanonicalSourceVersionIdentity`, OR unmapped/unknown normalization profile | Independence score counts one canonical source; duplicate `MemorySource` for same edge rejected; unknown/unmapped identity or profile fails closed as `UNKNOWN` |
| `GATE-MSP-04` | Execute `ForgetOperation` dependency registration and traversal against an underlying source | Traversal resolves all bound `MemorySource` targets exclusively via `Provenance.source_edges` (atomic `fence_generation` commit semantics deferred to Owner D cross-owner acceptance) |
