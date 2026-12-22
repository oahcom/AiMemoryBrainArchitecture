---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-brain
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "2a0e3919a713de72ed5a5c2f807f8ed259fbb70ffe8ec3dc58faed0cb62038d7"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-150/manifest.yaml"
        - "14-ai-development/work-items/AID-2026-242/evidence.md"
        - "Source branch session-d-memory-brain-2026-11-16 @ b525e1f8fee2471a131e4a38efda99804045e424"
        - "AID-2026-089 / PR #1232 — D-only logical Fence authority"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "§17 rewritten in-place to bind Forget Fence authority solely to AID-2026-089 and 01-system-architecture/forget-fence-and-completion-contract.md; temporary conflict banner removed. Candidate only; no D Owner acceptance, cross-owner acceptance, implementation or production conformance is asserted."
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
    canonical_scope: "D canonical Memory identity, immutable version, lifecycle and canonical commit/change-feed semantics (Forget Fence authority bound solely to AID-2026-089 and 01-system-architecture/forget-fence-and-completion-contract.md)"
    canonical_scope_id: "memory-brain/canonical-memory-store"
    canonical_scope_keywords:
      - canonical-memory-store
      - memory-version
      - canonical-commit-cursor
      - index-watermark
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/canonical-memory-store.md"
    en: "docs/en/03-memory-brain/canonical-memory-store.md"
---
# Canonical Memory Store（权威记忆存储）

## 1. 目的

持久化 Memory 资产及其类型化链接的权威身份和不可变版本。提供精确历史读取、原子 Canonical Commit、Lifecycle 状态权威、Provenance 可见性和可恢复变更流。它不是向量数据库、事件接收系统，也不是可变的“最新事实”表。

## 2. 范围

拥有 Memory Identity、MemoryVersion、受 ADR 约束的 Canonical Claim Revision 引用、Entity/Relation Canonical 引用、Evidence/Provenance 链接、LifecycleEvent、ConflictSet 和 Canonical Forget 记录。不拥有 Event Ingestion、Extraction、Ranking、Context Version、Policy Evaluation、Physical Erasure 或外部副本。

## 3. 职责

- 分配稳定的不透明 ID 并强制唯一性。
- 追加不可变 MemoryVersion Snapshot；绝不覆盖历史内容。
- 维护受 CAS 保护的 Current Version Pointer，以及按 tenant/shard 分区单调递增的 Commit Sequence。
- 校验引用、Scope 兼容性、必需 Evidence/Provenance 和 Schema Version。
- 通过原子事务或可恢复 Transaction/Outbox 提交 Canonical Data 和发布意图。
- 支持精确版本读取和双时态查询：“在 T 时有效，并在 T2 时已知”。
- 暴露 Canonical Change Feed 和可重建的 Projection Checkpoint。

## 4. 非职责

不负责独立裁定真伪、提取、Embedding 生成、检索排序、Context 组装、Agent 推理、全局授权策略、备份生命周期或物理删除执行。

## 5. 领域对象

- **MemoryIdentity：** memory_id、owner_scope_ref、applicability_scope_refs、created_at、created_by_actor_ref、schema_family、identity_status。ID 稳定且永不复用。
- **MemoryVersion：** memory_version_id、memory_id、sequence、parent_version_id、commit_sequence、content_digest、immutable_payload_ref/snapshot、claim_refs、entity_refs、relation_refs、evidence_refs、provenance_refs、lifecycle_projection、change_reason、author_actor_ref、recorded_at、schema_version。它是固定的已提交快照。lifecycle_projection 仅为便利字段；LifecycleEvent 才是权威。
- **CanonicalCommit：** operation_id、idempotency_key、request_digest、expected_version_id、resulting_version_id、commit_sequence、outcome、committed_at。用于确定性重试。
- **LifecycleEvent：** event_id、memory_id、from_state、to_state、actor_ref、scope_refs、reason、policy_decision_ref、related_version_id、occurred_at、sequence。它是追加式生命周期转换唯一权威；当前状态是该有序流的投影。
- **OutboxRecord：** event_id、aggregate_ref、aggregate_version、event_kind、payload_ref/digest、created_at、publication_state。它是持久化发布意图，不是第二个 Canonical Truth 来源。

## 6. 数据模型与 ADR 边界

所有记录都有类型化 ID、schema_version、所有权 ScopeRef、适用 ScopeRefs、Actor/Time 元数据；有内容的记录还具有 Content Digest。Version Snapshot 使用类型化引用指向 Canonical 对象，不使用自由格式 ID。敏感 Evidence 内容可以在更严格授权控制下单独存储；MemoryVersion 只保存获准的 ContentRef 和完整性 Digest。

