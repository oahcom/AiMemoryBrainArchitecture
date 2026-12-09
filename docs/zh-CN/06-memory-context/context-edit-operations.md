---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3200 (COG-20261209-04)"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "与 06-memory-context/context-edit-operations.md 对齐的中文镜像（Issue #3200）；实现未验证。"
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "06-memory-context/context-edit-operations.md"
    en: "docs/en/06-memory-context/context-edit-operations.md"
    zh-CN: null
---

<!-- source-revision: 801623f5e24abe5ceb76a5befa73aa0d1f53d65d -->
<!-- bilingual-pair: ../../en/06-memory-context/context-edit-operations.md -->

# 上下文编辑操作

**状态：** DECIDED 语义规则；CANDIDATE 操作编码  
**负责人：** Session G

## 1. 通用契约

每个操作归属于唯一一个 Context 与唯一一个 Base Version，携带 `operation_id`、`operation_type`、相关时的 `target_entry_id`、类型化载荷、前置条件、执行者、原因、时间戳、策略纪元与幂等身份。Change Set 内操作顺序确定且有意义。所有操作均在暂存工作副本上校验；不得提交部分目标版本。

前置条件：Context 允许变更；调用方与精确 Scope 已经认证/授权；Base Version 等于当前头版本；全部规范引用仍符合资格且获授权；无 Forget/撤销墓碑阻断；预算与密级约束通过。

成功的非空操作 Change Set 恰好创建一个不可变 Context Version。空操作可去重且不递增版本号（CANDIDATE）。默认情况下任何操作均不修改规范记忆。

## 2. 操作集

### Add
- **目的/输入：** 新增引用精确 Memory ID/版本、渲染/投影引用、层级/优先级、激活原因、源/证据引用与有效期的 Context Entry。
- **前置条件：** 条目不存在或提供稳定 ID；精确规范版本可读且获授权；无重复成员冲突。
- **输出/版本：** 新条目；非空提交产生一个新 Context Version。
- **幂等性：** 相同操作 ID + 规范化载荷返回先前结果；相同键/不同载荷返回 `IDEMPOTENCY_KEY_REUSE`。默认成员去重键为 `(context, memory, version, rendering profile)`。
- **失败/审计：** 拒绝整个集合；审计执行者、规范引用/版本、原因、授权纪元与结果。
- **规范影响：** 无。

### Update
- **目的/输入：** 修改 Context 元数据或渲染配置；包含 `entry_id`、`expected_entry_revision` 与补丁。
- **前置条件：** 条目处于 active/deferred 且修订号匹配；新渲染仍获授权并绑定同一或显式变更的规范版本。
- **输出/版本：** 外层 Context Version 中的新条目修订。
- **幂等性：** 相同操作 ID/补丁为空操作。
- **失败/审计：** 过期条目修订冲突；非法补丁拒绝整个集合；审计变更字段及前后哈希。
- **规范影响：** 无。

### Remove
- **目的/输入：** 按 `entry_id`、原因及可选预期修订号移除成员关系。
- **前置条件：** 条目存在于暂存视图；Context 变更获授权。
- **输出/版本：** 成员关系墓碑；历史版本仍受保留策略约束。
- **幂等性：** 重复相同移除为空操作；否则不存在条目返回未找到。
- **失败/审计：** 过期修订冲突；审计条目、原因、执行者与先前版本。
- **规范影响：** 无；不等于 Forget。

### Replace
- **目的/输入：** 原子地以新规范引用/版本及元数据替换旧条目；可选继承位置。
- **前置条件：** 旧条目活跃；替换项合格且获授权；未决冲突策略允许；预算有效。
- **输出/版本：** 同一版本中旧条目被移除/取代、新条目生效。
- **幂等性：** 相同新旧引用与操作 ID 返回先前结果。
- **失败/审计：** 全有或全无；审计新旧引用、原因与哈希。
- **规范影响：** 无。

