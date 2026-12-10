---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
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
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3102"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Issue #3102（CF-005/CF-007/CF-014, #1867）配套架构契约中文镜像；待独立审查与 Owner 批准。"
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
    canonical_scope: "Storage row ownership, physical atomicity boundaries, SC-13 restore authority alignment, and Phase 1 vs Phase 2+ profile promotion gates"
    canonical_scope_id: "consistency-recovery/storage-ownership-atomicity-sc13-and-profile-promotion-contract"
    canonical_scope_keywords:
      - row-ownership
      - physical-atomicity
      - sc-13-restore
      - forget-fence
      - profile-promotion
      - l4-assurance
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/storage-ownership-atomicity-sc13-and-profile-promotion-contract.md"
    en: "docs/en/10-storage-consistency/storage-ownership-atomicity-sc13-and-profile-promotion-contract.md"
    zh-CN: null
---

# 存储行所有权、物理原子性、SC-13 恢复与配置晋升契约

- 源规范：[规范性原文](../../../10-storage-consistency/storage-ownership-atomicity-sc13-and-profile-promotion-contract.md)
- 源版本：c0f615ebd34200be1372536ea1b3109430f29ff3
- 英文镜像：[Storage Row Ownership, Physical Atomicity, SC-13 Restore, and Profile Promotion Contract](../../en/10-storage-consistency/storage-ownership-atomicity-sc13-and-profile-promotion-contract.md)

**权威与范围：** 本文件为 `10-storage-consistency/` 下的配套规范性架构契约，用于收口 Issue `#3102`（`CF-005`、`CF-007`、`CF-014`、`#1867`）的架构定义边界。本文件补充 `storage-physical-consistency-contract.md` 而不修改或取代后者（Stage-2 反向链接延后处理，以避免与在途 PR `#3867` 发生并发编辑碰撞）。本文件严格运行在现有不变量 `I-01`–`I-24` 之内，不引入新不变量，且不绑定任何实现 crate 或引擎专属物理文件制品。本文件不将任何 Candidate 或 Draft 契约晋升为 Approved，不关闭实现证据门禁，也不主张后端符合性。

## 1. 逻辑行所有权与物理原子性（CF-007）

一行数据或一次状态跃迁的逻辑所有者由其所代表的领域事实决定，而不由碰巧持久化它的数据库文件、表名、适配器或事务决定。以下所有权拆分具有强制约束力：

| 记录或事实 | 唯一逻辑权威 | Storage 职责 | 禁止的解释 |
|---|---|---|---|
| 规范身份、生命周期、`CanonicalCommitCursor`、`ForgetFence`、目标集谱系、Producer Admission 台账与 Producer Registration 回执 | Owner D | 将 D 签发的值与对应物理写入集原子持久化；仅在持久提交后对外暴露。 | Storage MUST NOT 铸造、递增、修复、重解释或独立推进 D 的身份、游标、生产者准入或围栏值。 |
| 授权、撤销与 `PermissionEpoch` | Owner I | 持久化或校验操作所需的精确 I 签发 epoch/引用，并将其绑定至持久回执。 | Storage 本地标记、D 游标或备份元数据 MUST NOT 替代 I 授权。 |
| 编译器执行状态/证据与持久入口 `AcceptedReceipt` | Owner E | 仅持久化 E 拥有的编译器状态及约定的物理意图/入口回执记录。 | 物理回执 MUST NOT 推进编译器、规范层、生产者准入或发布状态。 |
| 上下文与投递投影 | Owner G | 持久化约定的 G 拥有物理记录并保持其事务边界。 | Storage 成功 MUST NOT 被解释为 Delivered 或 Applied。 |
| 原子事务、持久提交日志位置、检查点、可见性指针与存储回执 | Storage 执行角色 | 强制执行原子性、持久化顺序、提交前隐藏可见性与确定性恢复证据。 | Storage 元数据 MUST NOT 成为领域权威或替代 Owner 签发证明。 |

单个事务 MUST 包含其所属领域已接受写入集契约要求的全部物理记录，包括不可变载荷、受保护的 head/指针更新、Owner 签发身份引用、幂等结果、持久回执及必需的 outbox/intent 行。所有此类记录 MUST 在声明的资源边界内原子提交。若写入集跨越多资源，则它不是单个 ACID 事务：需要单独获批的协调器协议、持久化参与者决策、幂等重放以及终态前隐藏可见性门禁；缺乏这些前提时，操作 MUST 保持 `UNKNOWN` 且不可见。

Storage 适配器 MUST NOT 仅因其存储某一行而主张所有权。表布局与适配器边界属于物理实现选择，不能转移 D/E/G/I 领域权威。缺失或歧义的权威证明、CAS 失败、部分写入或不确定提交 MUST 使受影响操作保持未发布并 fail closed。

## 2. SC-13 恢复遗忘权威对齐与崩溃/故障转移边界（CF-007, #1867）

SC-13 恢复校验在激活前 MUST 使用两个独立的当前权威锚点：（1）Owner D 的权威 `ForgetFence` 代次、目标集摘要与谱系/高水位证明；（2）Owner I 的独立 `PermissionEpoch`/撤销锚点与谱系证明。备份内嵌值仅作比对证据。任一锚点均不得派生自备份、Storage 本地序列、另一 Owner 的值或本地重建的最大值。

