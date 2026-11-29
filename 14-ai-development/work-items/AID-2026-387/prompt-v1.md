---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2026-387/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Prompt snapshot is an authoring reference. Exact transmission provenance has not been independently verified."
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
    canonical_scope: "Implementation instructions for AID-2026-387: tree-aware work-item ID occupancy."
    canonical_scope_id: "ai-development/aid-2026-383-prompt-v1"
    canonical_scope_keywords:
      - "AID-2026-387"
      - "prompt"
      - "aid-claims"
      - "tree-occupancy"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 追加裁决（p77）：#1599 必须改号并补齐树内占号闭环

裁决全文：`D:\code\chatgpt-session-ops\scripts\replies\reply-6b0b9c69-141420.md`（§Q1、§Q2、§Q4，逐字执行，不得改写）。

## 已实测的事实（你上一轮报告未覆盖）

你的 PR **#1599** head `bdb40727ff7dffd52a3d3f9c73128ae06cc36999` 现在 3 项红：

```
Repository hygiene (hard gate)   failure  -> ERROR T-04 duplicate INDEX entry AID-2026-382
Session Evidence                 failure  -> AID-2026-382/manifest.yaml entry #1: issue_refs contains unlinked Issue #1517
Session identity ratchet         failure  -> SESSION IDENTITY: 90 violations, 89 baselined, 1 new
```

根因：**`AID-2026-382` 在 main 上早已被 MG-CANDIDATE round 2 占用**（`origin/main` = `7debef2ca`，`14-ai-development/work-items/AID-2026-382/manifest.yaml` 存在，`scope.issue: "#1517"`，INDEX 第 51 行已有该行）。你的 claim ref 之所以拿到 `201`，是因为 create-only ref 只防并发，不防「树里已有该 ID」——这是 p76 的真实漏洞，不是偶发。

第三条 `Session identity ratchet` 不是你的责任：main 自身已红，新增违规是 `AID-2026-268/manifest.yaml#3`（来自 PR #1570）。已另开工作线 `FIX-268-IDENTITY` 修复，你不需要动它。

## 你要做的（Q1 + Q2）

**Q1｜改号到 `AID-2026-383`**（不回填 375–379，永不复用 382，382 的 claim ref 不得删除/覆盖/移动/改名）：

1. 删除 #1599 新增的那一行 INDEX（`| [AID-2026-382](AID-2026-382/manifest.yaml) | Atomic work-item ID claims via create-only git refs | ...`），**main 已有的 382 行不动**。
2. 新建 `14-ai-development/work-items/AID-2026-383/`：`manifest.yaml`（骨架见裁决 §1.4，必须补齐 `prompt_file_blob_sha` 与 schema 其他必填字段，九键 `review:` 全部保留、不得虚构 reviewer/SHA）、`evidence.md`、`prompt-v1.md`、`session-evidence.md`。
3. 新增 INDEX 行（裁决 §1.3 给出逐字模板；SHA-256/字节数必须由最终落盘文件实际计算）。
4. 建 claim ref `refs/heads/aid-claims/AID-2026-383`（走 Q2 的 writer 树内检查之后）。

**Q2｜补上树内占号（必须进本 PR，不得单开 follow-up）**：

- Writer（`scripts/ci/claim_work_item_id.py`）：在 `publish_candidate()` **之前**、拿到 `base_sha` 之后，检查 `14-ai-development/work-items/<ID>/manifest.yaml` 是否在 base tree、`work_item_id` 是否已在 base 的 manifest 声明集合、ID 是否已在 INDEX 登记；任一命中 → `EXIT_ID_ALREADY_PRESENT_IN_TREE = 4` / `ID_ALREADY_PRESENT_IN_BASE_TREE`，**且不得产生 candidate ref / claim ref / claim commit**。tree API `truncated: true` 或 YAML 不可解析 → 不得继续。
- Checker（`scripts/ci/check_work_item_claims.py`）：实现裁决 §2.2 的三条不变量（A 新增 manifest 必须有 claim；B claim 必须对应 PR 实际新增的 manifest；C 状态符合树生命周期），新增错误 `CLAIM_TREE_MISMATCH`，退出码保持 0/1/2。
- 测试：裁决 §2.4 的 10 个测试名逐条落地，**必须包含本次真实事故的回归**（base 已有 382 manifest + INDEX 有 382 + 无 claim ref → writer 请求 382 → exit 4 且零副作用；以及 claim ref 已存在时 checker 判 `CLAIM_TREE_MISMATCH` exit 1）。
- 验收命令见裁决 §2.5，全部贴原始输出。

**Q4｜顺序**：`FIX-268-IDENTITY` 先合（修 main ratchet），你这条线可以并行做代码；#1599 最终合并前必须：AID-2026-383 注册完整、382 重复行删除、writer/checker 测试全绿、全部 required contexts PASS、独立 exact-Head review 实际发生（未发生就保持 HOLD，不得声称已审查）。

## 纪律

- 不 rebase、不 force、不 amend 已推送提交、不临时改 `.gitattributes`。
- 不得扩充任何 ratchet baseline；不得编造 UUID / 审查者 / 审查结论 / 审查 SHA。
- 未覆盖的判断持锁投 ChatGPT：`D:\code\_aimb\round\.chatgpt.lock` 独占打开（失败 15s 重试），`$env:PYTHONIOENCODING='utf-8'`，`python D:\code\chatgpt-session-ops\scripts\chatgpt_send.py --account acct1 6b0b9c69-6ab4-83ec-aab3-60ab55208867 <prompt_file>`。
- 报告更新到 `D:\code\_aimb\round\CLAIM-LEDGER.md`（追加 §9 p77 改号与树内占号）。
- 最终回复给出：新 head SHA、测试计数（多少 pass）、10 个测试逐条结果、`check_work_item_claims.py` 原始输出、INDEX 改动行数、claim ref 的 SHA、仍未达标项。


---

# 改号说明（p78）

本文件是 p77 任务书的原始快照，正文中的 `AID-2026-383` 是当时的任务编号，不改写。
p78 裁决（reply-6b0b9c69-153050.md）认定 383 已被 PR #1617 在文件型 claim ledger 中登记，
本线改用 `AID-2026-387`；改号细节见同目录 `evidence.md`。