### Reorder
- **目的/输入：** 有序条目 ID 列表或稳定相对顺序约束。
- **前置条件：** 全部 ID 属于当前 Context；无重复；省略项显式声明。
- **输出/版本：** 确定性位置分配。
- **幂等性：** 相同顺序为空操作。
- **失败/审计：** 拒绝跨 Context/未知 ID；审计前后顺序与理由。
- **规范影响：** 无。

### Expire
- **目的/输入：** 条目 ID、`expires_at` 或类型化过期谓词、原因。
- **前置条件：** 过期语义与时钟不确定性显式；策略允许变更。
- **输出/版本：** 生效时刻条目变为不合格；当期望成员集合变化时物化 Change Set/版本。
- **幂等性：** 相同过期条件为空操作。
- **失败/审计：** 未知条件被拒绝或按策略保守视为不合格；审计规则与评估时间。
- **规范影响：** 无。

### Compact
- **目的/输入：** 选中条目、目标预算、压缩配置、保留的源引用及声明的省略/损失。
- **前置条件：** 全部输入获授权；溯源/证据引用保留；风险关键字段校验通过；无 Forget 阻断。
- **输出/版本：** 带源成员关系与展开引用的压缩投影/分组；属 Context 工件而非规范记忆。
- **幂等性：** 按源条目/版本集合 + 配置 + 算法/模型版本做键。
- **失败/审计：** 若臆造事实、抹除不确定性/冲突、丢弃溯源或授权失败则拒绝；审计算法、源/输出哈希、成本与省略项。
- **规范影响：** 无；不等于 Compiler 整合。

### Reconcile
- **目的/输入：** 触发器/水位、受影响引用、当前授权纪元、规范解析与索引完整性。
- **前置条件：** 重新授权 Context 及每个受影响引用；必须依据 D/治理权威状态而非陈旧 F 索引。
- **输出/版本：** 包含失效、更新、替换、合理重排/压缩、未决阻断与覆盖缺口的 Change Set。
- **幂等性：** 相同触发器/水位/状态返回先前运行；新水位创建新运行。
- **失败/审计：** 失败或不完整运行保留墓碑并标记 `Stale`/`ReconcileRequired`/`Blocked`；绝不恢复无效条目；审计触发器、水位、引用、决策与缺口。
- **规范影响：** 无；Reconcile 不能改写事实或裁决真值。

## 3. 原子性与错误类别

Change Set 对期望 Context 状态具备全有或全无原子性。可返回逐操作诊断，但不意味着部分提交。Adapter 默认行为是原子全区域应用或拒绝；部分覆盖绝不静默晋升为 Full Applied。

错误码：`ENTRY_NOT_FOUND`、`ENTRY_REVISION_CONFLICT`、`DUPLICATE_MEMBERSHIP`、`CANONICAL_REF_INVALID`、`CANONICAL_VERSION_STALE`、`OPERATION_PRECONDITION_FAILED`、`CHANGE_SET_ATOMIC_REJECT`、`IDEMPOTENCY_KEY_REUSE`、`FORGET_BLOCKED`、`BUDGET_EXCEEDED`、`COMPACTION_VALIDATION_FAILED`、`ORDER_INVALID`。

- **DECIDED：** 操作不修改规范资产；Change Set 提交原子；Remove != Forget；Compact != 规范整合。
- **CANDIDATE：** 重复 Add 按规范引用/版本/渲染配置去重；空操作集不推进版本。
- **TO_VALIDATE：** 不确定性/冲突/时间限定下的压缩保真度。
- **OPEN：** 规范渲染/证据引用（D/I）、逐条目投递支持与线格式编码（H）。

## 4. Phase 3.5 生产者、栅栏与授权前置条件

对任何读取、派生、物化、保留或重新发布规范记忆内容的操作，通用契约扩展以下按权威类型化的证据：

