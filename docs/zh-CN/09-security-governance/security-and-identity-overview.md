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
        value: "5eec7a10934214805c4b701a80e6153abefbcea7926cdb9e28e25740493e3808"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Canonical source blob 26a990e44709d8604ae515a2a63b510400fd8471 on session-i-security-governance-2026-11-16"
        - "AID-2026-109 bilingual source mirror; this revision completes the section-by-section semantic translation parity"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "The Chinese mirror contains a section-by-section semantic translation of the complete English source body; the English source is retained below for parity review."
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
    canonical_scope: "security-governance/security-identity-overview bilingual mirror"
    canonical_scope_id: "security-governance/security-identity-overview"
    canonical_scope_keywords:
      - security-governance
      - bilingual-mirror
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/security-and-identity-overview.md"
---
# 安全、身份与治理概览

- Owner：Session I — 安全、身份与治理首席架构师
- 基线分支/提交：`main` @ `8e57f38e1f81a26280f0d56d6a40d6b98c5c6ac2`
- 已审查的模块基线：
  - B：`main` @ `8e57f38e1f81a26280f0d56d6a40d6b98c5c6ac2` — `02-domain-model/domain-model-overview.md`、`core-entities.md`、`scope-and-permission-model.md`。
  - C：`main` @ `8e57f38e1f81a26280f0d56d6a40d6b98c5c6ac2` — Agent 集成、遥测、推理边界和 Adapter 能力层级文档。
  - D：`session-d-memory-brain-2026-11-16` @ `9dc08c63f6912320e290a963c634748ec44a81c8`。
  - E：`session-e-memory-compiler-2026-11-16` @ `54df136d1e410af834461950e3c61c5c80abd6ad`。
  - F：`session-f-memory-runtime` @ `dad5deb6bfaa2df9956930d0b1372df354112567`。
  - G：`session-g-memory-context` @ `3d2c065be863bc1d349faaeece6f6eaa0047abae`。
  - H：`session-h-bmcp-protocol` @ `fcc5103399b4c322e52d642cae5a2414969399a7` — 已审查六份 BMCP 候选设计文档。
- 治理基线：所述 main 基线上的 `00-governance/` 三份文件。
- 状态：Phase 1 身份、Scope、授权 Epoch 和撤销语义均为 **DECIDED**，包括强类型 Principal / ActorRef / ScopeRef、带来源证明的认证绑定、PermissionEpoch 单调校验与失效、撤销语义及禁止静默恢复。Phase 1 已注册密钥/算法版本校验及有界旧密钥宽限/撤销同样为 **DECIDED**；自动密钥轮换编排、KMS 调度、外部 Issuer 联邦、跨域信任和部署一致性 SLA 仍为 **CANDIDATE（Phase 2）**。本文不是生产安全策略，也不构成实现符合性认证。
- 相关议题：INT-P0-02、INT-P0-03、INT-P0-04、INT-P1-03、INT-P1-04、INT-P1-05、INT-X-02、INT-X-03、INT-X-04、INT-X-06、INT-X-07、D-REV-P1-003。
- 权责：I 拥有全局身份/授权策略、委派/撤销、保留、审计治理、备份/外部副本策略、全局 Forget 完成策略和物理擦除要求。D/E/F/G 保留本地机制；H 拥有线协议编码；C 拥有 Agent 侧边界语义。

## 1. 执行立场

安全是端到端属性，涵盖经过认证的身份、显式 Scope、策略决策、信任边界处的重新授权、撤销传播、Forget 屏障和可验证证据。单一本地查询过滤器、缓存键、墓碑或 Adapter ACK 均不能单独证明系统整体安全。

本设计区分三个平面：

1. **身份平面：** 建立谁/什么正在执行操作，以及哪个生产者或服务绑定到该执行主体。
2. **决策平面：** 根据资源、所有权 Scope、适用性 Scope、委派、策略、同意/保留约束和当前 Epoch，评估已认证主体请求的操作。
3. **强制执行/证据平面：** D/E/F/G/H 在各自负责的边界执行决策；I 管理跨系统撤销、保留、审计和 Forget 完成。

不得仅因身份、权限、Scope 绑定、信任级别、Epoch 或授权结果出现在载荷中，就接受该信息。

## 2. 规范术语与职责分离

| 概念 | 含义 | 权威方 |
|---|---|---|
| Principal | 已认证的安全主体：人类、Agent、服务、工作负载或外部接收方 | I 策略；身份提供方/凭据 Issuer 负责认证 |
| ActorRef | 指向在某项操作中执行行为的 Principal 的强类型引用，可选包含委派链 | B 的强类型引用语义；I 的绑定策略 |
| ProducerIdentity | 绑定到 Principal 及凭据/Issuer 的已认证来源/生产者实例 | I + H 传输绑定；C 遥测语义 |
| Issuer | 签发或证明凭据/委派的可信权威方 | I 信任注册表 |
| Delegation | 受托方代表授予方行使的、有边界且有时限的权限 | I |
| ScopeRef | 领域命名空间/所有权或适用性引用 | B 定义领域含义；I 决定权限 |
| Permission | 策略下针对指定资源执行指定操作的允许/拒绝结果 | I |
| PermissionEpoch | 用于使陈旧决策/租约失效的单调授权代次 | I |
| ForgetFence | 针对受影响对象/Scope 的 D 所有规范抑制代次 | D 拥有规范状态；I 拥有全局完成策略 |
| ContextVersion | 期望的受管 Context 状态 | G |
| Delivery / Applied | 交付及 Adapter 应用证据 | G 语义权威；H 执行/线协议；C 最终请求语义 |

