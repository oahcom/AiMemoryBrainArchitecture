# 任务：为 required-context-audit 的 GraphQL 迁移建立 Issue + 工作项证据，并开 Draft PR

## 环境硬约束
- Windows PowerShell。**禁止 WSL**：不得 `wsl` / `wsl.exe` / 裸 `bash`；需要 POSIX 时用 `C:\Program Files\Git\bin\bash.exe`。
- 仓库 `D:\code\AiMemoryBrainArchitecture`。**自建独立 worktree**，不动主工作区。
- token：`D:\code\_aimb\.ghtok`（PowerShell: `$t=(Get-Content D:\code\_aimb\.ghtok -Raw).Trim()`）。
- 推送：`git -c credential.helper= push "https://x-access-token:$t@github.com/oahcom/AiMemoryBrainArchitecture.git" HEAD:<branch>`。
- **REST core 配额经常 403**：能用 GraphQL 就用 GraphQL（`https://api.github.com/graphql`，独立配额）。需要 REST 时先试一次，403 就换 GraphQL 或改用本地 git。
- PowerShell 坑：`>` 写 UTF-16 BOM；**不要用 `python -c "..."` 跑带引号的正则**，会 PowerShell 撕碎。一律写成 `.py` 文件再运行，落盘用 python `open(...,encoding="utf-8")`。

## 已定事实（不要推翻、不要重新论证）
- 既有分支 `fix/required-context-audit-graphql-20261130`，head `3f912dba2f1f7970b7cedcb2598f2647a82403d4`，已 rebase 到当时 main，**3 个文件**：`.github/workflows/required-context-audit.yml`、`scripts/ci/check_required_context_execution.py`、`scripts/ci/test_check_required_context_execution.py`。
- 该分支已本地验证：`python scripts/ci/test_check_required_context_execution.py` → `Ran 62 tests ... OK`；真实 API 直跑 `--all-open --require-test-merge` → 28 open PR、29 次 GraphQL 请求、零 403；6 个 INCOMPLETE 全是 `not-yet-scheduled`（head 太年轻），符合原有 fail-closed 语义。
- 该文件是**唯一 carrier**：另一个并行实现 #1834 已被要求停止修改该 workflow，只允许后续抽取"仅审计触发 PR"的纯 scope 改动。
- 迁移实现要点（供你写 PR body 用，不必重新分析）：全部读取走 GraphQL primary 桶；`PullRequest.mergeCommit` 对 open PR 恒为 null，因此 merge-ref 见证改用 `object(expression:"refs/pull/N/merge")` 读真实 merge ref 并比对 `parents(first:2)` 的第二父是否等于 head；`CheckRun.app` 不存在，须用 `checkSuite { app { databaseId } }`；分页 `pageInfo.hasNextPage/endCursor` 逐页校验，`hasNextPage=true` 且无 cursor → `INCOMPLETE`；限流按 `Retry-After` 与 `x-ratelimit-reset` 有界等待，超过 `--max-retry-wait` 立即 `INCOMPLETE`，绝不当 PASS；`EXIT_CODES` / `evaluate()` / verdict 判定顺序未改。

## 硬性流程（顺序不能改）
上一轮裁决明确：**必须先建 Issue 并让 `AI-assisted work: YES` 成为 Issue 的初始声明，再建工作项与 session evidence，最后才开 PR。** 反过来做会触发 temporal check 的 `INCOMPLETE`。

### 第 1 步：新建 Issue
- 标题建议：`Required-context audit cannot complete because the REST core quota is exhausted`（英文，仓库惯例）。
- Issue body 必须在**创建时**就包含：
  ```
  AI-assisted work: YES
  Session evidence reference(s): 14-ai-development/work-items/<本工作项 AID>/session-evidence.md
  ```
- Issue 内容要如实描述问题：`required-context-audit` 在 main 上反复 `INCOMPLETE: cannot list open pull requests: HTTP 403 ... API rate limit exceeded for user ID 81014746`，导致执行完整性无法判定；REST core 桶与审计作业共享，被 CI 扇出打爆。**不要**把它描述成 #1580（startup failure）或 #1826（repair deadlock）的重复——那两个的问题定义不同。
- **不要**挂 #1580 / #1826；**不要**使用 `LEGACY_UNDECLARED`。

