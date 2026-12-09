---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3091"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Phase 1 物理边界规范；不宣称实现符合性、断电安全、恢复或生产符合性。"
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
    canonical_status: Non-Canonical
    canonical_scope: "Phase 1 SQLite 物理持久化与 EventStore 存储边界"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/phase-1-storage-eventstore-boundary-contract.md"
    en: "docs/en/10-storage-consistency/phase-1-storage-eventstore-boundary-contract.md"
    zh-CN: null
---

- Source: [Canonical specification](../../../10-storage-consistency/phase-1-storage-eventstore-boundary-contract.md)
- Source revision: 849b42f3002ecbb65658cb915d82c8c2fa3bbefa

# Phase 1 存储与 EventStore 物理边界规范

- 规范 ID：STOR-EVENT-BOUNDARY-001
- 版本：1.0
- 关联 Issue：#3091
- 状态：规范性设计，Under-Review，等待正式批准。
- 范围：Phase 1 Local-first 单节点 SQLite 物理持久化，以及 EventStore 托管边界的物理部分。
- 非声明：本文不证明实现符合性、断电安全、介质级擦除、生产就绪或跨主机线性一致性。

## 1. 目的、权威与优先级

本规范为 Phase 1 物理持久化义务建立唯一权威归属，收敛此前散落在领域层和编译器文档中的物理约束。本文定义物理事务、SQLite 适配器、持久化 Outbox、启动回填、崩溃恢复、提交水位交接，以及 Forget/Tombstone 物理投影要求。

必须遵守以下权威分工：

1. 02-domain-model 拥有纯领域含义、身份、不变量和后端无关的领域契约，不拥有 SQLite DDL 或物理事务机制。
2. 04-memory-compiler 拥有 Event ingress 含义、Accepted 语义、处理生命周期、状态迁移、编译意图和业务决策，不拥有 SQLite 物理实现契约。
3. 10-storage-consistency 通过本文统一拥有 Phase 1 SQLite 物理持久化，以及 EventStore 持久性边界的物理实现。
4. Memory Brain / Runtime 编排拥有应用级组合与 Memory Store facade 边界。Facade 不是第二个持久化权威。
5. memory-store crate 仍是 V3 依赖矩阵记录的 L3 Port 组合 facade；本文不重新分配 crate，也不把 SQLite 物理所有权转移给该 crate。

本文只对上述物理事项具有权威。EventStore 逻辑状态机仍由 04 拥有；领域语义仍由 02 拥有。若物理实现细节与领域权威决策冲突，必须以领域权威为准；在契约完成协调前，物理存储必须 fail-closed。

## 2. 术语与不可互换状态

| 术语 | 含义 | 不得解释为 |
|---|---|---|
| Accepted | 04 按其状态机持久化接受不可变 ingress envelope | 已编译、已验证、已索引、已发布或已成为 Canonical |
| Durable | 适用的物理事务已越过其声明的提交边界 | 已交付、已 Applied 或已全局复制 |
| Commit watermark | EventStore append 顺序位置，由成功 append 事务分配 | D CanonicalCommitCursor、F IndexWatermark 或 Runtime DerivedIndexWatermark |
| Outbox intent | 表明存在持久化待处理工作的记录 | 已派发队列消息或已完成工作 |
| Unknown | 尚不能从权威持久化证据确定提交结果 | Commit、Abort、允许使用新身份重试或不存在 |
| Forget projection | 权威 Forget 指令的物理表示 | 新的 Forget authority 或物理介质已擦除的证明 |

Accepted、Durable、Published、Applied、Unknown 必须在 API、日志、指标、receipt 和测试中保持不同。任何缺失 ACK、进程退出、超时、缓存缺项或本地序列都不得用于推断终态。

## 3. Phase 1 物理配置

Phase 1 Local-first 使用单一物理 SQLite 数据库文件 brain.sqlite，并由一个 SqliteUnitOfWork 协调。这是受限的单节点配置，不是分布式事务设计。

对于文件型连接：

- journal mode 必须为 WAL。
- 每个连接的 synchronous 必须为 FULL。
- 每个连接的 foreign_keys 必须为 ON。
- busy_timeout 必须限制为 5 秒。
- 写入准入和所需写集合必须在同一个 SQLite immediate 写事务中执行。
- 事务内不得执行网络调用、远端协调等待或无界外部操作。
- 物理写集合必须完整提交，或不留下任何部分可见效果。

内存 SQLite 仅是测试夹具，不得表示为持久化托管能力，也不得作为文件型配置的证据。

