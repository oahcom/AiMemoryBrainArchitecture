---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-brain
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "da5c33a2fa9e133bb4d43ea30b944471bda94249573061087e6844125a2a3c04"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-150/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-26"
      last_verification_note: "Metadata and three-way counterpart links added; mirror body is unchanged. Structural correspondence reviewed; this is not a certified line-by-line translation review."
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "D canonical commit cursor, aggregate revision and lifecycle cursor semantics"
    canonical_scope_id: "memory-brain/commit-cursor-semantics"
    canonical_scope_keywords:
      - "memory-brain"
      - "canonical-commit-cursor"
      - "aggregate-revision"
      - "index-watermark"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/commit-cursor-semantics.md"
    en: "docs/en/03-memory-brain/commit-cursor-semantics.md"
    zh-CN: null
---
# Canonical Commit 与 Cursor 语义

- 文档 ID：D-CURSOR-001
- 版本：1.0
- 源分支：session-d-memory-brain-2026-11-16
- 源文件版本：与根目录规范源文件 `03-memory-brain/commit-cursor-semantics.md` 同步。
- 审查时源分支 HEAD：6b654d5cffaeb71b01f2b0750daa0abc14eb64b3
- 源规范：[03-memory-brain/commit-cursor-semantics.md](../../../03-memory-brain/commit-cursor-semantics.md)（根目录唯一规范源）。
- 对应英文：[Canonical Commit and Cursor Semantics](../../en/03-memory-brain/commit-cursor-semantics.md)
- Owner：Session D — Memory Brain Principal Architect（仅拥有 Canonical Cursor 权威）
- 状态：D 的 Canonical 语义为 DECIDED；Storage Engine 实现和 E/F/G 消费者一致性为 OPEN
- 相关问题：D-REV-P1-002、INT-P1-06、INT-P0-03

## 1. 决议

D 按 tenant/shard 分区独立签发 CanonicalCommitCursor；身份包含 Authority、Epoch/Incarnation、tenant_id、shard_id 和 Sequence。不同分区、Authority 或 Epoch 的游标不可比较。MemoryVersion 是内容版本，不是提交位置。

## 2. 类型化 Cursor 注册表

| 类型 | 结构（领域级，不是 Wire Schema） | Owner | 排序/证明什么 | 不能证明什么 |
|---|---|---|---|---|
| CanonicalCommitCursor | (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence) | D | 仅在相同 Authority、Epoch 和 tenant/shard 分区内排序的成功 Canonical Transaction | 跨分区/Authority/Epoch 顺序、Index 应用、Context 状态、Forget 抑制或物理删除 |
| AggregateRevision | (aggregate_type, aggregate_id, revision_sequence) | D | 单个 Aggregate 的不可变修订 | 不同 Aggregate 之间的全局顺序 |
| LifecycleEventCursor | (memory_id, lifecycle_event_sequence, event_id) | D | 单个 Memory 的追加式 Lifecycle Event | 不带 Commit Cursor 时的 Aggregate Revision 或跨 Aggregate 顺序 |
| IndexWatermark（`PersistedIndexWatermark` / `DerivedIndexWatermark`） | (index_id, partition_id, applied_through: CanonicalCommitCursor, coverage_version, schema_version) | L1 `memory-storage`（`PersistedIndexWatermark`，兼容别名 `IndexWatermark`）/ F `memory-runtime`（`DerivedIndexWatermark`） | 某个 Index Partition 已核算的连续 Canonical Commit 前缀 | 所有目标均已删除/抑制、Forget 已完成，或因 `PermissionEpoch` 递增导致历史记录失效 |
| ForgetFenceCursor | (forget_operation_id, fence_generation, target_set_digest) | D | 针对精确目标集合/血缘的单调抑制 Fence | Commit 位置、Index 进度、G ContextVersion 或 I Policy Epoch |
| ContextVersion | G 拥有的不可变 Version 引用/序列 | G | 期望的受管 Context 状态 | Canonical Memory Revision 或 Adapter 应用 |
| DeliveryId / AdapterEpoch / InferenceRequestId | H/C 拥有的标识符 | H/C | Delivery 和最终推理边界关联 | Canonical Commit 顺序 |

所列字段是各方达成一致所需的语义组成，不是最终序列化 Schema。B/H/I 必须对齐通用类型化引用和身份定义；只有 H 定义 Wire Encoding。

## 3. Commit 与事务可见性

Canonical Transaction 先校验 Scope/Domain 不变量和期望 Aggregate Head，然后原子提交所有 Canonical Write、新 Aggregate Revision、Aggregate Head 更新、LifecycleEvent 追加（如有）、CanonicalCommit 记录和 Outbox Intent；也可以采用已证明等价的可恢复机制。成功事务仅在完全相同的 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 分区内获得下一个 Commit Sequence；任一身份分量不同均不存在序列顺序。Cursor 分配和持久化提交属于同一个原子可见性边界。被拒绝、中止或回滚的事务不会获得已提交 Cursor。

