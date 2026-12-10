---
document_metadata:
  domain: "agent-integration"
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
        - "Issue #3723 (PG7-01): English mirror of adapter reconnect fence-first reconciliation, restart integrity bootstrap, retry provenance, and partial-application rejection contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3723 (PG7-01); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Fence-first adapter reconnect state machine, MAC-verified restart bootstrap, inference-boundary UUIDv7 retry provenance, and fail-closed partial-application rejection"
    canonical_scope_id: "agent-integration/adapter-reconnect-fence-first-retry-provenance"
    canonical_scope_keywords:
      - "adapter-reconnect"
      - "fence-first"
      - "retry-provenance"
      - "partial-application"
      - "pg7-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "07-agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract.md"
    en: null
    zh-CN: "docs/zh-CN/07-agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract.md"
  steward: "Owner C (Primary: Agent Integration), Owner G, Owner H, Owner D, Owner I"
---

# Adapter Reconnect Fence-First Reconciliation, Restart Integrity Bootstrap, Inference-Boundary Retry Provenance, and Partial-Application Rejection Contract (`PG7-01`)

- Source specification: [Canonical root contract](../../../07-agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract.md)
- Source revision: 8ded965d5773915696cc23e2fe2a500c97dc1d16
- Chinese counterpart: [适配器断线重连先围栏对账、重启完整性引导、推理边界重试血缘与部分应用拒收契约](../../zh-CN/07-agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3723` / `PG7-01`; binds to `I-09`, `I-10`, `I-11`, `I-13`, `I-17`, `I-18`, `I-20`, `I-22`, `I-23`, `I-24`; no `I-25`).

## 1. Fence-First Reconnect & Restart Integrity (`adapter-reconnect-bootstrap/v1`)

- Enforces `AUTHENTICATED -> FENCE_ENFORCED -> STATE_VERIFIED | UNTRUSTED -> DELTA_RECONCILE | FORCED_FULL_SNAPSHOT`, unified `ForgetFence` freshness fields (`forget_fence_currentness_proof_ref`, `forget_fence_currentness_proof_digest`, `forget_fence_namespace_ref`, `target_set_digest`, `forget_fence_generation_high_water`) + `permission_epoch`, keyed `state_integrity_mac`, and `[TO_VALIDATE]` offline caps.

## 2. Retry Provenance, Partial-Application Rejection & Gates (`GATE-PG7-01-01`..`06`)

- Enforces UUIDv7 `boundary_invocation_id`, `in_flight_immutable: true`, binary retry provenance (`SAME_VERSION_REUSE | REASSEMBLED_NEWER_VERSION`), `REJECT_DEFAULT` atomic rollback vs `PARTIAL_APPLIED_UNVERIFIED` (`g_applied_projection_eligible: false`), 11 fail-closed error codes, and `GATE-PG7-01-01..06`.