Claim 与 Fact 的领域语义模型已由落地的 `02-domain-model/adr/ADR-001-fact-claim-canonical-model.md` 收敛裁决（Option A + I1：`Claim` 与 `Fact` 分离、稳定身份、可变聚合 `aggregate_revision` 与不可变 `ClaimRevision`/`FactRevision` 关联 `MemoryVersion`）。物理 DDL、存储表结构与跨模块线缆编码在物理 Schema 正式批复前仍保持 **OPEN**；在此之前，未冻结接口继续使用中性 `PropositionRef`/不透明提案 Envelope（`03-memory-brain/proposition-envelope-and-claim-revision-storage-contract.md`，`SR22-01`），严禁提前冻结 DDL 或线缆字段。

## 7. Commit 状态机

Draft Proposal → Validated → Committed 或 Rejected/Deferred。只有 Committed 才会创建 MemoryVersion 并推进 Current Pointer。相同 Idempotency Key/相同 Request Digest 返回原 Commit；相同 Key/不同 Digest 返回 IDEMPOTENCY_CONFLICT。

Lifecycle 不是可变列权威：追加式 LifecycleEvent Stream 才是权威；当前状态由该流确定性折叠/物化得到。MemoryVersion 可以为高效读取快照记录提交时观察到的 Lifecycle State，但不能独立修改它。

## 8. 操作与提交顺序

操作：CreateMemoryIdentity；CommitVersion(expected_current_version)；ReadCurrent；ReadVersion；ReadAsOf(valid_time, known_by_time)；ListChanges(after_sequence, scope_filter)；ReadLifecycleHistory；RebuildProjection；ResolveIdempotency；AppendLifecycleEvent。

提交顺序：
1. 认证/解析 ActorRef 和 ScopeRefs。
2. I 授权操作/资源；Brain 校验 Scope 语义。
3. 校验 Schema、Expected Version、引用、Content Digest 和 Provenance 完整性。
4. 验证每个引用对象可见且 Scope 兼容。
5. 原子持久化不可变 Version、Pointer 更新、Idempotency Record 和 Outbox Event，或采用等价可恢复提交协议。
6. 返回 Commit Receipt 和 Canonical Sequence。
7. Projection/Index 异步消费 Outbox 并发布 Watermark。

## 9. 不变量

