# 上下文增量留存、快照哈希与断层回退契约（CM18-05）

- 源规范：[`06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md`](../../../06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md)
- 源版本：535c59057add740d4f4c56bebd0182169a21e5e8

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3660`（`CM18-05`、`DF-03`、`MG-OPEN-04`，Owner G）。
- **Stage 1 范围**：定义上下文增量留存窗口、断层触发全量快照回退、规范快照哈希毕业标准（`aimba-ctx-snap-sha256-jcs-v1`）以及持久化应用审计台账的独立规范契约。
- **显式非重叠边界**：压缩与写者竞争归口 `CM16-04 (#3493)`；离线重连编排归口 `CM17-06 (#3542)`；JCS 规范化与 `PG6-03 (#3630)` 对齐。
- **约束不变量**：`I-07`、`I-08`、`I-09`、`I-10`、`I-17`、`I-18`、`I-20`、`I-22`、`I-23`、`I-24`。
- **校准规则**：所有未校准留存计数、时间窗口、比例、预算与黄金向量数量均标注 `[TO_VALIDATE]`。

## 2. ContextDeltaRetentionAndGapFallbackContractV1
1. **留存与追赶边界**：
   - `min_retained_delta_count: 64 [TO_VALIDATE]`、`max_retained_delta_count: 1024 [TO_VALIDATE]`。
   - `min_retention_horizon_seconds: 900 [TO_VALIDATE]`、`max_retention_horizon_seconds: 86400 [TO_VALIDATE]`。
   - `max_delta_chain_len_for_catchup: 128 [TO_VALIDATE]`、`max_cumulative_delta_to_snapshot_bytes_ratio: 0.75 [TO_VALIDATE]`。
   - `max_fallback_retry_budget: 3 [TO_VALIDATE]`、`bookmark_emit_interval_seconds: 60 [TO_VALIDATE]`。
2. **严格连续性与围栏重投影**：
   - `strict_contiguous_version_check: true`；`silent_applied_advance_on_gap: FORBIDDEN`。
   - 任何缺失或已压缩增量必须触发基于当前 `active_forget_fence_epoch` 重投影的全量快照回退。

## 3. ContextSnapshotHashCanonicalizationGraduationV1
1. **规范哈希算法（`aimba-ctx-snap-sha256-jcs-v1`）**：
   - 对快照包含集合采用 RFC 7493 I-JSON + RFC 8785 JCS（与 `PG6-03` 对齐）序列化，严格拒绝 `-0.0`、`NaN`、`Inf` 与孤立 UTF-16 代理项。
   - 包含集合：`context_id`、`context_version`、`active_forget_fence_epoch`、规范排序槽位条目与策略摘要。
   - 排除集合：传输时间戳、临时追踪 ID 与本地缓存提示。
2. **毕业准入（`GRAD-01..05`）**：
   - `GRAD-01`：模式冻结；`GRAD-02`：`>= 24 [TO_VALIDATE]` 跨语言黄金向量；`GRAD-03`：非法输入拒绝向量（`-0.0`/`NaN`/`Inf`/代理项）；`GRAD-04`：双哈希影子比对；`GRAD-05`：零漂移切换。

## 4. DurableAppliedAuditLedgerContractV1
1. **落盘先于确认**：
   - 强制 `FSYNC_BEFORE_APPLIED_ACK`，仅在台账落盘后确认已应用增量或回退快照。
   - `min_audit_retention_days: 30 [TO_VALIDATE]`。
2. **哈希链台账与协议诚实性**：
   - 记录 `prev_entry_hash`、`entry_hash`、`context_version`、`snapshot_hash`、`active_forget_fence_epoch` 与 `fallback_reason`。
   - 遵循 `I-10` 与 `I-18`：台账仅证明协议层应用状态，不宣称未经验证的下游模型遵从性。

## 5. 规范错误码
- `ERR_CTX_VER_GAP_DETECTED`：增量应用阶段检测到非连续 `context_version`。
- `ERR_CTX_VER_GAP_COMPACTED`：请求增量范围已超出留存窗口并被压缩。
- `ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED`：增量链长度或字节比超出回退阈值。
- `ERR_CTX_VER_HASH_MISMATCH`：重算的 `aimba-ctx-snap-sha256-jcs-v1` 与声明 `snapshot_hash` 不一致。
- `ERR_CTX_VER_CANONICAL_INVALID`：快照违反 RFC 7493 / RFC 8785（`-0.0`/`NaN`/`Inf`/代理项）。
- `ERR_CTX_VER_FENCE_STALE`：快照或增量落后于 `active_forget_fence_epoch`。
- `ERR_CTX_VER_LEDGER_PERSIST_FAILED`：`FSYNC_BEFORE_APPLIED_ACK` 台账持久化失败。
- `ERR_CTX_VER_FALLBACK_BUDGET_EXHAUSTED`：快照回退重试超出 `max_fallback_retry_budget`。

## 6. 验证门禁
- `GATE-CM18-05-01`：增量留存计数/窗口边界与 `strict_contiguous_version_check` 断层测试。
- `GATE-CM18-05-02`：断层触发并按 `active_forget_fence_epoch` 重投影的快照回退测试。
- `GATE-CM18-05-03`：`aimba-ctx-snap-sha256-jcs-v1` RFC 7493/8785 拒绝（`-0.0`/`NaN`/`Inf`/代理项）测试。
- `GATE-CM18-05-04`：`GRAD-01..05` 毕业准入与 `>= 24 [TO_VALIDATE]` 黄金向量一致性测试。
- `GATE-CM18-05-05`：`FSYNC_BEFORE_APPLIED_ACK` 哈希链台账落盘与崩溃恢复测试。
- `GATE-CM18-05-06`：`max_fallback_retry_budget` 耗尽与 `I-10`/`I-18` 协议层诚实性断言测试。
