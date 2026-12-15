---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "f55ca547bffa0c5af05e1ad123e1a349efe54af985d858fdfe18f1354d8b3a3a"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Canonical source blob 9100061fa986fb6676656169de3fcf9fc1c72664 on session-i-security-governance-2026-11-16"
        - "AID-2026-109 bilingual source mirror; this revision completes the section-by-section semantic translation parity"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "The Chinese mirror contains a section-by-section semantic translation of the complete English source body."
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
    canonical_scope: "security-governance/global-forget-target-inventory bilingual mirror"
    canonical_scope_id: "security-governance/global-forget-target-inventory"
    canonical_scope_keywords:
      - security-governance
      - bilingual-mirror
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/global-forget-target-inventory-and-completion-evidence.md"
---
# 全局 Forget 目标清单与完成证据契约

- Owner：Session I — 安全、身份与治理
- 状态：**CANDIDATE 全局治理契约；C/D/E/F/G/H 一致性 OPEN**
- 关联项：CR-P1-05、CR-P0-02、INT-P0-02、INT-P0-03、INT-X-02、INT-X-03、CT-004、CT-009..014、CT-020。
- 配套文档：`forget-retention-backup-and-erasure-policy.md`

## 1. 目的与归属

本文档定义由 I 负责的封闭世界目标清单（closed-world inventory）以及 I 评估全局 Forget 所需的证据。本文档不实现本地抑制、队列、索引、Context 版本、线缆消息、Adapter SDK、备份删除或存储事务。

- I 负责 `ProducerDomainInventoryEpoch`、目标注册策略、`TargetInventorySeal`、全局证据向量、例外策略以及全局状态评估。
- D 负责规范 `ForgetOperation`、`ForgetFence`、规范依赖清单、`ProducerRegistrationHighWater` 以及按操作划分的工作项屏障（`WorkItemBarrier`）。
- C/E/F/G/H 负责各自的生产者/消费者执行与本地证据。
- Owner G（Memory Context & Storage/Context）负责备份目录、恢复隔离（restore quarantine）、过期与物理擦除执行（收编原有独立的 Storage/备份操作方）。
- 外部接收方（External recipients）负责其自身的删除动作；I 仅记录可验证的证据。

## 2. 不可互换的 Epoch 与屏障

| 名称 | 权威方 | 作用域 | 回答的问题 | 禁止替代 |
|---|---|---|---|---|
| ProducerDomainInventoryEpoch | I | 全局已注册生产者/接收方域目录，由治理注册表界定作用域 | 所有能够创建/持有/交付/恢复数据的类别与实例是否均已枚举？ | 不是工作项序列，也不是 D 的屏障 |
| ProducerRegistrationHighWater / WorkItemBarrier | D | 单次 ForgetOperation 及其已注册的具体工作项 | 哪些 Fence 前的工作项必须达到终态处置？ | 不是全局域清单代际（epoch） |
| ForgetFenceGeneration | D | 规范目标/血缘抑制命名空间 | 当前适用哪一代规范抑制代际？ | 不是 PermissionEpoch 或索引水位 |
| PermissionEpoch | I | 策略域 | 该主体/操作在当前策略下是否仍然获得授权？ | 不是 ForgetFenceGeneration |
| IndexWatermark | F | 单个索引/通道分区 | 该分区已发布/处理到何种进度？ | 不是全局 Forget 证明 |
| ContextVersion | G | Context 聚合 | 当前期望的 Context 状态是哪一个？ | 不是 Forget 或授权代际 |
| AdapterCapabilityEpoch | H | Adapter 实例/能力配置档案 | 已声明/协商了哪些 Adapter 能力？ | 不是清理动作已成功的证明 |

所有引用均为类型化的不透明值（typed opaque values）。验证方必须使用签发权威方提供的比较/校验操作。跨命名空间的数值比较、转换或相等判断均无效。

## 3. 生产者域清单（Producer Domain Inventory）

每一个能够创建、转换、保留、复制、提供服务、应用、恢复或导出目标或其派生数据的域，在处理受保护数据前都必须完成注册。

一条注册表条目包含：
- 稳定且不可复用的 `TargetId` 以及目标类别/域类别；
- 归属 `Principal`/签发者（issuer）及主责团队；
- 经认证的实例身份或显式声明的单例身份；
- 精确的 `ScopeRef` 覆盖范围及作用域绑定指纹；
- 能力集合、能力版本/代际及支持的操作；
- 生产者/接收方角色及血缘（lineage）关系；
- 在线、离线、禁用、已吊销或未知状态；
- 证据配置档案、必需确认（ACK）、验证方及端点契约版本；
- 保留类别、备份/恢复关系、司法管辖区及下游转交接收方义务；
- 首次/最近观测到的清单代际与审计引用。