- 由 I/H 解析的经认证生产者/`ActorRef` 绑定；在 B/I 下解析的类型化 `ScopeRefs`；
- 精确源 `MemoryRef` 与 `MemoryVersionRef`，及完整传递谱系/溯源引用；
- 当前 I `PermissionEpoch` 与操作级授权决策引用；
- 当前 D `ForgetFenceCursor` 及适用目标/谱系决策；
- 派生工作准入时的 D `ProducerClass`/注册表版本、`ProducerWorkItemId`、`RegistrationReceipt` 及尝试/租约引用；
- 每个派生工件可见前的 D `DependencyRegistrationReceipt`；
- 可见性转换的 D 最终发布门禁回执/决策；
- 消费运行时候选时的 F 源完整性及按索引/按分区 `IndexWatermark` 向量；
- 仅当 I 为已注册 G 拥有 Forget 目标提供时使用的 I `TargetId`/`TargetInventorySeal` 引用。

上述游标互不可替代。有效 Base Version 或先前通过的操作不能授权后续派生发布；每次重试与最终可见性/应用边界均重新校验当前权限与 `ForgetFence`。

### 4.1 逐操作生产者/栅栏行为

| 操作 | Phase 3.5 下的规范/派生行为 |
|---|---|
| Add | 固定精确 `MemoryVersion` 与完整源谱系；在进入可见 `ContextVersion` 或投递前注册所得 `ContextEntry`/投影依赖。 |
| Update | 重新校验新渲染/源版本与谱系；注册变更后的派生投影；语义变更的纯元数据更新仍生成新 `ContextVersion`。 |
| Remove | 仅移除成员关系，不修改或 Forget 规范记忆；重放含已移除或受栅栏覆盖条目的旧 Snapshot/Delta 必须被拒绝/取代。 |
| Replace | 校验新旧引用；新谱系须在替换生效前注册；旧引用按 I 保留策略作为历史/审计数据留存，不再属活跃成员。 |
| Reorder | 不改变规范真值，但 ChangeSet/版本仍属 G 拥有的派生记录，受 G 生产者准入与发布控制约束。 |
| Expire | 到期使条目在生效时刻不合格；任何持久化移除/快照/投递均为 G 派生物，须通过当前栅栏/权限发布校验。 |
| Compact | 注册每个源条目、规范版本与传递谱系；保留展开引用与认知/冲突/时间限定；在依赖注册与最终发布门禁成功前保持私有。 |
| Reconcile | 消费 D/I 权威触发器与当前 F 完整性；Forget/撤销先写墓碑；绝不依据陈旧快照或仅 F 结果重建目标；新安全 `ContextVersion` 须通过相同门禁。 |

### 4.2 Forget 优先于暂存或重放编辑

在 G 工件可见性/应用边界前胜出的 `ForgetFence` 或权限撤销会使包含受影响谱系的任何暂存 ChangeSet、`ContextVersion`、Snapshot、Delta 或 Delivery 失效。G 必须拒绝、隔离或从当前安全头重算新 ChangeSet，不得通过静默跳过栅栏检查进行变基、重放历史操作或伪造新工件 ID 逃逸谱系。墓碑持续生效直至 D/I 权威对账确认不再受阻。

栅栏前已提交的 ChangeSet 保留为不可变历史，但其快照/增量/投递在栅栏后不得用于新用途；历史审计保留遵循 I 策略且不得保留可重构已遗忘明文。

### 4.3 零部分可见性

操作级诊断可指出失败前置条件，但仅当完整有序操作集、D 依赖注册与 D 最终发布门禁全部成功时，期望 Context 头才变更。失败或未知跨权威门禁保持目标工件私有且当前头不变。Adapter 部分覆盖是应用结果，而非部分 ChangeSet 提交。

## 5. Phase 3.5 — ChangeSet 并发与重放加固

### 5.1 重复与并发变更处理