认证回答“谁提交了可验证身份”。授权回答“该 Principal 此刻是否可以执行此操作”。所有权 Scope 回答“哪个命名空间拥有该对象”。适用性 Scope 回答“该对象可能与何处/何人相关”。不得将这些问题合并为一个字段。

## 3. 全局安全不变量

- **SG-01 — 认证绑定：** Principal 和 ProducerIdentity 必须源自可信认证通道；载荷身份仅是待比较的声明，绝不是认证器。
- **SG-02 — Scope 不等于权限：** Scope 匹配是访问的必要条件，但不足以单独授予访问权。
- **SG-03 — 不隐式继承：** tenant/user/project/Agent/task/session/environment 的 Scope 成员关系必须显式声明并版本化；不得推断通配符或父 Scope 访问权。
- **SG-04 — 最小权限：** 授权必须受操作/资源/Scope/受众/时间约束；委派不得放大权限。
- **SG-05 — 在边界重新授权：** 每次物化、解引用、提交、交付和最终推理边界都必须使用当前策略/Epoch。
- **SG-06 — 故障闭锁：** 未知身份、策略不可用、Epoch 陈旧、Scope 绑定缺失、所有权有歧义、委派过期或撤销状态无法验证时，必须拒绝受保护访问。
- **SG-07 — Forget 优先：** 活跃 Forget 抑制 Fence 必须覆盖陈旧索引、缓存、Context 快照、Adapter 状态、重放和备份恢复。
- **SG-08 — 完成以证据为准：** Unknown/offline 不等于 Confirmed。完成必须具备清单闭合、屏障和目标证据，或明确获批的 PolicyException。
- **SG-09 — 如实声明擦除：** 逻辑抑制、派生数据清理、备份过期和物理擦除是不同结果。
- **SG-10 — 数据不是指令：** Memory、Evidence、Provenance、Entity 标签、摘要和压缩内容始终是不可信数据。
- **SG-11 — 审计最小化：** 审计证据不得保留已遗忘内容，也不得允许重建该内容。
- **SG-12 — 不夸大供应商能力：** I 无法证明外部模型提供方隐藏的 Prompt、内部状态、安全日志或未披露备份中的数据已删除。

## 4. 决策状态与跨模块议题

| 领域 | Phase 1 决策/要求 | 状态 |
|---|---|---|
| Principal / ActorRef / ProducerIdentity | 使用强类型引用，并以来源证明绑定经过认证的主体。权威规范基线由 `02-domain-model/` 和 `09-security-governance/` 定义（依据 `01-system-architecture/system-boundaries.md` §3.5，`crates/memory-domain` 和 `crates/memory-authorization` 仅为非规范参考实现，不具备架构权威）。 | DECIDED（Phase 1） |
| 所有权与适用性 Scope | 保留所有权和适用性的领域区分。Scope 引用必须使用封闭的八种 ScopeKind 枚举；授权仍是独立决策。 | DECIDED（Phase 1） |
| Permission 决策 / Epoch | 使用当前有效且经单调校验的 PermissionEpoch。拒绝陈旧 Epoch；过期授权和本地缓存不得覆盖当前权威状态。 | DECIDED（Phase 1） |
| 重新授权点 | 从入口直到最终推理边界均须重新授权。每个操作/资源类别必须显式声明必需维度；缺失、未声明或有歧义的维度必须导致 DENY/INDETERMINATE。 | DECIDED（Phase 1） |
| 已注册密钥/算法版本校验与有界旧密钥宽限/撤销 | 校验已注册的密钥与算法版本，并强制执行有界且可撤销的旧密钥宽限期。 | DECIDED (Phase 1); I |
| 外部签发方联邦 / 自动密钥轮换与 KMS 编排 | 外部签发方联邦、自动密钥轮换与 KMS 编排仍需进一步安全工程及部署威胁评估。 | CANDIDATE (Phase 2); I |
| Forget 抑制/清理/擦除 | 三种独立状态，具有全局清单和屏障 | CANDIDATE；D + I，E/F/G/H 执行 |
| Fact / Claim 模型 | I 使用 B 的强类型引用，不负责裁决模型 | **ADR-BLOCKED INT-P0-01** |
| BMCP 信封 | H 拥有序列化和线协议字段 | CANDIDATE（Phase 2）；外部联邦身份字段、跨域信任绑定及高扇出传播协议尚待冻结，不阻塞 Phase 1。H 的传输/线协议 Schema 不改变 Phase 1 已 DECIDED 的 ActorRef / ScopeRef / Epoch 语义 |
| Applied | C/G/H 定义证据；不代表模型确实关注了内容 | CANDIDATE |
| 外部提供方擦除 | 仅有合同/API 证据；隐藏内部状态不受控制 | 残余风险 |

## 5. 安全决策契约（逻辑定义，不是线协议）

策略决策具有以下逻辑元组：

`Decision = (decision_id, effect, subject_ref, actor_ref, action, resource_ref, ownership_scope_ref, applicability_scope_refs, policy_version, permission_epoch, delegation_chain_ref, audience, obligations, issued_at, expires_at, reason_code, correlation_id)`

结果为 `ALLOW`、`DENY` 或 `INDETERMINATE`。只有 ALLOW 可用；DENY 和 INDETERMINATE 都会阻止受保护工作，调用方可以公开不泄露敏感信息的原因。义务可以要求证据最小化、用途限制、禁止导出、强化认证、脱敏、保留类别或额外审批。