当前配置记录既有 Phase 1 决策，不扩大现有测试证据。同一进程内多个独立 SQLite Connection 对象的竞争测试，不能证明多进程、多主机、内核崩溃、断电、控制器缓存、介质损坏、备份恢复或生产持久性保证。

## 4. 物理适配器与 Storage Trait 边界

Storage Trait 仍是后端无关的 Port。其操作名称、resolved Scope 要求、身份检查、expected-version compare-and-swap 和幂等语义仍属于领域/应用契约。

本文拥有该 Port 的物理适配器必须满足的约束：

1. 在所属契约要求原子性的情况下，物理适配器必须将不可变版本、current-version 指针更新、幂等结果和 Owner 签发的提交序列引用作为一个可恢复写集合持久化。
2. 适配器必须在返回幂等 receipt 或读取受保护状态前授权 resolved Scope。
3. 适配器不得签发 D CanonicalCommitCursor、ForgetFence、PermissionEpoch 或其他 Owner 权威值。
4. 适配器不得将过期投影提升为 canonical state。
5. 相同 request digest 的重复幂等键可以返回原始持久化 receipt；相同键但不同 digest 必须以 IdempotencyConflict 拒绝且零变更。
6. compare-and-swap 失败不得留下部分版本、指针、commit-log、幂等记录、receipt 或 outbox 效果。
7. 物理适配器必须将无法确定的提交结果表达为 Unknown，并使用原始 operation identity 与 digest 进行协调。

适配器不拥有领域身份语义、策略决策、编译器生命周期或 Memory Store facade 的应用编排。

## 5. EventStore 托管：逻辑部分与物理部分

04-memory-compiler/phase-1-event-store-contract.md 仍是 EventStore ingress 生命周期及九种状态/结果的权威。它定义 Received、Dedup Checked、Durably Appended、Receipt Issued、Duplicate Replayed、Idempotency Conflict、Append Failed、Idempotency Window Expired 和 Forgotten Tombstone，以及对应逻辑迁移规则。

本文只拥有这些决策的物理实现。一次成功的新 append 必须在同一物理事务中原子持久化：

- 不可变 event envelope 及其声明的 payload reference 和 digest；
- 已认证的幂等身份与持久化去重记录；
- 初始 Pending 处理状态；
- 确定性 AcceptedReceipt 所需材料；
- 以不可变 event identity 为键的唯一 compile-intent outbox 行；
- append commit watermark 及读取已提交结果所需的物理元数据。

EventStore 不得将部分子集持久化为 Accepted。成功物理提交是 Accepted 的必要条件，但不意味着已编译、已验证、已索引、已发布或已修改 Canonical Memory。

Scope 授权必须先于幂等 replay。权威 Forget Tombstone 优先于重复 replay 和 digest 比较。同一有效幂等身份下不同 digest 必须零变更拒绝。违反 retention floor 必须拒绝，不能静默重新 append。

## 6. Outbox 原子性与启动回填

Compile-intent outbox 是持久化意图账本，不是队列交付确认。

- 新 Accepted event 与其 compile-intent outbox 行必须在同一物理事务提交。
- Outbox 行必须以原始不可变 event identity 为键。
- Append rollback 必须同时不留下可见 Accepted event 和 outbox 行。
- 派发、worker lease、compiler processing 和 compiler 终态仍由各自契约拥有；不得从行存在推断这些状态。

启动初始化必须对缺少所需 compile-intent outbox 行的历史 Accepted event 执行有界、幂等协调。回填必须保留原始 event identity、payload digest、accepted_at 和 receipt identity。不得创建替代 event 或改写原始接受时间。

若既有 outbox 行与 Accepted event identity/digest 冲突、缺少必要源证据，或无法证明回填事务原子性，启动必须对受影响 Store fail-closed。不得猜测、静默跳过、创建第二条 intent，或将不完整 Accepted record 暴露为 ready。

## 7. Commit-watermark 分配与可见性交接

EventStore commit watermark 是 append 顺序坐标，不是 D 签发的 cursor，也不是 F index watermark。

1. 每次成功的新 append 必须在成功物理提交线性化点分配一个严格递增的 watermark。
2. rollback、拒绝、过期、已 Forget 或失败的 append 不得消耗或推进 watermark。
3. Duplicate replay 必须返回原始 watermark，不得再次分配。
4. 事务提交前不得向读者发布 watermark。
5. Gap、重复分配、回退、缺少 commit record，或 event/receipt/outbox 不匹配，必须阻断 freshness-sensitive 可见性并要求协调。
6. 下游消费者必须区分 append 进度和 derived-index 进度。Index watermark 不能证明 EventStore 持久性，EventStore watermark 也不能证明 index 已追赶。

