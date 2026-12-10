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
      last_verification_note: "面向 CM11-05 (#3288) 的候选架构契约；已锁定根规范 blob 135a1dc04b2d277ebea441c2412cfd4df750320e；实现验证待完成。"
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
- 源版本：135a1dc04b2d277ebea441c2412cfd4df750320e

# 程序性工作流记忆、多模态来源锚点/遗忘闭环与 DSR 认知衰减优先级契约（CM11-05）

## 1. 范围、责任方与不变量
- **范围**：收口 `#3288`（`CM11-05`），定义（a）非可执行安全程序性工作流记忆（`ProceduralArtifactRevision`）、（b）多模态来源锚定与遗忘级联闭环（`MultimodalSourceSpan`、`CrossModalEntityAnchor`）、（c）DSR 认知衰减与保留治理硬优先级，以及（d）反向双语漂移与废弃 `evidence_role` 零残留规则。
- **责任方**：`Owner B`（Domain Model）主责，`Owner C`（Compiler）与 `Owner I`（Security/Forget）联审。
- **不变量**：强制满足 `I-01`、`I-05`、`I-12`（指令/数据隔离）、`I-14`、`I-20` 与 `I-23`/`I-24`。对 `lifecycle-model.md`、`domain-model-overview.md`、`relationships-and-provenance.md` 及 `04-memory-compiler/extraction-and-normalization.md` 的回写延后至阶段二，以确保与在途 PR 零文件碰撞。

## 2. 非可执行程序性工作流记忆（`ProceduralArtifactRevision`）
- **必填字段**：`artifact_id`、`revision_id`、`scope_id`、`workflow_description`（严格非可执行描述性步骤）、`trigger_preconditions[]`、`source_evidence_refs[]`、`owner_i_admission_gate_status`（`PENDING | APPROVED | REJECTED`）及 `version_token`。
- **指令隔离（`I-12`）**：程序性记忆必须（MUST）保持非可执行描述性抽象（对标 AWM、ExpeL、Voyager）；严禁（MUST NOT）绕过 Owner I 显式准入闸从记忆中自动执行原始脚本或代码载荷。

## 3. 多模态来源锚点与遗忘级联闭环
- **锚定实体**：
  - `MultimodalSourceSpan`：绑定 `modality`（`IMAGE | AUDIO | VIDEO | DOCUMENT_PAGE`）、`source_blob_ref`、`temporal_or_spatial_bounds`、`scope_id` 与 `forget_fence_seq`。
  - `CrossModalEntityAnchor`：将规范领域实体关联至一个或多个 `MultimodalSourceSpan` 并保留溯源链（`I-05`；对标 M3-Agent、ColPali）。
- **强制多模态遗忘级联（`I-20`）**：任一 `MultimodalSourceSpan` 触发遗忘时，必须（MUST）原子级联清除/墓碑化全部派生切片：`patch_vector_shard`、`keyframe_crop`、`asr_transcript_shard`，并生成可审计的 `RedactionMaskRecord`。

## 4. 衰减/保留硬优先级与反向双语漂移闭环
- **严格优先级顺序（关闭 6 项生命周期 OPEN）**：
  `Cognitive Decay (DSR) < Legal Hold < Governed Forget / Max TTL`
  - DSR 认知衰减（Difficulty/Stability/Retrievability，FSRS 模型）可（MAY）仅降权或归档分层，严禁（MUST NOT）覆盖生效中的 `Legal Hold`，且必须（MUST）无条件让位于 `Governed Forget` 或硬 `Max TTL` 过期。
- **反向双语漂移与 `evidence_role` 退场**：`02-domain-model/domain-model-overview.md`、`lifecycle-model.md`、`relationships-and-provenance.md` 及 `docs/{en,zh-CN}/` 镜像必须（MUST）达成 1:1 章节对等（含 `SYNC-03` 与 `## 13`，消除重复 `## 11.`），且废弃字段 `evidence_role` 残留数为 `0`（与 `CM11-01` 协同）。

## 5. 可证伪验证门禁（`GATE-CM11-05-01..04`）
| 门禁编号 | 验证目标 | 通过判据 |
| --- | --- | --- |
| `GATE-CM11-05-01` | 多模态遗忘负向向量验证 | 任一 `MultimodalSourceSpan` 遗忘后，`patch_vector_shard`、`keyframe_crop`、`asr_transcript_shard` 检索命中为 `0`。 |
| `GATE-CM11-05-02` | 程序记忆隔离闸（`I-12`） | `0` 条未批准 `ProceduralArtifactRevision` 绕过 Owner I 准入闸或自动执行。 |
| `GATE-CM11-05-03` | 衰减与保留优先级 | 全部 6 项生命周期场景严格满足 `Cognitive Decay (DSR) < Legal Hold < Governed Forget / Max TTL`。 |
| `GATE-CM11-05-04` | 漂移与 `evidence_role` 零残留检查 | `docs/{en,zh-CN}/` 章节与条款号 `100%` 对等（`I-23`/`I-24`），废弃 `evidence_role` 出现次数为 `0`。 |