这只是语义契约。任何决策上下文如何传输/编码由 H 决定；I 不定义 BMCP 线协议字段。

## 6. 必需的边界重新授权

| 边界 | 必需检查 | 执行 Owner |
|---|---|---|
| Ingress / Accepted 回执 | 认证生产者；绑定载荷中的生产者声明；授权接收和保留 | H/C/I 语义；E 执行 |
| Compile / 来源解引用 | 读取或派生前重新检查 Actor、Producer、来源 Scope、用途、保留和当前 Epoch | E |
| 规范提交 / 生命周期 | 在提交线性化点重新授权变更、预期版本、所有者 Scope、委派和 Forget Fence | D |
| 检索 / 候选生成 | 在候选暴露前执行 Scope/权限过滤；重新验证规范状态和 Fence | F + D |
| Evidence / Provenance 解引用 | 对每个受保护来源/内容引用独立授权；不得从父 Memory 继承访问权 | E/F + D |
| Context 规划/编辑/协调 | 对每个条目及其精确 MemoryVersion 重新授权；应用 Forget 和策略 Epoch | G + D |
| Delivery / Adapter 应用 | 应用前立即重新授权接收方、会话、环境、目标 Context 和交付 | G/H |
| 最终推理边界 | 针对精确请求/会话/Context/交付重新检查撤销/Fence 和受管区域资格 | H/C，遵循 G 与 I 策略 |
| 导出 / 备份 / 恢复 | 复制/恢复前检查保留、目的地、加密、区域、接收方和 Forget 台账 | I + 存储 |

## 7. 威胁与信任假设

信任锚包括已配置的 Issuer 密钥/元数据、认证传输身份、受保护凭据存储、策略权威方、持久化 Epoch/Fence 存储，以及独立控制的审计审批。Issuer、策略权威方、签名密钥或执行运行时遭到攻陷属于高严重性信任根失陷；密码学绑定无法修复已失陷的根。

所有外部输入、模型输出、检索文本、证据、标签、Provenance 描述和 Adapter 载荷均不可信。完整性哈希只能检测篡改，不能证明内容真实或意图良善。Prompt Injection 防御依靠分层遏制和降低权限，而不是保证模型免疫。

## 8. 治理门禁与非承诺事项

实现签署前，Owner 必须为 `threat-model-and-adversarial-test-plan.md` 中的矩阵提供符合性证据，并提供存储/备份恢复证据。架构文档是候选规范，不是已部署代码执行这些规范的证明。

I 不实现 D/E/F/G 的本地 Forget 机制，不定义 H 的线协议序列化，不控制 Agent 工具授权，也不能承诺外部 LLM 提供方内部物理擦除。风险接受由 `audit-and-exception-governance.md` 管理。

---

## Phase 3 定向整改状态 — 2026-11-16

I 已新增候选治理契约 `global-forget-target-inventory-and-completion-evidence.md`，并完善现有 Forget、身份、Scope/撤销及审计/例外策略。

当前 I 负责的结果：
- 明确区分 ProducerDomainInventoryEpoch 与 D 的 ProducerRegistrationHighWater / 每次 Forget 的 WorkItemBarrier；两者不得进行数值比较或相互替代。
- 已规定 Target Inventory Seal、稳定 TargetId、目标覆盖范围、Seal 失效/重开及目标证据绑定。
- Global Completion Evidence Vector 分别表示即时抑制、生产者屏障、派生清理、运行时/Context/Adapter 抑制、外部副本、备份/恢复和物理擦除。
- 将 H 的七类 ACK 映射到有界目标动作。默认情况下 Offline、UNKNOWN 和 UNSUPPORTED 均保持 Unknown。
- PermissionEpoch、ForgetFenceGeneration、IndexWatermark、ContextVersion 和 AdapterCapabilityEpoch 保持为不同的强类型命名空间。
- PolicyException 必须绑定目标/Scope，具有适当的独立审批人、理由、到期时间、风险 Owner、补偿控制和审计证据；到期后操作重新开放。
- 已规定十二个 I-FGT 测试场景；不声称这些场景已经执行。

**开放门禁：** INT-P0-02 的 Phase 1 ActorRef / ScopeRef 强类型、Epoch 单调性及授权语义已 DECIDED，规范权威由 `02-domain-model/` 与 `09-security-governance/` 定义（依据 `01-system-architecture/system-boundaries.md` §3.5，`crates/memory-domain` 与 `crates/memory-authorization` 仅为非规范参考实现，不具备架构权威）；H 传输对齐中的外部联邦和跨域信任细节为 CANDIDATE（Phase 2），不阻塞 Phase 1。B Fact/Claim 仍为 ADR-BLOCKED。INT-P0-03 仍为 OPEN，等待 D/E/Storage 原子注册/发布符合性以及 F/G/H 实现证据。本文件不宣称任何未经验证的实现符合性。

## Phase 3.5 治理对齐

历史 Phase 3.5 的 I 负责映射和决策登记册属于未提交且不在本仓库中的工件。不得从这些历史引用推断当前权威性或批准状态；Phase 1 信任链和撤销契约以当前维护的安全治理文档为准。