负载（payload）中自行提供的生产者、接收方、Adapter 或 Owner ID 仅构成声明（claim）。只有在对签发者/`Principal` 完成认证并将实例绑定到所声明的 `ScopeRef` 覆盖范围后，注册才会被接受。不可信签发者、歧义身份、缺失 Owner 或未知 Scope 均构成注册表缺口（registry gap）。

### 3.1 必需的域类别

1. D 的规范 Memory/`ForgetFence` 与规范依赖清单。
2. E 的入口生产者、编译器工作进程、队列、租约、重试、死信队列（DLQ）、重放、暂存输出及派生制品。
3. F 的按分区索引、检索物化视图、缓存、工作集（Working Sets）及重建工作进程。
4. G 的 Context 成员关系/物化视图、快照、增量（deltas）、ChangeSet、交付意图及交付账本。
5. H 的 Adapter 实例，按独立声明的能力覆盖各个托管区域、本地缓冲、队列与缓存。
6. 外部接收方：webhook、导出、同步服务、分析系统、模型/推理提供方及下游转交接收方。
7. 备份、副本、快照、WAL/归档日志、对象版本、容灾存储及恢复目标位置。
8. 其他派生或复制产物：摘要、压缩结果、向量嵌入、投影、报表、人工/管理员导出及支持诊断包。
9. 审计/可观测性系统：日志、追踪、指标、事件附件及不可重建墓碑（non-reconstructive tombstones）。

凡动作或证据可能存在差异的独立分区/区域/实例/能力面，均须可单独寻址。聚合条目仅在附带经认证且完整的成员枚举时方为有效。

## 4. ProducerDomainInventoryEpoch 生命周期

每当注册、退役、能力变更、Scope 变更、Owner/签发者变更、新增接收方、备份路径变更或证据契约变更可能影响封闭世界覆盖范围时，I 递增该代际（epoch）。该代际仅在 I 的注册表权威内单调递增。

对于一次 Forget 操作：
1. I 对当前注册表代际拍摄快照，并计算规范清单摘要（canonical inventory digest）。
2. I 枚举适用于该 Forget 目标/血缘与请求 Scope 的所有目标记录。
3. I 使用签名者、模式版本、摘要、时间戳、代际、证据要求及未解决缺口列表对该枚举结果进行封存（seal）。
4. Forget 操作及每一次完成评估均引用该封存记录（seal）。
5. 相关的注册表变更或迟发目标发现会使该封存失效，并要求进入 `Reopened` 状态、生成新的封存并重新对账证据。

仅当独立审查方验证目标成员集合、Scope、能力与证据义务均未发生变化时，纯描述性的元数据修正才可避免重新打开（reopening）。该证明须接受审计。

## 5. 目标清单封存（Target Inventory Seal）模式

逻辑模型（非线缆编码）：

```text
TargetInventorySeal {
  seal_id
  schema_version
  forget_operation_id
  producer_domain_inventory_epoch
  canonical_inventory_digest
  target_records[]
  enumeration_started_at
  sealed_at
  unresolved_registry_gaps[]
  d_forget_fence_ref?                 // opaque D reference
  d_work_item_barrier_ref?             // opaque D reference, separate
  signer_principal_ref
  issuer_ref
  integrity_proof
  supersedes_seal_id?
  audit_correlation_id
}
```

每条目标记录包含 `TargetId`、类别、域类别、经认证的实例身份、`OwnerPrincipal`、`ScopeRef` 覆盖范围、能力配置档案/版本、必需操作、证据配置档案、当前状态与验证方。封存记录不可变，其摘要覆盖规范排序及所有影响作用域或证明的目标字段。

封存失效条件：
- 相关的 `ProducerDomainInventoryEpoch` 变更；
- 新增生产者、接收方、副本、派生目标或恢复路径；
- 目标身份、Owner、Scope、能力或证据契约变更；
- 未解决的枚举缺口或注册表分区丢失；
- 签发者/签名验证失败；
- 有证据表明某个目标被遗漏或误分类。

封存仅证明 I 在某一时间点所枚举的内容，并不证明 D 的工作队列已排空、某个目标已清理或某份备份已擦除。

## 6. 按目标划分的状态与证据

目标状态为以下之一：

- **Pending：** 已注册；动作尚未完成或证据尚未评估。
- **Confirmed：** 针对该目标与 Scope 的精确必需动作具备有效且经认证的证据。
- **Failed：** 尝试的动作明确失败，或 Owner 报告不合规。
- **Unknown：** 离线、超时、能力不支持、结果不明确、证据缺失/无效或存在水位缺口。
- **PolicyException：** 残留条件已在例外策略下获得明确批准；这不构成技术上的成功。

证据必须绑定 `ForgetOperationId`、`TargetId`、清单封存 ID/版本、精确 `ScopeRef` 覆盖范围、动作、相关 D `ForgetFence` 引用、能力/证据契约版本、尝试 ID、状态、时间戳、经认证的生产者/Owner 身份、完整性证明、验证方与审计关联标识。对权限敏感的操作须包含 `PermissionEpoch`；严禁将其用作 D Fence 的替代品。

