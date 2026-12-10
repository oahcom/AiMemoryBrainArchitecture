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
      last_verification_note: "Issue #3737 的 Draft/Candidate 阶段 1 中文镜像规范；Owner 验收与可执行验证仍待完成。"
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
- 源版本: 9f1fe3eb61daf20becc18b46229a5c649f6c58d8
- 追踪 Issue：`#3737`（`Wave SR24-01`，Owner D；会签 E / F / G / H / I）
- 阶段 1 零碰撞边界：仅新增本独立契约及其 EN/ZH-CN 双语镜像；阶段 2 对 `03-memory-brain/commit-cursor-semantics.md` 与 `13-engineering-decisions/decision-register.md`（`L90` 悬空 `§6.4` -> `§6.1` / `§10`）的最小交叉引用更新滞后至后续小 PR 完成。与 `SR18-02`（`#3440`）、`SR20-02`（`#3469`）、`SR21-01`（`#3514`）正交无重叠。严禁修改 `crates/**`、`scripts/**`、`00-governance/**` 或 `14-ai-development/work-items/INDEX.md`。

## 1. 目标、不变量与权威边界

本规范收口 `03-memory-brain/commit-cursor-semantics.md`（`L55`、`L61-73`、`L77-85`、`L112-123`）中遗留的存储引擎与 E/F/G 消费者一致性空白，并落实 `C-DEC-011`（`13-engineering-decisions/decision-register.md:L90`），冻结以下三大机制：（a）带严格反 `AUTOINCREMENT`/隐式 `rowid` 隔离的 `canonical_commit_allocation_record`；（b）绑定多聚合修订与单 Memory `LifecycleEventCursor` 推进的 `AtomicMultiAggregateCommitEnvelope`；（c）用于有界乱序暂存与快照独占续传的 `consumer_cursor_conformance_state`。

- **强制执行的不变量：**
  - `I-04`：规范提交与多聚合变更 MUST 在精确分区作用域 `CanonicalCommitCursor` 边界上暴露全有或全无可见性。
  - `I-05`：单聚合 `AggregateRevision` 与单 Memory `LifecycleEventCursor` MUST 保持强类型并在各自归属实体/记忆作用域内独立定序。
  - `I-15`：强类型游标命名空间 MUST NOT 发生混用、跨分区强转或替代 `IndexWatermark` / `ForgetFenceGeneration`。
  - `I-16`：重放与恢复 MUST 保持幂等，强制独占续传（`sequence > snapshot_base_cursor`），禁止静默 `reset-to-latest`。
  - `I-20`：游标连续性与重放 MUST 维护 `ForgetFence` 抑制边界以防复活。

## 2. `canonical_commit_allocation_record`（D 唯一签发者与反 AUTOINCREMENT 防火墙）

1. Owner D 的串行提交定序器 MUST **仅在**全部域不变量、CAS 前置条件与 `ForgetFence` 校验通过后，在同一原子持久化事务内分配 `assigned_commit_sequence == previous_commit_sequence + 1`。
2. 中止、拒绝或 CAS 失败的事务 MUST 严格零消耗提交游标（`rollback_consumes_cursor: false`）。
3. 存储层 MUST 强制执行 `require_explicit_cursor_bind: true`、`reject_gap_or_regression: true` 与 `vacuum_resilient: true`。
4. `SQLITE_AUTOINCREMENT`、`SQLITE_IMPLICIT_ROWID`、`NON_TRANSACTIONAL_DB_SEQUENCE` 与 `TRANSPORT_PRIVATE_OFFSET` MUST NOT 充当逻辑提交游标权威；任何省略 Owner D 显式游标或企图以 `rowid` 回填的写入 MUST fail-closed 返回 `ERR_CURSOR_AUTHORITY_VIOLATION`。

| 字段 | 类型 / 约束 | 规范性要求 |
| --- | --- | --- |
| `partition_key` | `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` | MUST 匹配精确 D 权威分区 |
| `assigned_commit_sequence` | `u64` | MUST 等于 `previous_commit_sequence + 1` |
| `rollback_consumes_cursor` | `bool` (`false`) | MUST NOT 在中止/CAS 失败时推进 |
| `require_explicit_cursor_bind` | `bool` (`true`) | 存储层 MUST 拒绝隐式/自增序列 |
| `vacuum_resilient` | `bool` (`true`) | 逻辑游标 MUST NOT 在 `VACUUM` 后漂移 |

## 3. `AtomicMultiAggregateCommitEnvelope` 与命名空间隔离

1. 单笔多聚合事务 MUST 仅获配唯一 `CanonicalCommitCursor`，同时各受影响聚合独立推进 `AggregateRevision` 并回填 `enclosing_commit_sequence`。
2. 单 Memory `LifecycleEventCursor` 序列 MUST 在同一原子提交边界内按 `memory_id` 连续推进。
3. 命名空间隔离断言 MUST 恒成立：`commit_cursor_not_derived_from_aggregate_revision: true`、`lifecycle_cursor_not_interchangeable_with_index_watermark: true`、`forget_fence_generation_independent_of_commit_cursor: true`。
4. `as_of` 读取 MUST 要么观测到绑定至 `enclosing_commit_sequence` 的全部聚合修订与生命周期事件，要么全无可见（`ERR_MULTI_AGGREGATE_CURSOR_MISMATCH`）。

