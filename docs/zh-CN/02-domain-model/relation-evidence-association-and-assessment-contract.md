---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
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
        - "14-ai-development/work-items/AID-2027-1129/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-11"
      last_verification_note: "ZH-CN mirror synchronized with root 02-domain-model/relation-evidence-association-and-assessment-contract.md blob 7eaa698db64b4a609066beada8a377a9afb454a9."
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/relation-evidence-association-and-assessment-contract.md"
    en: "docs/en/02-domain-model/relation-evidence-association-and-assessment-contract.md"
    zh-CN: null
---
# 按 Relation 粒度的 Evidence 关联与评估契约

**状态：** Owner 决策 D-2 已落档（Issue `#1169`，`2026-11-25T21:01:34Z`）；Stage 1 纯架构候选契约（`02-domain-model`）。  
**Source revision:** `02-domain-model/relation-evidence-association-and-assessment-contract.md` @ `a95f35741f1978f28b659c587ddd8d4910097049`

## 1. 目的与范围
本契约记录 Issue `#1169` 的 Owner 决策 D-2，在 `02-domain-model/relationships-and-provenance.md`（§2、§4）与 `02-domain-model/core-entities.md`（§7、§8）基础上补充按 Relation 粒度的 Evidence 关联与评估语义，并与 `#1103`（Claim–Evidence 关联）、`#1159`（Relation 历史修订身份）及 `#1160`（Evidence 证明类型与规范 Fact 语义边界）保持协同。

## 2. 统一参数化 `EvidenceLink` 模型
1. Claim–Evidence 与 Relation–Evidence 关联必须（MUST）复用同一套规范 `EvidenceLink` 关联/评估类型，并按精确目标修订引用（`ClaimRevisionRef` 或 `RelationRevisionRef`）进行参数化。
2. 实现严禁（MUST NOT）引入独立于 `EvidenceLink` 的 Relation 专用证据关联类型，以避免并行结构导致校验器与语义分叉。
3. `EvidenceLink.role` 必须（MUST）作为 Evidence 相对其绑定目标修订的唯一权威角色字段；`Evidence` 对象自身严禁（MUST NOT）持有权威的全局 `evidential_role`。
4. 同一条 `Evidence` 记录可以（MAY）通过多条独立的 `EvidenceLink` 记录关联至多个 Relation 与 Claim，并分别声明独立角色（例如对一条 Relation 为 `supporting`，同时对另一条 Relation 为 `contradicting`、`qualifying` 或 `contextual`）。

## 3. 规范字段与精确修订锚定
每条面向 Relation 的 `EvidenceLink` 评估修订必须（MUST）包含：
- `evidence_link_id` 与不可变的 `assessment_revision_id`；
- `target_revision_ref`，精确绑定不可变的 `RelationRevisionRef`——该类型当前为前向引用、待 `#1159` 在 `02-domain-model/core-entities.md` §7 正式冻结的不可变修订引用契约（最小结构边界：`(relation_id, revision_id)` 不可变元组；在 `#1159` 冻结前，消费者严禁（MUST NOT）假定 `core-entities.md` §7 已存在该类型）——绝不指向可变的 Relation 当前头别名；
- `evidence_ref`，绑定规范 `EvidenceRef`（引用来源溯源域中的规范 `Evidence` 记录，包含遵循 `#1160` 的 `evidence_kind=attestation`；严禁（MUST NOT）将规范 `Fact` / `FactRevision` 记录绑定为 `evidence_ref`）；
- `role`，取值自受治理的 `EvidenceLink` 角色词表（`supporting`、`contradicting`、`qualifying`、`contextual`、`context_only`，任何后续扩展均遵循 `02-domain-model/relationships-and-provenance.md` §4 由 Owner B 治理）；其中 `qualifying` 是一等结构化评估角色，用于表达对绑定目标修订的条件、范围、前提或适用性限定，严禁隐含或触发 `supporting` 或 `contradicting` 推断（从而支持单条 `Evidence` 仅限定 `Relation` 而不构成支持）；
- 可选的 `strength` 与 `assessment_method`（方法标识及版本，仅描述过程而非真实性证明）；
- `scope_refs`，约束适用边界与披露可见性；
- `assessed_at` 与 `recorded_at` 时间戳；
- `actor_ref` 与 `provenance_ref`；
- `correction_lineage`（`predecessor_assessment_revision_ref` 与更正原因），用于仅追加修订链。