在 Cursor N 读取时，可以看到截至 N 的所有 Canonical Transaction 效果，不能看到后续事务。不能只看到一个多对象事务中的部分对象。MemoryVersion 拥有自己的 Per-Memory Revision Sequence，并保存事务 Cursor；EntityVersion 和 RelationRevision 同样如此。

## 4. 缺口、Replay、Resume 与 Outbox

在每个完全相同的 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 分区内，Canonical Committed Sequence 必须连续；不存在 Authority 全局或跨分区连续性。消费者观察到缺口，表示它尚未核算每一笔已提交事务，而不是 Canonical Authority 跳过了某笔已中止事务。消费者持久化最后一个连续应用的 Cursor，并且只能从其后继续。Delivery 采用 At-least-once；稳定 Event/Operation ID 使 Replay 幂等。乱序 Event 可以暂存，但连续 Watermark 不得越过它推进。

Outbox Intent 与 Canonical Data 一起提交。发布可能延迟、重复或重试；发布顺序不能重新定义 Canonical 顺序。消费者自己的 Transport Offset 不是 CanonicalCommitCursor。如果 Event 缺失，消费者请求 Replay/Reconciliation；如果 Canonical History 保留策略导致无法 Replay，则加载带 Base Cursor 的一致 Snapshot，并从该 Cursor 之后继续。任何消费者都不得静默重置到 Latest，同时声称连续性没有中断。

## 5. LifecycleEvent 语义

LifecycleEvent 是追加式、权威的 Lifecycle Transition 记录。其序列按 Memory ID 连续，而不是全局连续。每个 LifecycleEvent 记录其所属的 CanonicalCommitCursor。单个 Memory 的多个 Lifecycle Event 由 LifecycleEventCursor 排序；不同 Memory 之间的事件仅在属于同一 tenant/shard 分区时由 CanonicalCommitCursor 排序；跨分区事件不可比较。LifecycleProjection 可以重建，并记录最后折叠的 LifecycleEventCursor；该字段不是 Index Watermark。

## 6. IndexWatermark 语义

按 V3 `BR-02b` / `RT-07` 分层权威：持久化原型水位 `PersistedIndexWatermark`（兼容别名 `IndexWatermark`）由 L1 `memory-storage` 唯一拥有（含 SQLite FTS5 与经 `VectorWatermark::to_persisted_watermark()` 收口的 Vector 投影），消费态验证水位 `DerivedIndexWatermark` 由 Owner F（`memory-runtime`）经单一可审计转换边界拥有。它限定在指定 Index/Channel Partition 内，并记录已核算所有相关变更的最高连续 CanonicalCommitCursor，包括明确标记的 No-op/Irrelevant Coverage。如果相关 Commit 延迟、失败或 Schema 不兼容，Watermark 必须停在它之前。重建从一致 Snapshot Cursor 开始，并重放后续 Canonical Commit。Index 在重新检查 Canonical Eligibility 和当前 ForgetFence 之前，不得从某个 Segment 输出候选。

Watermark 只是新鲜度/完整性信号。它不能证明某个目标已经不存在、Cache 已清除、Context 已协调或物理擦除已完成。

## 7. ForgetFence 语义

ForgetFenceCursor 是限定于某个 ForgetOperation 和其 Target Set Digest 的单调 Generation。它在 Admission 时以及 Canonical 可见或下游暴露之前立即检查。它不是从 CanonicalCommitCursor 派生的，尽管 Fence 安装本身有 Commit Cursor 供审计/Replay 使用。Fence Generation 不能用作 LifecycleEvent Sequence、Aggregate Revision 或 IndexWatermark。

## 8. 契约 Owner 矩阵

| 关注点 | D | E | F | G | H | I |
|---|---|---|---|---|---|---|
| CanonicalCommitCursor | 权威 | 消费 D 结果 | 消费 | 消费 | 传输不透明引用 | Policy 可审计 |
| AggregateRevision | 权威 | 引用 | 读取准确修订 | 固定准确 MemoryVersion | 传输不透明引用 | Policy 可审计 |
| LifecycleEventCursor | 权威 | 消费信号 | 消费新鲜度/失效信号 | 消费协调触发 | 传输不透明引用 | Governance 可审计 |
| IndexWatermark | 不拥有 | 单独提供来源/Outbox 进度 | 权威 | 消费 | 不拥有 | 不拥有 |
| ForgetFenceCursor | Canonical 权威 | 执行 Producer Gate | 执行 Retrieval/Index/Cache Gate | 执行 Context/Delivery Gate | 执行 Adapter Reconnect Gate | 单独设置全局 Policy/Permission Epoch |
| ContextVersion | 不拥有 | 不拥有 | 不拥有 | 权威 | 传输 | 不拥有 |

## 9. 故障与验收测试

