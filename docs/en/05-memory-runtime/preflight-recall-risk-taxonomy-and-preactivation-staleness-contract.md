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
        - "Issue #3603 (SR23-04): English mirror of preflight recall risk taxonomy and async preactivation staleness contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3603 (SR23-04); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Preflight recall risk taxonomy (L0-L3), async preactivation fence/epoch staleness bounds, and L1/L2/L3 fail-closed disposition closing DF-06"
    canonical_scope_id: "memory-runtime/preflight-recall-risk-staleness"
    canonical_scope_keywords:
      - "preflight-recall"
      - "risk-taxonomy"
      - "preactivation-staleness"
      - "df-06"
      - "sr23-04"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/preflight-recall-risk-taxonomy-and-preactivation-staleness-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/preflight-recall-risk-taxonomy-and-preactivation-staleness-contract.md"
  steward: "Owner F (Primary: Memory Runtime), Owner A, Owner C, Owner D, Owner G, Owner H, Owner I"
---

# Preflight Recall Risk Taxonomy and Async Preactivation Staleness Contract (`SR23-04` / `DF-06`)

- Source: [Canonical root contract](../../../05-memory-runtime/preflight-recall-risk-taxonomy-and-preactivation-staleness-contract.md)
- Source revision: 172c79ed74a6697505950397c1acfb24e8871176
- Chinese counterpart: [预检召回风险分级与异步预激活陈旧度围栏契约](../../zh-CN/05-memory-runtime/preflight-recall-risk-taxonomy-and-preactivation-staleness-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3603` / `SR23-04`, closing `DF-06` in `01-system-architecture/data-flows.md`; binds `CanonicalCommitCursor` to `03-memory-brain/commit-cursor-semantics.md`; binds to `I-06`, `I-13`, `I-20`, `I-22`, `I-23`, `I-24`; no new invariant beyond `I-24`).

## 1. `PreflightRecallRiskTaxonomyV1` (`I-06`)

- **Four Risk Tiers**: `RISK_L0_READONLY_LOW`, `RISK_L1_MUTATION_REVERSIBLE`, `RISK_L2_CONFLICT_OR_SENSITIVE`, and `RISK_L3_IRREVERSIBLE_EXTERNAL`.
- **Capability Floor & No-Downgrade Rule**: Actual action capability, sensitivity, and external side effects establish the minimum risk tier (`L3` irreversible/external, `L2` sensitive/conflict, `L1` reversible write, `L0` read-only low-sensitivity); declared risk metadata MAY match or escalate above this floor and MUST NOT downgrade below it; any downgrade attempt MUST be clamped upward or rejected fail-closed (`ERR_PREFLIGHT_UNDECLARED_RISK_CLASS`).
- **Undeclared Default & No-Skip Rule**: Undeclared actions MUST default to `RISK_L2_CONFLICT_OR_SENSITIVE` (write-capable actions MUST escalate to `RISK_L3_IRREVERSIBLE_EXTERNAL`); any attempt to skip synchronous preflight for undeclared or `L2`/`L3` actions MUST be rejected fail-closed (`ERR_PREFLIGHT_UNDECLARED_RISK_CLASS`).
- **`L2`/`L3` Explicit Recall & `I-06` Separation**: `L2`/`L3` mandate `require_explicit_recall: true` and `require_commit_cursor_proof: true`. Pending preflight verification MUST remain separated from confirmed execution, and passing preflight or `audit_receipt` MUST NOT assert or imply confirmed external execution (`I-06`).

## 2. `AsyncPreactivationStalenessAndFenceContractV1` (`I-13`, `I-20`, `I-22`)

- **Composite Fence Tuple & Bounds**: Every async preactivation package MUST bind `(forget_fence_gen, permission_epoch, commit_cursor, lease_token)` plus `snapshot_ts`—where `commit_cursor` MUST carry the full `CanonicalCommitCursor` 5-tuple `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` per `03-memory-brain/commit-cursor-semantics.md`—with `[TO_VALIDATE]` ceilings `l0_max_staleness_ms: 15000` and `l1_max_staleness_ms: 3000` (elapsed age since `snapshot_ts`) and `invalidation_propagation_slo_ms <= 50`.
- **Fence & Epoch Override**: `L2`/`L3` forbid async preactivation reuse. Advancing `forget_fence_gen` (`I-20`, emits `ERR_PREFLIGHT_FENCE_STALE`) or `permission_epoch` (`I-13`, emits `ERR_PREFLIGHT_PERMISSION_EPOCH_MISMATCH`) immediately overrides remaining TTL and sets `stale_set_rejection: true` to discard in-flight stale prefetch results.
- **Atomic 4-Tuple Linearization, Partition-Scoped `CanonicalCommitCursor` Domain & Lease Lifecycle**: `commit_cursor` is a `CanonicalCommitCursor` 5-tuple `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` (distinct from wall-clock `snapshot_ts` staleness). Per `03-memory-brain/commit-cursor-semantics.md` §1 and §10, `sequence` monotonicity is defined strictly within the exact same `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` partition domain: cursors from differing authorities, epochs, or partitions are incomparable and MUST NOT be compared or coerced to a scalar, and any cross-partition comparison MUST fail closed with `CROSS_PARTITION_CURSOR_NOT_COMPARABLE` (multi-partition preflight cuts MUST carry an immutable `snapshot_id`, complete participant partition/cursor set, and verifiable common-cut proof). Intra-partition `sequence` regression emits `ERR_PREFLIGHT_CURSOR_REGRESSION` and blocks fail-closed; stale packages exceeding the tier bound MUST NOT be consumed; pre-consumption validation and consumption authorization MUST execute at a single atomic linearization point (or equivalent versioned read-guard) verifying the full 4-tuple `(forget_fence_gen, permission_epoch, commit_cursor, lease_token)` including all 5 cursor identity components, racing in-flight prefetch responses MUST be discarded, and expired, revoked, or superseded `lease_token` packages MUST be rejected fail-closed (re-issuance MUST invalidate prior tokens and bind the latest tuple).

## 3. `PreflightTimeoutAndFailClosedDispositionV1` & Error Codes

- **Sync Budgets & `L1`/`L2`/`L3` Fail-Closed Guarantee**: `[TO_VALIDATE]` sync budgets `L1=150ms`, `L2=300ms`, `L3=500ms`. `L1` MUST NOT fail-open on timeout, backend disconnect, or validation failure (it MUST block the mutation fail-closed, caller-initiated retry only). Timeout, backend disconnect/unavailability, intra-partition cursor regression, cross-partition cursor incomparability (`CROSS_PARTITION_CURSOR_NOT_COMPARABLE`), fence/epoch mismatch, or unresolved conflict on `L2`/`L3` MUST enforce `HARD_FAIL_CLOSED_BLOCK` with zero allow-through, zero external side effects, and MUST emit an immutable `audit_receipt` that MUST NOT represent execution success (`{decision, risk_class, verified_commit_cursor, forget_fence_gen, permission_epoch}`, preserving the full `CanonicalCommitCursor` 5-tuple or multi-partition snapshot handle).
- **7 Explicit Error Codes**: `ERR_PREFLIGHT_TIMEOUT_FAIL_CLOSED`, `ERR_PREFLIGHT_BACKEND_UNAVAILABLE`, `ERR_PREFLIGHT_FENCE_STALE`, `ERR_PREFLIGHT_PERMISSION_EPOCH_MISMATCH`, `ERR_PREFLIGHT_UNDECLARED_RISK_CLASS`, `ERR_PREFLIGHT_CONFLICT_UNRESOLVED`, `ERR_PREFLIGHT_CURSOR_REGRESSION` (intra-partition `sequence` regression; cross-partition/authority/epoch comparison MUST instead fail closed with `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`).

## 4. Falsifiable Acceptance Gates (`GATE-SR23-04-01`..`06`)

- `GATE-SR23-04-01`: Undeclared action classification verifies escalation to `RISK_L2`/`RISK_L3`, capability-floor no-downgrade, mandatory explicit recall + cursor proof, and refusal to skip synchronous preflight.
- `GATE-SR23-04-02`: `L2`/`L3` (and `L1` mutation) storage timeout or backend disconnect injection verifies `ERR_PREFLIGHT_TIMEOUT_FAIL_CLOSED` or `ERR_PREFLIGHT_BACKEND_UNAVAILABLE`, `HARD_FAIL_CLOSED_BLOCK` (zero fail-open for `L1`), zero allow-through, zero external side effects, and immutable `audit_receipt`.
- `GATE-SR23-04-03`: Advancing `forget_fence_gen` before TTL expiry verifies immediate invalidation (`<= 50ms [TO_VALIDATE]`), atomic 4-tuple rejection with `stale_set_rejection: true` discarding in-flight stale prefetch results, and `ERR_PREFLIGHT_FENCE_STALE` (`I-20`).
- `GATE-SR23-04-04`: Advancing `permission_epoch` before TTL expiry verifies immediate TTL override at the atomic consumption guard and deterministic `ERR_PREFLIGHT_PERMISSION_EPOCH_MISMATCH` (`I-13`).
- `GATE-SR23-04-05`: Verifies full 5-tuple `CanonicalCommitCursor` domain enforcement (rejecting cross-partition comparison with `CROSS_PARTITION_CURSOR_NOT_COMPARABLE` and intra-partition regression with `ERR_PREFLIGHT_CURSOR_REGRESSION`) and that `audit_receipt` never marks a passing preflight decision as external action execution success (`I-06`).
- `GATE-SR23-04-06`: Verifies `docs/en/` and `docs/zh-CN/` bilingual parity (`I-23`/`I-24`), accurate `Source revision` blob pointers, and `[TO_VALIDATE]` numeric thresholds (`I-22`).