重试构成关联到前一次尝试的新尝试。超时保持 `Unknown`。相互矛盾的 ACK 须经审计并由目标 Owner/验证方解决；后续的正向 ACK 不会抹除先前的失败记录。

## 7. 完成证据向量（Completion Evidence Vector）

全局完成是一个类型化向量：

| 组件 | Owner 证据 | 仅当满足以下条件时为 Confirmed |
|---|---|---|
| ImmediateAccessSuppression | D Fence + 本地边界抑制 | 所有强制受保护的访问/派生/交付路径均已阻断 |
| ProducerBarrierCompletion | D 屏障 + E/F/G/H 工作处置 | D 确认所有 Fence 前工作项均已进入终态，无注册表缺口、未决租约或迟发发布 |
| DerivedArtifactCleanup | E 血缘/注册与派生 Owner 证据 | 所有已注册派生目标均已按策略要求抑制/清理到位 |
| RuntimeContextAdapterSuppression | F 按分区/缓存、G 对账/交付、H 按区域 ACK | 所有强制消费方目标均处于或晚于所需 Fence，且无法暴露陈旧状态 |
| ExternalCopyHandling | 接收方请求/回执/ACK 或例外 | 每个外部目标均为 Confirmed 或持有有效已批准例外 |
| BackupRetentionRestore | 备份目录、保留期、隔离与恢复证据 | 所有备份均已隔离且满足恢复安全；必需的到期/擦除已完成或已获例外 |
| PhysicalErasure | 存储/接收方介质/密钥证据 | 适用的物理擦除标准已获独立取证证明 |

每个组件的状态为 `Pending | Confirmed | Failed | Unknown | PolicyException | NotApplicable`。`NotApplicable` 要求基于已封存清单证明该类别不存在，并经审查方批准。组件汇总结果不得掩盖缺失的分区成员。

## 8. H Adapter ACK 映射

| H ACK | 目标状态映射 | 证据边界 |
|---|---|---|
| SUPPRESSED | 仅针对托管区域访问抑制映射为 Confirmed | 精确目标无法进入后续托管推理请求；不主张已清除存储 |
| LOCAL_BUFFER_CLEARED | 仅针对具名易失缓冲动作映射为 Confirmed | 不覆盖持久化缓存、队列或提供方副本 |
| LOCAL_CACHE_PURGED | 仅针对具名 Adapter 受控缓存映射为 Confirmed | 不构成安全介质擦除或其他缓存/区域覆盖 |
| QUEUED_DELIVERY_CANCELLED | 仅针对已枚举交付 ID 映射为 Confirmed | 不覆盖已提交请求或无关队列 |
| FAILED | Failed | 尝试的动作明确失败 |
| UNKNOWN | Unknown | 结果不可验证 |
| UNSUPPORTED | 默认 Unknown；仅在显式批准后可为 PolicyException | 能力缺失；永不为 Confirmed |

强制绑定字段：`ForgetOperationId`、`TargetId`、经认证的 `AdapterIdentity` 与签发者、实例 ID、托管区域/缓存/队列身份、`ScopeRef` 覆盖范围、D Fence 引用、相关时的 `PermissionEpoch`、能力代际/版本、ACK 类型、动作/尝试 ID、相关时的 G Context/交付引用、观测时间、证据配置档案/版本、完整性证明及原因。缺失绑定即判定为 `Unknown`/`Failed`。针对某一动作的 ACK 不意味着另一动作已完成。

离线 Adapter 在完成经认证的重连、获取当前权限/Fence、执行托管区域抑制/清理、完成交付对账并提交有效的目标绑定 ACK 之前，保持 `Unknown`/`Pending`，不得隐式视为成功。

## 9. 备份、恢复与外部副本证据

备份目标必须报告目录身份、快照/副本/WAL 覆盖范围、保留到期时间、加密/密钥作用域、隔离状态、恢复目标控制以及删除/加密擦除证据。恢复操作仅允许进入隔离区（quarantine-only）。在恢复对外提供服务或建立索引前，必须重放当前独立的 Forget/吊销控制账本，并证明受影响数据保持被抑制或已移除。控制账本不得随数据快照一并回滚。

保留至到期的备份保持 `BackupPending` 或 `PolicyException`，不得标记为 `PhysicallyErased`。仅凭主表删除、墓碑标记、缓存失效或拒绝恢复不足以构成物理擦除证明。密钥销毁仅在所有相关副本均完全受该密钥加密保护且不存在明文、托管备份密钥、备用密钥或可恢复派生数据时方为充分。

外部接收方的交付回执仅证明已收到请求。删除/撤回 ACK 必须标明接收方、Scope、受影响副本类别、动作、时间、下游转交处理及证据保证等级。超出可验证控制范围的提供方内部副本保持 `Unknown` 或受狭义批准的例外约束；Adapter ACK 绝不能证明提供方已完成擦除。

