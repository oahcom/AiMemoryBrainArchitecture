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
      last_verification_note: "English mirror of 01-system-architecture/cross-layer-concurrency-causality-cut-contract.md for Issue #3114."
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
    source: "01-system-architecture/cross-layer-concurrency-causality-cut-contract.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/cross-layer-concurrency-causality-cut-contract.md"
---

# Cross-Layer Multi-Tenant Concurrent Forget, Read, and Replay Causality-Cut Contract

- Document ID: SYS-CONCURRENCY-CUT-001
- Source: [Normative source specification](../../../01-system-architecture/cross-layer-concurrency-causality-cut-contract.md)
- Source revision: 0b3e91fccd90c057c9950f3cb067f73bed194fdc
- Chinese counterpart: [跨层多租户并发遗忘/读取/重放复合因果切面契约](../../zh-CN/01-system-architecture/cross-layer-concurrency-causality-cut-contract.md)
- Related Issue: `#3114` (Parent Umbrella: `#1865`; Deduplicated from `#3094`, `#3096`, `#3098`, `#3099`, `#3100`, `#3101`)
- Verified Baseline Commit: `origin/release/2026-12-10` (`f57ed70c859b0d061adc09b797e630a065c19847`)
- Protocol Baseline: BMCP 1.2.17 (Phase 1 DECIDED)
- Invariant Boundary: Maps strictly to existing invariants `I-04`, `I-07`, `I-08`, `I-09`, `I-11` (24-invariant ceiling preserved; zero new top-level invariants).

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
2. **Component-Wise Dominance**: Admissibility against authoritative barrier `C_auth` requires `C_obs.forget_fence_gen >= C_auth.forget_fence_gen`, `C_obs.permission_epoch >= C_auth.permission_epoch`, and `C_obs.commit_cursor` not exposing uncommitted `04` outbox intents beyond `03/10`'s publication gate.
3. **Zero-Resurrection Handoff (`04 -> 03/10 -> 05`)**: An in-flight Layer-04 compilation intent MUST pass Layer-03's publication gate after verifying `intent.forget_fence_gen >= active.forget_fence_gen`. If a concurrent Global Forget advances `forget_fence_gen` before publication commits, the in-flight derived artifact MUST be suppressed and MUST NOT become visible to Layer-05 indexes, working sets, or caches.
4. **Fail-Closed Error Codes**: Missing, torn, or regressed fields MUST reject explicitly rather than falling back to cached or partial state (`CAUSALITY_CUT_STALE`, `FENCE_GENERATION_REGRESSED`, `PERMISSION_EPOCH_STALE`, `WATERMARK_DISCONTINUITY`, `CROSS_TENANT_CUT_MISMATCH`).

## 2. Mandatory `07/08` Delivery & Replay Dual Re-Validation

1. **Four-Field Fence Carriage**: Every `07/08` delivery payload and `Applied` receipt MUST carry `forget_fence_currentness_proof_ref`, `forget_fence_currentness_proof_digest`, `forget_fence_namespace_ref`, and `forget_fence_generation_high_water` alongside `permission_epoch` without forging or mutating D/I-owned proofs.
2. **Pre-Emission Dual Re-Validation**: Before emitting a staged `MemoryContext` Change Set or replaying a cached `DUPLICATE` receipt for `(authority, tenant/scope, operation_kind, key_profile, key)`, `07/08` MUST jointly verify currentness against the latest authoritative `ForgetFence` and `PermissionEpoch`.
3. **No Resurrection via Idempotent Replay**: If `forget_fence_gen` or `permission_epoch` advanced after original delivery, `07/08` MUST NOT re-emit forgotten or revoked payloads; it MUST fail closed (`REPLAY_SUPPRESSED_BY_FENCE` / `REPLAY_DENIED_BY_EPOCH`) with non-content tombstoned audit metadata only.
4. **Identity Conflict Orthogonality**: Equal idempotency identity with unequal canonical declaration remains an explicit identity conflict rejection.

## 3. End-to-End Multi-Tenant Adversarial Scenarios & Layer-12 Mapping

| Scenario ID | Layer Span | Adversarial Race Sequence | Required Fail-Closed Outcome | Layer-12 Mapping |
|---|---|---|---|---|
| `E2E-CC-01` | `04 -> 03/10 -> 03/09 -> 05` | Tenant A Event in `04` outbox; concurrent Global Forget advances `forget_fence_gen`; `05` Recalls against pre-fence cursor/cache. | `03` suppresses stale `04` artifact; `05` rejects stale hit (`FENCE_GENERATION_REGRESSED`) with zero resurrection. | `RT-03`, `RT-10`, `L12-2` |
| `E2E-CC-02` | `09 -> 05 -> 06 -> 07/08` | `05` returns candidates to `06`; `09` advances `permission_epoch` revoking Scope S; client retries `07/08` with same idempotency key. | `07/08` blocks staged payload and `DUPLICATE` replay (`REPLAY_DENIED_BY_EPOCH`); emits non-content audit record. | `RT-06`, `RT-14`, `RT-18`, `L12-2` |
| `E2E-CC-03` | `03/09 -> 05 -> 06 -> 07/08` | Tenant A and Tenant B run concurrent Recall/delivery over shared cache while Tenant A advances `forget_fence_gen` and `typed_watermark`. | Strict `(tenant_id, namespace_ref)` isolation blocks cross-tenant reuse (`CROSS_TENANT_CUT_MISMATCH`); zero leakage or false suppression. | `RT-03`, `RT-06`, `RT-10`, `L12-4` |

## 4. Non-Claims & Convergence Handoff

- Pure-architecture contract addendum (`Draft / Non-Canonical / Informative`) pending formal Owner A/D/G/H/I ratification; single-layer defects (`#3094`, `#3096`, `#3098`, `#3099`, `#3100`, `#3101`) remain owned by their respective layer contracts.
