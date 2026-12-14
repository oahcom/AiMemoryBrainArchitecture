---
document_metadata:
  domain: domain-model
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Under-Review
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
      last_verified_date: "2026-12-09"
      last_verification_note: "Issue #3148 Phase 2+ 纯架构中文镜像初稿，待 Owner B/D 审查。"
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
    canonical_scope: "Phase 2+ formal belief revision (AGM/ATMS) and three-stage zero-leakage evidence retraction protocol."
    canonical_scope_id: "domain-model/belief-revision-and-evidence-retraction-protocol"
    canonical_scope_keywords:
      - belief-revision
      - evidence-retraction
      - provenance-semirings
      - grade-evidence-levels
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "02-domain-model/belief-revision-and-evidence-retraction-protocol.md"
    en: "docs/en/02-domain-model/belief-revision-and-evidence-retraction-protocol.md"
    zh-CN: null
---
# 形式化信仰修正与证据撤回三段式零泄漏协议

- 文档 ID：DOMAIN-BELIEF-REVISION-001
- 版本：0.1
- 源规范：[规范性原文](../../../02-domain-model/belief-revision-and-evidence-retraction-protocol.md)
- 源版本：7d8276952f77af4e31e7a40d0806bd7cd323cab8
- 对应英文：[Belief Revision and Evidence Retraction Protocol](../../en/02-domain-model/belief-revision-and-evidence-retraction-protocol.md)
- 状态：Under-Review（Phase 2+ / 研究储备；Issue #3148）
- Owner：Memory Domain Model（Owner B），协同 Memory Brain（Owner D）

## 1. 目的、范围与阶段边界
本规范解决 `#3141` 暴露的 `phase-1-domain-model-freeze.md`（要求原子撤回提交）与 `core-entities.md` §8（单事务不级联）之间的根本张力。跨分区强同步长锁会引发死锁风险，而普通异步队列会在传播窗口期泄漏过期推论（分布式 Zanzibar New Enemy Problem）。
本协议严格定性为 **Phase 2+ / 研究储备**，不纳入 Phase 1 Local-first 必选收口范围。任何实现不得（MUST NOT）将本领域契约绑定至具体运行时 crate（`crates/**`）、`turmoil` 或 FUSE 机制。`03-memory-brain` 的跨层运行时执行引用这些不变量，且不改变 Phase 1 契约。

## 2. 理论基线与 GRADE 证据等级
- **MemTX（`arXiv:2607.23929`）**：`Causally-stable-read` 隔离级与全局不变量 G3（不存在祖先已撤销但自身仍处于 `committed` 或 `action-safe` 的可达状态）。
- **经典 ATMS（de Kleer）与 Provenance Semirings（Green 等），并由 StateGraph / Dependency-Aware State Revision（`arXiv:2611.02912`）扩展**：经典 ATMS 与 Provenance Semirings 定义析取最小根支撑环境 `(e1 ⊗ e2) ⊕ e3` 以保护由存活替代路径支撑的结论免于过度坍塌，而 `arXiv:2611.02912` 专门对应面向依赖感知智能体状态修正的 StateGraph / Dependency-Aware State Revision（DASR）。
- **Nous（`arXiv:2606.22030`）+ MemLineage（`arXiv:2605.14421`）**：来源封顶贝叶斯更新 `r_eff = min(provenance_cap(channel), content_epistemic(text))` 与污点上限传递，防止低信源洪水覆盖与摘要洗白。
- **TOKI（`arXiv:2606.06240`）+ DCM（`arXiv:2611.40585`）**：时序先于权威，同级冲突强制置 `QUARANTINED`（排除静默 LWW）并写双行审计，只读派生证书探针用于检测外部世界静默漂移。
- **GRADE 证据等级：** 逐链接 `EvidenceAssessment.strength_tier` 字段及封闭四级枚举 `HIGH | MODERATE | LOW | INSUFFICIENT` 遵循 `epistemic-and-temporal-semantics.md` §4.1（Issue #3214 / `COG-20261209-01`）；每个派生节点另行携带聚合 GRADE 等级，撤回后依据存活 `support_envs` 与 `effective_trust_cap` 重算。撤回重算必须（MUST）将派生 GRADE 等级下调至存活环境所能支撑的最高等级。

