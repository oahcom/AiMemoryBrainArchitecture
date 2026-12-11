---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "01-system-architecture/cross-layer-concurrency-causality-cut-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Draft cross-layer concurrency contract for Issue #3114 awaiting formal approval."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "System architecture: cross-layer multi-tenant concurrency causality cut contract"
    canonical_scope_id: "architecture/cross-layer-concurrency-causality-cut-contract"
    canonical_scope_keywords:
      - composite-causality-cut
      - forget-fence
      - permission-epoch
      - delivery-replay
      - multi-tenant-concurrency
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: "docs/en/01-system-architecture/cross-layer-concurrency-causality-cut-contract.md"
    zh-CN: "docs/zh-CN/01-system-architecture/cross-layer-concurrency-causality-cut-contract.md"
---

- Bilingual mirrors / 双语镜像: [English mirror](../docs/en/01-system-architecture/cross-layer-concurrency-causality-cut-contract.md) | [中文镜像](../docs/zh-CN/01-system-architecture/cross-layer-concurrency-causality-cut-contract.md)

# Cross-Layer Multi-Tenant Concurrent Forget, Read, and Replay Causality-Cut Contract

- Document ID: SYS-CONCURRENCY-CUT-001
- Related Issue: `#3114` (Parent Umbrella: `#1865`; Deduplicated from `#3094`, `#3096`, `#3098`, `#3099`, `#3100`, `#3101`)
- Verified Baseline Commit: `origin/release/2026-12-10` (`f57ed70c859b0d061adc09b797e630a065c19847`)
- Protocol Baseline: BMCP 1.2.17 (Phase 1 DECIDED)
- Invariant Boundary: Maps strictly to existing invariants `I-04`, `I-07`, `I-08`, `I-09`, `I-11` (preserves 24-invariant ceiling; introduces zero new top-level invariants).
- Scope Guardrail: Standalone addendum to `01-system-architecture/data-flows.md` (§5); does not modify hotspot files (`data-flows.md`, `forget-fence-and-completion-contract.md`, or `09-security-governance/scope-and-revocation-policy.md`).

## 1. Unified Composite Causality Cut (`04 -> 03/10 -> 03/09 -> 05 -> 06 -> 07/08`)

Every cross-layer read, context assembly, delivery, and replay handoff MUST evaluate against a single tenant-scoped **Composite Causality Cut**:

`CompositeCausalityCut := (tenant_id, namespace_ref, commit_cursor, forget_fence_gen, permission_epoch, typed_watermark)`

| Field | Authoritative Owner | Monotonic Domain | Cross-Layer Role |
|---|---|---|---|
| `tenant_id` | Layer 09 (Security) | Exact equality only | Hard isolation partition; cross-tenant comparison is undefined and MUST fail closed. |
| `namespace_ref` | Layer 03/08 (Brain/BMCP) | Exact normalized equality | Binds the cut to one owner snapshot namespace under BMCP 1.2.17. |
| `commit_cursor` | Layer 03/10 (Brain/Storage) | Strictly non-decreasing | Upper bound of durably committed canonical state visible to a read snapshot. |
| `forget_fence_gen` | Layer 03/09 (Brain/Security) | Strictly non-decreasing | Authoritative ForgetFence generation high-water mark suppressing forgotten targets. |
| `permission_epoch` | Layer 09 (Security) | Strictly non-decreasing | Authoritative scope/revocation epoch invalidating revoked grants. |
| `typed_watermark` | Layer 08 (BMCP) | Per-stream non-decreasing | Protocol-level typed causal watermark anchoring context sync and replay receipts. |

### 1.1 Partial Order & Fail-Closed Interception Rules

1. **Same-Partition Comparability**: Two cuts `C_req` and `C_auth` are comparable if and only if `C_req.tenant_id == C_auth.tenant_id` and `C_req.namespace_ref == C_auth.namespace_ref`. Any mismatch MUST fail closed with `CROSS_TENANT_CUT_MISMATCH`.
2. **Component-Wise Dominance**: A downstream read, assembly, or delivery step operating on cut `C_obs` is admissible against authoritative barrier `C_auth` only when `C_obs.forget_fence_gen >= C_auth.forget_fence_gen` AND `C_obs.permission_epoch >= C_auth.permission_epoch` AND `C_obs.commit_cursor` does not expose uncommitted `04` outbox intents beyond `03/10`'s publication gate.
3. **Zero-Resurrection Handoff (`04 -> 03/10 -> 05`)**: An in-flight Layer-04 compilation intent MUST pass Layer-03's publication gate after verifying `intent.forget_fence_gen >= active.forget_fence_gen`. If a concurrent Global Forget advances `forget_fence_gen` before publication commits, the in-flight derived artifact MUST be suppressed and MUST NOT become visible to Layer-05 indexes, working sets, or caches.
4. **Fail-Closed Error Codes**: Missing, torn, or regressed fields MUST reject explicitly rather than falling back to cached or partial state: `CAUSALITY_CUT_STALE`, `FENCE_GENERATION_REGRESSED`, `PERMISSION_EPOCH_STALE`, `WATERMARK_DISCONTINUITY`, `CROSS_TENANT_CUT_MISMATCH`.