## 10. 全局状态机

```text
Requested
  -> InventorySealed
  -> SuppressionEstablished
  -> BarrierPending
  -> TargetCleanupPending
  -> ExternalCopyPending
  -> BackupPending
  -> CompletionEvaluated
       -> Completed
       -> CompletedWithPolicyException
       -> Failed
       -> Reopened

Any relevant inventory change, late derivative, restore resurrection,
expired exception or invalidated evidence after completion -> Reopened.
```

| 状态 | 进入 / 退出条件 |
|---|---|
| Requested | 经认证的请求；完成授权并绑定 D 操作 |
| InventorySealed | I 持有经签名且无缺口的清单快照；相关变更将使其失效 |
| SuppressionEstablished | D Fence 及强制即时抑制证据均有效 |
| BarrierPending | D 工作项屏障保持打开，直至所有纳入的工作项达到持久化终态处置 |
| TargetCleanupPending | E/F/G/H 及其他内部目标对账中；未决交付或陈旧分区将使其保持打开 |
| ExternalCopyPending | 所有外部接收方已确认或已获明确例外 |
| BackupPending | 备份保留/恢复安全性及必需的擦除处于待完成状态 |
| CompletionEvaluated | 当前封存、D 屏障与全部类型化证据均已验证 |
| Completed | 所有强制目标/组件均为 Confirmed；无未解决的 Unknown/Failed；恢复安全；必需物理擦除已获证明 |
| CompletedWithPolicyException | 每项残留均已明确界定范围、获批、未过期并披露；其余全部要求已确认 |
| Failed | 明确的不合规或授权失败；仅可通过经审计的修复/重开流程重试 |
| Reopened | 先前证明因新目标、代际/封存变更、迟发派生、例外过期、恢复问题或证据失效而被取代 |

状态转换具备审计单调性。终态永不静默修改。`Reopened` 保留先前的完成证明作为标记为已取代（superseded）的历史证据。

## 11. PolicyException 最低审批要求

一项 `PolicyException` 必须包含：
- 精确的操作、`TargetId` 集合、Scope 及残留数据类别；
- 未满足的动作/证据及其无法完成的原因；
- 原因码/法律依据及风险评估；
- 具名的审批权威与独立审查方；
- 生效时间、硬性到期时间、复审日期及吊销条件；
- 隔离、加密、访问限制及禁止派生/禁止交付控制措施；
- 风险归属人、用户披露要求及经签名的审计记录。

审批按类别划分：法律保全需法务（Legal）+ 隐私（Privacy）；备份延迟需 Owner G（Storage/Context）+ 隐私/安全；外部无响应需隐私/法务 + 数据 Owner + 安全；监管保留需法务/隐私 + 审计 Owner；可用性例外需服务 Owner + 安全（若涉及保留则加隐私）；提供方保留需法务/隐私 + 安全 + 产品/数据 Owner。操作员/请求处理方不得自批。I 架构师不得单独承接法律/隐私风险。

过期或被吊销的例外不再满足完成条件，并强制转入 `Reopened`。`Unknown` 不得被重标为 `Confirmed`。

## 12. 必需场景矩阵

| ID | 场景 | 允许状态 | 禁止状态 | 责任 Owner | 审计证据 |
|---|---|---|---|---|---|
| I-FGT-01 | 存在未知生产者域 | Reopened / Pending Unknown | Completed | I + 新发现域 + D | 域身份、代际递增、封存失效、D 屏障对账 |
| I-FGT-02 | Fence 已安装但租约未解决 | BarrierPending | Completed | D + 工作项 Owner | 工作/租约/尝试 ID、终态处置、屏障证明 |
| I-FGT-03 | Forget 执行期间清单发生变更 | Reopened 并重新封存 | 继续沿用旧封存 | I + 受影响 Owner | 新旧代际、清单差异、新封存 |
| I-FGT-04 | H Adapter 离线且清理未确认 | Unknown/Pending 或已批准例外 | Confirmed | H + I | 经认证的最后在线时间、超时、重试与例外 |
| I-FGT-05 | H 返回 UNSUPPORTED | Unknown 或已批准例外 | Confirmed | H + I + 审批方 | 能力配置档案、缺失能力、替代控制、审批记录 |
| I-FGT-06 | G Context 交付待决 | TargetCleanupPending | Completed | G + H | 交付/Context 引用、待决状态与对账记录 |
| I-FGT-07 | F 水位落后于 Fence | TargetCleanupPending/Unknown | 已确认运行时清理 | F + I | 分区、水位引用、滞后与重试记录 |
| I-FGT-08 | 备份恢复包含已遗忘目标 | BackupPending/Failed 直至隔离 | 可见服务状态 | G + I + D | 恢复作业、隔离、账本重放、抑制测试 |
| I-FGT-09 | 外部接收方无 ACK | ExternalCopyPending/Unknown 或例外 | Confirmed | I + 接收方 Owner | 请求回执、重试/升级与例外记录 |
| I-FGT-10 | PolicyException 到期 | Reopened | CompletedWithPolicyException | 审批方 + I + 目标 Owner | 到期/吊销事件及续期证明 |
| I-FGT-11 | 权限吊销与 Forget 并发 | 拒绝陈旧权限；仅在当前服务权限下清理 | 复用陈旧 ALLOW 或合并代际 | I + D/E/F/G/H | Principal/签发者、PermissionEpoch、D Fence、决策与竞态结果 |
| I-FGT-12 | 封存后发现新的派生目标 | Reopened | 将旧 Completed 保留为当前状态 | 发现方 Owner + I + D | 血缘、发现时间、代际递增、被取代证明 |

