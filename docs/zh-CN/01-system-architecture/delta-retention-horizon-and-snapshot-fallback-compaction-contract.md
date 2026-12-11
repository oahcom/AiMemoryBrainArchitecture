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
        - "Issue #3515 (SR21-02)：增量历史保留视界、全量快照回退阈值与围栏保真快照压缩契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3515（SR21-02）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "按 Scope 隔离的增量保留上下界、三条款全量快照回退谓词、分块续传返回码与围栏保真快照压缩"
    canonical_scope_id: "architecture/delta-retention-horizon-snapshot-fallback-compaction"
    canonical_scope_keywords:
      - "delta-retention"
      - "snapshot-fallback"
      - "forget-fence-compaction"
      - "sr21-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md"
    en: "docs/en/01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md"
    zh-CN: null
  steward: "Owner G（主责：存储与上下文）、Owner D（记忆脑与遗忘围栏）、Owner F（记忆运行时）、Owner C（智能体集成）"
---

# 增量历史保留视界、全量快照回退阈值与围栏保真快照压缩契约（`SR21-02`）

- 源规范：[根级完整规范文档](../../../01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md)
- 源文件版本：18dc2fde143ecd2f0e59382e7620807ea56da258
- 英文对应：[Delta Retention Horizon, Full-Snapshot Fallback Threshold, and Fence-Preserving Snapshot Compaction Contract](../../en/01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3515` / `SR21-02`、闭合 `DF-03` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-10`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`，严禁新增 `I-25`）。

## 1. 增量历史保留视界与全量快照回退阈值

- 按 `scope_key`（`I-13`）实施双下界与字节上限（`min_delta_retention_commits`、`min_delta_retention_window_s`、`max_delta_log_bytes`、`max_pin_lease_s`，均标 `TO_VALIDATE` `I-22`）；硬不变量 `compacted_through_version <= latest_snapshot_version` MUST 无条件成立，越界 MUST 返回 `ERR_DELTA_HISTORY_COMPACTED` 并携带 `(compacted_through_version, latest_snapshot_version, authoritative_forget_fence_generation)`。
- 满足任一条件时消费端 MUST 切换三条款回退谓词（`requested_version <= compacted_through_version` OR `lag_commits > snapshot_fallback_commit_threshold`（`TO_VALIDATE`） OR `delta_bytes > snapshot_bytes * crossover_ratio`（`TO_VALIDATE`））；版本空洞 MUST NOT 静默推进 `Applied`，仅收到 `SNAPSHOT_APPLIED_ACK` 后推进 `Applied`（`I-10`）；分块幂等返回码为 `ACK_DUPLICATE_OK`、`ERR_SNAPSHOT_CHUNK_CORRUPT`、`ERR_SNAPSHOT_SESSION_EXPIRED`（`I-16`）。

## 2. 围栏保真快照压缩与可证伪验收门禁（`GATE-SR21-02-01`..`06`）

- 封存强制 `scrub_verified == true`，将 `(scope_key, snapshot_commit_cursor, authoritative_forget_fence_generation, permission_epoch_floor)` 绑定进 `manifest_sha256`，安装侧低于本地围栏代次 MUST Fail-Closed 返回 `ERR_STALE_FORGET_FENCE`（`I-20`）。
- `GATE-SR21-02-01..06` 验证压缩安全不变量、越界拒绝与 `I-10`、三条款回退与 `TO_VALIDATE`、分块幂等码、预清洗与 `ERR_STALE_FORGET_FENCE`，以及 `I-23`/`I-24` 双语对等。