## 2.1 Epoch 比较域
共享比较类型定义为 `TenantEpoch`，即绑定不可变 `tenant_id` 的无符号 64 位整数（`uint64`）。`ClientZookieEpoch`、`GlobalRevocationEpoch` 和 `VerifiedAtEpoch` 是同一 `TenantEpoch` 值的语义包装类型，并非各自独立递增的计数器。每个持久化值及每个签名 zookie 必须（MUST）保留其 `tenant_id` 绑定；比较无符号数值前必须（MUST）先确认租户一致。
每个租户持久化且可串行化的 `TenantEpochAuthority` 是唯一分配者和线性化权威，为所有与派生 Fact 相关的已提交因果变更（包括每次已提交撤回）分配一个严格递增序列，并覆盖该租户的所有分区和派生节点。该序列在单一租户范围内构成全序；不存在可与其比较的按分区、对象或节点划分的独立序列。`global_revocation_epoch` 表示该租户全部撤回事件的全局最新水位，而非跨租户或跨进程的全局计数器。
各字段的权威来源与范围如下：
- `client_zookie_epoch: ClientZookieEpoch` 是由租户可信 zookie 签发方依据 `TenantEpochAuthority` 签发并经验证的签名 zookie 中携带的值；调用方自行提供的值不具权威性。
- `global_revocation_epoch: GlobalRevocationEpoch` 是 `TenantEpochAuthority` 分配的租户级最新已提交撤回水位，并须与匹配的 `RevocationRegistry` 保护条目在同一 source-side commit 中持久化。
- `verified_at_epoch: VerifiedAtEpoch` 是可信验证器在验证快照中读取的 `TenantEpochAuthority` 水位，并与派生节点一同持久化；它不使用独立序列分配。
三个字段必须（MUST）使用相同租户绑定和同一 authority-issued sequence。因此 `read_epoch: TenantEpoch = max(client_zookie_epoch, global_revocation_epoch)` 是该租户全序中的最大值。跨租户比较不得（MUST NOT）发生；租户绑定或水位缺失、伪造、回退或无法验证时必须（MUST）fail closed。

## 3. 三段式零泄漏撤回协议
1. **阶段一 — 源提交（源优先短原子事务）**：执行单次独立原子 source-first 事务，其精确写集严格对齐 `core-entities.md` §8 的四组件边界（不新增第五类写入）：（1）权威来源 `Evidence.availability_state` 迁移至 `RETRACTED`、撤回原因元数据（`REVOKED` 或 `SUPERSEDED`）与 Phase 2+ 双时态扩展字段 `tx_end = now`；（2）来源级 fail-closed 保护标记/决策状态，在 Phase 2+ 中具体实现为租户 `global_revocation_epoch` 单调递增与对应 `RevocationRegistry` 保护条目；（3）持久化传播意图/工作记录，在 Phase 2+ 中具体实现为锚定本次阶段一提交由 `TenantEpochAuthority` 分配的精确 `retraction_epoch: GlobalRevocationEpoch` 的事务 Outbox `RetractEvent(evidence_id, retraction_epoch)` 工作记录，从而在不于阶段一事务内枚举或纳入下游聚合的前提下保证完整发现所有受影响 `Fact` 聚合集合；（4）记录请求身份、规范摘要与提交结果的持久化来源级幂等记录。来源保护不得（MUST NOT）依赖下游传播写入，且阶段一不得（MUST NOT）纳入下游 `EvidenceLink`、`Fact` 或 `Claim` 聚合记录、物理删除 `E`、在事务内执行下游派生图收缩或调用 LLM。
2. **阶段二 — 读时血缘围栏（零过期推论泄漏）**：显式承接 `core-entities.md` §8 与 `phase-1-domain-model-freeze.md` 要求，所有 Fact 披露读路径（读取、查询、缓存、索引、导出、投影）均必须（MUST）独立校验（a）权威来源级 `Evidence.availability_state`、（b）Fact 聚合当前 `aggregate_revision` 与（c）其可见性围栏代数（visibility fencing generation）——任一项缺失、陈旧、不匹配或不可验证时均 fail-closed 拒绝披露——并必须（MUST）锚定 `read_epoch = max(client_zookie_epoch, global_revocation_epoch)`。对于任意满足 `verified_at_epoch < read_epoch` 的派生节点，读路径必须（MUST）逐一校验有界支撑环境与 `RevocationRegistry`，时间复杂度为 O(max_support_envs * max_links_per_env)。部署必须（MUST）配置有限的 `max_support_envs` 与 `max_links_per_env` 上限。超出任一上限的节点必须（MUST）置为 `QUARANTINED`，并在确定性压缩完成前从读取结果中抑制；实现不得（MUST NOT）静默截断或丢弃支撑环境或其 EvidenceLink。若全部析取环境均失效则硬抑制（`SUPPRESSED`）；若部分支撑存活，则仅明确获授权的治理或重新评估参与者——且仅在其获授权的 Scope 内（only within their authorized Scope）——MAY 读取受限重新评估上下文并在内部重新评估操作中懒惰重算后验信念、`effective_trust_cap` 与 GRADE 等级（`HIGH | MODERATE | LOW | INSUFFICIENT`）。该内部重算 不得（MUST NOT）向普通消费者、缓存、索引、导出、投影或下游结论披露有效 Fact，且 不得（MUST NOT）清除、绕过或以其他方式解除可见性围栏。恢复可见性 必须（MUST）同时满足全部三项前提：独立验证的授权、有效 V3 Attestation，以及针对当前 `aggregate_revision` 成功提交的 CAS。此操作仅恢复仍有存活支撑的派生 Fact 的可见性；不得（MUST NOT）逆转来源 Evidence 撤回、修改已撤回的 ClaimRevision，或自动复活 `FactOutcome::Revoked`。任何命题重新确立 必须（MUST）遵循 `epistemic-and-temporal-semantics.md` §2.1 的 `ReinstatementLink`，并满足其独立授权 `Resolution` 与 `Attestation` 前提。来源级 fail-closed 保护 必须（MUST）持续生效，直至完整授权重新评估、全部三项可见性恢复前提、逐 Fact 聚合 CAS 与可见性提交均成功。在任何不可逆外部工具调用前，调用方必须（MUST）同时通过 MemTX Action Gate 与 DCM 蕴涵守卫。
3. **阶段三 — 后台异步收缩（单调格序幂等收敛）**：工作进程按节点类型消费 `RetractEvent`——对 Fact 执行核收缩，将 Summary 与 Profile 置为 `QUARANTINED` 等待重建，对已执行动作触发补偿或写入泄漏审计日志。收敛过程必须（MUST）单调推进 `verified_at_epoch`，且在同级冲突时不得（MUST NOT）应用静默 LWW。