EventStore append 进度到 Runtime/Index 消费者 freshness proof 的映射必须明确且可审计。不得使用 max()、默认值或推断连续前缀来掩盖 gap。

## 8. Forget Fence 与 Tombstone 物理投影

D 仍是逻辑 ForgetFence 和 canonical cursor 的唯一签发者。I 仍是独立授权与 anti-rollback authority。Storage 持久化并验证它们的权威引用、维护物理投影；Storage 不得签发、推进、修复或独立裁定 D/I authority。

物理要求：

- 每条 append 和 replay 路径必须在 Scope 授权后、返回 receipt 或暴露 payload metadata 前检查当前权威 Forget/Tombstone 状态。
- 被覆盖的 event 或幂等身份必须以 Forgotten Tombstone 拒绝；不得复活 event、receipt、outbox、cache、index 或 payload metadata。
- 本地 fence table 仅是投影。本地更大的序列或自洽数据库不能证明 D/I authority 当前有效。
- 启动、恢复和 rebuild 必须先将物理投影与当前 D/I anchors 对账，再启用受影响的读取、写入、发布、索引或交付。
- 缺失、过期、冲突、回滚或不可验证的 authority evidence 必须让受影响操作保持 fenced 并 fail-closed。
- Tombstone retention 必须覆盖适用的 replay 和 backup horizon。仍需防止复活的 marker 不得提前清理。
- 逻辑抑制、索引清理、备份清理和介质级不可恢复是不同结果，不得相互推断。

## 9. 崩溃恢复与 Unknown

恢复必须复用原始 event identity、幂等 identity、request digest 和 operation identity。

| 崩溃切点 | 必需恢复行为 |
|---|---|
| 事务提交前 | 回滚所有写入；无 receipt、outbox intent 或 watermark 推进 |
| 已提交、receipt 尚未到达调用方 | 解析原始幂等身份并返回字节等价的原始 receipt；不得再次 append |
| 启动回填期间 | 幂等重跑或保持 not-ready；不得暴露部分回填 |
| Outbox 派发期间 | 保留持久化 intent，并遵循所属 dispatcher 的幂等交付/重试契约 |
| Watermark readback 期间 | 缺失或不一致证据视为 Unknown/stale；阻断 freshness-sensitive 使用 |
| Forget 投影或 restore 期间 | 在 D/I authority 和投影覆盖范围独立验证前，保持受影响目标 fenced |

在持久化证据解决同一 operation 前，Unknown 必须保持 Unknown。超时、进程死亡、lease 过期、缺少 ACK 或内存缓存缺项不得视为 abort 或 commit。重试不得生成新的 event ID、幂等 key 或 digest。

## 10. Fail-closed 错误与处置矩阵

下表定义物理处置。既有 Owner 定义的错误码仍是权威；本文不创造新的公开 wire code。

| 条件 | 必需处置 | 禁止回退 |
|---|---|---|
| Scope 授权失败 | 在 dedup lookup 或 receipt replay 前拒绝 | 泄露 event/key 是否存在 |
| 相同幂等 key、不同 digest | IdempotencyConflict；零变更 | 替换 payload 或签发新 receipt |
| Key 或 timestamp 低于 retention floor | IdempotencyWindowExpired；不 append | 使用新 timestamp 或 event ID 重发 |
| 权威 Forget Tombstone 覆盖 event/key | ForgottenTombstone；抑制并拒绝 | replay、复活或披露 payload metadata |
| 写入准入超过 5 秒 | AppendFailed / STORAGE_BUSY_RETRYABLE；rollback | 部分提交或推进 watermark |
| 无法 readback 提交结果 | 保留 Unknown；协调原 operation | 从 timeout 或进程退出推断 commit/abort |
| Outbox 回填源/目标不匹配 | Store 保持 not-ready；要求权威修复 | 跳过、重复或改写 Accepted event |
| Watermark gap 或 event/receipt/outbox 不匹配 | 阻断 freshness-sensitive 可见性 | 使用合成值或最大值填 gap |
| D 或 I authority 不可用/不可验证 | 受影响操作保持 fenced | 信任本地投影或备份本地序列 |
| Restore artifact、path、lineage 或 anchor 不匹配 | 拒绝激活并保持 inactive | 部分激活或按本地最大值修复 |

## 11. Supersession 与权威映射

本节映射五份既有规范，不修改或删除它们。除非单独授权明确要求，历史文件保持不变。

