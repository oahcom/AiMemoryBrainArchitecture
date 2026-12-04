You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。**禁止 `cmd /c`、禁止 `.cmd`/`.bat`**；重定向 `*>`；**禁止任何 `rustup`、不要跑 cargo**。仓库 `D:\code\AiMemoryBrainArchitecture`，独占 worktree `C:\Users\Administrator\AppData\Local\Temp\opencode\dm14fix`（detached 于最新 `origin/main`）。**绝不碰主工作区或别人 worktree**；开工记 HEAD、收工比对，被移动就停手回报。git 抖动重试 5 次/8 秒，必要时 `-c http.proxy= -c https.proxy=`。token `D:\code\_aimb\.ghtok`。

## 已取证的事实（不要重复推理，直接引用）
- 冲突点：`scripts/check_document_management.py:3216-3220`（判据）+ `:155-166` 的 `"14-ai-development/work-items/**"` 路径例外表 + `:2972 historical_archive_path()`。
- 机制：`INDEX.md` 因为"住在 `work-items/` 里"被判为**历史归档**，所以 `M` 状态直接触发 `DM-14 historical-archive content is frozen: .../INDEX.md has Git status M`，`EXIT=1`。
- 死锁证明：同一棵树里，**不写 INDEX 行** → `hygiene EXIT=1`（`linked=414/415`，缺一条）；**写 INDEX 行** → `DM-14 EXIT=1`。无审批、无 baseline、无 force 出口。
- 规则来自 `#2681`（`ae8ebeda53`，2026-12-04 15:11:02）——在此之前 0% 触发，之后 100% 触发。这是**新规则引入的边界缺口**，不是历史遗留。
- 完整取证见 `D:\code\_aimb\dm14_index_conflict.md`。

## Owner 裁决（必须严格遵守）
```
Q1=A   排除 INDEX.md 的**机器生成部分**；不许排除整个 work-items/ 目录
Q2=A1  在 DM-14 规则里**明确列出**该例外；不许改渲染器绕过，不许让检查器按"一次 --write"推定整文件都是机器生成
Q3     机械修正，不需要 ADR
Q4=C   规则修正合入前，任何 lane 不得跳过 INDEX / 先合目录后补索引 / 借别人 AID
```

## 任务
1. **先复现死锁**（两条命令，各贴退出码与原文）：
```
# 情形 A：不写 INDEX 行
python -X utf8 scripts/ci/check_repository_hygiene.py --base <origin/main 全SHA> --head <HEAD>
# 情形 B：写了 INDEX 行
python -X utf8 scripts/check_document_management.py --require-changed origin/main
```
2. **实现 Owner 选的 A1**：
   - 在 `check_document_management.py` 里为"工作项索引的机器生成内容"加**显式、窄口径**的例外：只针对 `14-ai-development/work-items/INDEX.md`，且理由写成"渲染产物，其一致性由 required 的 `render_work_item_index.py --check` 约束"，并**引用该 required 检查的位置**（`document-management.yml:246` 附近，以你实测为准）；
   - **不许**：把 `work-items/**` 整体豁免、把判据改成"文件里有没有 `--write` 生成标记"、按时间戳/作者猜、或直接删掉 DM-14 的判据。
   - 例外必须有注释说明"DM-14 保护的是人工治理正文，渲染索引不是治理裁决正文"。
3. **回归测试**（关键，缺一不可）：
   - ① 渲染器生成的 INDEX 变更 → **不**触发 DM-14；
   - ② 人工修改 INDEX 里**非生成内容**（例如在文件中插入一段手工正文/篡改条目文字，使 `--check` 重渲染不一致）→ **仍**触发（这条同时由 `render_work_item_index.py --check` 兜住，要证明它确实报错）；
   - ③ 其它 `work-items/` 下的人工文档（如某个 `manifest.yaml`）变更 → **仍**触发 DM-14（证明例外没有外溢到整个目录）；
   - ④ `directories == linked` 仍成立、`render_work_item_index.py --check` 仍能发现漂移。
   全部作为自动化测试写进既有测试文件（沿用 `scripts/ci/test_check_document_management.py` 风格），不许只手工验一次。
4. 复跑：
```
python -X utf8 scripts/check_document_management.py --require-changed origin/main
python -X utf8 scripts/ci/check_repository_hygiene.py --base <origin/main 全SHA> --head <HEAD>
python -X utf8 scripts/render_work_item_index.py --check
python -X utf8 -m pytest scripts/ci/test_check_document_management.py -q     （或 unittest 形态，按仓库实际）
```
贴修前/修后退出码。

## 交付
分支 `fix/2026-12-04-dm14-index-generated-exception`。**AID 取三位数空号**（4 位仍被 `AID-[0-9]{4}-[0-9]{3}` 挡死）：`git ls-remote origin "refs/heads/aid-claims/*"` 全量 + `git grep -o "AID-2026-[0-9]\\{3\\}" origin/main -- 14-ai-development/work-items/INDEX.md`，取差集最小号；取号后**先跑一次 hygiene 自检准入**（临时目录 → rc=0）再正式写入。manifest 必须有 `session_reference_status`，`prompt-v1.md` 用本任务书逐字。
PR 正文：`## Summary`、`## The deadlock`（两条命令互斥的真实输出）、`## Owner ruling applied`（Q1=A/Q2=A1 原文）、`## The exception`（精确到函数与行、为什么窄口径）、`## Regression tests`（①②③④ 逐条）、`## Why DM-14 is not weakened`、`## Verification`、`## Not touched`（未动渲染器、未动 hygiene、未豁免整个目录）、`## Breaking change`、`## Related issue(s)`（`#2681` + 空映射表头）、三行 trailer（围栏外）。push 严禁 force push；**分支被外部改写/追加提交 → 立即停手回报**。claim 重试 6 次；`CONFLICTING` 则 `git merge origin/main`。

## 回报（≤10 行）
两条命令修前原文与退出码 / 例外实现位置（文件:行）/ ①②③④ 回归各自结果 / 四条命令修后退出码 / PR 号+AID+head+claim / mergeable / `cmd usage = NONE`。