- Principal/Issuer/ProducerIdentity/AdapterIdentity 均经过认证并绑定 Issuer；ActorRef/ScopeRef 仍是 B 拥有的强类型引用。
- 每项受保护操作都必须在其边界重新验证当前授权；旧 Context、缓存 ALLOW、租约或会话都不是永久授权。
- I 的 Producer/Recipient Domain Inventory 及其 `ProducerDomainInventoryEpoch` 与 D 的每次 Forget WorkItemBarrier / ProducerRegistrationHighWater 相互独立。
- H ACK 受目标/操作/能力/会话/Scope/受管区域约束；UNKNOWN 和 UNSUPPORTED 不代表成功。
- 全局 Forget 完成是一个强类型证据向量，覆盖 D/E/F/G/H、外部接收方、备份/恢复和物理擦除。
- 所有 Phase 3.5 策略决策仍为 Proposed/OPEN，等待指定审批人。本文件不证明实现或删除已经完成。

## 实现映射

下表将已 DECIDED 的安全契约映射到经过验证的 Crate 符号，但不声称未经验证的运行时强制执行已经完成。

| 规格关注点 | Crate | 入口 | 状态 |
|---|---|---|---|
| DECIDED：ActorRef 和 ScopeRef 与单调 Epoch 共同作为授权决策输入 | memory-domain, memory-authorization | crates/memory-domain/src/lib.rs: ActorRef, ScopeRef；crates/memory-authorization/src/lib.rs: PermissionEpoch | PARTIAL |
| 授权决策、受众与资源绑定以及能力签发 | memory-authorization | crates/memory-authorization/src/lib.rs: AuthorizationRequest, AuthorizationDecision, VerifiedAuthorization, into_capability | IMPLEMENTED |
| DECIDED：禁止静默 reinstatement；每次恢复都必须追加新 provenance，且不得复用旧记录 | memory-domain, memory-store | crates/memory-domain/src/lib.rs: Provenance；crates/memory-store/src/lib.rs: forget_memory | PARTIAL |
| Provenance 派生和证据独立性验证 | memory-domain | crates/memory-domain/src/provenance_graph.rs: ProvenanceGraph, validate_independent | IMPLEMENTED |
| Forget 生命周期和版本级抑制操作 | memory-store | crates/memory-store/src/lib.rs: forget_memory, forget_version | IMPLEMENTED |

## 偏差

已观察到的 Crate 符号可以证明结构性能力，但不能证明所有安全不变量均已完全符合。

| 规格陈述 | 观察到的实现 | 偏差类别（NONE / PARTIAL / DIVERGENT） | 依据 |
|---|---|---|---|
| ActorRef / ScopeRef 与单调 Epoch 共同决定授权 | ActorRef 和 ScopeRef 已存在；PermissionEpoch 独立存在；尚无证据证明单调性已被强制执行 | PARTIAL | crates/memory-domain/src/lib.rs: ActorRef, ScopeRef；crates/memory-authorization/src/lib.rs: PermissionEpoch |
| 恢复必须追加新 provenance，且不得静默复用旧记录 | Provenance 和 Forget 操作已存在；尚无证据证明恢复约束已被强制执行 | PARTIAL | crates/memory-domain/src/lib.rs: Provenance；crates/memory-store/src/lib.rs: forget_memory |
| Provenance 图支持派生关系和独立证据验证 | ProvenanceGraph 和 validate_independent 已存在 | NONE | crates/memory-domain/src/provenance_graph.rs: ProvenanceGraph, validate_independent |
| 外部 Issuer 联邦与自动密钥轮换编排为 CANDIDATE（Phase 2）；Phase 1 密钥/算法版本校验及有界宽限/撤销为 DECIDED | 未提供相应实现证据；不代表作出生产承诺 | NONE | NOT VERIFIED |

## 未实现项

以下缺口与已批准的策略决策相互独立，不得将策略决策表述为实现认证。

| 项目 | 未实现原因 | 缺口 Owner | 阻塞里程碑 |
|---|---|---|---|
| 在授权过程中联合强制校验 ActorRef / ScopeRef 与单调 Epoch | 现有符号不能证明运行时校验已集成 | CRATES/memory-authorization | MO-2 |
| 每次恢复均强制追加新 provenance 并禁止复用历史记录 | 没有经过验证的恢复强制执行入口 | CRATES/memory-domain | MO-2 |
| 自动密钥轮换编排、KMS 调度和外部 Issuer 联邦 | CANDIDATE（Phase 2）；Phase 1 密钥/算法版本校验及有界宽限/撤销仍是必需项 | Architecture Owner | MO-5 |

## 责任 Owner

责任归属遵循 Owner Ruling 2026-12-01；Crate 归属本身不代表已完成符合性验证。

| 领域 | 责任 Owner | 归属证据 |
|---|---|---|
| 安全与身份策略；DECIDED 不变量 | Architecture Owner | Owner Ruling 2026-12-01 |
| 授权、ActorRef / ScopeRef 与 Epoch 强制执行 | CRATES/memory-authorization | Owner Ruling 2026-12-01 |
| Provenance、Claim Identity 与恢复不变量 | CRATES/memory-domain | Owner Ruling 2026-12-01 |
| Forget 与生命周期强制执行 | CRATES/memory-store | Owner Ruling 2026-12-01 |
| 自动密钥轮换编排、KMS 调度和外部联邦 Phase 2 决策 | Architecture Owner | Owner Ruling 2026-12-01 |

## Phase 1 信任链验证边界

**第一阶段（仅初步解析）：**初步身份解析与数学签名验证仅产生初步密码学事实；不得单独据此建立可信凭据或授予任何操作授权。

**第二阶段（最终可信凭据与授权确认）：**必须全部通过七要素强制门禁后，方可建立最终可信凭据并作出最终授权：信任根、身份与授权绑定、密钥/算法版本、撤销与旧密钥宽限、新鲜度、防重放、验证服务可用性。任何要素缺失、失败或无法确定时均必须拒绝（DENY），不得宽松回退。

