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
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-501/manifest.yaml"
        - "#1842"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "This file is the prompt archive carrier for the single adjudication prompt that drove this record. The body is appended byte-for-byte by the executing agent; the placeholder front matter does not claim that prompt provenance is verified."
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
    canonical_scope: "Prompt archive for AID-2026-501: the adjudication prompt delivered to the ChatGPT session whose ruling this record reproduces."
    canonical_scope_id: "ai-development/aid-2026-472-adjudication-prompt-archive"
    canonical_scope_keywords:
      - "AID-2026-501"
      - "prompt"
      - "round-1"
      - "branch-protection-strict"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Prompt Archive - AID-2026-501

This archive holds the single prompt delivered to the adjudicating ChatGPT session for this record. The body below is the exact delivered prompt, appended verbatim; the byte count and SHA-256 in the manifest are computed from this file.

## Round 1
你是本仓库（oahcom/AiMemoryBrainArchitecture）治理裁决方。以下是已实测的量化事实，请据此裁决，不要泛泛而谈。

# 现网 protection（2026-11-30 16:45 +08 现读，非旧快照）
strict=True，enforce_admins=True，required_linear_history=False，required_pull_request_reviews=None，19 个 required context，全部由 GitHub Actions(app_id 15368) 产出，其中包含 "Branch freshness vs base"。