| 既有规范 | 保留的权威 | 本文的替代范围 |
|---|---|---|
| 02-domain-model/phase-1-sqlite-adapter-contract.md | 历史 Phase 1 决策和有限证据记录 | 本文是 SQLite 物理配置、适配器写集合和恢复义务的唯一当前权威。历史文件是兼容/证据指针，不是竞争的物理契约。 |
| 02-domain-model/phase-1-storage-trait-contract.md | 后端无关 Storage Port 操作、Scope 语义、身份/CAS/幂等含义 | 物理适配器实现、事务持久性、SQLite 设置和物理恢复由本文拥有；不整体迁移 Port 契约。 |
| 02-domain-model/phase-1-memory-store.md | 应用 facade 目的、领域校验、Scope 传播和编排语义 | Facade 不拥有 DDL、物理事务、outbox 持久化或 SQLite 恢复。其实现边界仍属于 Brain/Runtime 编排和 Port 组合。 |
| 04-memory-compiler/phase-1-event-store-contract.md | Event ingress 语义、九态生命周期、Accepted 含义、retention 策略语义和 compiler intent | 物理事务、SQLite outbox 持久化、启动回填机制和物理崩溃恢复由本文拥有。04 仍是逻辑状态机权威。 |
| 10-storage-consistency/storage-physical-consistency-contract.md | 更广泛的多资源一致性、可见性、restore 和跨 authority 恢复候选内容 | 本文是 Phase 1 SQLite/EventStore 物理细节的专属权威。更广泛的候选文档仍为 non-canonical，不能覆盖本文较窄的 Phase 1 契约；本文不选择 Phase 2 通用拓扑。 |

02-domain-model/domain-model-overview.md 仍是纯领域范围边界。01-system-architecture/system-boundaries.md 仍是跨层权威边界；本文不复制或修改其系统级策略。物理实现细节由本文拥有。

### 11.1 `01-system-architecture/system-boundaries.md`（§14–§16）逐节权威归属与取代映射表

为在不修改当前被在途 OPEN PR（`#3046`、`#3246`）占用的 `01-system-architecture/system-boundaries.md` 的前提下消除跨文档权威歧义，下表逐节明确 `01`、领域 D 权威规范与本 `10` Phase 1 物理契约之间的边界与取代关系：

| `01` 章节 | `01` 保留的跨层边界裁定 | 领域 D / 所属领域保留的逻辑权威 | 本文（`10`）拥有的 Phase 1 SQLite 物理执行约束 |
|---|---|---|---|
| `01 §14`（Forget Fence 权威边界） | 跨层边界裁定：D 规范契约为 Forget 唯一逻辑权威、本地抑制不等同于 Global Forget Completion、D 权威不可建立时受影响读与发布 fail-closed | 领域 D（`01-system-architecture/forget-fence-and-completion-contract.md`）与 Owner I 控制面契约拥有逻辑 `ForgetOperation` / `ForgetFence` 目标、谱系与授权语义 | Phase 1 SQLite 权威 Forget/Tombstone 物理投影、阻断 replay/复活/metadata 泄露的 `ForgottenTombstone` fail-closed 拒绝，以及启动/restore 锚点校验；Storage 永不独立签发 D Fence/Cursor 或 I 授权权威 |
| `01 §15`（Canonical commit cursor 权威，§§15.1–15.8） | 跨层分区/权威边界裁定（单一逻辑 Brain 权威、按 tenant/shard 分区、无跨分区全序、显式拒绝跨权威/跨分区比较、`max_snapshot_assembly_wait` 预算边界及非目标） | 领域 D 拥有逻辑 `CanonicalCommitCursor` `(authority_identity, epoch_or_incarnation, partition_identity, sequence)`、`MemoryVersion` 谱系与游标绑定、原子 `commit_identity` 信封、多分区 cut proof 及逻辑 `Committed` / `Aborted/Failed` / `Unknown` 语义 | Phase 1 SQLite 物理 append watermark 与持久化 receipt 交接、原子 event+outbox 写集合、严禁 EventStore 物理 append watermark 与 D `CanonicalCommitCursor` 互换（STOR-I06）、gap 检测且禁止合成值填补，以及崩溃恢复中保留 `Unknown` 直至持久化证据协调 |
| `01 §16`（本地优先一致性预算 B1–B5 与 Fail-closed 门禁 FC-01–FC-07，§§16.1–16.6） | 架构级 B1–B5 预算、FC-01–FC-07 fail-closed 门禁、Owner A–I 终裁归属（A4-2 无第十 Owner、A4-3 组件/Owner 解耦）、`IndexWatermark` 单向依赖（A4-4）及 Bug-04/Bug-07/Bug-08 下游切分 | 既有 Owner A–I 保留各预算唯一逻辑终裁权（B1/B2 Owner D、B3 Owner F 引用 Owner D 规范游标、B4 Owner I、B5 Owner A 就绪协调）；不新增 Storage 第十 Owner | 支撑 B1–B5 的 Phase 1 SQLite 物理执行与证据约束：B1 持久化写确认与 SQLite WAL/synchronous 配置；B2 缺失锚点/cut 时 fail-closed 且禁止部分视图；B3 EventStore 物理 watermark 与 F `IndexWatermark` 隔离；B4 物理 Forget/Tombstone 抑制与 restore 防回滚拒绝；B5 幂等启动 outbox 回填、崩溃恢复协调，以及 `Unknown` 或证据不完整时保持受影响范围 non-`READY` |