- Memory ID 在不同 Version 之间稳定且永不复用。
- MemoryVersion 不可变，最多只有一个 Parent。
- Current Pointer 必须指向同一个 Memory 的已提交 Version。
- Commit Sequence 仅在相同 Authority、Epoch 和 tenant/shard 分区内单调递增；跨分区不存在全序。
- 过期 Expected Version 不得覆盖新版本。
- 必需 Provenance 与目标 Version 一起提交，或明确标记不可用。
- 没有明确授权共享时，不接受跨 Scope 引用。
- Projection 滞后不改变 Canonical Truth。
- LifecycleEvent 是唯一状态转换权威（解决 DM-008 候选）。
- Forget 不得静默改写历史；受治理擦除使 Payload 不可用，且仅保留受 **`AID-2026-001` 双边 D/I 字段与权责映射**（`14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §§2, 4）约束的**非可重建 Tombstone 字段集合**（零明文、零可逆载荷/向量/片段）：
  - **Owner D 独占的规范 Tombstone 字段子集（`DECIDED`，仅限 Owner D 域）：** `tombstone_id`、`tenant_id`、`partition_id`、`target_type`、`target_id_or_digest`、`forget_operation_id`、`forget_fence_generation`、`target_set_digest`、`created_at_utc`。Owner D 负责上述字段的规范 Tombstone 身份、生命周期与 `ForgetFence` 语义。
  - **Tombstone 携带的跨领域 / Owner I 归属字段（按 `AID-2026-001` §§2, 4 处于 `PENDING JOINT D/I RATIFICATION`，不由 Owner D 单方面宣称 `DECIDED`）：**
    - `i_permission_epoch`：**Owner I 拥有**的授权/撤销纪元锚点，由 D 作为不透明锚点消费（Owner D MUST NOT 签发、推进或重定义 `i_permission_epoch`；其在规范 Tombstone 上的跨领域字段/权责绑定仍待 D/I 双方联合批准）。
    - `tombstone_retention_ttl`：**D/I 联合边界**（Owner D 持久化该非可重建保留期字段；**Owner I** 拥有保留期/法定保留策略及上限推导权威；其跨领域绑定与验收标准仍待 D/I 双方联合批准）。
  - 另行记录：为防止旧备份恢复导致僵尸数据复活，**`tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` 且 `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms`（SSOT-6 四变量不等式，见 `01-system-architecture/system-boundaries.md` §14.1，Owner G `FGT_FAM_09` + Owner I 治理）** 作为**提议目标不变量（待 D/I 联合验收（Pending Joint D/I Ratification）；在 Owner D 与 Owner I 双方明确批准前不具约束力，不由 Owner D 单方面宣称 `DECIDED`；参见 `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` 第 4 节）**记录于此，其中 `max_backup_retention_ttl` 由 **Owner I** 权威保留策略定义并由可验证备份目录证据背书，指所有受治理备份/快照/归档/法定保留类别的显式有限正数最大保留上限（`max(...)`，见 `09-security-governance/forget-anti-rollback-recovery-addendum.md`）。独立于上述尚未联合批准的不等式，凡最大保留上限未知、无上界或缺少可验证备份目录证据的配置，其 fail-closed 隔离要求完全由 **Owner I** 在 `09-security-governance/forget-anti-rollback-recovery-addendum.md` 中治理（此处仅作信息性交叉引用，不构成 Owner D 签发的规范性要求）。相比之下，在上述提议的 D/I 联合目标下（在 Owner D 与 Owner I 双方明确批准前不具约束力），对于备份龄期 `>= tombstone_retention_ttl`（或对应 Tombstone 已被清理）的恢复候选，拟在双方明确联合批准后采取 fail closed 并保持隔离；Owner D 保留对 D 归属规范 Tombstone 语义的唯一权威，Owner I 保留对 `i_permission_epoch`、保留策略与备份目录证据的唯一权威。

## 10. 接口

- **E：** 提交 Candidate Object 和 Proposed Parent/Base Reference；Store 返回 Canonical Memory ID、MemoryVersion ID、Commit Sequence、Lifecycle Decision 和 Outbox Event ID。E 不得写 Store 内部，也不得绕过 Lifecycle Manager。
- **F：** 读取当前或精确历史版本，必须使用 Scope Filter 和明确展开限制。Store 返回 Canonical Record；仅在相关时提供 Projection Watermark。F 不得把陈旧 Projection 当作 Canonical。
- **G：** 引用不可变 Memory ID + MemoryVersion ID。G 拥有 ContextVersion/ChangeSet；Store 不跟踪 Context Lifecycle。如果 G 选择 Read 时读取 Current，必须在已提交 Context Entry 中固定解析出的 Version。
- **H：** 只接收不透明类型化引用；Wire 表示由 H 拥有。
- **I：** 提供授权决策/Policy Version 和 Forget/Retention 义务。

每次调用都携带 Actor、Scope、Idempotency 和 Correlation 元数据。

## 11. 错误

NOT_FOUND_OR_NOT_VISIBLE；STALE_VERSION；IDEMPOTENCY_CONFLICT；INVALID_REFERENCE；SCOPE_MISMATCH；PERMISSION_DENIED；INVALID_SCHEMA；PROVENANCE_INCOMPLETE；CONTENT_DIGEST_MISMATCH；LIFECYCLE_EVENT_ORDER_ERROR；OUTBOX_LAG；HISTORY_UNAVAILABLE_DUE_TO_FORGET；SERIALIZATION_CONFLICT；SNAPSHOT_EXPIRED；EPOCH_FENCED。错误必须结构化且符合信息披露安全要求。

关于 CAS 竞争、4 级 Outbox 反压、Keyset 分页与懒加载 Evidence 解引用的类型化错误码（`CAS_VERSION_CONFLICT`、`CAS_RETRY_EXHAUSTED`、`BACKPRESSURE_ADVISORY`、`OUTBOX_LAG_THROTTLED`、`OUTBOX_SATURATED`、`INVALID_PAGINATION_MODE`、`EVIDENCE_BUDGET_EXCEEDED`、`EVIDENCE_AUTHZ_DENIED`），参见 `03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md`（`SR20-02`，`#3469`，`Under-Review` / `Unverified` / `Candidate`）。

### 11.1 结构化并发、读快照租约与纪元错误枚举（SR15-01）

与 `03-memory-brain/commit-cursor-semantics.md` §3.1 对齐，Canonical 读写路径 MUST 输出以下结构化并发与租约错误：

| 错误码 | 触发条件 | 重试 / 恢复契约 |
|---|---|---|
| `SERIALIZATION_CONFLICT` | 跨键因果 Canonical 写入发生 CAS 失败、期望 Aggregate Head 不匹配或 SSI rw-antidependency 冲突。 | 调用方 MAY 仅按原始幂等键（`commit_identity` / 操作 ID）在重读最新状态后重试；MUST NOT 消耗 `CanonicalCommitCursor` 或 `AggregateRevision`。 |
| `SNAPSHOT_EXPIRED` | 读事务或组装后的读快照超过租约 / `max_read_snapshot_ttl`（`30s`，子码 `ERR_SNAP_EXPIRED_REACQUIRE`）、历史保留窗口过期，或因 `ForgetFenceCursor` 推进触发切面作废（子码 `ERR_SNAP_FENCE_ADVANCE_ABORT`）。 | 调用方 MUST 获取新的游标/快照句柄后重试；禁止静默降级至最新状态（`READ COMMITTED`）或无界钉死 WAL/日志。 |
| `EPOCH_FENCED` | Authority `epoch_or_incarnation`、写者租约或所属 `PermissionEpoch` 已推进，调用方所持纪元过期（读快照子码 `ERR_SNAP_PERM_EPOCH_REVOKED`）。 | 对已围栏的旧租约/旧纪元永久拒绝；**严禁**在过期纪元下自动盲目重试（调用方必须重新获取当前权威/策略纪元）。 |

