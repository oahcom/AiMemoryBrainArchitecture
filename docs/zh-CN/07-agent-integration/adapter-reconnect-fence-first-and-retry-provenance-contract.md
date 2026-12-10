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
        - "Issue #3723 (PG7-01)：适配器断线重连先围栏对账、重启完整性引导、推理边界重试血缘与部分应用拒收契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3723（PG7-01）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "适配器先围栏重连状态机、带密钥 MAC 重启完整性引导、推理边界 UUIDv7 重试血缘与部分应用失败封闭拒收"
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
    en: "docs/en/07-agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract.md"
    zh-CN: null
  steward: "Owner C（主责：Agent 集成）、Owner G、Owner H、Owner D、Owner I"
---

# 适配器断线重连先围栏对账、重启完整性引导、推理边界重试血缘与部分应用拒收契约（`PG7-01`）

- 源规范：[根级完整规范文档](../../../07-agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract.md)
- 源文件版本：8ded965d5773915696cc23e2fe2a500c97dc1d16
- 英文对应：[Adapter Reconnect Fence-First Reconciliation, Restart Integrity Bootstrap, Inference-Boundary Retry Provenance, and Partial-Application Rejection Contract](../../en/07-agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3723` / `PG7-01` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-09`、`I-10`、`I-11`、`I-13`、`I-17`、`I-18`、`I-20`、`I-22`、`I-23`、`I-24`，严禁新增 `I-25`）。

## 1. 先围栏重连与重启完整性引导（`adapter-reconnect-bootstrap/v1`）

- 强制单向引导 `AUTHENTICATED -> FENCE_ENFORCED -> STATE_VERIFIED | UNTRUSTED -> DELTA_RECONCILE | FORCED_FULL_SNAPSHOT`，统一 `ForgetFence` 新鲜度字段（与 `PG7-02` 逐字一致）+ `permission_epoch`、带密钥 `state_integrity_mac` 校验与 `[TO_VALIDATE]` 离线窗口上限。

## 2. 重试血缘、部分应用拒收与门禁（`GATE-PG7-01-01`..`06`）

- 强制 UUIDv7 `boundary_invocation_id`、`in_flight_immutable: true`、二值重试血缘（`SAME_VERSION_REUSE | REASSEMBLED_NEWER_VERSION`）、`REJECT_DEFAULT` 原子回滚与 `PARTIAL_APPLIED_UNVERIFIED`（`g_applied_projection_eligible: false`）、11 项 Fail-Closed 错误码及 `GATE-PG7-01-01..06`。