**`01 §14–§16` 正文去重裁剪延后说明：** 为保持与 OPEN PR `#3046` 及 `#3246` 零文件碰撞，本 PR 刻意不修改 `01-system-architecture/system-boundaries.md`。`01 §14–§16` 的正文去重裁剪将在 `#3046` 合入并释放该文件后，由独立非碰撞后续 PR 落地。

## 12. 规范性不变量

- STOR-I01：一次 Accepted append 只有一个原子物理写集合。
- STOR-I02：Outbox intent 与 Accepted event 同时提交。
- STOR-I03：启动回填幂等，并保留原始 event identity 和 accepted_at。
- STOR-I04：失败或回滚写入不消耗 commit watermark。
- STOR-I05：Duplicate replay 返回原始 receipt 和 watermark。
- STOR-I06：EventStore watermark、D CanonicalCommitCursor、F IndexWatermark、Runtime DerivedIndexWatermark 不可互换。
- STOR-I07：Storage 从不签发 D Fence/Cursor 或 I authorization authority。
- STOR-I08：Forget Tombstone 阻止 replay、复活和 metadata 泄露。
- STOR-I09：Unknown 必须从同一 operation 的持久化证据中解决。
- STOR-I10：内存 SQLite 和本地测试不证明断电、介质、restore、多主机或生产符合性。

## 13. 验收与负向/恢复向量

符合性设计和实现审查必须逐项覆盖所有向量。文档校验通过不构成实现证据。

| 向量 | 输入/故障 | 必需结果 |
|---|---|---|
| STOR-NEG-01 | 部分 SQL 语句后、物理提交前崩溃 | 不可见任何部分 event、receipt、outbox 或 watermark |
| STOR-NEG-02 | 持久化提交后以相同 identity 和 digest 重试 | 精确原始 receipt 和 watermark；仅一个 event 和一个 outbox 行 |
| STOR-NEG-03 | 相同幂等身份以不同 digest 重试 | IdempotencyConflict；零变更 |
| STOR-NEG-04 | 在任一 retention 坐标以下重试 | IdempotencyWindowExpired；不得静默重 append |
| STOR-NEG-05 | Forget Tombstone 覆盖 append 或 replay | ForgottenTombstone；零复活、零 metadata 泄露 |
| STOR-REC-06 | 提交后、receipt 发送前崩溃 | 解析原始提交并返回原始 receipt；不二次 append |
| STOR-REC-07 | 启动发现 Accepted event 缺少 outbox 行 | 原子幂等回填；保留 event ID 和 accepted_at |
| STOR-NEG-08 | 回填行与 event identity/digest 冲突 | Store 保持 not-ready；不得猜测修复 |
| STOR-NEG-09 | Watermark gap、回退或跨坐标替代 | 阻断 freshness-sensitive 可见性；要求协调 |
| STOR-NEG-10 | 启动/restore 时 D/I anchor 缺失、过期或不可验证 | 受影响目标保持 fenced，拒绝激活 |
| STOR-NEG-11 | timeout 后无法 readback commit | 保留 Unknown；协调同一 operation；不替换身份 |
| STOR-NEG-12 | 试图将 Accepted 当作 Compiled、Published 或 Applied | 拒绝状态提升；要求所属生命周期迁移 |

## 14. 变更控制与明确非目标

对本权威分工、SQLite 配置、EventStore 事务写集合、Forget/Tombstone 优先级或错误处置的任何修改，都必须进行明确的规范修订，并同步英文/中文镜像及完整 bilingual manifest。

本文不授权修改 crates/**、scripts/ci/**、14-ai-development/work-items/INDEX.md、system-boundaries.md 或任何 OPEN PR 在途文件。本文不规定 Rust API、DDL migration、上述物理义务之外的运行时算法、分布式 2PC、多主机共识、介质级密码学擦除或生产 SLO。