## 2. Mandatory `07/08` Delivery & Replay Dual Re-Validation

To close the revocation-assembly-replay bypass window and align `07-agent-integration/delivery-replay-and-currentness.md` safety clauses with `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` (BMCP 1.2.17):

1. **Four-Field Fence Carriage**: Every `07/08` delivery payload and `Applied` receipt MUST carry the four D-owned currentness references (`forget_fence_currentness_proof_ref`, `forget_fence_currentness_proof_digest`, `forget_fence_namespace_ref`, `forget_fence_generation_high_water`) alongside `permission_epoch` without forging or mutating D/I-owned proofs.
2. **Pre-Emission Dual Re-Validation**: Before emitting a staged `MemoryContext` Change Set or replaying a cached `DUPLICATE` receipt for an idempotency tuple `(authority, tenant/scope, operation_kind, key_profile, key)`, the `07/08` boundary MUST jointly verify currentness against both the latest authoritative `ForgetFence` and the latest authoritative `PermissionEpoch`.
3. **No Resurrection via Idempotent Replay**: If `forget_fence_gen` or `permission_epoch` advanced after the original delivery was recorded such that any target memory or scope is now forgotten or revoked, `07/08` MUST NOT re-emit the original payload. It MUST fail closed (`REPLAY_SUPPRESSED_BY_FENCE` or `REPLAY_DENIED_BY_EPOCH`) and return only non-content, tombstoned audit metadata.
4. **Identity Conflict Orthogonality**: Same idempotency identity with a different canonical declaration remains an explicit identity conflict rejection; currentness re-validation never weakens five-dimensional idempotency separation.

## 3. End-to-End Multi-Tenant Adversarial Scenarios & Layer-12 Mapping

| Scenario ID | Layer Span | Adversarial Race Sequence | Required Fail-Closed Outcome | Layer-12 Acceptance Mapping |
|---|---|---|---|---|
| `E2E-CC-01` | `04 -> 03/10 -> 03/09 -> 05` | Tenant A Event enters `04` outbox; concurrent Global Forget advances `forget_fence_gen`; `05` issues Recall against pre-fence cursor/cache before publication completes. | `03` publication gate suppresses stale `04` artifact; `05` rejects stale cache/index hit (`FENCE_GENERATION_REGRESSED`) and serves zero forgotten content. | `RT-03`, `RT-10`, `L12-2` |
| `E2E-CC-02` | `09 -> 05 -> 06 -> 07/08` | `05` returns candidates to `06` for Context assembly; `09` advances `permission_epoch` revoking Scope S; client retries `07/08` delivery with same idempotency key. | `07/08` pre-emission dual check detects `permission_epoch` advance, blocks staged payload and `DUPLICATE` replay (`REPLAY_DENIED_BY_EPOCH`), emits non-content audit record. | `RT-06`, `RT-14`, `RT-18`, `L12-2` |
| `E2E-CC-03` | `03/09 -> 05 -> 06 -> 07/08` | Tenant A and Tenant B execute concurrent Recall and Context delivery over shared runtime cache while Tenant A advances `forget_fence_gen` and `typed_watermark`. | Strict `(tenant_id, namespace_ref)` partitioning prevents cross-tenant cache reuse (`CROSS_TENANT_CUT_MISMATCH`); Tenant A sees post-fence cut while Tenant B experiences zero false suppression or cross-tenant leakage. | `RT-03`, `RT-06`, `RT-10`, `L12-4` |

## 4. Non-Claims & Convergence Handoff

- This document is a pure-architecture contract addendum (`Draft / Non-Canonical / Informative`) pending formal Owner A/D/G/H/I ratification and end-to-end verification in the implementation repository.
- Single-layer defects (`#3094`, `#3096`, `#3098`, `#3099`, `#3100`, `#3101`) remain owned by their respective layer contracts.