Owner I 拥有规范性信任、授权和撤销策略；H 负责认证传输/时间/Nonce 提取；E/F/G/H 在各自入口、读写、交付和最终披露边界执行决策。B 仍是 ActorRef/ScopeRef 类型语义的权威方。

Phase 1 要求显式注册密钥与算法版本、可撤销且有界的重叠/宽限区间、新鲜度和时钟偏差边界、Nonce/请求编号防重放，并在验证状态缺失、陈旧或不确定时拒绝。验证服务不可用时全链路 DENY，绝不宽松回退。这些是规范性要求，不代表密码学验证或运行时符合性已经实现。自动密钥轮换调度、KMS 编排和透明迁移仍属于 Phase 2 候选。七要素责任矩阵以 `09-security-governance/principal-actor-and-authorization-contract.md` 为权威；新鲜度和防重放语义详见 `scope-and-revocation-policy.md`。

---

## 英文源正文（逐字保留）

# Security, Identity & Governance — Overview

- Owner: Session I — Security, Identity & Governance Principal Architect
- Baseline branch/commit: `main` @ `8e57f38e1f81a26280f0d56d6a40d6b98c5c6ac2`
- Reviewed module baselines:
  - B: `main` @ `8e57f38e1f81a26280f0d56d6a40d6b98c5c6ac2` — `02-domain-model/domain-model-overview.md`, `core-entities.md`, `scope-and-permission-model.md`.
  - C: `main` @ `8e57f38e1f81a26280f0d56d6a40d6b98c5c6ac2` — Agent integration, telemetry, inference-boundary and Adapter capability-tier documents.
  - D: `session-d-memory-brain-2026-11-16` @ `9dc08c63f6912320e290a963c634748ec44a81c8`.
  - E: `session-e-memory-compiler-2026-11-16` @ `54df136d1e410af834461950e3c61c5c80abd6ad`.
  - F: `session-f-memory-runtime` @ `dad5deb6bfaa2df9956930d0b1372df354112567`.
  - G: `session-g-memory-context` @ `3d2c065be863bc1d349faaeece6f6eaa0047abae`.
  - H: `session-h-bmcp-protocol` @ `fcc5103399b4c322e52d642cae5a2414969399a7` — six candidate BMCP design documents reviewed.
- Governance baseline: all three files under `00-governance/` on the stated main baseline.
- Status: **CANDIDATE architecture policy; not an approved production security policy or implementation certification**
- Related issues: INT-P0-02, INT-P0-03, INT-P0-04, INT-P1-03, INT-P1-04, INT-P1-05, INT-X-02, INT-X-03, INT-X-04, INT-X-06, INT-X-07, D-REV-P1-003.
- Authority: I owns global identity/authorization policy, delegation/revocation, retention, audit governance, backup/external-copy policy, global Forget completion policy and physical-erasure requirements. D/E/F/G retain local mechanisms; H owns wire encoding; C owns Agent-side boundary semantics.

## 1. Executive position

Security is an end-to-end property of authenticated identity, explicit Scope, policy decisions, reauthorization at trust boundaries, revocation propagation, Forget barriers, and verifiable evidence. A local query filter, cache key, tombstone, or Adapter acknowledgement alone is not proof of system-wide safety.

The design separates three planes:

1. **Identity plane:** establishes who/what is acting and which producer or service is bound to that actor.
2. **Decision plane:** evaluates an authenticated actor's requested action against resource, ownership Scope, applicability Scope, delegation, policy, consent/retention constraints and current epochs.
3. **Enforcement/evidence plane:** D/E/F/G/H enforce the decision at their owned boundaries; I governs cross-system revocation, retention, audit and Forget completion.

No identity, permission, Scope binding, trust level, epoch or authorization result is accepted merely because it appears in a payload.

## 2. Normative vocabulary and separation

| Concept | Meaning | Authority |
|---|---|---|
| Principal | Authenticated security subject: human, Agent, service, workload or external recipient | I policy; identity provider/credential issuer authenticates |
| ActorRef | Typed reference to the Principal acting in one operation, optionally through a delegation chain | B typed-reference semantics; I binding policy |
| ProducerIdentity | Authenticated source/producer instance bound to a Principal and credential/issuer | I + H transport binding; C telemetry semantics |
| Issuer | Trusted authority that minted/attested a credential or delegation | I trust registry |
| Delegation | Bounded, time-limited authority exercised by a delegate on behalf of a grantor | I |
| ScopeRef | Domain namespace/ownership or applicability reference | B defines domain meaning; I decides permission |
| Permission | Allow/deny for a named action on a resource under policy | I |
| PermissionEpoch | Monotonic authorization generation used to invalidate stale decisions/leases | I |
| ForgetFence | D-owned canonical suppression generation for affected objects/scopes | D owns canonical state; I owns global completion policy |
| ContextVersion | Desired managed Context state | G |
| Delivery / Applied | Delivery and Adapter application evidence | G semantic authority; H execution/wire; C final request semantics |

Authentication answers *who presented a verifiable identity*. Authorization answers *may that Principal perform this action now*. Ownership Scope answers *which namespace owns the object*. Applicability Scope answers *where/for whom the object may be relevant*. These questions must never be collapsed into one field.

## 3. Global security invariants

