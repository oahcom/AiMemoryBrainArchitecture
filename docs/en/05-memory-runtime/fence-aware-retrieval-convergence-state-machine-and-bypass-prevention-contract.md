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
        - "Issue #3498 (SEC17-03): English mirror of fence-aware retrieval convergence state machine and multi-channel bypass prevention contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3498 (SEC17-03); runtime verification remains OPEN/Unverified."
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
    source: "05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md"
  steward: "Owner F (Primary: Memory Runtime), Owner I (Security/Auth), Owner D (Memory Brain), Owner G (Storage/Context)"
---

# Fence-Aware Retrieval Convergence State Machine and Multi-Channel Bypass Prevention Contract (`SEC17-03`)

- Source specification: [Canonical root contract](../../../05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md)
- Source revision: 8824c421fbde4351c39d5f687e5c0925c485cb68
- Chinese counterpart: [围栏感知检索收敛状态机与多通道绕过防御契约](../../zh-CN/05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3498` / `SEC17-03`; binds to `I-12`, `I-13`, `I-20`, `I-22`, `I-23`, `I-24`; no `I-25`).

## 1. Convergence State Machine & Universal Visibility Predicate

- `FenceAwareConvergenceStateMachine` defines 4 states (`CONVERGED_CURRENT`, `CONVERGING_FENCE_FILTERED`, `REBUILD_IN_PROGRESS_FENCED`, `STALE_FENCE_BLOCKED_FAIL_CLOSED`), forbids direct `STALE_FENCE_BLOCKED_FAIL_CLOSED -> CONVERGED_CURRENT`, and mandates 4-owner (`F/I/D/G`) same-SHA co-sign (`silent_promotion_prohibited: true`).
- `UniversalVisibilityPredicateContract` enforces `V(item, active_forget_fence_gen, current_permission_epoch, scope_acl)` across FTS/ANN, per-hop graph expansion, index rebuild, and Adapter replay (`I-12`/`I-13`/`I-20`).

## 2. Bypass Rejection, Redacted Telemetry & Gates (`GATE-SEC17-03-01`..`06`)

- Error codes: `ERR_STALE_INDEX_BEHIND_FORGET_FENCE`, `ERR_FENCED_HOP_TRAVERSAL_BLOCKED`, `ERR_REPLAY_FENCE_VIOLATION`; `forgotten_item_leakage_rate == 0.0`; timing/lag bounds marked `[TO_VALIDATE]` (`I-22`); zero plaintext/vector/title leakage.
- `GATE-SEC17-03-01..06` verify state transitions, stale index block, 2-hop pivot pruning, rebuild/replay zero leakage, telemetry redaction, and `I-22`/`I-23`/`I-24`.
