---
document_metadata:
  domain: "memory-brain"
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
        - "Issue #3468 (SR20-01)：生产者屏障注册表、DLQ 治理与迟到派生对账契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3468（SR20-01）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "权威 ProducerClassRegistryEntry 清单、10 态 ProducerWork 尝试围栏、DLQ 屏障保留与不可变 BarrierReconciliationReceipt 哈希链"
    canonical_scope_id: "memory-brain/producer-barrier-registry-dlq-late-derivative"
    canonical_scope_keywords:
      - "producer-barrier"
      - "attempt-fencing"
      - "dlq-purge"
      - "late-derivative"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md"
    en: "docs/en/03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md"
    zh-CN: null
  steward: "Owner D（主责：记忆脑与遗忘围栏）、Owner E（记忆编译器）、Owner G（存储与准入）、Owner I（安全与证明）"
---

# 生产者屏障注册表、DLQ 治理与迟到派生对账契约（`SR20-01`）

- 源规范：[根级完整规范文档](../../../03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md)
- 源文件版本：ab398a1cb417fab85779ec454e2bdda12d13c2a0
- 英文对应：[Producer Barrier Registry, DLQ Governance, and Late-Derivative Reconciliation Contract](../../en/03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3468` / `SR20-01` 的 Stage-1 Pure-Arch 规范契约；绑定既有 `I-16`、`I-20`、`I-22` 与 `GOV-DOC-001`/`002`，严禁新增 `I-25`）。

## 1. 生产者注册表与 10 态 `ProducerWork` 尝试围栏

- 所有生产者类别必须持有 Owner I 签章的 `ProducerClassRegistryEntry`（含 `producer_class_id`、`owner_lane`、`registry_epoch`、`status ∈ {ACTIVE, DRAINING, RETIRED}`、`max_lease_duration_ms`、`heartbeat_timeout_ms <= max_lease_duration_ms / 3`、`dlq_channel_id`、`attestation_signature`）。Owner G 拒收未注册或 `RETIRED` 写入；任一 `ACTIVE`/`DRAINING` 缺失或 epoch 漂移则保持 `BLOCKED_REGISTRY_INCOMPLETE`。
- `attempt_id` 严格限定于单个 `ProducerWork`（严禁与 `barrier_epoch`/`fencing_epoch` 混用），在进入 `LEASED` 时单调递增；续租不得重置 `max_total_work_ttl_ms`；`PUBLISH_PENDING -> PUBLISHED` 强制原子三因子核验（`attempt_id == current_attempt_id` ∧ `now_utc <= lease_expires_at_utc` ∧ `fence_generation_seen >= authoritative_forget_fence_generation`），违例返回 `ERR_STALE_ATTEMPT_FENCED`。

## 2. DLQ 屏障阻断与不可变 `BarrierReconciliationReceipt` 哈希链

- 处于 `ENQUEUED_DLQ` 或 `REDRIVING` 的任务保持 `BARRIER_OPEN`，仅允许经自动围栏清理（`PURGED_WITH_PROOF -> TERMINAL`）或限速 Redrive（分配新 `attempt_id`）退出。
- `BarrierReconciliationReceipt` 为仅追加哈希链（`receipt_version = k` 严禁原地覆写）：发现 `LATE_DERIVATIVE` 时追加 `k + 1`（`BARRIER_REOPENED`）并推进 `authoritative_forget_fence_generation`，复验关闭后追加 `k + 2`。

## 3. 可证伪验收门禁（`GATE-SR20-01-01`..`06`）

- `GATE-SR20-01-01..06` 验证：未注册/`RETIRED` 拒收与 `BLOCKED_REGISTRY_INCOMPLETE`、三因子 `ERR_STALE_ATTEMPT_FENCED`、`max_total_work_ttl_ms` 与心跳比值约束、DLQ `BARRIER_OPEN` 保持及合法退出、不可变 `k -> k+1 -> k+2` 迟到派生链，以及 `GOV-DOC-001`/`002` 双语镜像一致。