以上为设计测试用例，而非已执行测试。判定 PASS 需要可复现夹具、测试版本/环境、预期与实际结果、Owner 签批及非敏感证据。

## 13. 完成硬阻断条件

只要存在以下任一情形，即禁止进入 `Completed` 状态：
- 存在未知生产者/接收方域或清单缺口；
- 相关清单封存无效或已被取代；
- D 屏障未关闭、租约未解决、存在生产者注册缺口或迟发派生；
- E/F/G/H 证据缺失/陈旧、分区水位不完整或存在待决交付；
- H Adapter 处于离线/`Unknown`/`UNSUPPORTED` 且无有效例外；
- 外部接收方缺少必需的 ACK 或例外；
- 备份恢复未隔离或未重放当前 Forget 控制账本；
- 物理擦除声明缺少精确的系统/介质/密钥作用域证明；
- `PolicyException` 已过期或被吊销；
- 身份、签发者、`ScopeRef` 或 `PermissionEpoch` 证据无法验证。

## 14. 与跨模块发现项的关系

- **CR-P1-05：** I 侧目标/证据/ACK 映射在此作为候选治理契约予以规范；仍需 D/E/F/G/H 的实现证据。
- **CR-P0-02 / INT-P0-02：** 身份语义已在 I 的身份契约中澄清；B 仍负责 `ActorRef`/`ScopeRef` 类型，H 负责传输绑定；联合审批状态仍为 OPEN。
- **INT-P0-03：** 保持 OPEN。D/E/G（Storage/Context）的原子注册/发布一致性及 C/F/G/H 目标证据均不由本策略文档证明。
- **B Fact/Claim ADR：** 保持 ADR-BLOCKED。本文档不作任何模式决策。

## 15. 非主张声明

本契约不证明已部署代码、运行时抑制、物理介质擦除、接收方合规、备份到期、恢复安全性或安全测试通过。本文档不定义 D 的原子 Fence 实现、E 的调度、F 的 `IndexWatermark`、G 的 `ContextVersion` 或 H 的线缆/Adapter 实现。


---

## Phase 3.5 对账补充条款

未提交历史草稿中详述的 I 侧身份与生产者清单映射未被恢复。本清单契约不依赖该缺失制品；当前授权语义仍以持续维护的 Principal/Authorization 与 Scope/Revocation 契约为准。

1. I 的 `ProducerDomainInventoryEpoch` 覆盖全局生产者/接收方类别与实例目录；D 的 `ProducerRegistrationHighWater` / 单次操作 `WorkItemBarrier` 覆盖一次 `ForgetOperation` 已准入的具体工作项。二者为各自独立的强制证据引用，互不替代。
2. 目标清单条目不得仅因负载或模块自行上报其 ID 而被视为有效；签发者、`Principal`、实例、`ScopeRef` 覆盖范围及 Owner 必须经过认证与解析。
3. Required/optional/`NotApplicable` 状态由经批准的策略分类体系与已封存清单共同决定。目标在失败或变为 `Unknown` 后不得降级为 optional。`NotApplicable` 需要不存在性的正向证据与独立审查。
4. H ACK 证据必须绑定经认证的 Adapter 身份与实例、能力代际/配置档案、ACK 时会话、精确 `ScopeRef` 覆盖范围、托管区域/缓冲/缓存/队列、操作、目标、D Fence、动作及完整性证明。证据有效期与具体动作相关，不假设存在通用 TTL。
5. 除非存在有效的独立 `PolicyException`，否则 `UNSUPPORTED` 保持 `Unknown`，不构成成功的清理或清除。
6. 全局评估必须显式涵盖 `ProducerDomainInventoryEpoch`、D 屏障引用、迟发派生状态、外部接收方/下游副本状态、备份恢复控制状态及物理擦除状态。缺失强制证据将阻断 `Completed`。
7. 任何相关的清单代际变更、迟发派生/接收方/备份路径、恢复复活或例外过期均会使先前的完成评估失效，并要求进入 `Reopened`/重新封存证据。

本补充条款不主张任何新的实现或运行时测试结果。