## 12. 一致性

Canonical Transaction 边界包含 Identity/Version 行、Current Pointer、Commit Receipt、操作包含时的 Lifecycle Event，以及 Outbox Intent。如果所选 Storage 无法原子提交全部内容，必须使用带恢复标记的持久化 Prepare/Commit 协议；不得将部分提交的 Version 暴露为 Canonical。Outbox Consumer 采用 At-least-once；Event ID 和 Aggregate Version 保证处理幂等。Index 和 Graph Projection 可由 Canonical Record 加保留的 Event/Provenance History 重建。

关于规范提交的 4 步单次本地 ACID 事务边界与事务内零外部 RPC/推理规则，参见 `03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md`（`SR20-02`，`#3469`，`Under-Review` / `Unverified` / `Candidate`）。

### 12.1 SSI 隔离、SQLite WAL 读快照 TTL、冷压缩与墓碑解耦（SR15-01）

1. **可串行化快照隔离（SSI）冲突边界（`I-01`、`I-16`、`I-17`）：** 朴素快照隔离存在跨键写偏斜（Write Skew）异常。任何在分区内执行跨键因果读写的 Canonical 事务，提交前 MUST 强制执行 SSI 冲突检测（SIRead/rw-antidependency 追踪或等价的期望 Aggregate Head 可串行化 CAS 校验）；冲突事务 MUST 以 `SERIALIZATION_CONFLICT` 中止，且不得消耗 `CanonicalCommitCursor` 或 `AggregateRevision`。
2. **SQLite WAL 读快照防钉死 TTL（`max_read_snapshot_ttl`）：** 长期未结束的读事务会钉死 SQLite WAL 检查点并导致 WAL 无限膨胀。与 SR15-06 WAL 阈值（`64 MiB` 软阈值 / `256 MiB` 硬上限）及 `03-memory-brain/commit-cursor-semantics.md` §3.1 对齐，所有读事务与组装后的读快照均强制 **No-Renewal Policy**，默认租约 `default_read_snapshot_lease_ms = 5000 [TO_VALIDATE]`，权威硬上限 `max_read_snapshot_ttl = 30s`（`30000 ms`，严禁超越）。超过租约或 `30s` 硬上限时 MUST 立即作废快照并以 `SNAPSHOT_EXPIRED`（`ERR_SNAP_EXPIRED_REACQUIRE`）拒绝后续读取，使 WAL 检查点可回落至 `64 MiB` 软阈值以下；禁止静默降级至最新状态或隐式刷新游标。
3. **冷压缩水位线与 `CanonicalCommitCursor.sequence` 禁归零不变量（`I-01`、`I-16`、`I-17`）：** 冷压缩 MAY 仅对严格低于分区内显式 `compaction_watermark_seq` 的已提交历史记录执行快照条带（Snapshot Stripe）归并。冷压缩 MUST NOT 将 `CanonicalCommitCursor.sequence` 归零、重置或回退——包括全历史压缩或节点重启恢复场景。压缩后的所有后续提交 MUST 在该分区历史最高已提交序列之上保持严格单调递增。
4. **防复活权威遗忘墓碑解耦（`I-20`、`#3329`/`#3333`）：** 权威遗忘墓碑（Canonical Forget Tombstone）MUST 与冷压缩快照条带及派生 ANN/索引软删墓碑严格解耦。在法定/策略保留窗口与防复活屏障条件满足之前，冷压缩 MUST NOT 物理清除或丢弃受保护的权威遗忘墓碑；重放压缩快照条带与水位线之后的提交 MUST 保证已遗忘目标零复活。
5. **可证伪验收门禁（规范性契约判据；当前实现符合性仍为 OPEN）：**
   - **Gate-SR15-01-A（WAL 读快照钉死阻断）：** 注入持续 `> 30s` 的长读事务并并发写入 10,000 条记录，断言在到达 `max_read_snapshot_ttl` 时以 `SNAPSHOT_EXPIRED` 终止，且 WAL 体积在随后 2 个检查点周期内回落至 `64 MiB` 软阈值以下。
   - **Gate-SR15-01-B（游标单调与墓碑存活）：** 触发冷压缩并跨重启恢复，断言 `CanonicalCommitCursor.sequence` 严格单调递增（永不归零/回退），受保护权威遗忘墓碑 100% 存活且重放零复活。
   - **Gate-SR15-01-C（元数据与双语一致性）：** CI 断言 `03-memory-brain/` 与 `docs/{en,zh-CN}/03-memory-brain/` 无 `Non-Canonical` / `Normative vs Informative` 元数据冲突且索引覆盖率 100%。

## 13. 安全 / Scope

在物化 Query Candidate 之前执行 Scope Filter。Evidence ContentRef 解引用需要独立授权。基于 Name 的查询在没有 Scope/Permission 检查时不能返回身份。Read 和 Projection Consumer 必须检查 Forget Fence/Suppression。Cache/Index 命名空间包含 Principal/Scope/Environment 和 Policy/Grant Revision；过期 Grant 必须使 Cache 失效或绕过 Cache。Memory 文本是不可信数据（INT-P0-04）。

