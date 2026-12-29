---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-brain
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3737 的 Draft/Candidate 阶段 1 中文镜像规范；已锁定根规范 blob e434d570ff36d4a6eef19edd49e30eab085ce559；Owner 验收与可执行验证仍待完成。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Normative design contract for CanonicalCommitCursor contiguity, anti-AUTOINCREMENT authority isolation, and E/F/G consumer conformance (Issue #3737 / Wave SR24-01)"
    canonical_scope_id: "memory-brain/commit-cursor-contiguity-and-consumer-conformance"
    canonical_scope_keywords:
      - canonical-commit-cursor
      - anti-autoincrement
      - consumer-conformance
      - snapshot-resume
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/commit-cursor-contiguity-and-consumer-conformance-contract.md"
    en: "docs/en/03-memory-brain/commit-cursor-contiguity-and-consumer-conformance-contract.md"
    zh-CN: null
---
# 提交游标连续性、反 AUTOINCREMENT 权威隔离与 E/F/G 消费者一致性契约
- 版本：1.0.0-draft
- 状态：**Draft / Candidate**（拟议规范性架构契约；合入并通过 Owner D、E、F、G、H、I 验收前非最终 SSOT）
- 源规范：[规范性原文](../../../03-memory-brain/commit-cursor-contiguity-and-consumer-conformance-contract.md)
- 源版本: e434d570ff36d4a6eef19edd49e30eab085ce559
- 追踪 Issue：`#3737`（`Wave SR24-01`，Owner D；会签 E / F / G / H / I）
- 阶段 1 零碰撞边界：仅新增本独立契约及其 EN/ZH-CN 双语镜像；阶段 2 对 `03-memory-brain/commit-cursor-semantics.md` 与 `13-engineering-decisions/decision-register.md`（`L168`，§5.1，`C-DEC-011`）的最小交叉引用更新滞后至后续小 PR 完成。从属于 `10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md`（`#3222`）及 `05-memory-runtime/` 现行契约定义的唯一权威四轴 `IndexWatermark` 与验证状态机 SSOT；与 `SR17-02`（`#3411`）及 `SR18-02`（`#3440`）在从属运维子状态 `watermark_health`（`HEALTHY | LAGGING | GAP_HEALING | STALLED_GAP | REBUILDING`，其中 `GAP_HEALING`/`STALLED_GAP`/`REBUILDING` 映射至 `#3222` §5.1 的 `has_gap == true` / `GapBlocked`）及 `CommittedNoOpCoverageCredential` 空洞闭合规则上保持对齐；与 `SR20-02`（`#3469`）、`SR21-01`（`#3514`）正交无重叠。严禁修改 `crates/**`、`scripts/**`、`00-governance/**` 或 `14-ai-development/work-items/INDEX.md`。
## 1. 目标、不变量与权威边界
本 Draft/Candidate 规范定义一套拟议规范性契约，用于回应 `03-memory-brain/commit-cursor-semantics.md`（`L55`、`L61-73`、`L77-85`、`L112-123`）中的 `OPEN` 存储引擎与 E/F/G 消费者一致性空白，并落实 `C-DEC-011`（`13-engineering-decisions/decision-register.md:L168 / §5.1`，引用 `10-storage-consistency/storage-physical-consistency-contract.md §6.4 Entry 1 和 Entry 2`）：（a）带严格反 `AUTOINCREMENT`/反隐式 `rowid` 隔离的 `canonical_commit_allocation_record`；（b）绑定分区级多聚合修订与单 Memory `LifecycleEventCursor` 推进的 `AtomicMultiAggregateCommitEnvelope`；（c）按分区键隔离的 `consumer_cursor_conformance_state`（有界乱序暂存、`ForgetFence` 重校验与快照至增量独占续传；实现符合性与 Owner 验收仍保持 `OPEN`）。
- **强制执行的不变量：**
  - `I-01`：Brain 是规范记忆资产与记忆上下文的逻辑权威；Owner D 是分区级 `CanonicalCommitCursor` 边界的唯一逻辑签发者。
  - `I-04`：Event、Memory、Fact、Entity、Relation 与 Evidence 是彼此独立的领域概念。
  - `I-05`：每个派生 Memory 均保留指向源 Evidence 的 provenance；若 provenance 不可用，则明确记录原因。
  - `I-15`：Event time、recording time 与 validity time 不得混为一谈。
  - `I-16`：协议与恢复操作的重试及重放 MUST 在既定幂等域内保持幂等，强制快照独占续传（`sequence > snapshot_base_cursor`）并禁止静默 `reset-to-latest`。
  - `I-17`：上下文或分区序列拥有单一权威顺序；并发变更与多聚合写操作 MUST 通过显式并发控制与类型化游标命名空间隔离串行化。
  - `I-20`：遗忘与保留治理覆盖派生记录与二级表示；游标连续性、暂存排空、快照装载与增量重放 MUST 重新校验权威 `ForgetFence` 边界，杜绝复活。
## 2. `canonical_commit_allocation_record`（D 单一签发与反 AUTOINCREMENT 防火墙）
1. Owner D 的单分区串行提交定序器 MUST 仅在全部领域不变量、CAS 前置条件与 `ForgetFence` 校验通过后，于同一原子耐久事务内分配 `assigned_commit_sequence == previous_commit_sequence + 1`；触达 `u64::MAX` 耗尽时 MUST fail-closed 或触发显式纪元/代际切换，且 MUST NOT 发生回绕或序号复用。
2. 中止、拒绝或 CAS 失败的事务 MUST 原子回滚，零游标消耗（`rollback_consumes_cursor: false`）、零部分聚合修订、零生命周期事件且零 Outbox 可见性。
3. 存储层 MUST 强制 `require_explicit_cursor_bind: true`、`reject_gap_or_regression: true` 与 `vacuum_resilient: true`。
4. `SQLITE_AUTOINCREMENT`、`SQLITE_IMPLICIT_ROWID`、`NON_TRANSACTIONAL_DB_SEQUENCE` 与 `TRANSPORT_PRIVATE_OFFSET` MUST NOT 充当逻辑提交游标权威；任何省略 Owner D 显式游标或试图以 `rowid` 回填的写入 MUST fail-closed 返回 `ERR_CURSOR_AUTHORITY_VIOLATION`。
| 字段 | 类型 / 约束 | 规范要求 |
| --- | --- | --- |
| `partition_key` | `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` | MUST 严格匹配 D 权威分区 |
| `assigned_commit_sequence` | `u64` | MUST 等于 `previous_commit_sequence + 1` |
| `rollback_consumes_cursor` | `bool`（`false`） | 中止/CAS 失败时 MUST NOT 推进 |
| `require_explicit_cursor_bind` | `bool`（`true`） | 存储层 MUST 拒绝隐式或自增序列 |
| `vacuum_resilient` | `bool`（`true`） | 逻辑游标在 `VACUUM` 后 MUST NOT 漂移 |
## 3. `AtomicMultiAggregateCommitEnvelope` 与命名空间隔离
1. 在单一 `partition_key` `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 内，单次多聚合事务 MUST 仅获配一个分区级 `CanonicalCommitCursor`，各受影响聚合各自推进 `AggregateRevision` 并回填 `enclosing_commit_sequence`；依据 `01-system-architecture/system-boundaries.md` §15.6 与 `03-memory-brain/commit-cursor-semantics.md` §10，跨分片原子事务 MUST 为每个参与分片各自获配一个分区级 `CanonicalCommitCursor` 并携带全局唯一且不可变的 `commit_identity` 将全部参与分区绑定至其精确目标游标（`commit_identity` MUST NOT 充当全局定序游标）。
2. 单 Memory 的 `LifecycleEventCursor` 序列 MUST 在同一原子提交边界内按 `memory_id` 连续推进。
3. 命名空间隔离断言 MUST 恒成立：`commit_cursor_not_derived_from_aggregate_revision: true`、`lifecycle_cursor_not_interchangeable_with_index_watermark: true`、`forget_fence_generation_independent_of_commit_cursor: true`。
4. `as_of` 读取方 MUST 要么观测到归属该 `enclosing_commit_sequence`（或跨分片一致切面下完整参与分片游标集合）的全部聚合修订与生命周期事件，要么全部不可见（`ERR_MULTI_AGGREGATE_CURSOR_MISMATCH`），且消费者 MUST NOT 在 `commit_identity` 对应的完整参与游标集合提交前暴露部分跨分区增量提交。
5. **跨分片幂等重放与三态结果（`§15.6` / `I-16`）**：跨分片重放 MUST 以原始 `commit_identity` 为键返回原始分片游标集合且不产生重复写入；崩溃/超时恢复 MUST 区分 `Committed`、`Aborted/Failed` 与 `Unknown`，且 `Unknown` MUST NOT 被猜测为成功或失败。
## 4. `consumer_cursor_conformance_state`（E/F/G 有界乱序暂存与独占续传）
1. **分区绑定与空洞驻留规则**：消费者（E、F、G）MUST 将 `last_contiguous_applied_cursor`、暂存区、`authority_min_retained_cursor` 与快照续传游标独立绑定至 `partition_key` `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)`，且 MUST 仅通过与 `SR17-02` §4 及 `SR18-02` §2 对齐的两条合法路径在 `commit_sequence == last_contiguous_applied_cursor + 1` 处推进 `last_contiguous_applied_cursor`：(a) 收到并应用该 `commit_sequence` 的完整已提交事件批次（`RESOLVED_APPLIED`），或 (b) 校验绑定至精确 `consumer_id`、`partition_key` 与已提交序号区间的 `Owner D` 签发 `CommittedNoOpCoverageCredential`（依据 `SR18-02` §2.1 记为 `RESOLVED_COMMITTED_NO_OP`；MUST NOT 签发或接受 `ABORTED` 墓碑）。
2. 收到 `commit_sequence > last_contiguous_applied_cursor + 1` 的事件 MUST 进入按分区隔离的有界乱序暂存区（`max_staged_events [TO_VALIDATE]`、`max_sequence_span [TO_VALIDATE]`、`max_staging_bytes [TO_VALIDATE]`、`max_gap_stall_duration_ms [TO_VALIDATE]`），MUST NOT 跨过未填补空洞跃迁连续水位。
3. **同序号批完整性、重放幂等与冲突检测（`I-16`）**：多聚合提交 MAY 在同一 `commit_sequence` 下发出多个不同的 `event_id` 条目，且此类多事件提交 MUST 携带显式批完整性边界（每事务事件总数 `commit_event_count` 或带终结标记 `is_commit_terminal` 的连续批内序号）；在该 `commit_sequence` 全部事件齐备前，消费者 MUST NOT 推进 `last_contiguous_applied_cursor`，以杜绝迟到同序号事件静默丢失。与已应用或已暂存 `(partition_key, commit_sequence, event_id)` 匹配且载荷摘要一致的重复投递 MUST 作为幂等空操作处理，而同一 `(partition_key, commit_sequence, event_id)` 但载荷摘要冲突的投递 MUST fail-closed 返回 `ERR_MULTI_AGGREGATE_CURSOR_MISMATCH`。
4. **权威 `ForgetFence` 重校验（`I-20`）**：在应用排空后的暂存事件、装载恢复快照或续传增量重放之前，消费者 MUST 重新校验当前权威 Owner D `ForgetFence` 边界，确保已遗忘目标被抑制且零复活。
5. 暂存区超限 MUST 将该分区消费者转入从属运维子状态 `watermark_health = STALLED_GAP`（映射至 `10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md` §5.1 的 `has_gap == true` / `GapBlocked`；取代早期别名 `STALLED_GAP_REPAIR_REQUIRED`；返回 `ERR_CONSUMER_STAGING_BUFFER_OVERFLOW`）、触发有界对账修复，并在空洞仍未闭环时升级至 `REBUILDING`（依据 `SR17-02` §3–§4 执行 `SnapshotBootstrapHandshake`）。
6. 当 `N + 1 < authority_min_retained_cursor` 时，增量重放 MUST 被阻断（`ERR_CURSOR_HISTORY_EXPIRED_SNAPSHOT_REQUIRED`），消费者 MUST 转入从属运维子状态 `watermark_health = REBUILDING`（映射至 `10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md` §5.1 的 `has_gap == true` / `GapBlocked`；取代早期别名 `SNAPSHOT_BOOTSTRAP_REQUIRED`，依据 `SR17-02` §3–§4 执行 `SnapshotBootstrapHandshake`），装载携带单分区 `snapshot_base_cursor = S`（跨多分区时保留多分区快照身份、参与分片游标集合与共同切面证明）的一致快照，并严格按独占语义（`> S`）续传。
7. 未经校验一致快照的静默 `reset-to-latest` 永久禁止（`silent_reset_to_latest_policy: FORBIDDEN`，`ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN`）。
## 5. Fail-Closed 错误码表
| 错误码 | 触发条件 | 强制处置 |
| --- | --- | --- |
| `ERR_CURSOR_AUTHORITY_VIOLATION` | 存储 `AUTOINCREMENT`/`rowid` 或非 D 组件尝试签发/覆盖游标 | 立即中止写入并产出安全审计 |
| `ERR_CURSOR_CONTIGUITY_GAP_AT_COMMIT` | 持久化检测到 `assigned_commit_sequence != persisted_head + 1` | 拒绝提交并回滚事务 |
| `ERR_CURSOR_NAMESPACE_CONFLATION` | 跨命名空间隐式转换或以 `LifecycleEventCursor` 冒充 `IndexWatermark` | 拒绝请求或投影更新 |
| `ERR_MULTI_AGGREGATE_CURSOR_MISMATCH` | 多聚合 `enclosing_commit_sequence` 不一致、部分可见或同序号载荷冲突 | 拒绝提交、中止读取或 fail-closed 拒收重放 |
| `ERR_CONSUMER_GAP_WATERMARK_ADVANCE_DENIED` | 尝试跨未填补空洞推进 `last_contiguous_applied_cursor` | 拒绝推进并保持空洞告警 |
| `ERR_CONSUMER_STAGING_BUFFER_OVERFLOW` | 乱序暂存超出 `[TO_VALIDATE]` 上限 | 转入 `watermark_health = STALLED_GAP` 并对账（未闭环时升级至 `REBUILDING`） |
| `ERR_CURSOR_HISTORY_EXPIRED_SNAPSHOT_REQUIRED` | 续传游标 `N + 1 < authority_min_retained_cursor` | 阻断增量重放，转入 `watermark_health = REBUILDING`（`SnapshotBootstrapHandshake`） |
| `ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN` | 无有效一致快照时尝试跳至最新游标 | 永久拒绝并触发告警 |
## 6. 可证伪验收门禁（`GATE-SR24-01-01..06`）
- `GATE-SR24-01-01`：并发 CAS 冲突与事务回滚压测（连续提交序列零空洞、中止零部分聚合/生命周期/Outbox 副作用、`VACUUM` 后逻辑游标零漂移）。
- `GATE-SR24-01-02`：反 `AUTOINCREMENT`/`rowid` 权威注入测试（省略 D 显式游标或以 `rowid` 回填 MUST 返回 `ERR_CURSOR_AUTHORITY_VIOLATION`）。
- `GATE-SR24-01-03`：单分区与跨分片多聚合 `as_of` 原子可见性、`commit_identity` 绑定、跨分片幂等重放（返回原始参与游标集合且无重复写入）、三态崩溃/超时结果（`Committed`、`Aborted/Failed`、`Unknown` 不得猜测）与命名空间隔离负向测试（跨空间混用 MUST 返回 `ERR_CURSOR_NAMESPACE_CONFLATION`）。
- `GATE-SR24-01-04`：乱序投递（复现 `ticdc#5508` 模式）、同 `commit_sequence` 多事件批完整性屏障（在 `commit_event_count` / `is_commit_terminal` 标定的全部事件齐备前水位零推进，杜绝迟到同序号事件静默丢失）、重复/冲突重放与过期 `ForgetFence` 暂存排空门禁（迟到事件到达前水位零跃迁，空洞填补后经权威 `ForgetFence` 重校验连续排空且零复活）。
- `GATE-SR24-01-05`：暂存区溢出、`CommittedNoOpCoverageCredential`（依据 `SR18-02` §2.1 记为 `RESOLVED_COMMITTED_NO_OP`）与历史过期快照独占续传测试（超限进 `watermark_health = STALLED_GAP` 并升级至 `REBUILDING`；历史过期经 `SnapshotBootstrapHandshake` 进入 `REBUILDING`；多分区快照保留参与分片游标集合与共同切面证明；静默 `reset-to-latest` MUST 返回 `ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN`）。
- `GATE-SR24-01-06`：双语镜像一致与 `decision-register.md:L168 / §5.1`（`C-DEC-011`）交叉引用核验门禁（守 `I-23`/`I-24`）。