## 全局遗忘完成与证据补充条款 — 候选契约（2026-11-30）

**状态：DECIDED (Phase 1)，范围仅限于业主裁决。** Phase 1 禁止撤销后的静默恢复。任何恢复 MUST 记录为携带新 provenance 的新 append-only Revision/Claim；MUST NOT 静默恢复、重新激活或复用已撤销的 Revision/Claim，使其看起来仿佛从未发生过撤销。强类型 `ActorRef` / `ScopeRef` 语义（`02-domain-model/`）与单调 `PermissionEpoch` / 授权语义（`09-security-governance/`）是 Phase 1 身份、Scope 和 Epoch 语义的权威规范基线（依据 `01-system-architecture/system-boundaries.md` §3.5，`crates/memory-domain` 和 `crates/memory-authorization` 仅为非规范参考实现，不具备架构权威）。D 是唯一逻辑 Fence/Cursor 签发者；本地 SQLite 自增序列 MUST NOT 建立竞争性的 Fence/Cursor 权威。

**CANDIDATE (Phase-2)：** 外部联邦和密钥轮换细节仍属于 Phase 2 候选项，不是 Phase 1 验收的前置条件。本状态声明不表示实现完成、测试完成、全局 Forget 完成或物理擦除证据已经具备。根据单独的存储裁决，FTS5 仍为 `TO_VALIDATE`；本补充条款不会将其升级。

本补充条款仅补充现有架构契约，不覆盖或修改原有 `Draft/Unverified` frontmatter 状态；规范性条文不构成执行证据、实施完成证明或合规验证结论。

1. **全局遗忘范围：** 每项 Forget 请求 MUST 明确目标主体、作用范围、适用的保留边界，以及所有参与模块和存储层的传播义务。

2. **完成语义：** 仅当所有必需模块均已确认执行，且所有必需的删除、失效和传播操作达到契约规定的终态时，Forget 才 MUST 被报告为全局完成。

3. **证据关联：** 每项 Forget 操作 MUST 使用稳定的关联标识符，将原始请求、模块确认、存储操作、重试及最终完成判定关联起来。

4. **失败与部分完成：** 缺失确认、超时、未解决的重试或操作失败 MUST 导致明确的未完成或失败状态；MUST NOT 将部分执行报告为全局成功完成。

5. **幂等与重试：** 参与模块 MUST 实现幂等 Forget 处理，并保留足够的操作标识，防止重试静默重复执行或绕过必要操作。

6. **规范存储（Owner G）：** Owner G（Storage/Context）MUST 为规范记录、派生索引、副本、缓存及其他受治理的持久化对象定义可验证的删除语义，并明确记录所有例外。

7. **派生数据与访问：** Context、Adapters 及下游消费者 MUST 防止已遗忘信息通过过期快照、缓存结果、重建上下文或后续同步重新引入。

8. **审计与证据：** 完成状态 MUST 由可归属、带时间戳且关联标识一致的执行证据支持，同时不得超出授权策略边界继续保留已遗忘内容。

9. **验收边界：** 只有所有跨模块 Owner 接受各自的接口义务，并独立审查所需执行证据后，才能认定全局 Forget 合规；此前状态均为未验证。

### 跨模块接口映射与签署矩阵

> **规范对齐（`SEC20-05` / Issue `#3772`）**：本八方签收矩阵与 [`global-forget-shared-envelope-owner-alignment-and-signoff-contract.md`](global-forget-shared-envelope-owner-alignment-and-signoff-contract.md)（`TenFamilyOwnerAlignmentMatrixV1` 与 `ExactVersionCrossOwnerSignoffReceiptV1`）达成单源一致。原非权威孤立 `Storage` 行已收编至 `Owner G`（Memory Context & Storage/Context），显式补齐 `Owner C`（Agent Integration）与 `Owner A`（Architecture Governance），且每次 `验收` 状态推进均须提供覆盖全部 8 个必需签收方（`Owner I` + `Owner A, C, D, E, F, G, H`）的精确版本（`spec_git_sha` + `doc_blob_sha256`）DSSE/in-toto 签收凭据。

