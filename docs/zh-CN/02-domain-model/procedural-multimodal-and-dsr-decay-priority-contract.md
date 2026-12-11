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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "面向 CM11-05 (#3288) 的候选架构契约；已锁定根规范 blob 436938308c220de58025b9b76fb0802470d9533c；实现验证待完成。"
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/procedural-multimodal-and-dsr-decay-priority-contract.md"
    en: "docs/en/02-domain-model/procedural-multimodal-and-dsr-decay-priority-contract.md"
    zh-CN: null
---

- 源规范：[02-domain-model/procedural-multimodal-and-dsr-decay-priority-contract.md](../../../02-domain-model/procedural-multimodal-and-dsr-decay-priority-contract.md)
- 源版本：436938308c220de58025b9b76fb0802470d9533c

# 程序性工作流记忆、多模态来源锚点/遗忘闭环与 DSR 认知衰减优先级契约（CM11-05）

## 1. 范围、责任方与不变量
- **范围**：收口 `#3288`（`CM11-05`），定义（a）非可执行安全程序性工作流记忆（`ProceduralArtifactRevision`）、（b）多模态来源锚定与遗忘栅栏/清理闭环（`MultimodalSourceSpan`、`CrossModalEntityAnchor`）、（c）DSR 认知衰减与保留治理硬优先级，以及（d）反向双语漂移与废弃 `evidence_role` 零残留规则。
- **责任方**：`Owner B`（Domain Model）主责，`Owner C`（Compiler）与 `Owner I`（Security/Forget）联审。
- **不变量**：强制满足 `I-01`、`I-05`、`I-12`（指令/数据隔离）、`I-14`、`I-20` 与 `I-23`/`I-24`。对 `02-domain-model/domain-model-overview.md`（`SYNC-03` 对齐与 `evidence_role` 移除）及 `02-domain-model/lifecycle-model.md`（DSR 衰减与保留优先级）的联动修订已同步落盘至根规范与 EN/zh-CN 双语镜像。

## 2. 非可执行程序性工作流记忆（`ProceduralArtifactRevision`）
- **必填字段**：`artifact_id`、`revision_id`、`scope_id`、`workflow_description`（严格非可执行描述性步骤）、`trigger_preconditions[]`、`source_evidence_refs[]`、`owner_i_admission_gate_status`（`PENDING | APPROVED | REJECTED`，仅为信息性镜像字段）、`owner_i_authorization_ref`（由 Owner I 签发的 `AuthorizationDecisionRef`）及 `version_token`。
- **指令隔离与独立可验证授权（`I-12`）**：程序性记忆必须（MUST）保持非可执行描述性抽象（对标 AWM、ExpeL、Voyager）。由于记忆属于不可信数据，存储于记忆记录内部的自断言 `owner_i_admission_gate_status` 严禁（MUST NOT）授予准入或执行权限。任何晋升或准入决策必须（MUST）附带由 Owner I 独立签发、含内容与结论语义的 `AuthorizationDecisionRef`，精确绑定 `artifact_id`、`revision_id`、`scope_id`、准入操作及适用策略版本，并经由基于记录的 Owner I 校验器验证；缺失、过期、无效或不可验证的授权必须（MUST）故障关闭（fail closed）。

## 3. 多模态来源锚点与遗忘闭环
- **锚定实体**：
  - `MultimodalSourceSpan`：绑定 `modality`（`IMAGE | AUDIO | VIDEO | DOCUMENT_PAGE`）、`source_blob_ref`、`temporal_or_spatial_bounds`、`scope_id` 与 `forget_fence_seq`。
  - `CrossModalEntityAnchor`：将规范领域实体关联至一个或多个 `MultimodalSourceSpan`，保留血缘溯源（`I-05`；对标 M3-Agent 与 ColPali）并携带 `forget_fence_seq`。
