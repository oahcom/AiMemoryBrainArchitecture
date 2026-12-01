---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

The supplied assignment identifies this work as a subagent task spawned by another session. The platform did not record an AI session identity for this work. Accordingly, the session identity is recorded as `NOT_RECORDED`; no free-text session label or inferred session identifier is asserted.

## Actual AI input

The assignment text available for this snapshot is reproduced below. It is the task instruction supplied for this work item.

> You are a subagent spawned by another session.
> Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。
>
> **内容/文案决策投 ChatGPT**：`chatgpt_send.py --account acct3 6b0ce1c9-a1a4-83ec-bfad-d0d5610fb666 <packet.md>`。机械操作自己做。
>
> ## 背景（已实测）
> main 的 `Repository hygiene (hard gate)` 唯一根因是两个 work-item 目录缺 INDEX 行：
> ```
> ::error::index membership violation: directory present, no index entry: 14-ai-development/work-items/AID-2026-710
> ::error::index membership violation: directory present, no index entry: 14-ai-development/work-items/AID-2026-802
> ```
> 修复已在分支 `fix/2026-12-01-index-membership-802-710` @ `dc51f3b1e0`（补了两行 INDEX，本地 `check_repository_hygiene.py` rc=0，`directories=304 linked=304`）。**该分支没有 work item 登记、没有 PR**。
>
> ## 任务：把它变成一个可合的 PR
> 1. 基于该分支继续（`D:\code\_aimb\wt-index` 已存在，若被别的会话占用就新开 worktree）。
> 2. **AID 取号**：`git ls-remote --heads origin "refs/heads/aid-claims/*"` 看真实占用，取一个空闲号（801/802/710 已被别人占用，别用）。claim ref 必须是**独立 create-only record commit**（`claim(AID-2026-XXX): create-only claim record`），严禁指向既有提交（621 已因此永久报废且不可删）。
> 3. 建 work item 三件套 `14-ai-development/work-items/<AID>/{manifest.yaml,prompt-v1.md,session-evidence.md}` + INDEX 一行：
>    - `prompt-v1.md` 必须带 `document_metadata` front matter（`lifecycle.approval.decision_status` 用合法枚举值，Draft 即可）；
>    - `session-evidence.md` 必须有 `Session role`、`## Actual AI input`、`## AI-visible output`（原文不可得时写 `NOT_AVAILABLE` + 如实说明）；
>    - `implementing_ai_session` 只能用合法 sentinel，不要写自由文本。
> 4. 先建 Issue（正文含 `AI-assisted work: YES` 与 `Session evidence reference(s):`），再建 PR（base main），PR 正文四行声明齐全 + Issue 表头行。
> 5. 建 PR 后立刻 `python -X utf8 scripts/ci/claim_work_item.py --id <AID> --pull-request <N> --source-branch fix/2026-12-01-index-membership-802-710 --repository oahcom/AiMemoryBrainArchitecture --repair-projection`（REST 403 就跳过并如实回报，不要循环重试）。
> 6. 本地复验 hygiene rc=0 后再 push。**不要 merge**。
>
> ## 边界
> 只改该分支；不碰 `scripts/`、不碰别人分支；GitHub 写操作走 GraphQL（REST 已 403）；禁止 sleep/轮询；查状态 `oc_tools.py pr-status <N>` 一次。
>
> 回报 ≤12 行：新 AID、PR 号、head、hygiene 本地 rc、投影是否成功、PR 当前红项与归因（系统性 vs 本 PR）。

## AI-visible output

The available output for this authoring step is the work-item registration content in this document set: the manifest, prompt snapshot, session evidence, Issue body, and PR body. The platform did not provide a separately recorded transcript of the implementing AI session or its complete execution trace.

NOT_RECORDED

The implementing AI session identity and a verbatim session transcript could not be obtained from the platform for this work. The supplied assignment text is available and reproduced in `prompt-v1.md` and this section; no session identifier or unobserved tool output is fabricated. The branch facts and local validation result stated in the task packet are recorded as supplied facts, not as independently re-run checks by this authoring step.