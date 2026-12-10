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
        - "Issue #3440 (SR18-02)：索引水位线连续性（无空洞推进）、消费者合规矩阵与 RYW 围栏契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3440（SR18-02）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "下游索引水位线连续性（无空洞推进）、E/F/G 消费者合规矩阵与 RYW/ForgetFence 硬门禁裁决"
    canonical_scope_id: "memory-brain/index-watermark-contiguity-consumer-conformance"
    canonical_scope_keywords:
      - "memory-brain"
      - "index-watermark"
      - "no-gap-skipping"
      - "ryw-forget-fence"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md"
    en: "docs/en/03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md"
    zh-CN: null
  steward: "Owner D（主责：Memory Brain / Governance / ForgetFence）、Owner F（Memory Runtime）、Owner E（Memory Compiler）、Owner G（Storage / Context）"
---

# 索引水位线连续性（无空洞推进）、消费者合规矩阵与 RYW 围栏契约（`SR18-02`）

- 源规范：[根级完整规范文档](../../../03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md)
- 源文件版本：d8809bf8050c86f5ad9860485ee691d903c6ad30
- 英文对应：[Index Watermark Contiguity, Consumer Conformance Matrix, and RYW ForgetFence Contract](../../en/03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3440` / `SR18-02` 的 Stage-1 Pure-Arch 规范契约；绑定既有 `I-01`、`I-13`、`I-16`、`I-20` 与 `GOV-DOC-001`/`002`，严禁新增 `I-25`）。

## 1. `IndexWatermark` 状态机与严禁空洞跳过铁律

- 主键为 `(scope_key, index_channel_id, partition_id)`，包含 `highest_contiguous_cursor`（对外可见水位唯一依据，严禁以 `max(applied_cursor)` 推进）、`highest_observed_applied_cursor`（仅诊断追踪）、`in_flight_gaps`（`OPEN | RESOLVED_APPLIED | RESOLVED_TOMBSTONE | TIMED_OUT`）、`max_gap_wait_ms`、`forget_fence_cursor` 与 `watermark_health`（`HEALTHY | GAP_WAITING | STALLED_GAP | REBUILDING`）。
- 绝不得（MUST NEVER）因超时跳过未闭环空洞；空洞仅允许通过缺失事件幂等应用或 `Owner D` 签发的 `ABORTED / NO_OP` 墓碑关闭，超时必须切入 `STALLED_GAP` 并触发全量或区间 `REBUILDING`。

## 2. E / F / G 消费者合规矩阵与 RYW 围栏裁决

- `Owner E`、`Owner F`、`Owner G` 下游消费者必须（MUST）强制满足五项硬合规：检查点原子持久化、`highest_contiguous_cursor` 单调不回退、`I-16` 重复重放结果等价、`I-20` 遗忘事件优先应用且不滞后、`I-13` 严禁跨 `scope_key` 共享空洞或复用游标。
- **ForgetFence 硬拒收红线**：无论 `ryw_mode` 为 `STRICT_RYW` 还是 `BOUNDED_WAIT_OR_STALE_FLAG`，只要 `partition.forget_fence_cursor < active_forget_fence`，读请求必须（MUST）立即返回 `REJECTED_FORGET_FENCE`（Fail-Closed），严禁降级 `STALE_FLAG` 返回旧结果。

## 3. 可证伪验收门禁（`GATE-SR-WMK-01`..`06`）

- `GATE-SR-WMK-01`：乱序到达 `seq=102, 103` 且延迟 `seq=101` 时，`highest_contiguous_cursor` 停留 `100` 且 `in_flight_gaps` 记录 `[101, 101]`。
- `GATE-SR-WMK-02`：`seq=101` 超时转入 `STALLED_GAP` 且水位不越过 `100`，仅在 `Owner D` `NO_OP` 墓碑或 `REBUILDING` 完成后推进。
- `GATE-SR-WMK-03`：崩溃重放同一批次 `3x` 后索引状态与水位逐字节一致（`I-16`）。
- `GATE-SR-WMK-04`：`forget_fence_cursor < active_forget_fence` 时两种 RYW 模式 100% 返回 `REJECTED_FORGET_FENCE`。
- `GATE-SR-WMK-05`：单 Scope 空洞卡死不影响其他 `scope_key` 分区水位（`I-13`）。
- `GATE-SR-WMK-06`：`docs/en/` 与 `docs/zh-CN/` 条款与门禁 ID 100% 对齐（`GOV-DOC-001`/`002`）。
