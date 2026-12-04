You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。**禁止 `cmd /c`、禁止 `.cmd`/`.bat`**；重定向 `*>`；**禁止任何 `rustup` 命令**。仓库 `D:\code\AiMemoryBrainArchitecture`，独占 worktree `C:\Users\Administrator\AppData\Local\Temp\opencode\protfp`（detached 于最新 `origin/main`）。**绝不碰主工作区或别人 worktree**；开工记 HEAD、收工比对，被移动就停手回报。git 抖动重试 5 次/8 秒，必要时 `-c http.proxy= -c https.proxy=`。token `D:\code\_aimb\.ghtok`。

## 事实（`211116bb86` 实测）
`Protection fingerprint` 在 main 上红，原因是：
```
missing=['crate-layering','rt-gates']
```
这是 **#2599 的"该消未消"**：那个 PR 补了 `Test reachability` 之后，这个检查换了另一个原因继续红。`main-required-contexts.json` 与 `protection-fingerprint.json` 是同一条链上的两个文件，`declared=4 required=4` 已对齐，但保护规则快照里缺这两个 required check。

## 关键前提：先证明 token 能不能读 /protection
`Protection fingerprint` 依赖 GitHub branch protection API。本 token 可能是只读或权限不足。
**第一步就做这个探测**，不要先改文件：
```
GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection
```
- 若 200：继续任务。
- 若 403/404：**停手回报 `INFRA_BLOCKED`**，贴 HTTP 状态与响应体前 300 字，说明"需要能读 /protection 的 token 或仓库管理员权限"，**不要**用猜测值填快照、不要 `--update` 拿默认值糊过去。

## 任务（仅在 token 可读时）
1. 复现：按 `.github/workflows/` 真实调用跑 `check_protection_fingerprint.py`（含需要的 `GITHUB_TOKEN`/参数），贴原文 + 退出码 + 它读哪个快照文件（给 文件:行）。
2. **逐项核对**：快照里 `crate-layering`、`rt-gates` 这两个 required check 现在**是否真实存在于 branch protection**。
   - 存在但快照没记 → 机械补记（快照未追上现实）；
   - 不存在于 protection → **不要补进快照**，那是伪造"我们要求了这个检查"；改为报告"protection 缺 required check"，归 `NEEDS_OWNER`（加 required check 是仓库设置动作，属人类权限）。
3. **禁止**：改检查逻辑/阈值、把缺的 check 直接从期望列表删掉、用 `continue-on-error` 或 baseline 掩盖。
4. 修完复跑，贴修前/修后退出码。

## 交付（仅当判定为"快照未追上现实"且 token 可读）
分支 `fix/2026-12-04-protection-fingerprint-required-checks`。AID 用**三位数空号**（`AID-2026-909` 已确认空闲；取号后仍要 `git ls-remote origin "refs/heads/aid-claims/*"` + `git grep` 双检，且**取号后先跑一次 `check_repository_hygiene.py --base <main 全SHA> --head <HEAD>` 自检准入**；四位数目前 `check_repository_hygiene.py:278,284` 与 `check_traceability.py:35` 仍钉死 `{3}`，别用四位数）。manifest 必须有 `session_reference_status`，`prompt-v1.md` 用本任务书逐字。
PR 正文：`## Summary`、`## Reproduction`、`## /protection probe`（HTTP 状态 + 关键字段）、`## Per-context judgement`（crate-layering / rt-gates 各自：protection 里有吗 / 快照里有吗 / 处置）、`## Why this is not fabrication`、`## Verification`、`## Not touched`、`## Breaking change`、`## Related issue(s)`（`#2599` + 空映射表头）、三行 trailer（围栏外）。push 严禁 force push。claim 重试 6 次；`CONFLICTING` 则 `git merge origin/main`，`INDEX.md` 取 `origin/main` 后重跑渲染器。

## 回报（≤9 行）
`/protection` HTTP 状态 / 判定（INFRA_BLOCKED 或可做）/ 两个 check 在 protection 与快照中的存在情况 / 修法一句 / 修后退出码 / PR 号+AID+head+claim / mergeable / `cmd usage = NONE`。