| 规范 Owner | 与 Owner I 的接口契约（`FGT_FAM_*` 覆盖） | 签署责任 | 可验证执行证据制品 | 验收 | 执行证明 |
|---|---|---|---|---|---|
| Owner I（主责） | 全局遗忘清单代际、防回滚锚点、下游副本治理、审计与凭证吊销（`FGT_FAM_06`、`FGT_FAM_07`、`FGT_FAM_09` 治理、`FGT_FAM_10B`） | Owner I | 清单封存、防回滚锚点验证与审计/吊销证明 | PENDING | REQUIRED |
| Owner A | 跨域架构治理、双语对等与精确版本八方签收闭环（`I-22`、`I-23`、`I-24`） | Owner A | 精确版本签收法定人数审计与双语/源版本对等记录 | PENDING | REQUIRED |
| Owner C | Agent 集成暂存缓冲、本地缓存与推理上下文装配边界失效（`FGT_FAM_05`；`I-11`、`I-12`） | Owner C | Agent 缓存/暂存清理 ACK 与推理边界失效测试 | PENDING | REQUIRED |
| Owner D | 规范遗忘操作、唯一 `ForgetFenceCursor` / `WorkItemBarrier` 权威与依赖谱系（`FGT_FAM_01`） | Owner D | Fence 线性化回执、请求/确认追踪记录及失败测试 | PENDING | REQUIRED |
| Owner E | Producer 登记、已准入工作屏障排空与编译器生命周期完成报告（`FGT_FAM_02`） | Owner E | Producer 屏障排空追踪、状态转换追踪及生命周期测试 | PENDING | REQUIRED |
| Owner F | 派生索引 / FTS5 可丢弃投影清理、`IndexWatermark` 与检索缓存失效（`FGT_FAM_03`） | Owner F | 分分区清理/重建追踪、水位校验及回归测试 | PENDING | REQUIRED |
| Owner G | Context 成员/交付协调、物理存储/WAL/介质擦除及备份/恢复隔离执行（`FGT_FAM_04`、`FGT_FAM_08`、`FGT_FAM_09` 执行；收编原孤立 `Storage`） | Owner G | Context 协调追踪、删除回执、一致性检查及恢复测试 | PENDING | REQUIRED |
| Owner H | Adapter 托管区域抑制、BMCP 线缆会话/队列覆盖与协议召回（`FGT_FAM_10A`） | Owner H | Adapter 能力/清理 ACK、BMCP 召回追踪及端到端测试 | PENDING | REQUIRED |


## Bug-07 收敛——共享 Forget 元数据与防回滚记录

全部十个域内 Forget 记录 MUST 使用同一类型化公共信封：`ForgetOperationId`、稳定 `TargetId`、精确 `ScopeRef`（租户/分区/目标范围）、D 签发的 `ForgetFenceCursor`/代际引用、`TargetSetDigest`、规范 `SourceLineageRefs`、域/动作及尝试身份、生命周期处置结果、按目标绑定的 `EvidenceRefs`。仅在涉及 Producer Work 时包含 `ProducerRegistrationHighWater`/`WorkItemBarrier`；`IndexWatermark` 仅作为 F 所有的派生投影水位。二者均不得替代或数值冒充 D Fence。域专属字段可以扩展信封，但 MUST NOT 重新定义或矛盾解释权威字段。域记录只是投影/证据项，不是新权威。

十类记录是明确的域内记录族映射，并不表示上文九个宽泛目标类别与记录一一对应。上一段定义的同一公共信封对下表每一行均为强制要求；各行专属字段只能作为附加字段：

| # | 域内记录族 | 负责规范 Owner（`Owner C–I`） | 除公共信封外必须携带的记录专属证据 |
|---:|---|---|---|
| 1 | 规范 Forget 操作与 Fence 记录（`FGT_FAM_01`） | Owner D | 不可变操作/Fence 引用、代际、抑制线性化回执及规范依赖 Lineage |
| 2 | Producer 登记与准入工作屏障记录（`FGT_FAM_02`） | Owner E（消费 Owner D 权威） | Producer 类别/实例、登记回执、`ProducerRegistrationHighWater`、`WorkItemBarrier`、工作/尝试终态处置 |
| 3 | 派生索引与检索投影记录（`FGT_FAM_03`） | Owner F | 投影身份/代际、`IndexWatermark`、清理/重建结果及源 Lineage；索引始终是可丢弃视图 |
| 4 | Context 成员关系与交付记录（`FGT_FAM_04`） | Owner G | Context 修订/快照/增量、交付意图/回执、陈旧交付取消及协调水位 |
| 5 | Adapter 托管区域记录（`FGT_FAM_10A`；Agent 暂存/缓存对齐 Owner C `FGT_FAM_05`） | Owner H（含 Owner C 负责 Agent 暂存/缓存 `FGT_FAM_05`） | 经认证的 Adapter/区域身份、声明能力、清理/隔离 ACK、会话/队列覆盖及 Owner C 推理边界清理证明 |
| 6 | Producer/Recipient 域注册表记录（`FGT_FAM_06`） | Owner I | `ProducerDomainInventoryEpoch`、注册表版本、完整且经认证的成员枚举、范围/能力覆盖及 Inventory Seal |
| 7 | 独立防回滚控制面锚定记录（`FGT_FAM_07`） | Owner I | I 控制面高水位、独立见证检查点、外部锚定回执、D Anchor 引用及完整性/审计验证 |
| 8 | 物理 Storage/介质擦除记录（`FGT_FAM_08`） | Owner G（Storage/Context；收编孤立 `Storage`） | 按主存储/副本/WAL/缓存/对象/介质记录处置、删除回执、物理后置条件或单独批准的保留例外引用 |
| 9 | 外部 Recipient、下游副本与安全审计/凭证记录（`FGT_FAM_10A` 协议 / `FGT_FAM_10B` 审计） | Owner H（BMCP 召回）/ Owner I（治理、审计与凭证吊销） | Recipient 身份、下游副本范围、交付/召回/删除回执、提供方限制、审计墓碑、凭证吊销及未解决状态 |
| 10 | Backup/副本/Restore 路径记录（`FGT_FAM_09`） | Owner G（`accountable_owner`，Storage/Context 执行）+ Owner I（`governance_owner_opt`，控制面治理） | Backup 集合/对象版本身份、隔离/到期/删除证据、Restore 路径绑定及恢复后追平证明 |

