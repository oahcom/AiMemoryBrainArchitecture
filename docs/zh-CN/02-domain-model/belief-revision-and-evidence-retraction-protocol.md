---
document_metadata:
  domain: domain-model
  role: design-specification
  steward: "B-DOMAIN-MODEL"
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
- 源版本：813f601798b2216b53945c0718021b18ad45af84
- 对应英文：[Belief Revision and Evidence Retraction Protocol](../../en/02-domain-model/belief-revision-and-evidence-retraction-protocol.md)
- 状态：Draft（Phase 2+ / 研究储备；Issue #3148）
- Owner：Memory Domain Model（Owner B），协同 Memory Brain（Owner D）

## 1. 目的、范围与阶段边界
本规范解决 `#3141` 暴露的 `phase-1-domain-model-freeze.md`（要求原子撤回提交）与 `core-entities.md` §8（单事务不级联）之间的根本张力。跨分区强同步长锁会引发死锁风险，而普通异步队列会在传播窗口期泄漏过期推论（分布式 Zanzibar New Enemy Problem）。
本协议严格定性为 **Phase 2+ / 研究储备**，不纳入 Phase 1 Local-first 必选收口范围。任何实现不得（MUST NOT）将本领域契约绑定至具体运行时 crate（`crates/**`）、`turmoil` 或 FUSE 机制。`03-memory-brain` 的跨层运行时执行引用这些不变量，且不改变 Phase 1 契约。

## 2. 理论基线与 GRADE 证据等级
- **MemTX（`arXiv:2607.23929`）**：`Causally-stable-read` 隔离级与全局不变量 G3（不存在祖先已撤销但自身仍处于 `committed` 或 `action-safe` 的可达状态）。
- **经典 ATMS（de Kleer）与 Provenance Semirings（Green 等），并由 StateGraph / Dependency-Aware State Revision（`arXiv:2611.02912`）扩展**：经典 ATMS 与 Provenance Semirings 定义析取最小根支撑环境 `(e1 ⊗ e2) ⊕ e3` 以保护由存活替代路径支撑的结论免于过度坍塌，而 `arXiv:2611.02912` 专门对应面向依赖感知智能体状态修正的 StateGraph / Dependency-Aware State Revision（DASR）。
- **Nous（`arXiv:2606.22030`）+ MemLineage（`arXiv:2605.14421`）**：来源封顶贝叶斯更新 `r_eff = min(provenance_cap(channel), content_epistemic(text))` 与污点上限传递，防止低信源洪水覆盖与摘要洗白。
- **TOKI（`arXiv:2606.06240`）+ DCM（`arXiv:2611.40585`）**：时序先于权威，同级冲突强制置 `QUARANTINED`（排除静默 LWW）并写双行审计，只读派生证书探针用于检测外部世界静默漂移。
- **GRADE 证据等级：** 逐链接 `EvidenceAssessment.strength_tier` 字段及封闭四级枚举 `HIGH | MODERATE | LOW | INSUFFICIENT` 遵循 `epistemic-and-temporal-semantics.md` §4.1（Issue #3214 / `COG-20261209-01`）；每个派生节点另行携带聚合 GRADE 等级，撤回后依据存活 `support_envs` 与 `effective_trust_cap` 重算。撤回重算 必须（MUST）将派生 GRADE 等级下调至存活环境所能支撑的最高等级。

## 2.1 Epoch 比较域
`client_zookie_epoch`、`global_revocation_epoch` 与 `verified_at_epoch` 必须（MUST）均为无符号 64 位整数（`uint64`），并属于同一租户级 epoch 域。
每个租户持久化且可串行化的 `TenantEpochAuthority` 是唯一权威源：它为每个可能影响派生 Fact 的已提交因果变更及每个撤回事件分配严格递增的序号。
`client_zookie_epoch` 是经验证客户端 zookie 携带的租户水位；`global_revocation_epoch` 是同一序列中最新已提交撤回的水位；`verified_at_epoch` 记录派生节点最近一次完成验证时的水位。
仅当租户相同且权威来源已验证时，三者才可比较；因此 `read_epoch = max(client_zookie_epoch, global_revocation_epoch)` 是同一全序域内的最大值。
不得（MUST NOT）进行跨租户比较；水位缺失、伪造、回退或无法验证时 必须（MUST） fail-closed。

