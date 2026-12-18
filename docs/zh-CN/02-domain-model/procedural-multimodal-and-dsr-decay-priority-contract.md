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
      last_verification_note: "面向 CM11-05 (#3288) 的候选架构契约；已锁定根规范 blob a3466b462e5e2c035350c04f020ac0eecc7d2936；实现验证待完成。"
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
- 源版本：a3466b462e5e2c035350c04f020ac0eecc7d2936

# 程序性工作流记忆、多模态来源锚点/遗忘闭环与 DSR 认知衰减优先级契约（CM11-05）

## 1. 范围、责任方与不变量
- **范围**：收口 `#3288`（`CM11-05`），定义（a）非可执行安全程序性工作流记忆（`ProceduralArtifactRevision`）、（b）多模态来源锚定与遗忘栅栏/清理闭环（`MultimodalSourceSpan`、`CrossModalEntityAnchor`）、（c）DSR 认知衰减与保留治理硬优先级，以及（d）反向双语漂移与废弃 `evidence_role` 零残留规则。
- **责任方**：`Owner B`（Domain Model）主责，`Owner E`（Memory Compiler）与 `Owner I`（Security/Forget）联审。
- **不变量**：强制满足 `I-01`、`I-05`、`I-12`（指令/数据隔离）、`I-14`、`I-20` 与 `I-23`/`I-24`。对 `02-domain-model/domain-model-overview.md`（`SYNC-03` 对齐与 `evidence_role` 移除）及 `02-domain-model/lifecycle-model.md`（DSR 衰减与保留优先级）的联动修订已同步落盘至根规范与 EN/zh-CN 双语镜像。

## 2. 非可执行程序性工作流记忆（`ProceduralArtifactRevision`）
- **必填字段**：`artifact_id`、`revision_id`、`scope_id`、`workflow_description`（严格非可执行描述性步骤）、`trigger_preconditions[]`、`source_evidence_refs[]`、`owner_i_admission_gate_status`（`PENDING | APPROVED | REJECTED`，仅为信息性镜像字段）、`owner_i_authorization_ref`（由 Owner I 签发的 `AuthorizationDecisionRef`）及 `version_token`。
- **指令隔离与独立可验证授权（`I-12`）**：程序性记忆必须（MUST）保持非可执行描述性抽象（对标 AWM、ExpeL、Voyager）。由于记忆属于不可信数据，存储于记忆记录内部的自断言 `owner_i_admission_gate_status` 严禁（MUST NOT）授予准入或执行权限。任何晋升或准入决策必须（MUST）对 Owner I 独立签发、含内容与结论语义的 `AuthorizationDecisionRef`（精确绑定 `artifact_id`、`revision_id`、`scope_id`、`Principal`、`ActorRef`、`ScopeBinding`、`PermissionEpoch`、准入操作及适用策略版本，经由基于记录的 Owner I 校验器）通过 `validate_authorization_decision` 校验，且必须（MUST）要求所记录的 `decision_kind` 等于 `Approved`（对齐 `02-domain-model/core-entities.md` 与 `14-ai-development/adr/OWNER-RULING-AUTHORIZATION-PRESENCE-GATE-025.md`）；有效的 `Denied` 或 `Conditional` 记录严禁（MUST NOT）满足无条件准入要求，缺失、过期、无效或不可验证的授权必须（MUST）故障关闭（fail closed）。

## 3. 多模态来源锚点与遗忘闭环
- **锚定实体**：
  - `MultimodalSourceSpan`：绑定 `modality`（`text | audio | image | video`）、`blob_ref`、`time_range_ms`、`spatial_bbox` 与 `source_digest`。
  - `CrossModalEntityAnchor`：将规范领域实体关联至一个或多个 `MultimodalSourceSpan`，保留血缘溯源（`I-05`；对标 M3-Agent 与 ColPali），遵守可见前先登记（register-before-visible）依赖边规则，并携带 `forget_fence_seq`（严格绑定至 Owner D `ForgetFenceGeneration` 与 `ForgetFenceCursor`，不得与 Owner I `PermissionEpoch` 互换）。