§3.1 的九个宽泛清单类别是覆盖分类，不是记录数量。派生/复制产物归入 F 或其所属 Recipient/Storage 记录；审计/可观测性引用作为证据附着于相关记录。以上十行是公共信封的完整域内记录族映射。任何记录行、Owner、成员枚举或证据绑定缺失，均构成清单缺口并阻断 Seal/Complete。

D 单独创建/推进 Forget 操作及 Fence 字段。I 单独治理独立防回滚控制面并审计 D 签发的 Anchor；I 不签发/修复 Fence。每条生效 D Fence Anchor 必须持久记录在受保护本地数据库/Backup 集合之外，并绑定经认证的 D 签发者/Lineage、租户、分区、精确目标范围、目标集摘要、D Fence 引用、完整性及审计时间。I 记录是 D Fence 的独立证据，不是第二个 Fence 代际。`ProducerDomainInventoryEpoch`、`ProducerRegistrationHighWater`、`ForgetFenceCursor`、`PermissionEpoch` 与 `IndexWatermark` 始终属于不同类型化命名空间。

各域消费者在登记、投影、清理、恢复或报告目标时均保留公共信封。字段缺失、歧义、陈旧或不匹配时结果为 `Unknown`/阻断，不得为 `Confirmed`。FTS5 及所有搜索索引都是单向可丢弃投影，MUST NOT 裁决规范存在性、Forget 完成或恢复安全性。条目可查询前，重建必须校验当前 D Fence 与 I Anchor。

共享锁键为 `(TenantId, PartitionId, ForgetTargetScopeDigest)`。租约到期/进程死亡不代表目标已关闭：接管必须使陈旧持有者失效，重新读取两个权威，协调已登记工作，并保持拒绝屏障，直到追平证明覆盖同一目标集摘要。证明绑定两个高水位引用、已应用操作、投影覆盖、零未解决目标、验证者及时间。I 控制面不可达/不可验证时，受影响目标保持 `Unknown`；读取、重建及 Restore 激活均 fail closed。
## SSOT-6 仲裁增补——统一责任域拓扑与 Phase 1 防记忆投毒最小必选子集（Issue #4247）

1. **统一 7 域运行拓扑与八方签收闭环**：`SEC13-04`（`forget-cross-domain-attestation-and-inventory-seal-contract.md`）与 `SEC12-02`（`global-forget-legal-hold-and-completion-envelope-v2-contract.md`）已与 `SEC20-05` 及本矩阵统一收敛至单一规范 `Owner A–I` 拓扑（`Owner I` 治理/验签 + 6 个执行域 `Owner C/D/E/F/G/H`，配合 `Owner A` 治理对等构成八方签收；孤立 `"Storage"` 收编至 `Owner G`，违者以 `ERR_SEC20_05_NON_CANONICAL_OWNER_ROLE` Fail-Closed 拒收）。
2. **Phase 1 防记忆投毒最小必选模型冻结（`I-12`）**：为消解三套未映射污点模型（`SEC12-03` 一维五级 `taint_class`、`#3880` 二维 FIDES 格与 `SEC20-06` `T0..T4`），Phase 1 冻结**唯一最小必选子集**：
   - **Phase 1 规范污点格**：采用 `SEC12-03` 一维全序五级 `taint_class`（`verified_internal < user_direct < tool_untrusted < external_untrusted < quarantined`），与 `SEC20-06` 建立 1 对 1 同构映射（`T0 = verified_internal`、`T1 = user_direct`、`T2 = tool_untrusted`、`T3 = external_untrusted`、`T4 = quarantined`），强制执行单调传播 `output.taint_class >= max_risk(inputs)`（`I-12a`）、压缩防洗白（`I-12b`）与推理边界 Spotlighting 隔离（`>= tool_untrusted` 严禁自动外部 URL/图片外泄，`I-12c`）。
   - **剥离至 Phase 2（移出 Phase 1 关键路径）**：重型双 LLM 交叉核验、多路径共识分类器及二维 FIDES 机密性/完整性扩展（`#3880`，其 Phase 2 完整性轴 MUST 保持与 `taint_class` 同向单调映射，严禁偏序倒置）明确延后至 Phase 2。