**受影响 Fact 完整发现保证**：面向 Phase 2+ 提议（信息性草案，须经 Owner B/D 批准并晋升为规范性文档后方可取代 `core-entities.md` §8 的 Phase 1 提交前枚举条款，并严格保持阶段一四组件写集边界），对撤回 `E` 所影响的全部 `Fact` 聚合的完整发现不得（MUST NOT）依赖隐式提交前枚举或未验证的最终一致反向索引。Phase 2+ 必须（MUST）强制执行三条封闭发现不变量：（a）**准入与撤回串行化围栏**：每次引用 `E` 的 `Fact` 准入或派生写入均必须（MUST）在由 `TenantEpochAuthority` 线性化的 `admission_epoch` 上对照 `RevocationRegistry` 校验 `E.availability_state != RETRACTED`，并在变为可见前将其根 `support_envs` 持久化登记到权威血缘索引中；因此任何满足 `admission_epoch > retraction_epoch` 的并发准入均必须（MUST）在准入时 fail-closed 拒绝，而任何满足 `admission_epoch < retraction_epoch` 的已准入 `Fact` 均保证同时被阶段二围栏拦截（`verified_at_epoch < read_epoch`）且已完成索引；（b）**连续前缀水位门控发现**：`lineage_index_watermark: TenantEpoch` 正式定义为所有租户分区/分片内每一笔已提交 `Fact` 准入与派生写入均已持久化索引的最高连续无空洞 `TenantEpochAuthority` 纪元前缀；阶段三工作进程必须（MUST）在验证 `lineage_index_watermark >= retraction_epoch` 后才可从权威持久化反向血缘索引发现受影响 `Fact` 聚合（或在覆盖全部租户分区且 `>= retraction_epoch` 的一致权威快照上执行兜底权威 `Fact` 扫描），且在发现范围覆盖所有于 `retraction_epoch` 及之前线性化的 `Fact` 聚合前，不得（MUST NOT）将 `RetractEvent(evidence_id, retraction_epoch)` 标记为完成；以及（c）**索引滞后或不可用时的 fail-closed 约束**：当反向血缘索引滞后、不可用或不可验证时，阶段二读时保护必须（MUST）无条件持续生效，且阶段三必须（MUST）保持 `RetractEvent` 处于未完成状态以执行幂等重试或一致权威扫描，而非跳过未发现的 `Fact`。