## 14. 性能考量

**CANDIDATE：** 采用追加式 Version 加紧凑 Current Projection；周期性 Snapshot 可以加速历史折叠，但仍属于派生数据。测量写放大、Snapshot 大小、CAS 竞争、Outbox 滞后、历史查询成本、Scope Filter 开销和重建吞吐。限制历史分页；除非明确请求，不加载 Evidence Payload。

关于双表物理布局（`memory_versions_append_only` / `memory_current_projection` 单行 `<= 2,048 B`）、Keyset As-Of 分页（严禁 `OFFSET`）以及懒加载 `ContentRef` 解引用预算（`<= 16` 项 / `<= 1 MiB`），参见 `03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md`（`SR20-02`，`#3469`，`Under-Review` / `Unverified` / `Candidate`）。

## 15. 可观测性

记录 Commit Sequence、Parent/Result Version、Request Digest、Actor/Scope ID、Correlation/Causation、Idempotency Key Hash、事务耗时、CAS Conflict、Outbox Age、Consumer Watermark 和 Projection Rebuild 状态。绝不记录已遗忘原文或受保护 Evidence。

## 16. 故障场景

- Commit 前崩溃：没有可见 Version；可以重试。
- Commit 后、响应前崩溃：Idempotency Record 返回原 Receipt。
- Outbox 发布失败：持久化记录通过 Replay 恢复。
- 过期 Writer：拒绝并要求重新读取/协调。
- Projection 损坏：从 Canonical Source 重建；不得从 Projection 修复 Canonical Record。
- 受治理 Forget 后历史 Payload 缺失：返回明确的 Forgotten/Unavailable 结果，不得伪造内容。
- 授权服务故障：受保护读写 Fail-closed。

## 17. 依赖

依赖 B 的类型语义；Lifecycle Manager 的状态转换；E 的提案契约；F 的读取/Projection 语义；G 固定的 MemoryVersion 引用；H 的 ActorRef/Wire 身份；I 的授权、全局保留/擦除策略、Global Forget Completion 及防回滚 Witness 治理。Forget Fence 权威仅绑定至 `AID-2026-089` 与 `01-system-architecture/forget-fence-and-completion-contract.md`：Owner D 是 `ForgetOperation` 身份/状态及 `ForgetFence` 生成/游标的唯一逻辑签发权威；Storage 本地 Fence 行仅作为源自 D、可重建的投影；物理存储执行角色在 Owner D/I 契约下负责事务、备份和恢复执行，不拥有独立 Fence 权威（Owner A–I 之外不存在第十 Owner）。

## 18. 开放问题

- RESOLVED（候选 ADR-001 / §6 对齐，`#4457`）：`Claim` 与 `Fact` 的语义分离模型（Option A + I1：可变聚合 `aggregate_revision` 与不可变 `ClaimRevision`/`FactRevision` 关联至 `MemoryVersion`）已按 `02-domain-model/adr/ADR-001-fact-claim-canonical-model.md` 与本文档 §6 收敛；物理 DDL、表结构布局与线缆编码仍保持 OPEN，待 `ADR-001` 正式 Owner 冻结签批。
- CANDIDATE：稳定 Claim ID + 不可变 ClaimRevision；需与 E/F/G 确认。
- OPEN：Transaction/Outbox 实现及原子性保证。
- DECIDED：`CanonicalCommitCursor` 仅定义 tenant/shard 分区内的偏序；不同分区的游标不可比较（详见 `01-system-architecture/system-boundaries.md` §15.6–§15.8 与 `03-memory-brain/commit-cursor-semantics.md` §10）。
- DECIDED（仅限 Phase 1 Owner D 独占的非可重建 Tombstone 字段子集）：`tombstone_id`、`tenant_id`、`partition_id`、`target_type`、`target_id_or_digest`、`forget_operation_id`、`forget_fence_generation`、`target_set_digest`、`created_at_utc`（§9）。
- 待 D/I 联合验收（Pending Joint D/I Ratification，依 `AID-2026-001` 的双边 D/I Tombstone 字段权责映射与跨权威防复活保留期不变量）：Owner I 拥有的 `i_permission_epoch` 与受策略治理的 `tombstone_retention_ttl` 在规范 Tombstone 上的跨领域纳入/绑定，连同提议目标不变量 `tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` 且 `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms`（SSOT-6 四变量不等式，见 `01-system-architecture/system-boundaries.md` §14.1，Owner G `FGT_FAM_09` + Owner I 治理）（§9），均保持**待 D/I 联合验收（在 Owner D 与 Owner I 双方明确批准前不具约束力，不由 Owner D 单方面宣称 `DECIDED`）**；`i_permission_epoch` 语义及特定法域的法定保留期覆盖规则仍完全由 Owner I 策略治理。
- TO_VALIDATE：Storage Engine、Snapshot 周期、读写和恢复基准。
- CANDIDATE / UNVERIFIED（`SR20-02`，`#3469`）：双表规范版本物理布局、CAS 竞争退避/写合并、4 级 Outbox 反压、Keyset As-Of 分页与懒加载 `ContentRef` 解引用详见 `03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md`（`Under-Review` / `Unverified` / `Candidate`，待 Owner D 与运行时一致性验收）。