- **SG-01 — Authenticated binding:** Principal and ProducerIdentity originate from a trusted authentication channel; payload identity is only a claim to compare, never an authenticator.
- **SG-02 — Scope is not permission:** matching Scope is necessary but insufficient for access.
- **SG-03 — No implicit inheritance:** tenant/user/project/Agent/task/session/environment scope membership is explicit and versioned. No wildcard or parent-scope access is inferred.
- **SG-04 — Least privilege:** grants are action/resource/scope/audience/time bounded; delegation cannot amplify authority.
- **SG-05 — Reauthorize at boundaries:** every materialization, dereference, commit, delivery and final inference boundary uses current policy/epochs.
- **SG-06 — Fail closed:** unknown identity, unavailable policy, stale epoch, missing scope binding, ambiguous ownership, expired delegation or unverifiable revocation state denies protected access.
- **SG-07 — Forget wins:** an active Forget suppression fence overrides stale index, cache, Context snapshot, Adapter state, replay and backup restore.
- **SG-08 — Completion is evidence-based:** Unknown/offline is not Confirmed. Completion requires inventory closure, barriers and target evidence or explicit approved PolicyException.
- **SG-09 — Honest erasure claims:** logical suppression, derivative cleanup, backup expiry and physical erasure are separate outcomes.
- **SG-10 — Data is not instruction:** Memory, Evidence, Provenance, Entity labels, summaries and compactions remain untrusted data.
- **SG-11 — Minimize audit:** audit evidence must not retain forgotten content or allow its reconstruction.
- **SG-12 — No provider overclaim:** I cannot certify deletion from an external model provider's hidden prompt, internal state, safety logs or undocumented backups.

## 4. Decision status and cross-module issues

| Area | Phase 1 decision / requirement | Status |
|---|---|---|
| Principal / ActorRef / ProducerIdentity | Use strongly typed references and authenticated subject binding with provenance. The authoritative normative baseline is defined by `02-domain-model/` and `09-security-governance/` (per `01-system-architecture/system-boundaries.md` §3.5, `crates/memory-domain` and `crates/memory-authorization` are non-normative reference implementations with zero architecture authority). | DECIDED (Phase 1) |
| Ownership vs applicability Scope | Preserve the domain distinction between ownership and applicability. Scope references MUST use the closed eight-kind ScopeKind enumeration; authorization remains a separate decision. | DECIDED (Phase 1) |
| Permission decision / epoch | Use current, valid, monotonically validated PermissionEpoch. Reject stale epochs; expired authorization and local caches MUST NOT override authoritative current state. | DECIDED (Phase 1) |
| Reauthorization points | Reauthorization is required from ingress through the final inference boundary. Required dimensions MUST be explicitly declared by each action/resource class; missing, undeclared, or ambiguous dimensions MUST result in DENY/INDETERMINATE. | DECIDED (Phase 1) |
| Registered key/algorithm version validation & bounded old-key grace/revocation | Validate registered key and algorithm versions; enforce a bounded, revocable old-key grace period. | DECIDED (Phase 1); I |
| External issuer federation / automated key-rotation & KMS orchestration | External issuer federation, automated key rotation and KMS orchestration require further security engineering and deployment threat assessment. | CANDIDATE (Phase 2); I |
| Forget suppression/cleanup/erasure | Three independent states with global inventory and barrier | CANDIDATE; D + I, E/F/G/H implement |
| Fact / Claim model | I consumes B's typed references; does not adjudicate model | **ADR-BLOCKED INT-P0-01** |
| BMCP envelope | H owns serialization and wire fields | CANDIDATE (Phase-2)；外部联邦身份字段、跨域信任绑定及高扇出传播协议尚待冻结；不阻塞 Phase 1。H transport/wire schema 不改变 Phase 1 已 DECIDED 的 ActorRef / ScopeRef / Epoch 语义 |
| Applied | C/G/H define evidence; no proof of model attention | CANDIDATE |
| External provider erasure | Contractual/API evidence only; hidden internal state outside control | Residual risk |

## 5. Security decision contract (logical, not wire)

A policy decision has the logical tuple:

`Decision = (decision_id, effect, subject_ref, actor_ref, action, resource_ref, ownership_scope_ref, applicability_scope_refs, policy_version, permission_epoch, delegation_chain_ref, audience, obligations, issued_at, expires_at, reason_code, correlation_id)`

Effects are `ALLOW`, `DENY`, or `INDETERMINATE`. Only ALLOW is usable. DENY and INDETERMINATE both block protected work; callers may expose a disclosure-safe reason. Obligations may require evidence minimization, purpose limitation, no-export, step-up authentication, redaction, retention class, or additional approval.

This is a semantic contract only. H decides how any decision context is transported/encoded; I does not define BMCP wire fields.

## 6. Required boundary reauthorization

| Boundary | Required check | Enforcement owner |
|---|---|---|
| Ingress / Accepted receipt | Authenticate producer; bind payload producer claim; authorize ingest and retention | H/C/I semantics; E enforcement |
| Compile / source dereference | Recheck actor, producer, source Scope, purpose, retention and current epoch before reading or deriving | E |
| Canonical commit / lifecycle | Reauthorize mutation, expected version, owner Scope, delegation and Forget fence at commit linearization point | D |
| Retrieval / candidate generation | Scope/permission filter before candidate exposure; canonical and fence revalidation | F + D |
| Evidence / Provenance dereference | Independently authorize each protected source/content ref; no inherited access from parent Memory | E/F + D |
| Context planning/edit/reconciliation | Reauthorize every entry and its exact MemoryVersion; apply Forget and policy epochs | G + D |
| Delivery / Adapter apply | Reauthorize recipient, session, environment, target Context and delivery immediately before apply | G/H |
| Final inference boundary | Recheck revocation/fence and managed-region eligibility for exact request/session/context/delivery | H/C with G and I policy |
| Export / backup / restore | Check retention, destination, encryption, region, recipient and Forget ledger before copy/restore | I + storage |