- **强制多模态遗忘栅栏、生产者屏障、锚点失效与异步清理（`I-14`）**：严格对齐 `01-system-architecture/forget-fence-and-completion-contract.md`，遗忘任一 `MultimodalSourceSpan` 必须（MUST）分两阶段执行：
  1. **原子栅栏安装、生产者屏障与可见性抑制**：原子推进 `forget_fence_seq`，捕获生产者登记高水位与栅栏前工作屏障（在抑制证明关闭前跟踪全部已入队与在途栅栏前工作直至终态处置），立即抑制目标 `MultimodalSourceSpan` 的常规可见性，并枚举完整直接与传递可见前先登记依赖闭包——显式包含全部引用该来源的 `CrossModalEntityAnchor`、`text_chunk`、`asr_transcript_shard` / `asr_transcript`、`patch_vector_shard` / `visual_embedding`、`keyframe_crop` 与 `RedactionMaskRecord`。凡引用受栅栏约束目标或来源血缘的栅栏后工作登记，必须（MUST）予以拒绝、隔离，或仅作为抑制/清理工作放行（严禁（MUST NOT）放行常规栅栏后派生工作，严格对齐 `01-system-architecture/forget-fence-and-completion-contract.md` §4.2）。
  2. **按目标异步清理、原子发布闸与 Owner I 完成判定**：各派生责任方异步墓碑化/删除其依赖目标（`CrossModalEntityAnchor`、`text_chunk`、`asr_transcript_shard` / `asr_transcript`、`patch_vector_shard` / `visual_embedding`、`keyframe_crop` 与 `RedactionMaskRecord`），出具可验证 `tombstone_receipt` 与逐目标确认回执（部分失败可重试），并在可见性转换边界执行原子/可线性化的最终发布闸，重新校验最新 `forget_fence_seq` 并依据生效与终态遗忘栅栏校验目标及来源血缘——即便工作节点携带当前 `forget_fence_seq`，凡引用受栅栏约束来源血缘的禁止发布均必须（MUST）拒绝或隔离。若在栅栏后发现未登记派生物，必须（MUST）重开或作废既有抑制/完成证明。在生产者屏障收口、完整依赖清点与必需逐目标处置未获验证前，Owner I 严禁（MUST NOT）宣告遗忘终态完成。

## 4. 衰减/保留硬优先级与反向双语漂移收口
- **严格优先级顺序（收口 6 项生命周期衰减/保留场景）**：
  `Cognitive Decay (DSR) < Legal Hold < Governed Forget / Max TTL`
  - DSR 认知衰减（Difficulty/Stability/Retrievability，FSRS 模型）可以（MAY）下调检索排序或归档分层，严禁（MUST NOT）覆盖生效中的 `Legal Hold`，且必须（MUST）立即让位于 `Governed Forget` 或硬 `Max TTL` 过期。
- **反向双语漂移与 `evidence_role` 清理**：`02-domain-model/domain-model-overview.md`、`02-domain-model/lifecycle-model.md`、`docs/en/**` 与 `docs/zh-CN/**` 镜像必须（MUST）保持 1:1 章节一致（含 `SYNC-03` 与 `## 12`，零重复 `## 12`），且废弃字段 `evidence_role` 残留数为 `0`（与 `EventEvidenceKind` 对齐）。

## 5. 可证伪验证门禁（`GATE-CM11-05-01..04`）
| 门禁 ID | 验证对象 | 通过标准 |
| --- | --- | --- |
| `GATE-CM11-05-01` | 多模态遗忘负向向量、生产者屏障与血缘闸 | 遗忘任一 `MultimodalSourceSpan` 后：`CrossModalEntityAnchor`、`text_chunk`、`asr_transcript_shard` / `asr_transcript`、`patch_vector_shard` / `visual_embedding`、`keyframe_crop` 与 `RedactionMaskRecord` 检索命中数均为 `0`；栅栏前在途生产者工作经生产者屏障收口；引用受栅栏约束目标/血缘的栅栏后工作登记被拒绝、隔离或仅作为抑制/清理工作放行；引用受栅栏约束来源血缘的栅栏后派生发布尝试即便携带当前 `forget_fence_seq` 亦在独立的原子最终发布闸被拒绝/隔离；栅栏后发现未登记派生物须重开/作废既有证明。 |
| `GATE-CM11-05-02` | 程序性隔离与 Owner I `AuthorizationDecisionRef` 授权闸（`I-12`） | 绕过 `validate_authorization_decision` + `decision_kind == Approved`、将有效 `Denied` 或 `Conditional` 记录视为无条件准入、在授权缺失/过期/无效时放行或自动执行的 `ProceduralArtifactRevision` 数为 `0`。 |
| `GATE-CM11-05-03` | 衰减与保留优先级（6 场景） | 在全部 6 项场景中强制满足 `Cognitive Decay (DSR) < Legal Hold < Governed Forget / Max TTL`：（1）无保留约束的 DSR 衰减、（2）DSR 衰减对生效 `Legal Hold`、（3）生效 `Legal Hold` 对 `Governed Forget`、（4）生效 `Legal Hold` 对硬 `Max TTL`、（5）DSR 衰减对 `Governed Forget`、（6）DSR 衰减对硬 `Max TTL`。 |
| `GATE-CM11-05-04` | 双语漂移与 `evidence_role` 零残留检查 | EN/zh-CN 章节与条款 1:1 对齐（`SYNC-03`/`## 12`），且废弃 `evidence_role` 出现次数为 `0`。 |