### 第 2 步：建工作项与 session evidence
- 先读 `14-ai-development/work-items/INDEX.md` 与仓库里负责 AID 分配的 checker/writer，弄清**受控申请流程**，不要手工编造 AID。
- 选一个**当前未被占用**的 AID（近期已用：AID-2026-474 / 475 / 476，需自行确认最新占用情况）。
- 建 `14-ai-development/work-items/<AID>/session-evidence.md`，最小结构（缺内容才允许写 `NOT_RECORDED`/`NOT_AVAILABLE`/`REDACTED` 并解释）：
  ```
  # Session role / use case
  # Actual AI input
  # AI-visible output
  ```
  内容如实：本次是"把 required-context-audit 的读取路径从 REST core 桶迁到 GraphQL 桶"，包含根因、改动边界、62 个离线测试、28 PR / 29 请求的实测。
- 若该 work item 需要 manifest / prompt snapshot entry，按仓库既有 schema 补齐（`role`、`issue_refs`、`implementing_ai_session`、`executed_prompt_snapshot_file`、`executed_prompt_sha256`（必须等于该文件真实字节）、`executed_prompt_bytes`、`executed_prompt_provenance`、`session_reference_status`、`session_evidence_ref`）。**sha256 与 bytes 必须真实计算，不得编造。**
- 若受控 writer 失败或 A/B/D projection 不一致：**停下来回报**，不要手工改 B-ledger、不要复用他人 AID。

### 第 3 步：开 Draft PR
- 基于 `3f912dba2` 的分支（必要时先 rebase 到最新 main，rebase 后重跑 62 个测试）。
- PR body 用**已验证可通过**的 #1784 模板形状：
  ```
  AI-assisted work: YES
  Session evidence reference(s):
  14-ai-development/work-items/<AID>/session-evidence.md
  Related issue(s):
  - #<新 Issue>
  
  | Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
  | --- | --- | --- |
  | #<新 Issue> | YES | 14-ai-development/work-items/<AID>/session-evidence.md |
  ```
  注意：**`Work Item ID:` 不是 PR body 验证器的必填字段**（上一轮据此过严，已修正）。
- body 其余部分按 #1784 的章节结构写：根因 / 修改 / 验证 / 未做与已知限制 / 唯一 carrier 声明。
- **用 GraphQL `createPullRequest` mutation 建 PR**（REST 可能 403），`draft: true`，title 建议 `fix(ci): move required-context audit reads to the GraphQL bucket`。

## 绝对禁止
- 不改 `check_required_context_execution.py` 的语义（除了 rebase 冲突的必要处理；若真冲突先回报）。
- 不把任何一个 `INCOMPLETE` 改成 PASS，不缩小审计覆盖面。
- 不动 `red-required-merges` 相关文件（那是 #1839 的地盘）。
- 不修改 `.github/workflows/required-context-audit.yml` 以外的 workflow。
- 不改任何人的 claim 状态、不改 baseline 文件。

## 回报
- 新 Issue 编号与 URL
- 使用的 AID、`session-evidence.md` 路径、`git diff --stat origin/main...HEAD`
- PR 编号、URL、head SHA、是否 draft
- `Session Evidence` 与 `required-context-audit` 的最终 conclusion（仍红则贴日志原文失败行）
- 受控 writer / claim 流程的实际结果（成功、或失败在第几步、证据）


## Subagent supplement (verbatim, delivered with the task brief)

- Windows PowerShell 环境，**禁止 WSL**（不得 wsl / wsl.exe / 裸 bash）。
- 仓库 D:\code\AiMemoryBrainArchitecture，token 在 D:\code\_aimb\.ghtok。必须自建独立 worktree。
- REST 配额常年 403，优先 GraphQL；建 PR 用 GraphQL createPullRequest mutation。
- 顺序硬约束：先建 Issue（Issue body 里就写 AI-assisted work: YES + evidence 路径）→ 再建 AID 与 session-evidence → 最后才开 Draft PR。反过来会触发 temporal check。
- AID 必须走受控流程，不许手工编造；writer 失败就停下来回报，不要绕。
- 已有分支 `fix/required-context-audit-graphql-20261130` head `3f912dba2`，62 个测试已过、真实 API 28 PR/29 请求零 403；不要重写实现，只做 rebase 与证据/PR 这一层。
- 完成后按任务书「回报」清单回报。
