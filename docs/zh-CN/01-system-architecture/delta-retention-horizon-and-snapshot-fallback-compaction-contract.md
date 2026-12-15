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
  steward: "Architecture Governance"
---

# 增量历史保留视界、全量快照回退阈值与围栏保真快照压缩契约（`SR21-02`）

- 源规范：[根级完整规范文档](../../../01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md)
- 源文件版本：510102b0334b3178daa3a23ccf16355f0896ec4e
- 英文对应：[Delta Retention Horizon, Full-Snapshot Fallback Threshold, and Fence-Preserving Snapshot Compaction Contract](../../en/01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3515` / `SR21-02`、闭合 `DF-03` 的 Stage-1 Pure-Arch 规范契约；补充 `01-system-architecture/data-flows.md` §4.3/§12 与 `07-agent-integration/applied-evidence-contract.md` `AE-02-03`；绑定 `I-10`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`，严禁新增 `I-01..I-24` 之外的新不变量）。

## 1. `DeltaRetentionHorizonContract`（`I-13`、`I-22`）

- **按作用域隔离的双下界与硬字节上限**：严格按 `scope_key` 隔离（`I-13`），每条增量日志强制执行 `min_delta_retention_commits`、`min_delta_retention_window_s`、`max_delta_log_bytes` 与 `max_pin_lease_s`（均按 `I-22` 显式标注 `TO_VALIDATE`）。
- **压缩安全不变量**：`compacted_through_version <= latest_snapshot_version` MUST 无条件成立；严禁压缩超过最新持久化快照。
- **保留下界 / 钉住租约 / 字节上限冲突策略（Fail-Closed）**：压缩 MUST NEVER 违反 `compacted_through_version <= latest_snapshot_version`。超过 `max_pin_lease_s` 的钉住租约 MUST 自动过期并回收。若某 `scope_key` 在达到 `max_delta_log_bytes` 时仍因未过期钉住租约或保留下界而无法压缩，该 `scope_key` 的新增量写入 MUST Fail-Closed 返回 `ERR_DELTA_LOG_BYTE_CAP_EXCEEDED`，保留所有已提交增量历史并触发紧急快照封存。
- **确定性越界拒绝**：任何请求版本小于等于 `compacted_through_version` 的增量拉取 MUST 返回 `ERR_DELTA_HISTORY_COMPACTED`，并携带 `(compacted_through_version, latest_snapshot_version, authoritative_forget_fence_generation)`。

## 2. `FullSnapshotFallbackThresholdContract`（`I-10`、`I-16`）

- **三条款确定性回退谓词（`DF-03` 六条件或谓词 SSOT 的投影，Issue `#4246`）**：与 `01-system-architecture/data-flows.md` §4.3 及 `06-memory-context/context-versioning.md` §7.1（`#3200`）规范对齐，以下三条款是唯一规范 `DF-03` 六条件或谓词 `C_fence | C_integrity | C_schema | C_span(>50) | C_bytes(>=0.70) | C_replay(>50ms)` 在压缩/视界维度的投影（默认 `DF-03` 锚点为 `snapshot_fallback_commit_threshold = 50`、`crossover_ratio = 0.70` `[TO_VALIDATE]`，默认三维保留窗为 `100 条 / 24h / max(4 * full_snapshot_bytes, 16 MiB)`）。满足 `C_fence`、`C_integrity`、`C_schema`、`C_replay(>50ms)` 或以下任一条款时，消费端 MUST 从增量追赶切换为全量快照回退：
  1. `requested_version <= compacted_through_version`，OR
  2. `lag_commits > snapshot_fallback_commit_threshold`（`TO_VALIDATE`），OR
  3. `delta_bytes >= snapshot_bytes * crossover_ratio`（`TO_VALIDATE`；`snapshot_bytes == 0` 时失败封闭为 `true`，与 `DF-03` `C_bytes(>=0.70)` 一致）。
- **禁止静默推进 `Applied`（`I-10`、`AE-02-03`）**：版本空洞 MUST NOT 静默推进 `Applied`。Adapter 为显式 `SNAPSHOT_APPLIED_ACK` 的权威签发方，该确认 MUST 绑定 `(adapter_id, scope_key, snapshot_id, snapshot_commit_cursor, manifest_sha256)`。依据 `07-agent-integration/applied-evidence-contract.md`（`AE-02-03`），持久化收到显式 `SNAPSHOT_APPLIED_ACK` 仅是推进 `Applied` 的**必要非充分条件**，其余所有 `I-10` 验证条件亦 MUST 同步满足。
- **可续传分块幂等性（`I-16`）**：分块快照传输在 `(scope_key, snapshot_id)` 作用域内使用幂等键 `(snapshot_session_id, chunk_index)` 并校验 `chunk_sha256`：
  - 重放相同的 `(snapshot_session_id, chunk_index, chunk_sha256)` MUST 为单次生效无副作用操作并返回 `ACK_DUPLICATE_OK`。
  - 重复的 `(snapshot_session_id, chunk_index)` 若携带不匹配的 `chunk_sha256` 或损坏载荷，MUST Fail-Closed 返回 `ERR_SNAPSHOT_CHUNK_CORRUPT` 且不得修改已提交状态。
  - 指向已过期或不匹配 `snapshot_session_id` 的分块 MUST Fail-Closed 返回 `ERR_SNAPSHOT_SESSION_EXPIRED`。

## 3. `FencePreservingSnapshotCompactionContract`（`I-20`）

- **强制封存前物理清洗**：封存快照要求 `scrub_verified == true`，确认所有被遗忘载荷在生成清单前已完成物理清除。
- **规范化围栏绑定清单摘要**：`manifest_sha256` MUST 对包含 `(scope_key, snapshot_commit_cursor, authoritative_forget_fence_generation, permission_epoch_floor, scrub_verified)` 的确定性 RFC 8785（JCS）规范 UTF-8 JSON 对象计算小写十六进制 SHA-256。
- **单调安装防回退守卫**：安装 `authoritative_forget_fence_generation` 低于本地围栏代次的快照 MUST Fail-Closed 返回 `ERR_STALE_FORGET_FENCE`。

## 4. 可证伪验收门禁（`GATE-SR21-02-01`..`06`）

- `GATE-SR21-02-01`：验证按 `scope_key` 隔离（`I-13`）、`min_delta_retention_commits` 与 `min_delta_retention_window_s` 保留下界、`max_pin_lease_s` 过期回收、达到 `max_delta_log_bytes` 时 Fail-Closed 返回 `ERR_DELTA_LOG_BYTE_CAP_EXCEEDED`，以及并发压缩与快照封存下 `compacted_through_version <= latest_snapshot_version` 恒成立。
- `GATE-SR21-02-02`：验证越界增量拉取返回携带 `(compacted_through_version, latest_snapshot_version, authoritative_forget_fence_generation)` 的 `ERR_DELTA_HISTORY_COMPACTED`、绝不静默推进 `Applied`，并强制校验 Adapter 签发且绑定 `(adapter_id, scope_key, snapshot_id, snapshot_commit_cursor, manifest_sha256)` 的持久化 `SNAPSHOT_APPLIED_ACK` 作为 `Applied` 的必要非充分条件（`I-10`、`AE-02-03`）。
- `GATE-SR21-02-03`：验证三条款全量快照回退谓词确定性触发——包含精确 `0.70`（`>=`）阈值边界（`delta_bytes == snapshot_bytes * 0.70` 触发全量快照回退、`< 0.70` 保持增量、且 `snapshot_bytes == 0` 失败封闭）——且所有数值阈值均标注 `TO_VALIDATE`（`I-22`）。
- `GATE-SR21-02-04`：验证 `(scope_key, snapshot_id)` 下 `(snapshot_session_id, chunk_index)` 幂等性：相同 `chunk_sha256` 重放为单次生效无副作用并返回 `ACK_DUPLICATE_OK`，冲突 `chunk_sha256` 或损坏载荷 Fail-Closed 返回 `ERR_SNAPSHOT_CHUNK_CORRUPT` 且不修改状态，过期或不匹配会话返回 `ERR_SNAPSHOT_SESSION_EXPIRED`（`I-16`）。
- `GATE-SR21-02-05`：验证未清洗快照（`scrub_verified != true`）无法封存，RFC 8785 JCS 规范 `manifest_sha256` 可独立复现并拒绝 `(scope_key, snapshot_commit_cursor, authoritative_forget_fence_generation, permission_epoch_floor, scrub_verified)` 任一字段篡改，且陈旧围栏安装 Fail-Closed 返回 `ERR_STALE_FORGET_FENCE`（`I-20`）。
- `GATE-SR21-02-06`：验证 Pure-Architecture 合规性与 Root、`docs/en/`、`docs/zh-CN/` 三语规范语义及稳定标识符 `I-23`/`I-24` 对等。