- **强制多模态遗忘栅栏、锚点失效与异步清理（`I-20`）**：严格对齐 `01-system-architecture/forget-fence-and-completion-contract.md`，遗忘任一 `MultimodalSourceSpan` 必须（MUST）分两阶段执行：
  1. **原子栅栏安装与可见性抑制**：原子推进 `forget_fence_seq`，立即抑制目标 `MultimodalSourceSpan` 的常规可见性，并枚举完整直接与传递依赖闭包——显式包含全部引用该来源的 `CrossModalEntityAnchor` 及所有派生切片（`patch_vector_shard`、`keyframe_crop`、`asr_transcript_shard`）。
  2. **按目标异步清理、栅栏校验与 Owner I 完成判定**：各派生责任方异步墓碑化/删除其依赖目标（`CrossModalEntityAnchor`、`patch_vector_shard`、`keyframe_crop`、`asr_transcript_shard`），出具可验证 `RedactionMaskRecord` 与逐目标确认回执（部分失败可重试），并在任何发布或复用前校验当前 `forget_fence_seq`，严禁（MUST NOT）因陈旧或并发派生恢复已遗忘内容。在完整依赖清点与必需逐目标处置未获验证前，Owner I 严禁（MUST NOT）宣告遗忘终态完成。

## 4. 衰减/保留硬优先级与反向双语漂移收口
- **严格优先级顺序（收口 6 项生命周期衰减/保留场景）**：
  `Cognitive Decay (DSR) < Legal Hold < Governed Forget / Max TTL`
  - DSR 认知衰减（Difficulty/Stability/Retrievability，FSRS 模型）可以（MAY）下调检索排序或归档分层，严禁（MUST NOT）覆盖生效中的 `Legal Hold`，且必须（MUST）立即让位于 `Governed Forget` 或硬 `Max TTL` 过期。
- **反向双语漂移与 `evidence_role` 清理**：`02-domain-model/domain-model-overview.md`、`lifecycle-model.md`、`relationships-and-provenance.md` 与 `docs/{en,zh-CN}/` 镜像必须（MUST）保持 1:1 章节一致（含 `SYNC-03` 与 `## 13`，零重复 `## 11.`），且废弃字段 `evidence_role` 残留数为 `0`（与 `CM11-01` 对齐）。

## 5. 可证伪验证门禁（`GATE-CM11-05-01..04`）
| 门禁 ID | 验证对象 | 通过标准 |
| --- | --- | --- |
| `GATE-CM11-05-01` | 多模态遗忘负向向量与栅栏检查 | 遗忘任一 `MultimodalSourceSpan` 后，`CrossModalEntityAnchor`、`patch_vector_shard`、`keyframe_crop`、`asr_transcript_shard` 检索命中数均为 `0`，且 `seq < forget_fence_seq` 的陈旧/并发派生发布或复用数为 `0`。 |
| `GATE-CM11-05-02` | 程序性隔离与 Owner I 授权闸（`I-12`） | 绕过基于记录的 Owner I `AuthorizationDecisionRef` 校验、在授权缺失/过期/无效时放行或自动执行的 `ProceduralArtifactRevision` 数为 `0`。 |
| `GATE-CM11-05-03` | 衰减与保留优先级（6 场景） | 在全部 6 项场景中强制满足 `Cognitive Decay (DSR) < Legal Hold < Governed Forget / Max TTL`：（1）无保留约束的 DSR 衰减、（2）DSR 衰减对生效 `Legal Hold`、（3）生效 `Legal Hold` 对 `Governed Forget`、（4）生效 `Legal Hold` 对硬 `Max TTL`、（5）DSR 衰减对 `Governed Forget`、（6）DSR 衰减对硬 `Max TTL`。 |
| `GATE-CM11-05-04` | 双语漂移与 `evidence_role` 零残留检查 | EN/zh-CN 章节与条款 1:1 对齐（`I-23`/`I-24`），且废弃 `evidence_role` 出现次数为 `0`。 |