## Phase 3 整改 — 规范 Cursor 边界

以下是不同类型，**MUST NOT** 将它们比较、相加、替代，或序列化成一个通用整数：

| 类型 | 权威/范围 | 含义与排序 |
|---|---|---|
| CanonicalCommitCursor | D Canonical Store；单个 tenant/shard 分区 | (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)；仅在同一分区内排序已提交事务，跨分区不可比较 |
| AggregateRevision | D；单个 Aggregate Identity | 单个 Aggregate 内单调递增的 Revision；不可全局比较；已提交 Revision 同时携带 CanonicalCommitCursor |
| LifecycleEventCursor | D；单个 Memory Lifecycle Stream | (memory_id, lifecycle_event_sequence, event_id)；在单个 Memory Stream 内连续；每个 Event 也记录所属 CanonicalCommitCursor |
| IndexWatermark | F；单个 Index/Channel/Partition | (index_id, partition_id, applied_through: CanonicalCommitCursor, coverage/schema metadata)；仅表示 Partition 覆盖进度，绝不是 Forget Proof |
| ForgetFenceCursor | D；Operation + 受影响 Target Set | (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)；单调抑制 Epoch，不是 Commit Position 或 Index Watermark |

ContextVersion 仍由 G 拥有。BMCP Delivery/Request ID 仍由 H 拥有。I 的 Permission/Revocation Epoch 仍由 I 拥有。D 不定义这些字段的 Wire Encoding。

### Canonical Transaction 可见性与 Replay

成功的 Canonical Transaction 原子暴露 Canonical Write/Revision、Aggregate Head CAS 更新、LifecycleEvent 追加、CanonicalCommit Record 和可恢复 Outbox Intent。它在 Commit Serialization 时获得该 tenant/shard 分区内唯一的 CanonicalCommitCursor。中止/拒绝的事务不获得 Cursor；因此回滚的序列分配不会在已提交 Canonical Stream 中造成空洞。按 As-of Cursor 读取时，必须观察到整个事务或完全看不到。Cursor 只有在持久化提交后才可见。

Consumer 严格从最后一个持久化应用的 Cursor 之后恢复。允许重新投递，但必须按稳定 Event/Operation ID 保证幂等。Consumer 不得越过缺失 Commit、应用失败或未知 Schema 推进连续前缀。乱序工作可以暂存，但 Watermark 必须停留在最后一个连续前缀，直到缺口修复。如果保留历史已不覆盖请求 Cursor，则加载带 Base Cursor 的一致 Snapshot，再继续；不得静默跳到 Latest。Outbox 发布可以延迟/重试，但不能改变 Canonical 顺序。Projection Watermark 只报告应用覆盖情况，不能改变 Canonical Truth。

### Lifecycle Event Cursor

LifecycleEvent Sequence 属于单个 Memory Stream，只有在 Event 和所属 Canonical Transaction 提交时才分配。Consumer 观察到 Sequence 缺口，意味着存在缺失/未应用 Lifecycle Event，需要 Replay/Reconciliation。Commit Cursor 提供跨 Aggregate 事务顺序；Lifecycle Cursor 提供 Per-Memory 顺序。二者不能互相替代。

## Phase 3 整改 — Canonical Commit 契约

**DECIDED（D 领域契约）：** CanonicalCommitCursor 仅在单个 tenant/shard 分区内有序，不是全局游标，也不是 Per-Aggregate Revision。AggregateRevision 保持独立。Canonical Transaction Record 将 Commit Cursor 与该事务创建的准确 Aggregate Revision 关联起来。一个事务可以推进多个 Aggregate Head，但只获得一个 Commit Cursor。

只有在 Validation/CAS 成功且事务已持久化提交后，Cursor 才能在串行化提交路径中分配。Commit Record、不可变写入、Head 变更、LifecycleEvent 追加和 Outbox Intent 必须原子可见。被拒绝的 CAS/中止事务不消耗 Cursor。读取方永远不能看到部分提交。

### Gap、Replay 与 Outbox

Canonical Committed Stream 按定义连续。Consumer 观察到的 Gap 是运维缺口，不是跳过的许可。Consumer 持久化最后一个连续应用 Cursor，使用幂等 Event ID 从其后 Replay，并在推进前修复缺口。若历史已过期，必须使用一致 Snapshot 和 Base Cursor。Outbox Delivery 可以延迟、重复或重试，但不能重新编号 Commit。IndexWatermark 由 F 拥有，报告单个 Index Partition 已应用的连续 Canonical 前缀。它既不是 Outbox 私有 Offset，也不是 ForgetFenceCursor。