恢复清单、制品摘要、租户/命名空间、目标范围、模式代次、D 锚点、I 锚点与解析后的激活路径 MUST 指向完全相同的恢复制品。缺失、陈旧、超前于权威、冲突、不可验证或跨谱系的值、路径替换或部分激活 MUST 拒绝或隔离该次恢复。激活与经校验的路径/元数据绑定保持原子性。激活前后，常规读取、检索、索引、编译、发布、投递与规范变更均保持阻断，直至双权威谱系与全部必需投影完成对账，且追赶证明绑定精确制品、范围、D/I 高水位、已应用区间与零未决目标。

在进程崩溃、主机重启或协调器故障转移后，继任者 MUST 保持拒绝/可见性屏障、隔离旧租约持有者、解析原操作身份与持久终态决策、重新读取 D 与 I 双锚点、对账所有受影响投影，并在释放屏障前校验追赶证明。超时、缺失确认、租约过期、本地行缺失或部分参与者成功均不构成 `ABORT` 或 `COMMIT` 证明。若任一权威或恢复切点不可用或存在歧义，系统 MUST 保持 `UNKNOWN`、未激活/隐藏并 fail closed。恢复过程 MUST NOT 铸造替代操作身份或降低权威高水位。

## 3. Phase 1 Local-First 与 Phase 2+ 服务端配置及 L4 架构晋升门禁（CF-014）

| 维度 | Phase 1 Local-first 嵌入式配置 | Phase 2+ 服务端配置（候选边界） |
|---|---|---|
| 持久化拓扑 | 单节点嵌入式事务存储基线（SQLite 类 local-first 配置）、持久提交日志与单一串行写入工作单元边界；本文不绑定引擎专属文件或 pragma 制品。 | 多节点或服务端关系引擎配置（PostgreSQL 类服务端配置，仅作候选边界）；在此定义晋升门禁并不预先选型、批准或认可任何服务端引擎。 |
| 原子性 | 每个声明的单资源写入集使用一次短本地事务；需对账时使用持久意图/租约记录与后续可见性翻转。 | 必须对照同一套 Owner 契约证明候选引擎的事务范围、隔离性、耐久性、故障转移与恢复语义。 |
| 禁止假设 | 本地写事务打开期间不得等待网络或协调器；不得主张跨资源 ACID。 | 不得声称仅引入服务端关系引擎即可自动提供分布式共识、跨库原子性、全局权威或预先批准的引擎选型。 |
| 晋升门禁 | Phase 1 嵌入式配置维持冻结基线设计目标；运行时符合性需独立可复现证据。 | 需经 Owner 明确批准的 L4 架构晋升 ADR、Owner D/E/G/I 边界评审、迁移/回滚方案、崩溃/故障转移与 SC-13 恢复证据以及生产前独立验收。 |

**Phase 2+ 服务端配置候选边界与 L4 架构晋升前提（CF-014）：** 任何 Phase 2+ 服务端配置（包括 PostgreSQL 类服务端配置候选）均严格限定为未批准的架构候选。将 Phase 2+ 服务端配置晋升至 L4 架构验收 MUST 同时满足以下五项前提：

1. 经 Owner 明确批准的架构决策记录（ADR），界定部署拓扑、租户隔离与非目标；
2. Owner D、E、G、I 边界评审，确认未向 Storage 转移任何领域权威或 `ForgetFence`/`PermissionEpoch` 签发权；
3. 对照同一套 Owner 契约的可复现事务隔离性、持久提交日志耐久性、崩溃/故障转移与 SC-13 双锚点恢复符合性证据；
4. 经验证的迁移与回滚运行手册，保持提交前隐藏可见性；
5. 若主张 L4 介质级不可恢复，需提供经验证的加密设计与不可逆密钥销毁独立证据。

Storage Forget 保证等级维持独立的四级阶梯：L1 逻辑抑制、L2 索引擦除、L3 存储制品清除与 L4 介质级不可恢复。未加密存储制品 MUST NOT 声称达到 L4。L4 要求经验证的加密设计以及所有相关密钥均已不可逆销毁的证据；仅删除主存储、持久提交日志、辅助持久化制品、备份或索引文件并不充分。配置或文档声明本身不构成任何保证等级已达成的证据。

## 4. 验收边界与不主张事项

本 Stage-1 配套契约收口 Issue `#3102` 的架构定义范围（通过 `10-storage-consistency/README.md` 完成 `CF-005` 导航对齐、`CF-007` D/Storage 所有权与 SC-13 恢复/故障转移边界，以及 `CF-014` Phase 1 与 Phase 2+ L4 架构晋升门禁），且与在途 PR `#3867` 零并发编辑重叠。与 `storage-physical-consistency-contract.md` 的集成已通过权威层索引 `10-storage-consistency/README.md` 即时锚定；`storage-physical-consistency-contract.md` 内部的非实质性 Stage-2 反向链接明确延后至 PR `#3867` 合入后补充。后端符合性、崩溃/断电测试、恢复执行、物理制品清除与 L4 密钥销毁证据属于独立验证门禁，在获得独立证明前 MUST 保持未验证状态。
