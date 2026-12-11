---
document_metadata:
  steward: Architecture Governance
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
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: 02-domain-model/provenance-cycle-inverse-traversal-and-lineage-compaction-contract.md
    en: null
    zh-CN: docs/zh-CN/02-domain-model/provenance-cycle-inverse-traversal-and-lineage-compaction-contract.md
---

- Source: [02-domain-model/provenance-cycle-inverse-traversal-and-lineage-compaction-contract.md](../../../02-domain-model/provenance-cycle-inverse-traversal-and-lineage-compaction-contract.md)
- Source revision: 7d581ee2519497c296f3d948f123770bf8ab8fb0

# Provenance Cycle Policy, Inverse Traversal Watermark & CPR-Preserving Lineage Compaction Contract (CM15-02)

## 1. Scope, Owners, Invariants & Non-Overlap
- **Scope**: Closes `#3418` (`CM15-02`) covering three provenance governance contracts for `02-domain-model/relationships-and-provenance.md` and `04-memory-compiler/compiler-overview.md` (`INT-P1-06`): two-tier `ProvenanceCyclePolicy`, single-writer `CanonicalEdgeAndInverseViewContract` with Forget watermark barrier, and CPR-preserving `LineageCompactionContract`. Zero overlap with `CM14` (`#3389`) and `SR17` (`#3412`).
- **Owners**: Primary `Owner B` (Domain Model); co-sign `Owner E` (Memory Compiler) and `Owner D` (Governance).
- **Invariants**: Enforces `I-05`, `I-13`, `I-14`, `I-19`, `I-20`, and `I-23`/`I-24`. Stage-2 back-pointers into `relationships-and-provenance.md` and `compiler-overview.md` are deferred until overlapping Open PRs merge.

## 2. `ProvenanceCyclePolicy` (Two-Tier Cycle Governance)
- **Derivation Edges — Strict DAG (Hard Reject)**: `DERIVED_FROM`, `COMPILED_FROM`, `SUMMARIZED_FROM`, and `REFLECTED_FROM` MUST form a strict directed acyclic graph. Any write introducing a cycle MUST atomically hard-reject and emit `PROVENANCE_CYCLE_REJECTED` (carrying `scope_id`, `cycle_edge_refs[]`, `rejected_write_id`) to the Owner D audit stream.
- **Semantic Edges — Bounded Cycles + Root-Set Idempotence**: `REFERENCES` and `CORROBORATES` MAY form bounded cycles (requiring `max_traversal_depth` and visited-node tracking), but confidence aggregation MUST enforce **Root-Set Idempotence**: when corroborating paths converge to the same underlying root evidence set, marginal confidence gain MUST be `0.0` and tagged `CIRCULAR_CORROBORATION_DAMPENED`.

## 3. `CanonicalEdgeAndInverseViewContract` (Single-Writer & Watermark Barrier)
- `canonical_provenance_edges` is the sole authoritative write table; `inverse_provenance_view` is an asynchronous/near-real-time projection index.
- Maintain a monotonic per-scope `inverse_sync_watermark_lsn`. Before any Forget cascade scan anchored at target write sequence `T_lsn` completes (`I-20`), it MUST verify `inverse_sync_watermark_lsn >= T_lsn`; otherwise it MUST enter `WAIT_FOR_INVERSE_BARRIER` retry state and NEVER declare Forget complete while the inverse view lags.

## 4. `LineageCompactionContract` (CPR-Preserving Reduction & Hard Vetoes)
- **Trigger Thresholds**: Eligible only when BOTH `chain_depth >= min_chain_depth` (floor `4`, default `6`) AND intermediate node `age >= min_age` (floor `24h`, default `168h`).
- **CPR Preservation (Causality-Preserving Reduction)**: Compacted output MUST retain the complete `root_evidence_anchors[]` list and materialize **1-hop direct anchor edges** from the compacted node to every root evidence anchor (`I-05`/`I-19`, preserving O(1) Forget reachability).
- **Hard Vetoes (Non-Bypassable; Aborts Compaction if Any Match)**:
  1. Any node on the chain has an active Forget Fence or in-flight Forget execution (`I-20`);
  2. Any node on the chain is linked to an `OPEN` `ConflictSet` (`I-14`);
  3. Chain nodes span multiple `scope_id` values (`I-13`);
  4. Any node carries `legal_hold == true`.

## 5. Falsifiable Verification Gates (`GATE-CM-PRV-01..06`)
| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-CM-PRV-01` | Two-tier edge classification & audit event | Separates 4 strict-DAG derivation edges from 2 bounded semantic edges; defines `PROVENANCE_CYCLE_REJECTED`. |
| `GATE-CM-PRV-02` | Root-Set Idempotence damping | Cyclic semantic corroboration yields `0.0` marginal confidence gain and emits `CIRCULAR_CORROBORATION_DAMPENED`. |
| `GATE-CM-PRV-03` | Forget inverse watermark barrier (`I-20`) | Enforces `inverse_sync_watermark_lsn >= T_lsn` (`WAIT_FOR_INVERSE_BARRIER` on lag); `0` premature completions. |
| `GATE-CM-PRV-04` | CPR compaction thresholds & 1-hop anchors | Enforces `min_chain_depth >= 4` (default `6`), `min_age >= 24h` (default `168h`), `root_evidence_anchors[]` + 1-hop edges. |
| `GATE-CM-PRV-05` | Four non-bypassable Hard Vetoes | Active Forget, `OPEN` `ConflictSet`, cross-`scope_id`, and `legal_hold` all hard-veto with no override switch. |
| `GATE-CM-PRV-06` | Bilingual parity (`I-23`/`I-24`) | `100%` semantic and identifier alignment across `docs/en/` and `docs/zh-CN/`. |
