---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Executed prompt snapshot: the delivery that produced the Phase 3.8 sections. Content is preserved as delivered; independent prompt provenance, review and Owner acceptance are not asserted."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Executed prompt snapshot - AID-2026-703

本文件是本次任务中实际投递、并直接产出本 PR 新增 Phase 3.8 章节的那条 prompt 原文副本。
该消息之前的两轮投递（固定任务头 + p4、固定任务头 + p5）未在此逐字重存，其源材料与轮次见 session-evidence.md。
文件开头的 document_metadata 由编排层在落盘时前置，非投递内容；manifest 的 pin 描述的是本文件已提交字节。

---

基线现在可从 GitHub 读取：

- 仓库：oahcom/AiMemoryBrainArchitecture
- 分支：docs/m14-domain-model-phase-fold
- commit：e89f1cb00（完整 SHA 见该分支头，也可用 raw.githubusercontent.com 读取同一 commit 的文件）
- 四个文件：
  docs/en/02-domain-model/core-entities.md
  docs/zh-CN/02-domain-model/core-entities.md
  docs/en/02-domain-model/domain-model-overview.md
  docs/zh-CN/02-domain-model/domain-model-overview.md

请读取该 commit 的这四个文件，逐字保留，只在每个文件末尾各追加 1 个 Phase 3.8 章节（主题与 Sources 行、35 行上限、Status: CANDIDATE、只在 CF-001…CF-016 内引用，均按上一条要求），然后输出四个 `<<<FILE path=...` 完整全文块。

如果读取该 commit 仍然失败，则退化为只输出新增章节：对每个文件给出
<<<SECTION path=docs/en/02-domain-model/<文件名>.md
<新增章节全文，从 ## 标题开始>
SECTION>>>
共 4 个 SECTION 块（en/zh 各 2），由编排层追加到文件末尾。两种输出方式只能选一种。