## 4. `consumer_cursor_conformance_state`（E/F/G 有界乱序暂存与独占续传）

1. **空洞驻留铁律（Gap Stall Rule）**：消费者（E、F、G）MUST 仅在 `commit_sequence == last_contiguous_applied_cursor + 1` 时推进 `last_contiguous_applied_cursor`。
2. 收到 `commit_sequence > last_contiguous_applied_cursor + 1` 的事件 MUST 写入有界乱序暂存区（`max_staged_events [TO_VALIDATE]`、`max_sequence_span [TO_VALIDATE]`、`max_staging_bytes [TO_VALIDATE]`、`max_gap_stall_duration_ms [TO_VALIDATE]`），且 MUST NOT 越过未填补空洞推进连续水位。
3. 暂存区溢出 MUST 将消费者切入 `STALLED_GAP_REPAIR_REQUIRED`（`ERR_CONSUMER_STAGING_BUFFER_OVERFLOW`）并触发有界对账。
4. 当 `N + 1 < authority_min_retained_cursor` 时，增量重放 MUST 被阻断（`ERR_CURSOR_HISTORY_EXPIRED_SNAPSHOT_REQUIRED`），消费者 MUST 进入 `SNAPSHOT_BOOTSTRAP_REQUIRED`，加载携带 `snapshot_base_cursor = S` 的一致性快照并严格以独占语义（`> S`）恢复。
5. 无有效一致性快照时的静默 `reset-to-latest` 永久禁止（`silent_reset_to_latest_policy: FORBIDDEN`，`ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN`）。

## 5. Fail-Closed 错误码表

| 错误码 | 触发条件 | 强制处置 |
| --- | --- | --- |
| `ERR_CURSOR_AUTHORITY_VIOLATION` | 存储自增键/`rowid` 或非 D 组件企图签发/覆写逻辑游标 | 立即中止写入并记入安全审计 |
| `ERR_CURSOR_CONTIGUITY_GAP_AT_COMMIT` | 持久化层检测到 `assigned_commit_sequence != persisted_head + 1` | 拒绝提交并回滚事务 |
| `ERR_CURSOR_NAMESPACE_CONFLATION` | 跨游标命名空间隐式强转或将 `LifecycleEventCursor` 报为 `IndexWatermark` | 拒绝请求或投影更新 |
| `ERR_MULTI_AGGREGATE_CURSOR_MISMATCH` | 同事务多聚合 `enclosing_commit_sequence` 不一致或读到半成品 | 拒绝提交或中止读取 |
| `ERR_CONSUMER_GAP_WATERMARK_ADVANCE_DENIED` | 存在未填补空洞时企图推进 `last_contiguous_applied_cursor` | 拒绝推进并保持空洞告警 |
| `ERR_CONSUMER_STAGING_BUFFER_OVERFLOW` | 乱序暂存区超出 `[TO_VALIDATE]` 上限 | 切入 `STALLED_GAP_REPAIR_REQUIRED` 并对账 |
| `ERR_CURSOR_HISTORY_EXPIRED_SNAPSHOT_REQUIRED` | 续传游标 `N + 1 < authority_min_retained_cursor` | 阻断增量重放，强制快照引导 |
| `ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN` | 无有效一致性快照时企图跳转至最新游标 | 永久拒绝并告警 |

## 6. 可证伪验收门禁（`GATE-SR24-01-01..06`）

- `GATE-SR24-01-01`：并发 CAS 冲突与事务回滚压测（连续提交序列零空洞，`VACUUM` 后逻辑游标零漂移）。
- `GATE-SR24-01-02`：反 `AUTOINCREMENT`/`rowid` 权威注入测试（省略 D 显式游标或以 `rowid` 回填 MUST 返回 `ERR_CURSOR_AUTHORITY_VIOLATION`）。
- `GATE-SR24-01-03`：多聚合 `as_of` 原子可见性与命名空间隔离负向测试（跨空间混用 MUST 返回 `ERR_CURSOR_NAMESPACE_CONFLATION`）。
- `GATE-SR24-01-04`：乱序投递（复现 `ticdc#5508` 模式）空洞驻留门禁（迟到事件到达前水位零跃迁，空洞填补后连续排空）。
- `GATE-SR24-01-05`：暂存区溢出与历史过期快照独占续传测试（超限进 `STALLED_GAP_REPAIR_REQUIRED`；静默 `reset-to-latest` MUST 返回 `ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN`）。
- `GATE-SR24-01-06`：双语镜像一致与 `decision-register.md:L90` 悬空 `§6.4` 引用核验门禁（守 `I-22`/`I-23`/`I-24`）。