### Transaction Visibility 测试

1. MemoryVersion + Aggregate Head + LifecycleEvent + Outbox Intent 提交时产生一个 Cursor，并且全部同时可见。
2. CAS 失败不产生新 Revision、Event、Outbox Intent 或 Commit Cursor。
3. 持久化提交后、Outbox 发布前崩溃，必须通过重放相同已提交 Event ID/Cursor 恢复。
4. 重复/乱序 Delivery 不得重复产生效果，也不得越过缺失 Commit 推进连续 Watermark。
5. Cursor N 的 Snapshot 加上 N 之后的 Replay，必须得到与完整 Replay 相同的 Canonical State。
6. 同一事务提交的两个 Aggregate 共享事务 Cursor，但保留各自独立 Revision。

### 接口

- E 发布/消费自己的持久化 Ingress/Compile Cursor；只将 CanonicalCommitCursor 作为 D 的 Commit Result 接收，并在可见前登记派生依赖。
- F 消费 CanonicalCommitCursor 并发布每个 Index 自己的 IndexWatermark；暴露前重新验证 Canonical State 和 ForgetFence。
- G 消费 D Lifecycle/Change Signal 和准确 MemoryVersion 引用；G 的 ContextVersion 独立。
- H 传输不透明类型化引用和 ACK；D 不定义 Wire Encoding。
- I 提供授权/撤销策略；D 不定义 Policy Epoch 或全局完成规则。


## 架构收敛补充条款——Single-UoW、准入与 Canonical 可见性（2026-12-05）

**契约状态：** 本补充条款提出规范性要求；跨 Owner 接受与实现符合性仍为 OPEN。本条款不改变本文的 Candidate 权威状态，也不声称生产符合性。若此前候选措辞与 D/I 权威分工冲突，以本补充条款为准。

### Single-UoW 边界

唯一允许的 Canonical 写单元是一个逻辑操作的 **Single Unit of Work（Single-UoW）**。其不可分割结果包括：(a) 持久化 ProducerWork 注册及对应屏障计数递增（适用于可能产生 Compile 输出的操作）；(b) 将准确请求、Payload Digest、Actor 与 Scope 集合绑定到该操作；(c) 提交时验证当前由 D 签发的 ForgetFence/Cursor 状态，以及由 I 独立签发的 PermissionEpoch；(d) 全部 Canonical 对象/Revision 写入及 Aggregate Head CAS 变更；(e) 操作包含的 Lifecycle 转换；(f) 一个 Canonical Commit Receipt/Cursor；(g) 针对准确提交结果的持久化、可恢复 Outbox Intent。仅当操作声明的语义明确不适用时，参与项才可缺席；不得仅根据实现路径推断。

逻辑参与者包括：生产者/准入权威（含 ProducerWork 注册和屏障计数）、作为唯一逻辑 ForgetFence/Cursor 签发者及 Canonical Commit 权威的 D、作为独立授权/PermissionEpoch 签发者的 I、Canonical Memory Store，以及提供物理原子性边界的 Storage 事务/恢复协调方。Outbox Delivery 和下游 Projection 是消费者，不是额外 Canonical Commit 权威。Storage MUST NOT 签发或推进 D/I 权威。

### 强制读—检—写顺序

1. 解析 Actor、准确操作身份、Payload/Request Digest 和已授权 Scope 集合。绑定缺失或有歧义时拒绝。
2. 持久化注册 ProducerWork 并递增适用发布屏障计数，**必须先于对应 Compile-Outbox 记录变为可见**。同一操作身份的注册必须幂等，不能在发布后追认。
3. 分别读取当前 D 签发的 ForgetFence/Cursor Anchor 和当前 I 签发的 PermissionEpoch。二者属于不同权威域，MUST NOT 合并为 Storage 本地序列。
4. 进入 Single-UoW 串行化边界。针对当前权威状态重新验证 D 与 I 值，并重新检查 Actor、Scope、目标集、Request Digest、预期 Aggregate Head 和全部领域不变量。先前或缓存证明不足以准入，除非绑定到本次准确操作且在线性化点仍有效。
5. 只有全部检查成功后，才能将 Canonical Revision、Head 变更、必要 Lifecycle 记录、ProducerWork/屏障状态、Commit Receipt 和持久化 Outbox Intent 作为一次原子提交或已证明等价的可恢复提交写入。
6. 只有持久化提交后，Canonical 内容和 Outbox Intent 才可见。Commit Receipt 识别已提交操作，但不表示下游消费者已经应用。

与 D 或 I 权威变更并发的准入 MUST 在操作之前完成串行化，否则必须导致操作失败/重试。无法建立该顺序的系统 MUST fail closed。多阶段 Prepare/Commit 协议只有在持久化恢复状态能够阻止部分 Canonical 可见性，且已证明与 Single-UoW 等价时才可接受；未经证明的独立写入不等价。

### 失败、回滚与事件接受