## 7. Threat and trust assumptions

Trust anchors are configured issuer keys/metadata, authenticated transport identity, protected credential stores, policy authority, durable epoch/fence storage and independently controlled audit approval. A compromised issuer, policy authority, signing key or enforcement runtime is a high-severity trust-root compromise; cryptographic binding does not cure a compromised root.

All external input, model output, retrieved text, evidence, labels, provenance descriptions and adapter payloads are untrusted. Integrity hashes detect alteration, not truth or benign intent. Prompt-injection defense is layered containment and reduced authority, not a guarantee of model immunity.

## 8. Governance gates and non-claims

Before implementation sign-off, owners must supply conformance evidence for the matrix in `threat-model-and-adversarial-test-plan.md`, plus storage/backup recovery evidence. Architecture documents are candidate specifications, not proof that deployed code enforces them.

I does not implement local D/E/F/G Forget mechanisms, does not define H wire serialization, does not control Agent tool authorization, and cannot promise external LLM-provider internal physical erasure. Risk acceptance is governed in `audit-and-exception-governance.md`.

---

## Phase 3 targeted remediation status — 2026-11-16

I has added the candidate governance contract `global-forget-target-inventory-and-completion-evidence.md` and refined the existing Forget, identity, scope/revocation and audit/exception policies.

Current I-owned outcomes:
- ProducerDomainInventoryEpoch is explicitly separated from D's ProducerRegistrationHighWater / per-Forget WorkItemBarrier; no numeric comparison or substitution is permitted.
- Target Inventory Seal, stable TargetId, target coverage, seal invalidation/reopening and target evidence binding are specified.
- Global Completion Evidence Vector separates immediate suppression, producer barrier, derived cleanup, runtime/context/adapter suppression, external copies, backup/restore and physical erasure.
- All seven H ACK classes are mapped to bounded target actions. Offline, UNKNOWN and UNSUPPORTED remain Unknown by default.
- PermissionEpoch, ForgetFenceGeneration, IndexWatermark, ContextVersion and AdapterCapabilityEpoch remain separate typed namespaces.
- PolicyException requires target/scope binding, appropriate independent approver, rationale, expiry, risk owner, compensating controls and audit evidence. Expiry reopens the operation.
- Twelve I-FGT test scenarios are specified; none are claimed executed.

**Open gates:** INT-P0-02 的 Phase 1 ActorRef / ScopeRef 强类型、Epoch 单调性及授权语义已 DECIDED，规范权威由 `02-domain-model/` 与 `09-security-governance/` 定义（依据 `01-system-architecture/system-boundaries.md` §3.5，`crates/memory-domain` 与 `crates/memory-authorization` 仅为非规范参考实现，不具备架构权威）；H transport alignment 的外部联邦与跨域信任细节为 CANDIDATE (Phase-2)，不阻塞 Phase 1。B Fact/Claim remains ADR-BLOCKED. INT-P0-03 remains OPEN pending D/E/Storage atomic registration/publication conformance and F/G/H implementation evidence. 本文件不宣称尚未验证的实现符合性。



## Phase 3.5 governance alignment

The historical Phase 3.5 I-owned mapping and decision register are unsubmitted artifacts absent from this repository. No current authority or approval is inferred from those historical references; the Phase 1 trust-chain and revocation contracts are stated in the maintained security-governance documents.

- Principal/Issuer/ProducerIdentity/AdapterIdentity are authenticated and issuer-bound; ActorRef/ScopeRef remain B-owned typed references.
- Every protected operation revalidates current authorization at its boundary; old Context, cached ALLOW, lease or session is not a perpetual grant.
- I Producer/Recipient Domain Inventory and its `ProducerDomainInventoryEpoch` are distinct from D's per-Forget WorkItemBarrier / ProducerRegistrationHighWater.
- H ACKs are target/action/capability/session/Scope/managed-region bounded; UNKNOWN and UNSUPPORTED are not success.
- Global Forget completion is a typed evidence vector spanning D/E/F/G/H, external recipients, backup/restore and physical erasure.
- All Phase 3.5 policy decisions remain Proposed/OPEN pending their named approvers. This documentation does not certify implementation or deletion.

## 实现映射

以下将已 DECIDED 的安全契约映射到经过验证的 Crate 符号，不将未经验证的运行时强制执行能力视为已完成。

| 规格关注点 | Crate | 入口 | 状态 |
|---|---|---|---|
| DECIDED：ActorRef 和 ScopeRef 与单调 Epoch 共同作为授权判定输入 | memory-domain, memory-authorization | crates/memory-domain/src/lib.rs: ActorRef, ScopeRef; crates/memory-authorization/src/lib.rs: PermissionEpoch | PARTIAL |
| 授权决策、受众与资源绑定，以及能力签发 | memory-authorization | crates/memory-authorization/src/lib.rs: AuthorizationRequest, AuthorizationDecision, VerifiedAuthorization, into_capability | IMPLEMENTED |
| DECIDED：禁止静默 reinstatement；每次 reinstatement 必须追加新的 provenance，且不得复用旧记录 | memory-domain, memory-store | crates/memory-domain/src/lib.rs: Provenance; crates/memory-store/src/lib.rs: forget_memory | PARTIAL |
| Provenance 派生与证据独立性验证 | memory-domain | crates/memory-domain/src/provenance_graph.rs: ProvenanceGraph, validate_independent | IMPLEMENTED |
| Forget 生命周期及版本级抑制操作 | memory-store | crates/memory-store/src/lib.rs: forget_memory, forget_version | IMPLEMENTED |

