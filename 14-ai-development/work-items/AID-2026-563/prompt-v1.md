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
      last_verification_note: "This file is an executed prompt snapshot. Its content is preserved as supplied task material. Independent prompt provenance, review, and Owner acceptance are not asserted."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Executed prompt snapshot - AID-2026-563

本文件是本次 AI 会话实际投递的 prompt 原文副本：第一段为父会话下发的 PR #1864 修复任务，第二段为同一会话的 follow-up PR 指令。两段均为逐字副本。

---

## 第一段：修 PR #1864 唯一的红

修 PR #1864 唯一的红（真实内容问题，已定性，不用再诊断）。

已实测证据（直接用）

CI 合并树 refs/pull/1864/merge = 2816fc400，head 7d109c9c5。

FAIL: 1 error(s)
  DM-01 missing document_metadata block: 14-ai-development/work-items/AID-2026-543/prompt-v1.md

用 live main（ff14b1b39）作 base 复跑，逐字相同 —— 不是 base 冻结，是文件真的缺块。

正确形状（main 上 14-ai-development/work-items/AID-2026-007/prompt-v1.md 前 10 行）：

---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
---

#1864 分支上的错误形状：AID-2026-543/prompt-v1.md 首行就是 `# Executed prompt snapshot - AID-2026-518`，没有任何 `---` front-matter。

同时修一处改号残留：正文标题写的是 AID-2026-518，而目录已是 AID-2026-543（提交 a561bd385 只改了目录与 manifest）。这类残留是本仓库反复出现的缺陷（AID-511 残行、AID-442 重复行都是同族），必须一并清掉。

执行步骤：worktree 隔离；按契约向 ChatGPT 取逐字编辑块（===FILE: <path>|REPLACE=== / ---OLD--- / ---NEW--- / ===END===）；改 prompt-v1.md 会改变 prompt_sha256 / prompt_bytes / prompt_file_blob_sha，必须同步更新 manifest.yaml 里所有引用该 prompt 的钉；本地门禁必须全 0；单次非 force push。

绝对不要做：不合并 PR、不 update-branch、不轮询 contexts；不改 baseline、不改 main-required-contexts.json；不动其它 PR 的文件。

---

## 第二段：follow-up PR 指令（本工作项的执行依据）

开一个 follow-up PR，把 518 残留从 main 上清掉。修复落在分支上但 PR 已先被合并，所以 main 仍带着 AID-2026-543/prompt-v1.md 里的 518 残留（blob 9eb810c3）。

为什么必须开：改号残留是本仓库已反复出现的缺陷类（AID-511 残行、AID-442 重复行、这次 518 残留），而且 prompt-v1.md 是按字节钉死的证据文件 —— 留着旧号会让后来人把两个身份搞混，这比一个红检查更严重。

执行：从现有的修复提交开新 PR，不要新开分支；取新 AID（三源核对：aid-claims refs、work-item-claims registry、work-items 目录，取 max+3 以上、三源皆空的号）；claim 的 create-only POST 必须同时写 pull_request_number；工作项三件套 + INDEX 行按仓库既有形状；PR 正文按既有模板，Session evidence reference(s) 后面不要加反引号；Validation 段写明四个门禁的实测 exit code；不要在 PR 里顺手改别的东西 —— 只清 518 残留 + pin 同步。

必须留下两条事实（写进 PR 正文 Notes）：其一，check_work_item_manifest_schema.py 的正确调用形状是 --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json，不加这两个参数会吐出 888 条 legacy ratchet 噪音；其二，main 上 Work Item manifest schema (read-only baseline) 的 advisory 红来自 AID-2026-545/manifest.yaml 的 4 条 finding，与本次改动无关。

绝对不要做：不合并 PR、不 update-branch、不轮询 contexts、不改 baseline、不改 main-required-contexts.json、不碰 aid-claims/* 已有 ref。