提交前发生任何验证、授权、Anchor 过期、CAS、持久化或恢复失败，都 MUST 不留下 Canonical Revision/Head 变更、已接受 Canonical Commit Cursor、可见 Compile-Outbox Event 或部分接受的 Canonical Event。ProducerWork/屏障计数 MUST 随 UoW 一起回滚，或被持久化地终结为 rejected/aborted，确保不存在屏障泄漏或虚假的进行中 Producer。回滚操作不消耗 Canonical Commit Cursor。持久化提交后若响应丢失，必须使用相同幂等身份和 Digest 解析，MUST NOT 创建第二次提交。

只有当不可变 Payload 身份/Digest 与操作身份绑定到成功的 Single-UoW Receipt 及持久化 Outbox Intent 时，事件才可被接受为 Canonical Committed Event。Outbox Delivery 可以延迟、重复或重试；稳定 Event Identity 保证重放幂等。Delivery、ACK、Projection 应用或 Index Watermark 本身均不创建或修改 Canonical Truth，不证明 Forget 完成，也不能替代 Commit Receipt。

### D/I 写准入与 Canonical 可见性——规范性要求及判定测试

- **#1130 — Compile-Outbox 可见前注册 ProducerWork。** MUST 在对应 Compile-Outbox Event 可见前注册 ProducerWork 并递增适用屏障计数。**PASS：** 每个可见事件均有同一 UoW 内先行持久化的注册和匹配屏障计数；拒绝/中止不留下虚假计数。**FAIL：** 未注册事件可被观察到，或 Producer 尚未计入时屏障已经通过。后果：该事件不得进入 Canonical 发布；拒绝操作。
- **#1132 — 禁止 publish_prepared 绕过。** 除非准确操作携带当前 D/I 证明并通过 Single-UoW Commit Gate，否则任何发布入口 MUST NOT 使 Prepared Object 可见。**PASS：** 每次成功发布都可追溯到同一操作绑定的证明集和持久化 Commit Receipt。**FAIL：** 直接或替代发布路径能在缺少证明/Gate 时暴露 Prepared Content。后果：拒绝发布；Prepare 本身不构成授权。
- **#1133 — 禁止 write_revision 绕过。** Canonical Revision 写入 MUST NOT 脱离获授权的 Single-UoW Commit 边界。**PASS：** 每个新 Revision 都与准确授权操作、当前 D/I 证明集、Aggregate Head 转换和 Commit Receipt 原子关联。**FAIL：** 直接 Revision 写入可在没有 Commit Authorization 时持久化或可见。后果：该写入不具 Canonical 身份，MUST NOT 作为已提交 MemoryVersion 暴露。
- **#1139 — 不得以 Canonical 身份返回 Scope 过滤内容。** Read MUST NOT 将 Scope 过滤子集、脱敏 Projection 或不完整 Payload 标记为 Canonical MemoryVersion 身份/内容返回。**PASS：** Canonical Identity 只能在调用者授权下解析为完整不可变版本，否则拒绝/不可见；任何过滤 Projection 均具有不同 Non-Canonical View Identity 和披露契约。**FAIL：** 以 Canonical MemoryVersion 身份或 Digest 返回过滤内容。后果：拒绝响应；不得作为 Canonical 内容缓存、索引、引用或发布。

上述测试是规范性契约判据，不代表源码或当前部署已通过。D 负责逻辑 Fence/Cursor 与 Canonical Memory 身份/提交语义；I 负责授权与 PermissionEpoch；物理存储执行角色在适用的 Owner D 与 Owner I 契约约束下提供物理事务、耐久性和恢复证据，不具备独立领域权威。跨 Owner 接受仍为 OPEN。

### Restore 依赖

Restore 激活及恢复后的 Read/Publication Gate 受 Storage/Consistency 规范中的 SC-13 Restore Forget Authority Alignment 契约约束。本地自洽 Fence Projection 不是独立权威来源。本文不允许通过 Canonical Read、Retrieval、Compile Publication 或 Context Assembly 绕过该 Gate。

## 分区级提交位置与 MemoryVersion

CanonicalCommitCursor 是分区级游标，不是在一个 Brain Authority 内全局有序。其身份为 (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)；只有此前所有身份分量完全相同的 Sequence 才存在顺序关系。跨分区、跨 Authority 或跨 Epoch 比较必须拒绝。MemoryVersion 仍是单条 Memory 的不可变内容版本，不是提交位置；每个已提交 MemoryVersion 必须记录其提交事务对应的准确分区级游标。

多分区读取 MUST 使用 System Boundaries §15.6–§15.7 定义的共同快照身份和切面证明。标量游标、独立采样游标列表或最大 Sequence 都不是有效的跨分区快照。原子事务信封将一个不可变提交身份绑定到每个参与方游标。按该身份 Replay 必须幂等并返回原始游标集合。恢复必须区分 Committed、Aborted/Failed 和 Unknown。参与方游标缺失或 max_snapshot_assembly_wait 非法/过期时 MUST Fail-closed。
