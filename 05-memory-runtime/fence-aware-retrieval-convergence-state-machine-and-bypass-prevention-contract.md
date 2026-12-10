---
document_metadata:
  domain: "memory-runtime"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3498 (SEC17-03): FenceAwareConvergenceStateMachine, UniversalVisibilityPredicateContract, and BypassRejectionAndTelemetryContract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3498 (SEC17-03); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Canonical"
    canonical_scope: "4-state fence-aware retrieval convergence machine, 4-owner promotion gate, universal visibility predicate, and multi-hop/rebuild/replay bypass prevention"
    canonical_scope_id: "memory-runtime/fence-aware-retrieval-convergence-bypass-prevention"
    canonical_scope_keywords:
      - "fence-aware-retrieval"
      - "convergence-state-machine"
      - "visibility-predicate"
      - "bypass-prevention"
      - "sec17-03"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md"
    zh-CN: "docs/zh-CN/05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md"
  steward: "Owner F (Primary: Memory Runtime), Owner I (Security/Auth), Owner D (Memory Brain), Owner G (Storage/Context)"
---

# Fence-Aware Retrieval Convergence State Machine and Multi-Channel Bypass Prevention Contract (`SEC17-03`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3498` / `SEC17-03`)
> **Authority & Boundaries**: Complements `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` (L322, L380) and `03-memory-brain/forget-fence-operation-and-publication-gate.md` (L498) via deferred Stage-2 back-links for zero file collision. Zero-overlap boundary: does not repeat `SR17-03` (Scoped ANN pre-filtering), `SR19-06` (FTS5 physical erasure), or `SR18-02` (`IndexWatermark`). Strictly binds to `I-12`, `I-13`, `I-20`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `FenceAwareConvergenceStateMachine` & Promotion Gate

- **Four Normative States**: `CONVERGED_CURRENT`, `CONVERGING_FENCE_FILTERED`, `REBUILD_IN_PROGRESS_FENCED`, `STALE_FENCE_BLOCKED_FAIL_CLOSED`.
- **Forbidden Transition**: Direct transition `STALE_FENCE_BLOCKED_FAIL_CLOSED -> CONVERGED_CURRENT` is strictly forbidden; recovery MUST pass through convergence verification.
- **`CANDIDATE -> APPROVED` Promotion Gate**: `silent_promotion_prohibited: true`; promotion requires 4-owner (`Owner F`, `Owner I`, `Owner D`, `Owner G`) co-sign on the exact same commit SHA accompanied by complete `GATE-SEC17-03-01..06` evidence.

## 2. `UniversalVisibilityPredicateContract` (`I-12`, `I-13`, `I-20`)

- **Conjunction Predicate**: `V(item, active_forget_fence_gen, current_permission_epoch, scope_acl)` fails closed unless ALL hold: (a) no direct tombstone, (b) no transitive `lineage_parent_ids` tombstone (`I-20`), (c) `scope_acl` valid at `>= current_permission_epoch` (`I-13`), and (d) untrusted data isolation honored (`I-12`).
- **Four Mandatory Enforcement Paths (Zero Exceptions)**:
  1. **FTS / ANN**: Pre-truncation filtering plus assembly-handoff re-verification.
  2. **Multi-Hop Graph Expansion**: Per-hop pruning strictly blocking retrieval pivot traversal through fenced or unauthorized intermediate nodes.
  3. **Index Rebuild Catch-Up**: Mandatory active fence filtering throughout `REBUILD_IN_PROGRESS_FENCED`.
  4. **Adapter Replay**: Historical activation/replay payloads MUST re-evaluate `V(...)` against current fence and epoch.

## 3. `BypassRejectionAndTelemetryContract` (`I-20`, `I-22`)

- **Error Codes**: `ERR_STALE_INDEX_BEHIND_FORGET_FENCE`, `ERR_FENCED_HOP_TRAVERSAL_BLOCKED`, `ERR_REPLAY_FENCE_VIOLATION`.
- **Telemetry Redaction & Bounds**: Zero raw memory body, embedding vectors, or deleted titles in rejection logs/metrics. Hard invariant: `forgotten_item_leakage_rate == 0.0` (`I-20`). Uncalibrated timing/lag thresholds (`max_fence_convergence_lag_ms`, `max_fence_gen_skew`, `max_rebuild_fenced_window_s`, `max_visibility_predicate_p99_ms`) are marked `[TO_VALIDATE]` (`I-22`).

## 4. Falsifiable Acceptance Gates (`GATE-SEC17-03-01`..`06`)

- `GATE-SEC17-03-01`: Direct `STALE_FENCE_BLOCKED_FAIL_CLOSED -> CONVERGED_CURRENT` transition or promotion missing 4-owner same-SHA co-sign fails closed 100%.
- `GATE-SEC17-03-02`: FTS/ANN index watermark behind `active_forget_fence_gen` past tolerance rejects degraded pass-through with `ERR_STALE_INDEX_BEHIND_FORGET_FENCE`.
- `GATE-SEC17-03-03`: 2-hop hybrid RAG path `Seed(authorized) -> Mid(fenced) -> Target(authorized)` is pruned 100% with `ERR_FENCED_HOP_TRAVERSAL_BLOCKED`.
- `GATE-SEC17-03-04`: Forgotten parent-lineage items injected during `REBUILD_IN_PROGRESS_FENCED` or Adapter Replay yield `forgotten_item_leakage_rate == 0.0` and `ERR_REPLAY_FENCE_VIOLATION`.
- `GATE-SEC17-03-05`: Rejection telemetry audit confirms zero raw content, vectors, or deleted titles leaked.
- `GATE-SEC17-03-06`: All timing/lag parameters marked `TO_VALIDATE` (`I-22`) and 1:1 `docs/en/` & `docs/zh-CN/` parity (`I-23`/`I-24`).