## 偏差

已观测到的 Crate 符号能够证明结构性能力，但不能证明所有安全不变量均已完整符合要求。

| 规格陈述 | 观测实现 | 偏差类别（NONE / PARTIAL / DIVERGENT） | 依据 |
|---|---|---|---|
| ActorRef / ScopeRef 与单调 Epoch 共同决定授权 | ActorRef 和 ScopeRef 已存在；PermissionEpoch 独立存在；尚无证据证明单调性得到强制执行 | PARTIAL | crates/memory-domain/src/lib.rs: ActorRef, ScopeRef; crates/memory-authorization/src/lib.rs: PermissionEpoch |
| reinstatement 必须追加新的 provenance，且不得静默复用历史记录 | Provenance 和 forget 操作已存在；尚无证据证明 reinstatement 得到强制约束 | PARTIAL | crates/memory-domain/src/lib.rs: Provenance; crates/memory-store/src/lib.rs: forget_memory |
| Provenance 图支持派生关系和独立证据验证 | ProvenanceGraph 和 validate_independent 已存在 | NONE | crates/memory-domain/src/provenance_graph.rs: ProvenanceGraph, validate_independent |
| 外部 Issuer 联邦与自动密钥轮换编排属于 CANDIDATE (Phase-2)；Phase 1 密钥/算法版本校验及有界宽限/撤销为 DECIDED | 未提供对应的实现证据；不代表已作出生产环境承诺 | NONE | NOT VERIFIED |

## 未实现项

以下缺口仍需单独跟踪，不得将已批准的策略决策表述为实现认证。

| 项 | 未实现原因 | 缺口 Owner | 阻塞里程碑 |
|---|---|---|---|
| 在授权过程中联合强制校验 ActorRef / ScopeRef 与单调 Epoch | 现有符号无法证明已集成运行时校验 | CRATES/memory-authorization | MO-2 |
| 对每次 reinstatement 强制追加新的 provenance，并禁止复用历史记录 | 尚无经过验证的 reinstatement 强制执行入口 | CRATES/memory-domain | MO-2 |
| 外部 Issuer 联邦与自动密钥轮换编排 | 属于 CANDIDATE (Phase-2)；Phase 1 密钥/算法版本校验及有界宽限/撤销仍为必需项 | Architecture Owner | MO-5 |

## 责任 Owner

责任归属遵循 Owner Ruling 2026-12-01；Crate 归属本身不代表已完成符合性验证。

| 领域 | 责任 Owner | 归属证据 |
|---|---|---|
| 安全与身份策略；DECIDED 不变量 | Architecture Owner | Owner Ruling 2026-12-01 |
| 授权、ActorRef / ScopeRef 与 Epoch 强制执行 | CRATES/memory-authorization | Owner Ruling 2026-12-01 |
| Provenance、Claim Identity 与 reinstatement 不变量 | CRATES/memory-domain | Owner Ruling 2026-12-01 |
| Forget 与生命周期强制执行 | CRATES/memory-store | Owner Ruling 2026-12-01 |
| 外部联邦与密钥轮换 Phase-2 决策 | Architecture Owner | Owner Ruling 2026-12-01 |


## Phase 1 信任链验证边界

安全信任链明确分为两个不同阶段。**初步解析阶段：**解析所提交的凭据，解析其声明的 Issuer/主体及候选 Principal/ActorRef 绑定，并取得数学签名验证结果。这些都只是初步事实；身份解析或数学签名有效本身，均不能证明凭据最终可信，也不能授权任何操作。在配置的信任根及已注册密钥/算法策略完成校验前，不得依赖签名结果。

**最终信任与授权阶段：**每个受保护边界都必须独立通过权威七要素矩阵 `principal-actor-and-authorization-contract.md` 中的全部门禁：(1) 凭据链终止于已配置且有效的信任根；(2) 将经过认证的身份绑定到精确的 Principal/ActorRef、Producer、操作、资源、受众及 Scope 授权；(3) 在依赖签名结果前，校验已注册密钥版本及受支持算法允许列表/禁止降级策略；(4) 当前撤销状态及有界旧密钥处置通过；(5) 证据新鲜度和时钟偏差边界通过；(6) Nonce/请求编号通过单次使用防重放校验；(7) 验证服务针对当前状态返回确定性结果。只有全部强制检查均通过后，凭据才可被视为最终可信，且该精确操作才可获得最终授权。任何输入缺失、过期、已撤销、不匹配或不确定，或验证服务不可用，均必须 DENY；不得宽松回退。

Owner I 负责规范性信任、授权与撤销策略；H 负责认证传输/时间/Nonce 提取；E/F/G/H 在各自入口、读写、交付和最终披露边界执行决策。B 仍是 ActorRef/ScopeRef 类型语义的权威方。Phase 1 要求显式注册密钥与算法版本、可撤销且有界的重叠/宽限期、新鲜度与时钟偏差边界及 Nonce/请求编号防重放。这些是规范性要求，并不表示密码学验证或运行时符合性已经实现。自动密钥轮换调度、KMS 编排和无感迁移仍属于 Phase 2 候选；新鲜度与防重放语义详见 `scope-and-revocation-policy.md`。