- 多 Aggregate 原子提交必须整体可见，或完全不可见。
- CAS/Validation 失败不得消耗 Commit Cursor 或 Aggregate Revision。
- Per-Memory LifecycleEventCursor 必须连续且 Replay 结果确定。
- 消费者存在缺口时阻止 Watermark 推进；重复 Replay 必须幂等。
- Snapshot Bootstrap + Exclusive Replay 必须重现相同 Canonical State。
- 同一事务中的两个 Aggregate 共享 Commit Cursor，但拥有独立 Revision。
- IndexWatermark（`PersistedIndexWatermark` / `DerivedIndexWatermark`）必须限定于 Partition，严禁与 `ForgetFenceCursor` 或 `PermissionEpoch` 混用；历史索引文档与候选不得按静态 `permission_epoch ==` 等值过滤静默失效，必须由实时 Owner I 鉴权、`ScopeRef` 交集与 D `ForgetFence` 门禁把关。
- Fence 安装具有用于审计的 Commit Cursor，但其 Generation 不由该 Cursor 计算。

**验收状态：** 领域语义已决议；Storage/Recovery 实现和 E/F/G Cursor 一致性仍为 OPEN。本文不声称任何 SLO 或实现结果。

## 10. 跨分区快照契约

本节是下游实施契约，引用并承接 `01-system-architecture/system-boundaries.md` §15 关于提交游标模型与跨分区快照协议的唯一规范权威；本节不构成独立或竞争性的规范权威。CanonicalCommitCursor 是元组 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`。Sequence 仅在完全相同的 Authority、Epoch 和 tenant/shard 分区内严格递增。不同分区、Authority 或 Epoch 的游标不可比较，MUST NOT 相互比较、排序成虚构全序或强制转换为标量。跨分区比较 MUST 显式返回 CROSS_PARTITION_CURSOR_NOT_COMPARABLE。

MemoryVersion 标识单条 Memory 的不可变内容快照及其 Parent/内容演进链。它不是提交位置，不可全局或跨 Memory 比较，MUST NOT 替代或与 CanonicalCommitCursor 做数值比较。已提交 MemoryVersion 必须记录使其可见的准确分区级游标。

六项强制契约：
1. **分区内全序：** D 仅在单个 tenant/shard 内为可靠持久化提交分配严格递增游标。身份包含 Authority、Epoch/Incarnation、Partition 和 Sequence。中止事务不获得已提交游标；缺口必须触发 Replay/Reconciliation，MUST NOT 静默跳过。
2. **跨分区拒绝：** 不同 tenant/shard 分区游标不可比较，与数值无关。API、消费者和诊断逻辑 MUST 显式拒绝比较。
3. **快照身份与切面证明：** 多分区快照 MUST 携带不可变 snapshot_id、完整参与分区/游标集合及快照权威签发的可验证共同切面证明。独立采样游标不构成快照；证明缺失、不匹配、过期或不可验证时快照无效。
4. **原子提交信封：** 跨分区原子事务 MUST 携带全局唯一不可变 commit_identity，并绑定每个参与分区的准确目标游标。可见性必须全有或全无。该身份不是全局排序游标。
5. **Fail-closed 恢复：** 任一参与方游标、分区身份或切面证明组件缺失时，快照组装和恢复 MUST 拒绝。不得跳过参与方，也不得将局部视图作为完整快照返回。
6. **幂等重放与三态结果：** Replay MUST 以原始 commit_identity 为键，返回原始分区游标集合且不重复写入。恢复 MUST 区分 Committed、Aborted/Failed 和 Unknown；Unknown 保持未决，不得猜测成功或失败。

### 10.1 快照组装预算

max_snapshot_assembly_wait 是必需的显式毫秒配置，MUST 解析为有限正数。缺失、零、负数、非有限或无法解析时 MUST 在组装前拒绝。预算从请求被接受时开始计时。到期前未获得全部参与方和共同切面证明时，组装 MUST 立即 Fail-closed，返回超时诊断且不得返回部分快照。禁止无限默认值、静默降级或无界等待。

### 10.2 Phase 1 验收向量

| ID | 必须验证的场景 | 通过条件 |
|---|---|---|
| A3-1 | 同一 tenant/shard 并发提交，包含中止 | 游标身份完整且分区内严格有序；中止事务无游标；缺口触发协调追查。 |
| A3-2 | 比较两个分区游标 | 显式不可比较错误；无数值/全局排序。 |
| A3-3 | F/G 请求多分区快照 | 一个快照身份、完整游标集合和可验证共同切面证明。 |
| A3-4 | 跨分区原子提交 | 一个不可变提交身份绑定所有参与方游标；可见性全有或全无。 |
| A3-5 | 参与方游标缺失时恢复 | Fail-closed 拒绝并诊断缺失参与方；不返回局部视图。 |
| A3-6 | F 与 G 消费同一快照句柄 | 提交可见性切面完全一致。 |
| A3-7 | 重放同一已提交身份 | 返回原游标集合；不重复写入或分配新游标。 |
| A3-8 | 超时/崩溃后查询结果 | Committed、Aborted/Failed、Unknown 保持区分；不得猜测 Unknown。 |
| A3-9 | 组装超时及非法配置 | 必须显式配置有限正数预算；超时/非法配置立即拒绝，不返回不完整快照。 |

**非目标：** 不设计 Raft/Paxos；Phase 1 不引入跨租户多策略域原子事务；不修改 ForgetFence/Bug-07；不修改 Prepare-Hidden/Bug-08。
