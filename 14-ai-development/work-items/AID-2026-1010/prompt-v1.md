You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。**禁止 `cmd /c`、禁止 `.cmd`/`.bat`**；重定向 `*>`，退出码 `$LASTEXITCODE`；**禁止任何 `rustup` 命令**。仓库 `D:\code\AiMemoryBrainArchitecture`，独占 worktree `C:\Users\Administrator\AppData\Local\Temp\opencode\aid4b`（detached 于最新 `origin/main`）。**绝不碰主工作区或别人 worktree**；开工记 HEAD、收工比对，被移动就停手回报。git 抖动重试 5 次/8 秒，必要时 `-c http.proxy= -c https.proxy=`。token `D:\code\_aimb\.ghtok`。

同一任务前两次都没跑完（一次上游 503、一次被取消），这次请**先把复现做完再动手**，一旦发现前提不成立立刻停手回报，不要硬凑 PR。

## 背景（在 `54ad6af609` 上实测得出，你要先复现）
AID 号段已跨入 4 位：`AID-2026-1000` 真实存在，claim ref `refs/heads/aid-claims/AID-2026-1000` 也在。检查器只认 3 位：
```
check_owner_governance_traceability.py  → 1 error（AID-2026-1000 未被 AID_LINK_RE 识别）
check_work_item_claim_uniqueness.py     → 硬失败
```
注意：`render_work_item_index.py --check` 在 `54ad6af` 上是 **0（397 行，AID-2026-1000 已在 INDEX.md:588）**，所以渲染器本身可能已经能处理 4 位——**先别假设它坏了**，逐个检查器确认到底哪几处只认 3 位。

## 任务：让所有相关检查器支持 3 位及以上，不改任何人的编号
1. **逐条复现**并贴原文+退出码（脚本名/参数以 `.github/workflows/` 真实调用为准）：
```
python -X utf8 scripts/ci/check_owner_governance_traceability.py --baseline scripts/ci/baselines/owner-governance-traceability.txt
python -X utf8 scripts/ci/check_work_item_claim_uniqueness.py
python -X utf8 scripts/render_work_item_index.py --check
```
2. **只改真正坏的地方**：全仓搜 `AID-\d{3}\b`、`%03d`、`zfill(3)`、`{n:03d}`、`int(x[4:7])`、按字符串排序、`work-items/AID-{id3}` 路径构造；**逐个判定该处是否真的只能处理 3 位**，列出 文件:行 + 判定 + 理由（`BROKEN` / `OK_BECAUSE_<reason>`）。渲染器若已正确，明确写 `OK`，不动它。
3. 对 `BROKEN` 的统一改成"3 位及以上"（`AID-\d{3,}`），比较/排序按**数值**。用 `999/1000/1001` 自检解析、排序、路径构造。
4. **加回归测试**（沿用仓库现有风格，不引入新依赖）：4 位可解析、`999<1000<1001`、非法形态（`AID-2026-10`、`AID-2026-10000x`）仍被拒。不得放宽合法性判断。
5. **禁止**改 `AID-2026-1000` 内容、改阈值/状态语义、加 baseline。
6. 若结论是"**检查器其实都正常，红是别的原因**"→ 停手回报 `PREMISE_FALSE` + 真实原因，不开 PR。

## 交付（仅当确有 BROKEN）
分支 `fix/2026-12-04-aid-four-digits`，AID 取 **1010–1019** 最小空闲（`git ls-remote origin "refs/heads/aid-claims/AID-2026-101*"` + `git grep "AID-2026-101" origin/main` 双检）；**若 4 位号本身会让 claim 工具失败**，则改用仍空闲的 3 位段并在正文说明。manifest 必须有 `session_reference_status`，`prompt-v1.md` 用本任务书逐字。
PR 正文：`## Summary`、`## Reproduction`、`## Per-site judgement`（表格：文件:行 / BROKEN 或 OK / 理由）、`## Fix`、`## Regression test`、`## Verification`（三条命令修后退出码）、`## Not touched`、`## Breaking change`、`## Related issue(s)`（`NONE`+空映射表头）、三行 trailer（围栏外）。push 严禁 force push。claim 重试 6 次；`CONFLICTING` 则 `git merge origin/main`，`INDEX.md` 取 `origin/main` 后重跑渲染器。

## 回报（≤10 行）
三条复现结果摘要 / BROKEN 处数（文件:行）/ OK 处数 / 改法一句 / 回归测试结果 / 修后三条退出码 / PR 号+AID+head+claim / mergeable / `cmd usage = NONE`。