## 3. 三段式零泄漏撤回协议
1. **阶段一 — 源提交（源优先短原子事务）**：执行单次独立原子 source-first 事务，其精确写集严格对齐 `core-entities.md` §8 的四组件边界（不新增第五类写入）：（1）权威来源 `Evidence.availability_state` 迁移至 `RETRACTED`、撤回原因元数据（`REVOKED` 或 `SUPERSEDED`）与 Phase 2+ 双时态扩展字段 `tx_end = now`；（2）来源级 fail-closed 保护标记/决策状态，在 Phase 2+ 中具体实现为租户 `global_revocation_epoch` 单调递增与对应 `RevocationRegistry` 保护条目；（3）在源提交前基于最新已提交权威状态确定的持久化传播意图/工作记录，标识待处理的完整受影响 `Fact` 聚合集合（包含在本次撤回前已串行提交的新准入 `Fact`），在 Phase 2+ 中具体实现为事务 Outbox `RetractEvent` 工作记录；（4）记录请求身份、规范摘要与提交结果的持久化来源级幂等记录。来源保护不得（MUST NOT）依赖下游传播写入，且阶段一不得（MUST NOT）纳入下游 `EvidenceLink`、`Fact` 或 `Claim` 聚合记录、物理删除 `E`、在事务内执行下游派生图收缩或调用 LLM。
2. **阶段二 — 读时血缘围栏（零过期推论泄漏）**：显式承接 `core-entities.md` §8 与 `phase-1-domain-model-freeze.md` 要求，所有 Fact 披露读路径（读取、查询、缓存、索引、导出、投影）均必须（MUST）独立校验（a）权威来源级 `Evidence.availability_state`、（b）Fact 聚合当前 `aggregate_revision` 与（c）其可见性围栏代数（visibility fencing generation）——任一项缺失、陈旧、不匹配或不可验证时均 fail-closed 拒绝披露——并必须（MUST）锚定 `read_epoch = max(client_zookie_epoch, global_revocation_epoch)`。对于任意满足 `verified_at_epoch < read_epoch` 的派生节点，读路径必须（MUST）逐一校验有界支撑环境与 `RevocationRegistry`，时间复杂度为 O(max_support_envs)。部署必须（MUST）配置有限的 `max_support_envs` 上限。超出该上限的节点必须（MUST）置为 `QUARANTINED`，并在确定性压缩完成前从读取结果中抑制；实现不得（MUST NOT）静默截断或丢弃支撑环境。若全部析取环境均失效则硬抑制（`SUPPRESSED`）；若部分支撑存活，则仅明确获授权的治理或重新评估参与者——且仅在其获授权的 Scope 内（only within their authorized Scope）——MAY 读取受限重新评估上下文并在内部重新评估操作中懒惰重算后验信念、`effective_trust_cap` 与 GRADE 等级（`HIGH | MODERATE | LOW | INSUFFICIENT`）。该内部重算 不得（MUST NOT）向普通消费者、缓存、索引、导出、投影或下游结论披露有效 Fact，且 不得（MUST NOT）清除、绕过或以其他方式解除可见性围栏。恢复可见性 必须（MUST）同时满足全部三项前提：独立验证的授权、有效 V3 Attestation，以及针对当前 `aggregate_revision` 成功提交的 CAS。此操作仅恢复仍有存活支撑的派生 Fact 的可见性；不得（MUST NOT）逆转来源 Evidence 撤回、修改已撤回的 ClaimRevision，或自动复活 `FactOutcome::Revoked`。任何命题重新确立 必须（MUST）遵循 `epistemic-and-temporal-semantics.md` §2.1 的 `ReinstatementLink`，并满足其独立授权 `Resolution` 与 `Attestation` 前提。来源级 fail-closed 保护 必须（MUST）持续生效，直至完整授权重新评估、全部三项可见性恢复前提、逐 Fact 聚合 CAS 与可见性提交均成功。在任何不可逆外部工具调用前，调用方必须（MUST）同时通过 MemTX Action Gate 与 DCM 蕴涵守卫。
3. **阶段三 — 后台异步收缩（单调格序幂等收敛）**：工作进程按节点类型消费 `RetractEvent`——对 Fact 执行核收缩，将 Summary 与 Profile 置为 `QUARANTINED` 等待重建，对已执行动作触发补偿或写入泄漏审计日志。收敛过程必须（MUST）单调推进 `verified_at_epoch`，且在同级冲突时不得（MUST NOT）应用静默 LWW。

**Phase 2+ 契约映射说明**：阶段一源证据撤回显式锚定至 `core-entities.md` 中的 `Evidence.availability_state = RETRACTED`，其中 `REVOKED` 与 `SUPERSEDED` 严格作为撤回原因元数据（而非独立的 `E.status` 字段），`tx_end` 为 Phase 2+ 双时态扩展字段。`SUPPRESSED`（读时可见性围栏）与 `QUARANTINED`（异步重建隔离态）不得（MUST NOT）替代 `phase-1-domain-model-freeze.md` 中已冻结的 Fact 聚合四态（`ACTIVE | UNSUPPORTED | REASSESSMENT_REQUIRED | INVALIDATED`）：当全部支撑环境失效时，受影响 Fact 聚合必须（MUST）经逐 Fact 聚合 CAS 迁移至 `UNSUPPORTED`；当部分支撑存活时，在重新评估与聚合 CAS 提交完成前必须（MUST）遵守 `REASSESSMENT_REQUIRED` 非可见约束。

**GRADE 聚合边界**：`EvidenceAssessment.strength_tier` 保留为单条证据评估/证据链接的 GRADE 等级。派生节点的 GRADE 等级则依据存活支撑环境与有效信任上限重新计算；本协议不改写、不合并底层逐链接的 `EvidenceAssessment.strength_tier`。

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