1. 仅在认证调用方并解析精确 Context/Scope 后解析幂等命名空间，包含 Principal、Context、操作族与键保留窗口。
2. 执行前规范化完整有序操作列表并计算规范载荷哈希。
3. 已存在键 + 相同哈希返回原始不可变结果（含原始 TargetVersion），不重复执行。
4. 已存在键 + 不同哈希返回 `IDEMPOTENCY_KEY_REUSE` 并产出一致性/安全审计事件。
5. 在提交线性化点验证 BaseVersion 等于权威 Context 头；不匹配返回 `BASE_VERSION_MISMATCH`，调用方须重载并新建 ChangeSet。
6. 针对单一暂存工作副本校验全部操作，将 ChangeSet、不可变 `ContextVersion`、审计与 outbox 作为单一 G 逻辑转换原子提交。
7. 并发写入按 Context 串行化或使用等效 CAS；同一 BaseVersion 仅允许一个写入者提交，失败方重读重规划，禁止隐式合并或预测 `BaseVersion+1`。
8. 已提交 ChangeSet 不可变；Forget/撤销后的重试不会继承先前 ALLOW，每个受保护读、派生、发布与投递边界均重验当前权限与栅栏。

### 5.2 Remove、Forget 与重放区分

Remove 在新 `ContextVersion` 中写入 G 成员墓碑，不创建规范 `ForgetOperation` 也不推进 D 的 `ForgetFence`。试图恢复已移除成员的旧 Snapshot/Delta/ChangeSet 重放会被当前 Context 头拒绝或取代。规范 Forget 事件按精确源谱系与 Scope 独立墓碑化所有匹配 G 条目，即使尚未提交 Remove ChangeSet。

### 5.3 跨权威可见性门禁

G ChangeSet 可在等待 D/Storage 发布证据时完成逻辑校验并私下暂存，但在满足以下全部条件前不得成为公开 Context 头、可发送 Snapshot/Delta 或 Prepared Delivery：
- D 已持久注册每条源/依赖边；
- 在可见性线性化点重新校验当前 D `ForgetFence` 与 I `PermissionEpoch`；
- D 最终发布门禁决策/回执已就绪并绑定至该精确工件/摘要；
- G 自身 Context BaseVersion CAS 成功且无竞争头推进。

任一条件为 Unknown、失败或过期时不得暴露或发送。此为显式跨权威实现门禁，不暗示存在可调用的 D API 或 Storage 事务。

## 6. Compact 保真准入与 Delta 回退联动（Issue #3200）

1. **`Compact` 两阶段 Fail-Closed 准入：** 每个 `Compact` 操作必须（MUST）通过 `06-memory-context/context-budget-and-sufficiency.md` §10.2 定义的两阶段 `CompactionFidelityValidator`（Stage 1 确定性符号校验 `< 5ms` + Stage 2 轻量级 NLI 在 `p_contra >= 0.20` OR `p_entail < 0.85` 或分数缺失/不可用时 fail-closed）。任一失败即以 `COMPACTION_VALIDATION_FAILED` 原子拒绝整个 ChangeSet。
2. **Delta 回退与 `ForgetFence` 立即截断：** 产出 Delta 的任何 `ChangeSet` 必须（MUST）绑定 `(base_version_id, target_version_id, base_snapshot_hash, target_snapshot_hash, replay_watermark, forget_fence_cursor)`，并遵守 `06-memory-context/context-versioning.md` §7.1 的六条件 OR Full-Snapshot 回退谓词 `C_fence | C_integrity | C_schema | C_span(>50) | C_bytes(>=0.70) | C_replay(>50ms)` 与三维保留窗（`100 条`、`24h`、`max(4xSnapshot, 16MiB)`）。`ForgetFence` 立即截断保留 Delta；严禁任何 Delta 跨越 `ForgetFence`。
3. **局部幂等与环境 Fail-Closed：** `commit_change_set` 幂等域严格为 `(principal, context_id, operation_family, caller_key)`（`context-versioning.md` §14.7），且每次操作必须（MUST）满足 `EnvMatchFailClosed`（`caller_env_ref == context.environment_ref`）。
