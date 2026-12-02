# Executed assignment — AID-2026-824

来源：实际下发给本执行会话（Little Code Sauce，会话 side）的任务书。以下为原文逐字记录，含
上下文、步骤、边界与回报要求；两条追加约束（防撞车、Owner 裁决）原样附在后面。

---

## 任务书原文

### 上下文

追平 `feat/2026-12-01-authz-forget-fence-triple-rb`（旧基线 `13b263e4bc`）到 `origin/main`，
然后提交 AID-2026-824 登记文件、开 PR、claim work item、读 mergeable/CI。

### Requirements

- 只改 `crates/memory-authorization/src/forget_fence.rs` 与 `14-ai-development/work-items/AID-2026-824/`；不改 `scripts/`。
- 不 rebase、不 force push、不 merge PR、不碰别人分支/PR；禁止 sleep 或轮询超过 3 次。
- 冲突只解 `forget_fence.rs`；其它文件冲突一律取 `origin/main` 版本。
- 验证三条命令全绿 + `git grep -n "EpochDomain\|IssuerRef" -- crates/memory-authorization` 零命中 + PR diff 只含 `forget_fence.rs`。
- AID：静态测试数用真实数字（unit/integration/doc）；`base_commit_sha` 用 fork 点 main sha；原始 prompt 写 `NOT_AVAILABLE`；跑 `python -X utf8 scripts/render_work_item_index.py --write` 后确认 INDEX diff 只多自己一行。
- PR 正文含 `## Summary`、`## Verification`（真实数字）、`## Breaking change`（写"无"），末尾三行 `Work Item ID: AID-2026-824` / `AI-assisted work: YES` / `Session evidence reference(s): 14-ai-development/work-items/AID-2026-824/session-evidence.md`；所有仓库路径放 ``` 围栏。
- claim：`python -X utf8 scripts/ci/claim_work_item.py --id AID-2026-824 --pull-request <PR号>`，无 token 时把 `.ghtok` 设进 `$env:GITHUB_TOKEN`；push record 被拒则 fetch + rebase 重试最多 3 次。
- 只用 GraphQL + git 协议（REST 已耗尽）；Windows PowerShell，禁止 WSL。
- 回报 ≤12 行。

### Decisions（已定，不要再问）

- 不触碰主工作区 `D:\code\AiMemoryBrainArchitecture`（有他人未提交的 6 个改动 + 5 个未跟踪项，HEAD 在 `fix/admission-replay-actor-binding`）。
- 新 worktree 建在 `C:\Users\Administrator\AppData\Local\Temp\opencode\wt-824`。
- 分支名 `feat/2026-12-01-authz-forget-fence-triple-rb` 被存活 worktree 占用，未 prune、未抢，改用 `git push origin HEAD:feat/2026-12-01-authz-forget-fence-triple-rb` 的 refspec 推送。
- 因 `git worktree add` 用远程分支导致 detached HEAD，未创建本地分支。

### 执行步骤

1. 跑 `cargo fmt -p memory-authorization -- --check` 确认全绿。
2. 提交 AID-2026-824：拷 `D:\code\_aimb\aid_drafts\AID-2026-824\{manifest.yaml,session-evidence.md}` 到 `14-ai-development/work-items/AID-2026-824/`，填真实测试数、`base_commit_sha` = fork 点 main sha、原始 prompt。
3. 跑 `python -X utf8 scripts/render_work_item_index.py --write`，确认 INDEX 只多 AID-2026-824 一行。
4. 提交并 `git push origin HEAD:feat/2026-12-01-authz-forget-fence-triple-rb`（普通推送，非 force）。
5. GraphQL `createPullRequest`，base `main`，正文按规范。
6. 设 `$env:GITHUB_TOKEN` = `.ghtok` 内容，跑 claim 脚本。
7. GraphQL 读 `mergeable` 与 `statusCheckRollup`，红项逐个归因，≤12 行回报。

### 回报格式

≤12 行；写明实际 AID 号、PR 号、claim 结果、CI 红项归因。

---

## 补充约束（原文）

【补充约束，优先级高于原任务】防撞车：有其它会话在并发抢 AID 号（`AID-2026-823` 已被别家引用，
我已把自家 PR1 改号到 828）。你的 `AID-2026-824` 在跑 claim 之前必须做一次实测自检：

1. `git ls-remote origin "refs/heads/aid-claims/AID-2026-824"` 必须为空；
2. `git grep "AID-2026-824" origin/main` 必须为空（目录与 INDEX 都不能已存在）；
3. `git ls-remote origin "refs/heads/aid-claims/*"` 确认没有别的新 ref 落在 823–832 区间。

任一条不满足 → **立即改号**：按 825、826…832 顺序取第一个同时满足上述三条的号（不要与 828 冲突，
828 已被本家 PR1 占用），把目录、manifest `work_item_id`、session-evidence 正文、PR 正文三行全部
改过去，并在回报第一行写明实际号。

若 claim 脚本报 record 已存在或 push 被拒（non-fast-forward），说明号被别人抢先：同样改号重来，
最多 2 次，失败就在回报里写清冲突号与时间。

其余约束不变。

---

## Owner 裁决（原文）

【补充裁决，并入你的任务】Owner 裁定（`reply-6b0ce1c9-131131.md` Q2=A）：

1. **必须**在 `14-ai-development/work-items/<你的AID>/` 里放 `prompt-v1.md`，内容是**你实际收到的这份任务书原文逐字**（含"Windows PowerShell，禁止 WSL"那句、上下文、步骤、边界、回报要求），不得润色/摘要/重排；`session-evidence.md` 里注明"来源：实际下发给子代理的任务书"，并保留"ChatGPT 会话侧原始裁决请求 NOT_AVAILABLE"的声明。不这么做 `Prompt-to-commit trace` 会新增 `NO_TRACE` 红灯。
2. **claim 若失败不要硬重试**：`claim_work_item.py` 有已知缺陷（`/git/trees/{sha}?recursive=1` 的 ~1MB 响应稳定截断，抛 `http.client.IncompleteRead`），正在另一条修复 PR 里修。你只需：把 claim 失败的原样错误写进回报，**不要**手工构造 record、不要绕过脚本、不要改 `scripts/`。修复合入后我会统一补 claim。
3. 其余不变：PR 照开、正文三行照写、红项归因照做。

回报里加一行：`prompt-v1.md` 是否已落盘 + claim 失败的错误摘要。

---

## 环境事实（执行时记录，非任务书内容）

- 平台：Windows（win32），shell 为 PowerShell；本机禁用 WSL，统一入口 `powershell -NoProfile -Command`。
- 工作目录：`D:\code`；临时目录 `C:\Users\Administrator\AppData\Local\Temp\opencode`。
