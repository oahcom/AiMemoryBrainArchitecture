---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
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
      last_verification_note: "Phase 1 纯逻辑存储权威边界规范；不绑定具体存储引擎，不宣称运行时或生产符合性。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Phase 1 存储权威分工、逻辑持久性配置与 01 §14-§16 边界映射"
    canonical_scope_id: "consistency-recovery/phase-1-storage-authority-and-boundary"
    canonical_scope_keywords:
      - phase-1-storage
      - authority-split
      - durability-boundary
      - storage-port
      - system-boundaries-mapping
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/phase-1-storage-authority-and-boundary-contract.md"
    en: "docs/en/10-storage-consistency/phase-1-storage-authority-and-boundary-contract.md"
    zh-CN: null
---

- Source: [Normative source specification](../../../10-storage-consistency/phase-1-storage-authority-and-boundary-contract.md)
- Source revision: 64ddafb48bbbd7e11f4fe3b843e209e10085d444

# Phase 1 存储权威分工与边界契约

- 规范 ID：STOR-AUTH-BOUNDARY-001
- 版本：1.0
- 关联 Issue：#3091
- 状态：信息性设计提案，Under-Review，等待正式批准。本文件分类为 `Informative`，在 `Candidate` 期间不具有约束力；下文义务仅在本契约获批并晋升后生效，届时由单独的治理变更将其分类改为 `Normative` 与 `Canonical`。在此之前，此处列出的既有规范文档保持控制力。
- 范围：Phase 1 Local-first 单节点存储权威分工、引擎无关持久化配置不变量、Storage Port 适配器义务及跨层替代映射。
- 非声明：本文不选型具体存储引擎，不定义 DDL，不宣称运行时、断电、介质擦除或生产符合性。

## 1. 目的、权威分工与优先级

在获批后，本契约将成为此前散落在领域层与编译器规范中的 Phase 1 持久化边界义务的唯一权威归属；在此之前，下文列出的既有规范保持控制力：

1. `02-domain-model` 拥有纯领域含义、身份、不变量及引擎无关 Port 语义。持久化引擎机制仅在本契约获批并单独替代相关裁定后才脱离其归属；在此之前，`02-domain-model/phase-1-sqlite-adapter-contract.md` 中已批准的 Phase 1 SQLite 适配器裁定仍为该边界的控制性表述。
2. `04-memory-compiler` 拥有 Event 接入含义、`Accepted` 语义、九态处理生命周期与编译意图。持久化提交机制仅在本契约获批并单独替代相关裁定后才脱离其归属；在此之前，`04-memory-compiler/phase-1-event-store-contract.md` 仍为其控制性表述。
3. 获批后，`10-storage-consistency` 将拥有 Phase 1 单节点持久性不变量、原子写集合义务、恢复交接及权威 Forget/Tombstone 持久化投影；在此之前，这些义务仍由当前表述它们的规范承载。
4. `03-memory-brain` 与 Runtime 编排拥有应用组合与 Memory Store Facade 边界；Facade 不是第二持久化权威。

持久化机制与所属领域裁定发生冲突时，必须以领域权威为准，且存储层必须在契约重新对齐前 fail-closed。

## 2. 不可互换的状态词汇

本表为解释性交叉引用索引，而非定义：它只记录各术语不得被如何解读，本身不新增含义。定义由 `04-memory-compiler/phase-1-event-store-contract.md` 及其他被引用文档拥有；当本索引与拥有方的定义不一致时，以拥有方定义为准，且本契约必须 fail-closed。

| 术语 | 逻辑含义 | 严禁解读为 |
|---|---|---|
| Accepted | `04` 已按其状态机持久化接纳不可变接入信封 | 已编译、已验证、已索引、已发布或规范态 |
| Durable | 原子持久化单元已跨越声明的提交边界 | 已投递、已应用或多节点复制 |
| Commit watermark | 提交线性化点分配的 EventStore 追加序位置 | Domain D `CanonicalCommitCursor`、Owner F `IndexWatermark` 或 Runtime `DerivedIndexWatermark` |
| Outbox intent | 记录需要下游编译工作的持久化意图 | 已投递队列消息或已完成工作 |
| Unknown | 尚无法依据持久化证据判定提交结果 | 已提交、已中止、允许换新身份重试或不存在 |
| Forget projection | 权威 Forget 指令的持久化投影 | 新的 Forget 权威或介质已擦除证明 |

`Accepted`、`Durable`、`Published`、`Applied` 与 `Unknown` 五类状态在接口、回执、日志与测试中必须保持严格区分。任何超时、进程退出或缓存未命中均不可推定为终态。

