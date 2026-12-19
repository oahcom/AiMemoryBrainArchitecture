---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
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
      last_verification_note: "Draft/Candidate Stage 1 normative design specification for Issue #3742 (SR24-06); Owner acceptance and executable verification remain pending."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "Normative design contract for retrieval freshness-wait deadline negotiation, stale-channel lag disclosure, and 4-class end-to-end synchronization guarantees (Issue #3742 / Wave SR24-06)"
    canonical_scope_id: "memory-runtime/retrieval-freshness-wait-sync-class-guarantee"
    canonical_scope_keywords:
      - "retrieval-freshness-wait"
      - "stale-channel-lag"
      - "sync-class-guarantee"
      - "sr24-06"
      - "issue-3742"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/05-memory-runtime/retrieval-freshness-wait-and-sync-class-guarantee-contract.md"
    zh-CN: "docs/zh-CN/05-memory-runtime/retrieval-freshness-wait-and-sync-class-guarantee-contract.md"
---
# Retrieval Freshness-Wait Deadline, Stale-Channel Lag Disclosure, and End-to-End Synchronization Class Contract (SR24-06)

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3742` (`SR24-06`, Owner F; co-sign Owners D/E/G/A/I).
- **Stage 1 Scope**: Normative standalone contract for dual-capped bounded freshness-wait negotiation, per-channel/per-partition lag disclosure with anti-false-`COMPLETE` enforcement, and the 4-class end-to-end synchronization matrix with non-negotiable security fence exceptions.
- **Explicit Non-Overlap & Cross-Contract Unification**: Delegates `IndexWatermark` contiguity and RYW internals to `SR18-02 (#3440)`, `DF-05` latency budgets to `SR21-06 (#3519)`, and canonical read snapshot leases to `SR23-05 (#3604)`. Unifies the 6-state `completeness_verdict` enum and dual-lag fields (`cursor_lag_commits`, `estimated_lag_ms`) with `SR24-03 (#3739)`. Stage 2 back-links target `data-flows.md`, `runtime-scheduling.md`, and `runtime-overview.md`.
- **Governing Invariants**: `I-05`, `I-13`, `I-15`, `I-17`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: All uncalibrated wait budgets and execution reserves are tagged `[TO_VALIDATE]`.

## 2. `FreshnessWaitNegotiationContract`
1. **Dual-Capped Effective Wait Budget**:
   - `effective_wait_budget_ms <= min(wait_for_fence_budget_ms, max_freshness_wait_ms, remaining_request_deadline_ms - min_execution_reserve_ms)` (all defaults `[TO_VALIDATE]`, `I-22`), preventing unbounded head-of-line blocking.
2. **4-State Wait Outcomes**:
   - `SATISFIED_IMMEDIATE | SATISFIED_AFTER_WAIT | TIMED_OUT_PARTIAL_LAG | FENCE_UNREACHABLE_FAIL_CLOSED`.
   - `SYNC_STRONG_LINEARIZABLE` MUST NOT configure `RETURN_PARTIAL_WITH_EXACT_LAG`.

## 3. `PerChannelFreshnessAndCompletenessDisclosure`
1. **Per-Channel / Per-Partition Lag Fields**:
   - Discloses `channel_applied_cursor`, `required_cursor`, `cursor_lag_commits`, `estimated_lag_ms` (computed from `recorded_at`, never conflated with `occurred_at`, `I-15`), `watermark_lag_basis` (`CONTIGUOUS_PREFIX_EXACT | UNVERIFIED_NON_CONTIGUOUS`), `channel_status`, and `freshness_satisfied`.
2. **Anti-False-`COMPLETE` Rule (Unified with `SR24-03`)**:
   - Uses closed enum `completeness_verdict` in `{COMPLETE, PARTIAL_BUDGET, PARTIAL_DEADLINE, PARTIAL_CHANNEL_FAILURE, PARTIAL_STALE_WATERMARK, DEGRADED_NON_GPU}`.
   - If any required channel/partition has `cursor_lag_commits > 0` or `watermark_lag_basis != CONTIGUOUS_PREFIX_EXACT`, `COMPLETE` is forbidden even when `top-k` is full; MUST emit `PARTIAL_STALE_WATERMARK` and NEVER mask lagging partitions via max/average watermarks.

## 4. End-to-End Synchronization Class Matrix & Security Exception
1. **4 Strongly-Typed Sync Classes**: Formalizes the 10 data flows of `data-flows.md` §6 into `SYNC_STRONG_LINEARIZABLE`, `SYNC_SESSION_RYW`, `SYNC_BOUNDED_STALENESS`, and `SYNC_EVENTUAL_DERIVED`.
2. **Non-Negotiable Security Exception**: Regardless of outer retrieval sync class, `ForgetFenceGeneration` (Owner D / `I-20`) and `PermissionEpoch` (Owner I / `I-13`) are permanently locked to `SYNC_STRONG_LINEARIZABLE` at all checkpoints. Forget splits into `Fence Activation` (`SYNC_STRONG_LINEARIZABLE`) and `Physical Cleanup` (`SYNC_EVENTUAL_DERIVED`).

## 5. Normative Fail-Closed Error Codes
- `ERR_FRESHNESS_WAIT_TIMEOUT_STRICT`: `SYNC_STRONG_LINEARIZABLE` or `FAIL_CLOSED_REJECT` timed out waiting for fence.
- `ERR_FRESHNESS_WAIT_BUDGET_INVALID`: Invalid wait budget or remaining deadline below `min_execution_reserve_ms`.
- `ERR_WATERMARK_NON_CONTIGUOUS_OR_UNVERIFIABLE`: Channel watermark has gaps or is incomparable -> fail-closed.
- `ERR_SYNC_CLASS_POLICY_VIOLATION`: Attempt to downgrade security fence or P0 strong stream to eventual consistency.
- `ERR_FORGET_FENCE_UNREACHABLE_FAIL_CLOSED`: Unable to verify `ForgetFenceGeneration` with D -> fail-closed, zero leak.
- `ERR_PERMISSION_EPOCH_UNREACHABLE_FAIL_CLOSED`: Unable to verify `PermissionEpoch` with I or revoked mid-wait -> fail-closed, zero count leak.

## 6. Verification Gates
- `GATE-SR24-06-01`: Hard wait-budget clamping and zero head-of-line blocking for parallel `SYNC_EVENTUAL_DERIVED` probes.
- `GATE-SR24-06-02`: Anti-false-`COMPLETE` chaos gate (vector lagging 1 commit with full `top_k` MUST emit `PARTIAL_STALE_WATERMARK`).
- `GATE-SR24-06-03`: Multi-partition anti-masking test (Partition-2 lagging 5 commits explicitly disclosed).
- `GATE-SR24-06-04`: Catch-up vs timeout state-machine fork (timed-out candidates write `0` entries to Working Set/cache).
- `GATE-SR24-06-05`: Non-downgradable security exception gate (in-flight Forget/revocation suppressed `100%` or fail-closed on outage).
- `GATE-SR24-06-06`: Bilingual parity, `SR24-03` enum alignment, and `[TO_VALIDATE]` compliance (`I-22`/`I-23`/`I-24`).