**Phase 2+ 契约映射说明**：阶段一源证据撤回显式锚定至 `core-entities.md` 中的 `Evidence.availability_state = RETRACTED`，其中 `REVOKED` 与 `SUPERSEDED` 严格作为撤回原因元数据（而非独立的 `E.status` 字段），`tx_end` 为 Phase 2+ 双时态扩展字段。`SUPPRESSED`（读时可见性围栏）与 `QUARANTINED`（异步重建隔离态）不得（MUST NOT）替代 `phase-1-domain-model-freeze.md` 中已冻结的 Fact 聚合四态（`ACTIVE | UNSUPPORTED | REASSESSMENT_REQUIRED | INVALIDATED`）：当全部支撑环境失效时，受影响 Fact 聚合必须（MUST）经逐 Fact 聚合 CAS 迁移至 `UNSUPPORTED`；当部分支撑存活时，在重新评估与聚合 CAS 提交完成前必须（MUST）遵守 `REASSESSMENT_REQUIRED` 非可见约束。

**GRADE 聚合边界**：`EvidenceAssessment.strength_tier` 保留为单条证据评估/证据链接的 GRADE 等级。派生节点的 GRADE 等级则依据存活支撑环境与有效信任上限重新计算；本协议不改写、不合并底层逐链接的 `EvidenceAssessment.strength_tier`。

## 3.1 契约闭合（定义性，不含规范令牌）
- 支撑环境规范形式：`support_env` 为其 `EvidenceLink` SHA-256 标识符按字典序排序后的元组；重复标识符合并，若某元组真包含另一元组，则该元组不具极小性。替代支撑等于存活环境上的极小析取范式，极小性由规范元组上的集合包含测试判定。
- 确定性压缩：对压缩前集合与压缩候选集合分别规范化（排序、去重、丢弃非极小元组）并比较两者的规范形式；仅当两个规范形式完全一致（逻辑等价，而非未规范化原始集合相等）且满足 `max_support_envs` 与 `max_links_per_env` 上限时压缩才提交。压缩幂等、按 Fact 以 `aggregate_revision` 的 CAS 串行，并在该 CAS 提交前保持 `QUARANTINED`；每次压缩追加一行审计 `(fact_id, aggregate_revision, before_digest, after_digest, reason, actor)`。
- 信任算术：`provenance_cap` 与 `content_epistemic` 取 `[0, 1]` 内、量化步长 `10^-6` 的有理数；`r_eff = min(provenance_cap, content_epistemic)`。
- 格序合并：节点状态按节点类型对 `TenantEpoch` 取 `max` 连接；该连接幂等、可交换、可结合，`verified_at_epoch` 仅通过该连接推进。
- 门禁 I/O：MemTX Action Gate 与 DCM 蕴涵守卫的输入为 `(action, fact_id, read_epoch, attestation)`，输出为 `allow` 或 `deny(reason)`；输入缺失或不可验证时返回 `deny`。

## 4. 六条可机检核心不变量
| 编号 | 不变量 | 规范性要求 |
|---|---|---|
| INV-BR-01 | 零过期推论可见性（MemTX G3） | `committed` 或 `action-safe` 读取状态不得（MUST NOT）暴露所有根支撑环境均含已撤销祖先的节点；仅部分支撑存活时，该节点不得（MUST NOT）对普通消费者可见，直到授权重评估、有效 V3 Attestation 与逐 Fact `aggregate_revision` CAS 提交全部成功；支撑环境数量超过配置的 `max_support_envs` 时，必须（MUST）标记为 `QUARANTINED` 并抑制读取，且实现不得（MUST NOT）静默截断。 |
| INV-BR-02 | 双时态非破坏性 | 撤回必须（MUST）封口 `tx_end` 并保留 `valid_from`/`valid_to` 审计历史；不得（MUST NOT）物理删除已撤回记录。 |
| INV-BR-03 | Hansson 替代支撑存活 | 撤回 `(e1 ⊗ e2) ⊕ e3` 中的冗余分支不得（MUST NOT）导致由独立存活环境支撑的结论坍塌。 |
| INV-BR-04 | 来源封顶反洗白传递 | 派生权重必须（MUST）遵守 `r_eff = min(provenance_cap(channel), content_epistemic(text))`，传递最小 `effective_trust_cap` 并重定级至 `HIGH | MODERATE | LOW | INSUFFICIENT`。 |
| INV-BR-05 | 单调格序幂等收敛 | 异步收缩必须（MUST）在重复或乱序投递下保持幂等，同级冲突强制置 `QUARANTINED` 并记录双行审计。 |
| INV-BR-06 | 不可逆动作前置门禁 | 不可逆外部工具执行在派发前必须（MUST）通过 MemTX Action Gate 与 DCM 只读派生证书探针。 |

## 5. 关联单据
- 上级伞单：`#1865`、`#1866`、`#1867`。
- 强关联单据：`#3141`、`#3103`。