1. 当 Relation 状态或下游消费者依赖评估语义（角色、强度、方法或独立性）时，必须（MUST）通过规范二元组 `(evidence_link_ref, assessment_ref)` 锚定精确且不可变的 `EvidenceLink` 评估修订：其中 `evidence_link_ref`（`EvidenceLinkRef`）标识稳定的 `EvidenceLink` 关联记录（`evidence_link_id`，遵循 `02-domain-model/relationships-and-provenance.md` §12.1），`assessment_ref` 为不可变评估修订引用，唯一解析至该 `EvidenceLink` 仅追加修订历史中的精确 `assessment_revision_id`，从而保证确定性的历史重建与可审计性。
2. 仅当消费者不依赖评估语义时，才可以（MAY）引用裸 `EvidenceRef`（含遗留 `Relation.evidence_refs`）；消费者严禁（MUST NOT）从裸 `EvidenceRef` 或历史 `Evidence.evidential_role` 推断支持、反驳、限定语义（qualification）或强度语义。权威限定语义必须（MUST）通过锚定的 `(evidence_link_ref, assessment_ref)` 且 `role = qualifying` 表达，严禁（MUST NOT）与 `supporting` 混同。
3. 更正 Relation 的证据评估必须（MUST）通过 `correction_lineage` 追加新的不可变评估修订，严禁（MUST NOT）原地修改底层 `Evidence` 记录或改写无关 Relation 或 Claim 的历史。

## 4. 共同祖先与重复 Evidence 独立性
1. 在 `Provenance` 血缘中共享共同派生祖先的多条 `Evidence` 记录，在 Relation 支持度聚合中必须（MUST）进行折减，最多按单一独立来源计权。
2. 指向同一底层工件的重复 `Evidence` 必须（MUST）归一化为单一规范 `EvidenceRef`，严禁（MUST NOT）对 Relation 支持度重复计数。
3. 聚合消费者应当（SHOULD）随计算后的 Relation 支持度一并记录精确的去重与共祖折减血缘。

## 5. 授权与 Forget 遍历
1. 授权校验与 Forget 依赖发现必须（MUST）将 Relation–Evidence `EvidenceLink` 记录作为受治理依赖边进行遍历，并依据显式 `scope_refs` 与 Owner I 策略独立执行。
2. 对 `Evidence` 执行 Forget 必须（MUST）执行 `02-domain-model/relationships-and-provenance.md` §12.1 与 §12.3.1 定义的规范 `FORGOTTEN` → `INVALIDATED` 正向传播转换（归属 `EvidenceLink` 的 `ACTIVE` / `RETRACTED` / `INVALIDATED` 生命周期），从而抑制所有关联 `EvidenceLink` 记录及其支持贡献，同时不删除或修改目标 `Relation` 记录本身；为可审计性保留历史 `EvidenceLink` 记录不授予对已被遗忘 `Evidence` 的任何解引用权限。
3. 历史 `EvidenceLink` 血缘严禁（MUST NOT）授予解引用或重建已被遗忘 `Evidence` 内容的权限。

## 6. 跨 Owner 权限边界
Owner B 拥有 `EvidenceLink` 领域语义、角色词表与独立性规则；Owner D 拥有规范持久化、提交原子性与 Forget 围栏执行；Owner E 生成派生候选且严禁（MUST NOT）修改提交后治理状态；Owner F 消费已锚定评估用于求值而不改变规范绑定；Owner I 拥有授权与 Forget 策略。本文档属于 Stage 1 纯架构契约，严禁（MUST NOT）被解释为授权物理 Schema/DDL 或生产代码变更。

## 7. 确定性验证向量（Red Cases）
| 向量 ID | 场景 | 必须执行的 Fail-Closed 结果 |
| --- | --- | --- |
| `relation_evidence_uses_same_association_type_as_claim` | Relation 关联尝试使用非 `EvidenceLink` 的独立关联类型 | 拒绝；仅允许参数化 `EvidenceLink` |
| `shared_ancestor_evidence_does_not_double_count` | 同一 Relation 下两条 `Evidence` 共享共同 `Provenance` 祖先 | 折减为单一独立来源权重 |
| `same_evidence_multi_role_isolation` | 同一 `EvidenceRef` 对 Relation A 为 `supporting`、对 Relation B 为 `contradicting` | 两条 `EvidenceLink` 独立共存 |
| `assessment_correction_preserves_history` | 评估修订 R2 取代 Relation A 的 R1 | 锚定至 R1 的历史 Relation 状态保持不变 |
| `bare_evidence_ref_no_support_inference` | 仅有遗留 `Relation.evidence_refs` 而无 `(evidence_link_ref, assessment_ref)` | 视为非权威数据；严禁推断任何支持、反驳、限定语义（qualification）或强度 |
| `qualifying_evidence_independent_of_support` | 同一 `EvidenceRef` 通过锚定 `(evidence_link_ref, assessment_ref)` 且 `role = qualifying` 绑定 Relation A（无 `supporting` 链接），而 Relation B 仅携带裸 `EvidenceRef` | Relation A 记录显式结构化限定语义且零 `supporting` 贡献推断；Relation B 保持非权威状态且严禁推断任何 `supporting`、`contradicting` 或 `qualification` |
| `forget_evidence_suppresses_link_not_relation` | Owner I Forget 将绑定于活跃 Relation 的 `Evidence` 转为 `FORGOTTEN` | `EvidenceLink` 按 §12.3.1 转为 `INVALIDATED`（`FORGOTTEN` → `INVALIDATED`）并被抑制；目标 `Relation` 保持完整 |