## 3. 逻辑单节点持久性配置

Phase 1 Local-first 配置定义单一受限的单节点事务持久化单元，而非分布式事务协调器：

- 写入准入与所需写集合必须在单一原子串行写事务内执行。
- 每次提交的写事务在返回成功前必须跨越持久化提交边界，失败时必须不留任何部分外部可见副作用。
- 每个活跃持久化会话均必须持续强制执行引用完整性约束。
- 写锁竞争准入必须受有限超时预算约束（Phase 1 为 5 秒）。
- 持久化事务内不得执行网络调用、远程协调等待或无界外部 I/O。
- 易失性内存存储仅作测试夹具，不得表示为持久化托管能力或文件级持久性证据。

## 4. Storage Port 持久化义务

Storage Port 保持引擎无关契约；任何实现该 Port 的持久化适配器均受以下不变量约束：

1. 在所属契约要求原子落盘时，适配器必须将不可变版本、当前版本指针更新、幂等记录及 Owner 签发的提交引用作为单一原子可恢复写集合持久化。
2. 适配器在返回任何幂等回执或读取受保护状态前，必须先校验已解析的 Scope 授权。
3. 适配器不得自行签发 Domain D `CanonicalCommitCursor`、`ForgetFence`、`PermissionEpoch` 或其他 Owner 权威值。
4. 适配器不得将过期投影提升为规范状态。
5. 使用活跃幂等键但携带不同请求摘要重放时，必须以 `IdempotencyConflict` 拒绝并保证零变更。
6. 失败的 CAS 比较交换必须不留任何部分版本、指针、提交日志、幂等记录、回执或 Outbox 变更。
7. 不确定的提交结果必须暴露为 `Unknown`，并依据原始操作身份与摘要进行核对协调。

## 5. 替代关系与 `01 §14–§16` 权威映射

本 PR 不修改既有规范文件；权威边界按如下划分：

本契约以 `Candidate` 身份发布，作为权威分区而非既有规范文档的替代物。

保留行内部的权威属于委托而非复制，且仅在获批后生效。在本契约仍为 `Candidate` 与 `Under-Review` 期间，所有既有规范文档保持控制力：当既有表述与本契约在持久化机制上不一致时，以既有文档为准，本契约必须 fail-closed，直至一项单独批准的替代裁定把该机制迁移至此；当表述涉及含义时，始终由既有规范控制，本契约不得重述。本段不改变 `02-domain-model/phase-1-sqlite-adapter-contract.md` 的效力（其已批准决定继续有效），也不在 `lifecycle.supersession.supersedes` 中记录任何内容——后者保持为空，因为没有任何文档被替代或撤回。

| 既有规范 | 保留权威 | 由 `10-storage-consistency` 治理的权威 |
|---|---|---|
| `02-domain-model` 历史持久化适配器记录 | 历史 Phase 1 决策与有限证据指针 | 本契约获批后对 Phase 1 持久性配置、写集合原子性与恢复义务的拟议权威；在此之前由历史记录保持控制力 |
| `02-domain-model/phase-1-storage-trait-contract.md` | 引擎无关 Storage Port 操作、Scope、CAS 与幂等语义 | 持久化适配器实现义务、事务持久性与恢复不变量 |
| `02-domain-model/phase-1-memory-store.md` | 应用 Facade 校验、Scope 传播与 Port 组合 | Facade 不拥有持久化事务、Outbox 持久性或崩溃恢复 |
| `04-memory-compiler/phase-1-event-store-contract.md` | Event 接入语义、九态生命周期、保留策略与编译意图 | 持久化事务写集合、Outbox 持久化、启动回填与崩溃恢复 |
| `01-system-architecture/system-boundaries.md`（`§14`–`§16`） | 跨层边界裁定、B1–B5 预算、FC-01–FC-07 门禁与 Owner A–I 终裁（不设第十 Owner） | 支撑 B1–B5 的 Phase 1 持久化执行约束：持久化提交确认（B1）、fail-closed 切面执行（B2）、与 Owner F 水位隔离（B3）、Forget/Tombstone 投影与防回滚（B4）、幂等回填与 `Unknown` 非 `READY` 门控（B5） |

`01-system-architecture/system-boundaries.md` `§14`–`§16` 正文去重裁剪将留待在途 PR 释放该文件后以零碰撞后续 PR 落地。

## 6. 变更控制与非目标

对本权威分工或持久性配置的任何规范性修订，均必须同步更新中英文镜像。本文不授权修改实现代码、CI 脚本、工作项索引或 `system-boundaries.md`，亦不规定存储引擎、DDL、分布式 2PC 或生产 SLO。