# 两个门禁的真实实现
A) required context "Branch freshness vs base"：scripts/ci/check_branch_freshness.py
   - BASE_SHA = github.event.pull_request.base.sha（事件时冻结，只在 push/reopen/ready 时刷新；main 之后前进不改变它）
   - 判定：git merge-base --is-ancestor BASE HEAD == 0 则 PASS
   - **路径限定**：若落后但增量未触及 GUARDED_ROOTS（13 个 NORMATIVE_ROOTS + docs/en + docs/zh-CN + crates/*/src），打印 warning 后 return 0（PASS）
   - 只在 merge_group 事件用 base_sha，其余用 pull_request.base.sha
B) strict=True：GitHub 平台在每次 PUT /merge 时要求 head 包含**当前** main 尖端，持续重算，全路径无条件。

# 量化事实
1) 最近 22 个已合并 PR（git 计算，非逐条 REST）：
   head==baseRefOid：0/22；head==合并前 main 尖端：0/22
   behind==0：11/22；behind min/max/avg = 0/22/3.36
   分支上存在 sync merge（把 main 回灌）的 PR：16/22，合计 57 个 merge commit（最多 #1685=12）
2) strict 的翻转窗口：behind>0 仍合并成功的最后一个是 #1754 @ 07:33:13Z（behind=7）。
   最强单点：#1685 @ 07:08:30Z 全绿，一直绿到 07:32:22Z（24 分钟），期间 main 前进 22 个提交，照样合并成功。
   此后 5 个合并全部 behind=0，且 #1756 在 08:12Z 前后开始 405。
   → strict 从 False 变 True 的窗口 = (07:33:13Z, 07:48:37Z)。
3) CI 时长 D（13 个 behind=0、完整跑完、无合并后重跑的样本）：min 2.08 / median 2.90 / mean 3.41 / max 6.50 分钟
4) main 前进间隔 I：3h 窗口 n=24，median 4.9 / mean 7.3 分钟；6h n=43，median 4.5 / mean 7.7；最短 0.1 分钟
5) 判据「I > D + L」（L=全绿到 PUT 的延迟，实测中位 1.0 分钟）：
   I < D + L 的占比 = 3h 窗口 33.3%(L=0.25)/37.5%(L=1.0)；6h 窗口 37.2%/39.5%；D 取长尾 6.5 分钟时升到 62%–67%
   → 单轮成功概率 p≈0.62–0.67，期望合并轮数 1/p≈1.5
6) 活锁实拍：#1756 16:12:32 回灌 main（head=75e2c7dbc，当时 main=68ea15d87）→ 16:16:31 main 前进到 58668e08f → behind=1 → PUT 405 → 16:34:06 head 变成 1efe1167（parents=64c313557 + 58668e08f，"Merge remote-tracking branch 'origin/main' into HEAD"）→ 19 项 CI 重跑。`git rev-list --count 75e2c7dbc..58668e08f = 1`。
7) 当前 13 个 open PR：BEHIND 7（#1770 #1769 #1760 #1758 #1756 #1751 #1704）、DIRTY 5（#1767 #1752 #1743 #1742 #1699）、BLOCKED 1（#1766）。#1742 刚从 clean 变 dirty 时零 check-run（pull_request 事件在 merge conflict 时不建 run，此前已裁定过）。
8) 归因：GET /orgs/oahcom/audit-log → 404；GET /orgs/oahcom → 404（oahcom 是个人账号，不是组织；个人账号无 audit log API）。本地工作区对 protection 只有 GET，无任何 PATCH。仓库基线 scripts/ci/baselines/protection-fingerprint.json 自 2026-11-28T09:27+08 落地起就写 strict=true（contexts=16）。

# 需要你裁决的 5 个问题（逐条回答，给结论 + 依据 + 可执行动作）

Q1. `strict=True` 与 required context `Branch freshness vs base` 是否语义重复？
    注意：命题提出者认为二者「都要求 head 含 base，语义重复，只是 strict 持续重算」。
    但实测显示 freshness 是**路径限定 + 事件时冻结的 base**，并不无条件强制祖先关系。
    请明确回答：是重复、部分重叠、还是不重复？如果是「部分重叠」，重叠的是哪个子集，各自的独有部分是哪些。

Q2. 如果判定为（部分）重复：把 strict 设回 False 算不算「放宽门禁」？
    论证要点需覆盖：(a) 合并瞬间的祖先关系是否仍被某个 required context 保证（考虑路径限定与事件时 base 的冻结语义）；
    (b) 不碰 guarded 路径的 PR 在 strict=False 下会出现什么实际风险（给出具体事故形态，不要抽象）；
    (c) 「回到仓库已提交的基线值」与「放宽门禁」是不是同一件事——基线文件自 11-28 起就写 strict=true，线上 False 属于漂移。

Q3. 如果不重复：strict=True 到底多防了什么？给出具体攻击/事故场景（要能落到本仓库的文件与流程上）。

Q4. 若维持 strict=True：活锁怎么解？请对下列方案逐一给出「有效性 / 代价 / 是否可立即落地 / 与现有 19 项 required 的兼容性」：
    (a) 缩短 CI（D 从 3 分钟压到 1 分钟以内）；(b) 批量合并（一次 PUT 前先攒够 N 个 PR）；
    (c) 改用 auto-merge / merge queue；(d) 降低 main 提交频率（例如把直接推送改为定时批推）；
    (e) 把 freshness 检查器改为「与当前 main 尖端比较」从而让 strict 冗余、然后关掉 strict；
    (f) 保持现状 + 操作纪律（全绿后 X 秒内 PUT）。
    并给出你推荐的组合与量化预期（把 33%–40% 的必然失败率降到多少）。

Q5. `strict` 被人从 False 改成 True 这件事本身：应不应该在仓库里留记录？
    谁改的、为什么、有没有裁定依据（audit log 不可得）。给出记录载体（文件路径/PR 形态/字段）与最小可执行写法。

# 约束
- 不要建议 rebase / force-push / amend（全域禁止，已裁定）。
- 不要建议放宽 19 项 required context 中任何一项的判定逻辑，除非你明确论证它本身就是错的。
- 任何 protection 变更由 owner 手工 PATCH，你只需给出确切 body 与命令；你不需要也不能自己改。
- 若你认为命题（「语义重复且 strict 多引入竞态导致活锁」）部分错误，请直接指出错在哪，并给出修正后的命题表述。
