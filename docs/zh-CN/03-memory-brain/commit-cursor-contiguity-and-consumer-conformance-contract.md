# 跨消费者 CanonicalCommitCursor 连续性、反 AUTOINCREMENT 权威隔离与重放一致性契约（SR24-01）

- 源规范：[`03-memory-brain/commit-cursor-contiguity-and-consumer-conformance-contract.md`](../../../03-memory-brain/commit-cursor-contiguity-and-consumer-conformance-contract.md)
- 源版本：7ca57215efe97f5526905dfdf79c5b991044f10f

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3737`（`SR24-01`，Owner D 主责；Owner E/F/G/H/I 会签）。
- **Stage 1 范围**：定义多聚合中止/CAS 失败下的 `CanonicalCommitCursor` 零空洞分配、`C-DEC-011` 反 `AUTOINCREMENT`/`rowid` 权威隔离、消费者有界乱序暂存以及快照独占续传的独立规范契约。
- **显式非重叠边界**：`IndexWatermark`/RYW 归口 `SR18-02 (#3440)`，append-only 物理布局与热点 CAS 归口 `SR20-02 (#3469)`，序列分区键与 Outbox 投递归口 `SR21-01 (#3514)`。Stage 2 回链更新 `03-memory-brain/commit-cursor-semantics.md` 并修正 `13-engineering-decisions/decision-register.md`（`L90` `§6.4` -> `§6.1 / §10`）。
- **约束不变量**：`I-04`、`I-05`、`I-15`、`I-16`、`I-17`、`I-20`、`I-22`、`I-23`、`I-24`。
- **校准规则**：所有未校准暂存与驻留阈值均标注 `[TO_VALIDATE]`。

## 2. `canonical_commit_allocation_record`（D 唯一逻辑权威与反 AUTOINCREMENT 防火墙）
1. **零空洞原子分配**：
   - 仅在全部域不变量、CAS 与 `ForgetFence` 校验通过后，由 Owner D 串行提交定序器在同一原子持久化事务内按 `assigned_commit_sequence == previous_commit_sequence + 1` 分配。
   - 回滚与 CAS 失败严格零消耗（`rollback_consumes_cursor: false`）。
2. **存储层权威防火墙（`C-DEC-011`）**：
   - 存储层强制 `require_explicit_cursor_bind: true`、`reject_gap_or_regression: true`、`vacuum_resilient: true`。
   - 永久禁止 `SQLITE_AUTOINCREMENT`、`SQLITE_IMPLICIT_ROWID`、`NON_TRANSACTIONAL_DB_SEQUENCE`、`TRANSPORT_PRIVATE_OFFSET` 充当逻辑游标权威。

## 3. `AtomicMultiAggregateCommitEnvelope`（多聚合原子提交与命名空间隔离）
1. **单事务唯一游标**：
   - 单笔多聚合事务仅分配唯一 `CanonicalCommitCursor`；各受影响聚合推进 `AggregateRevision` 并回填 `enclosing_commit_sequence`，按 `memory_id` 连续推进 `LifecycleEventCursor`。
2. **强类型命名空间隔离与原子 `as_of`**：
   - 强制 `commit_cursor_not_derived_from_aggregate_revision: true`、`lifecycle_cursor_not_interchangeable_with_index_watermark: true`、`forget_fence_generation_independent_of_commit_cursor: true`。
   - `as_of` 读取强制全有或全无可见性（守 `I-04`、`I-05`、`I-15`）。

## 4. `consumer_cursor_conformance_state`（E/F/G 空洞驻留与快照独占续传）
1. **空洞驻留与有界乱序暂存**：
   - 仅当 `commit_sequence == last_contiguous_applied_cursor + 1` 时推进连续前缀。
   - 收到 `> N + 1` 时写入受 `[TO_VALIDATE]` 约束的暂存区（`max_staged_events`、`max_sequence_span`、`max_staging_bytes`、`max_gap_stall_duration_ms`），严禁越洞推进水位。
2. **快照独占续传**：
   - 历史过期（`N + 1 < authority_min_retained_cursor`）必须进入 `SNAPSHOT_BOOTSTRAP_REQUIRED`，加载携带 `snapshot_base_cursor = S` 的一致性快照后严格以独占语义（`> S`）恢复重放。
   - `silent_reset_to_latest_policy: FORBIDDEN`。

## 5. Fail-Closed 规范错误码
- `ERR_CURSOR_AUTHORITY_VIOLATION`：存储自增键/`rowid` 或非 D 组件企图签发/覆写逻辑游标。
- `ERR_CURSOR_CONTIGUITY_GAP_AT_COMMIT`：持久化层检测到 `assigned_commit_sequence != persisted_head + 1`。
- `ERR_CURSOR_NAMESPACE_CONFLATION`：跨游标命名空间隐式强转或将 `LifecycleEventCursor` 报为 `IndexWatermark`。
- `ERR_MULTI_AGGREGATE_CURSOR_MISMATCH`：同事务多聚合 `enclosing_commit_sequence` 不一致或读到半成品。
- `ERR_CONSUMER_GAP_WATERMARK_ADVANCE_DENIED`：存在未填补空洞时企图推进 `last_contiguous_applied_cursor`。
- `ERR_CONSUMER_STAGING_BUFFER_OVERFLOW`：乱序暂存区超出 `[TO_VALIDATE]` 上限 -> `STALLED_GAP_REPAIR_REQUIRED`。
- `ERR_CURSOR_HISTORY_EXPIRED_SNAPSHOT_REQUIRED`：续传游标 `N + 1 < authority_min_retained_cursor`，阻断增量重放。
- `ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN`：无有效一致性快照时企图跳转至最新游标。

## 6. 验证门禁
- `GATE-SR24-01-01`：并发 CAS 冲突/回滚零空洞与 `VACUUM` 后零漂移测试。
- `GATE-SR24-01-02`：反 `AUTOINCREMENT`/`rowid` 权威注入必返 `ERR_CURSOR_AUTHORITY_VIOLATION`。
- `GATE-SR24-01-03`：多聚合原子 `as_of` 可见性与 `ERR_CURSOR_NAMESPACE_CONFLATION` 负向测试。
- `GATE-SR24-01-04`：乱序投递（复现 `ticdc#5508` 模式）空洞驻留与连续排空测试。
- `GATE-SR24-01-05`：暂存区溢出（`STALLED_GAP_REPAIR_REQUIRED`）、快照独占（`> S`）续传与 `ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN` 测试。
- `GATE-SR24-01-06`：双语镜像一致与 `decision-register.md:L90` 悬空 `§6.4` 引用核验（守 `I-22`/`I-23`/`I-24`）。
