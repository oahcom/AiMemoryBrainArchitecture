---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Runtime normative contract: fence-aware-six-checkpoint-closure-and-skew-contract"
    canonical_scope_id: "memory-runtime/fence-aware-six-checkpoint-closure-and-skew-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "fence-aware-six-checkpoint-closure-and-skew-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/fence-aware-six-checkpoint-closure-and-skew-contract.md"
---

# Fence-Aware Six-Checkpoint Closure and Authority Skew Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/fence-aware-six-checkpoint-closure-and-skew-contract.md](../../../05-memory-runtime/fence-aware-six-checkpoint-closure-and-skew-contract.md)
- Source revision: de077b769b1cdd010d56dd9d981afe82b4c87405

## 1. Scope and Normative Authority

This normative contract resolves `SR20-03` by defining the immutable `CheckpointAuthorityEnvelope`, strong four-type authority isolation, the six-checkpoint (`CP-1` to `CP-6`) enforcement pipeline, two-layer `I-22` latency budgets, and the `CL-01`..`CL-05` closure matrix. Planned Stage-2 back-link anchors: `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` (L70, L103-104, L147-156, L211-226), `05-memory-runtime/activation-policy-engine.md` (L72), and `05-memory-runtime/retrieval-engine.md` (L68).

## 2. `CheckpointAuthorityEnvelope` and Four-Type Isolation (`I-13`, `I-20`)

Every retrieval/activation attempt MUST carry an immutable `CheckpointAuthorityEnvelope`:
- `request_id`, `attempt_id` (`max_replan_attempts = 2`), `scope_token_hash`,
- `i_permission_epoch` (Type 1: I-layer permission authority),
- `authoritative_forget_fence_generation` (Type 2: authoritative forget generation),
- `d_forget_fence_cursor` (Type 3: D-layer storage cursor, never a standalone security proof),
- `f_local_invalidation_gen` (Type 4: F-layer local cache invalidation counter, never a security proof),
- `snapshot_captured_mono_ns` and `max_local_staleness_ms <= 50 ms`.

Cross-type comparison or implicit casting among the four authority/counter types is strictly prohibited.

## 3. Six-Checkpoint Pipeline (`CP-1` to `CP-6`)

| Checkpoint | Stage | Normative Rule |
| :--- | :--- | :--- |
| `CP-1` | Cache Read | Verify full `CheckpointAuthorityEnvelope` against local atomic epoch/fence before returning any cached hit. |
| `CP-2` | Pre-Scoring Drop | Filter revoked/forgotten candidates prior to relevance scoring (`relevance_scorer_invocation_count == 0` for dropped items). |
| `CP-3` | Post-Fusion Gate | Re-check authority epoch and forget fence before candidate hydration/evidence assembly. |
| `CP-4` | Activation Policy | Validate `scope_token_hash` and envelope freshness prior to context packing. |
| `CP-5` | Pre-Emission Sync | Perform authoritative sync check within `max_local_staleness_ms <= 50 ms` with `0` early stream flush; on skew emit `SUPPRESS_AND_REPLAN` (`<= 2` attempts, unified with `#3121` re-entering `FENCE_RESOLVED`) then terminate with `FAIL_CLOSED_CANCEL` emitting canonical error `STALE_FENCE` (or `ERR_SNAP_FENCE_ADVANCE_ABORT` / `ERR_SNAP_PERM_EPOCH_REVOKED` / `ERR_STALE_INDEX_BEHIND_FORGET_FENCE` per `SR23-05` & `SEC17-03`). |
| `CP-6` | G-Layer Handoff | Emit payload only with signed/bound `VerifiedHandoffReceipt` matching the verified envelope. |

## 4. Two-Layer Latency Budgets (`I-22`, `TO_VALIDATE`) and Closure Matrix

- **Local Fast Checkpoints (`CP-1`..`CP-4`)**: per-checkpoint target `<= 0.50 ms`, cumulative sum `<= 1.50 ms` (`TO_VALIDATE`).
- **Authoritative Sync & Handoff (`CP-5`..`CP-6`)**: per-checkpoint target `<= 8.0 ms`, total 6-point delta `<= 10.0 ms` (`TO_VALIDATE`).
- **Closure Matrix (§1.3 `CL-01`..`CL-05`)**:
  - `CL-01`: Strong 4-type separation (compile/schema rejection of cross-type comparison).
  - `CL-02`: `CP-2` pre-scoring drop guarantees `relevance_scorer_invocation_count == 0` on revoked/forgotten items.
  - `CL-03`: Notification Blackhole Test — even with 100% dropped async invalidation events, `CP-5` `50 ms` sync catches skew and blocks emission.
  - `CL-04`: Replan exhaustion (`attempt_id > 2`) transitions deterministically from `SUPPRESS_AND_REPLAN` to `FAIL_CLOSED_CANCEL` with `0` early flush.
  - `CL-05`: `CP-6` rejects any G-layer handoff lacking a valid `VerifiedHandoffReceipt`.

## 5. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR20-03-01` | `CheckpointAuthorityEnvelope` enforces immutability and strong 4-type isolation (`f_local_invalidation_gen`/`d_forget_fence_cursor` never accepted as security proofs). |
| `GATE-SR20-03-02` | `CP-2` drops revoked/forgotten candidates before scoring with `relevance_scorer_invocation_count == 0`. |
| `GATE-SR20-03-03` | `CP-5` enforces `<= 50 ms` authoritative staleness check with `0` early flush and passes Notification Blackhole Test (`CL-03`). |
| `GATE-SR20-03-04` | Skew triggers `SUPPRESS_AND_REPLAN` up to `max_replan_attempts = 2`, then deterministically terminates with `FAIL_CLOSED_CANCEL`. |
| `GATE-SR20-03-05` | `CP-6` requires `VerifiedHandoffReceipt` matching envelope identity for every G-layer handoff. |
| `GATE-SR20-03-06` | Benchmark harness tracks two-layer latency targets (`CP-1..4 <= 0.50ms / 1.50ms`, `CP-5..6 <= 8.0ms / 10.0ms`, `TO_VALIDATE`) and `CL-01..CL-05`. |
