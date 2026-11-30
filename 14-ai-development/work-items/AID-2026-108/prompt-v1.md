---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: ai-development
  role: work-record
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
        - "14-ai-development/work-items/AID-2026-108/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-26"
      last_verification_note: "Snapshot of the user-directed task; prompt provenance is recorded as NOT_VERIFIED."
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-108 — Prompt snapshot v1

The following is the user-directed task snapshot, preserved byte-for-byte for the session evidence reference.

~~~text
﻿审计做完了，任务换一个：**做一次小的登记纠错**（不再是只读）。

## 目标：修正 AID-2026-099 里一条已过期的钉

事实：
- `14-ai-development/work-items/AID-2026-099/manifest.yaml` 第 68 行写 `AID-2026-098 = NOT_AVAILABLE_ON_BASELINE`
- `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` 第 88 行同样写着 098 在写作基线上不可得
- 但 **AID-2026-098 已经随 PR #1283 合并进 main**（merge commit `cdba0b73`），`10-storage-consistency/storage-physical-consistency-contract.md` 三份文档齐全，18 检查点 = 10 `DOCUMENTED_ONLY` + 8 `EVIDENCE_REQUIRED`

所以这两处是**基线过期**，不是仓库缺口。要留痕纠正，不能直接改已合并的 099 内容（编号与内容不得改写）。

## 执行

1) 新建 `14-ai-development/work-items/AID-2026-108/`（编号 free：090-096、098-103 占用，097/104/105/106/107 已分配）。
2) 写纠正记录（Canonical + `docs/en/` + `docs/zh-CN/` 三份，结构一致，GOV-DOC-002 元数据齐全）：
   - 记录纠正前原文（099 manifest 第 68 行、H 合同第 88 行的实际文本）
   - 记录纠正后的正确表述：098 已于 PR #1283 合并，给出 merge commit `cdba0b73`、合同三份路径、18 检查点统计
   - 明确说明「这是基线过期纠正，不改变 099 的任何规范结论；HIR-06 引用 098 仍然成立」
3) 在 099 的 manifest 与 H 合同正文里做**最小改动**：只把「不可得」改成「已于 PR #1283 合并，见 AID-2026-098」，并在改动处标注 `corrected_by: AID-2026-108`。不要动其它任何文字、不要重排。
4) 在 #1211 留一条评论，说明 098 已落地、H 合同的 Storage 映射现在可以对着真实合同核，但 HIR-06/16/17/18 的**实现证据仍然缺**。
5) 分支 + Draft PR，`id_status: PROVISIONAL`；16 项全绿后**自己合并**，合并后核 blob（含被改动的 099 manifest 与 H 合同三份）。

硬约束：不改任何规范结论；不动 098 的内容；不伪造证据；不关 Issue。

回报：纠正前/后原文对照、改动文件清单与 blob、PR 链接、16 项、merge commit SHA、#1211 评论链接。
~~~
