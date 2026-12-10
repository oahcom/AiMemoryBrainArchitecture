---
document_metadata:
  domain: "architecture"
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
        - "Issue #3455 (SR19-01)：单源事件全序、乱序观测与增量/快照保留契约（DF-01/DF-03）中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3455（SR19-01）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "单源事件全序、三区乱序观测处理、双下限硬上限 Delta 保留与确定性 FALLBACK_FULL_SNAPSHOT 优先级矩阵（DF-01/DF-03）"
    canonical_scope_id: "architecture/event-ordering-out-of-order-delta-retention"
    canonical_scope_keywords:
      - "architecture"
      - "event-ordering"
      - "delta-retention"
      - "fallback-full-snapshot"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md"
    en: "docs/en/01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md"
    zh-CN: null
  steward: "Owner A（主责：System Architecture / Release Governance）、Owner D、Owner E、Owner G"
---

# 单源事件全序、乱序观测与增量/快照保留契约（`SR19-01` / `DF-01`、`DF-03`）

- 源规范：[根级完整规范文档](../../../01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md)
- 源版本：9d85a18c0f2d0bed287ff84b43419c94f1ffadf4
- 英文对应：[Per-Source Event Ordering, Out-of-Order Observations, and Delta/Snapshot Retention Contract](../../en/01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3455` / `SR19-01` 的 Stage-1 Pure-Arch 规范契约；绑定既有 `I-09`、`I-15`、`I-16`、`I-20` 与 `GOV-DOC-001`/`002`，严禁新增 `I-25`）。

## 1. 单源全序与三区乱序处理（`I-15`）

- 全序键固定为 `(source_stream_key, source_seq, idempotency_key)`，严格与 `event_time`、`observed_time`、`valid_time` 解耦。
- **乱序与序列缺口恢复状态机**：`IN_ORDER`（`source_seq == committed_source_seq + 1`）单调推进 `committed_source_seq` 水位；`GAP_WAIT`（`source_seq > committed_source_seq + 1`）在 `allowed_lateness_ms` 内缓存乱序事件且不越过缺口推进水位（缺口闭合后经 `BOUNDED_LATE_REORDER` 生成补偿编译事件）；超时事件转入 `EXCESSIVELY_LATE_SIDE_PATH` 持久化至旁路审计流触发异步重算，绝不得（MUST NEVER）静默丢弃且绝不得（MUST NEVER）回退 `committed_source_seq` 或 `Applied` 游标（`I-16`），重复 `(source_stream_key, source_seq, idempotency_key)` 重放必须（MUST）幂等无操作。

## 2. Delta 保留边界与 `FALLBACK_FULL_SNAPSHOT` 优先级矩阵

- **完整快照前置条件**：在存在覆盖待淘汰区间的可验证、可读取完整快照前，严禁（FORBIDDEN）淘汰任何 Delta（`ERR_DELTA_EVICTION_NO_VERIFIED_SNAPSHOT`）。
- **保留下限（`AND` 逻辑）**：仅当上述可验证快照前置条件满足 **且** `age >= min_delta_retention_hours`（默认 `24h` / 生产高可用 `72h`）**且** `retained_versions >= min_delta_versions`（`min_delta_versions >= 128`）同时满足时才允许裁剪。
- **保留硬上限（`OR` 逻辑）**：满足 `max_delta_retention_hours = 168h` **或** `max_delta_chain_bytes` 任一条件即强制裁剪。
- **确定性降级优先级**：（1）`FORGET_FENCE_CROSSED`（`client_forget_fence_generation < authoritative_forget_fence_generation` 时无条件强制全量快照，覆盖保留窗口，守 `I-20`）；（2）`DELTA_HISTORY_EVICTED`；（3）`DELTA_BYTE_RATIO_EXCEEDED`（`> 0.75`）；（4）`DELTA_CHAIN_INTEGRITY_GAP`。

## 3. 可证伪验收门禁（`GATE-SR19-01-01`..`06`）

- `GATE-SR19-01-01`：乱序/重放注入下 `committed_source_seq` 单调不回退且零静默丢弃。
- `GATE-SR19-01-02`：跨源时钟漂移（`±5 min`）不影响单源全序与 `valid_time` 语义（`I-15`）。
- `GATE-SR19-01-03`：`AND` 下限（127 vs 128 版本）与 `OR` 硬上限（168h）边界裁剪回归。
- `GATE-SR19-01-04`：`ForgetFence` 推进后旧游标 100% 返回 `FALLBACK_FULL_SNAPSHOT(FORGET_FENCE_CROSSED)`。
- `GATE-SR19-01-05`：Delta 字节比 `> 0.75` 与断层场景确定性降级至全量快照。
- `GATE-SR19-01-06`：双语文档与锚点完整性校验通过（`GOV-DOC-001`/`002`）。
