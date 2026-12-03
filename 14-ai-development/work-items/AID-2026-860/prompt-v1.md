You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。**最小修复 PR，只动检查器与它的测试。**

## 缺陷（已实测，`origin/main` 干净 worktree）
```
$ python -X utf8 scripts/ci/check_rt_gates.py
RT SUMMARY: passed=0 failed=0 not_runnable=0 path_missing=0 registered_pending=20
RT gate evaluation: PENDING BASELINE (20/20 registered as approved-but-unimplemented) ...
$ echo $?
0
```
**20 条 RT 一条都没验收，退出码却是 0。** 来源是已合入的 `#2438`（`AID-2026-984`，lane `lane-rt/gate-baseline`）：它往 `rt_gates.json` 加了顶层 `registered_pending` 块（每条 gate 一条，带 `path`/`reason`/到期日 `2027-01-31`），并把该态的退出码定为 **0**。

副作用：`path_missing` 从 15 变成 **0**，而文件其实依然不存在——可计数信号被抹掉了。

## Owner 裁决（`D:\code\chatgpt-session-ops\scripts\accounts\acct3\replies\reply-6b0ce1c9-133057.md`，Q1=A / Q2=A）
Q1=A 原文要点：
> `REGISTERED_PENDING` 可以保留为独立的登记状态，供报告展示，但**必须非零退出，与 `PATH_MISSING` 同级**；登记未实现项不等于验收通过。
> 保留 `registered_pending` 的 path、reason、到期日及独立计数；**同时恢复缺失语义的可见性**，报告必须明确显示 `passed=0`、`registered_pending=20`，并以非零退出阻断 required check。**不得把登记状态计入 PASSED，也不得用到期日豁免退出码。**

Q2=A：由本 lane 提最小修复 PR；**不回退登记内容**，不改其他 lane 的测试文件。

## 任务
1. 从最新 `origin/main` 起分支 `fix/2026-12-03-registered-pending-must-fail`。
2. 先读 `scripts/ci/check_rt_gates.py` 中 `registered_pending` 相关实现（`validate_registered_pending` ~`:328`、汇总与退出码在 `:1179`–`:1340` 一带），确认当前把它算成 0 的确切位置。
3. 改（**最小面**）：
   - `REGISTERED_PENDING` 的退出码与 `PATH_MISSING` **同级非零**（沿用现有退出码表，不要新增语义，除非现有表里没有合适的码）；
   - **登记不等于文件存在**：一条 `registered_pending` 项若其 `planned_test_path` **在树里不存在**，`path_missing` 计数**必须仍然 +1**（即 `path_missing` 恢复真实值，`registered_pending` 是附加标注而不是替代）；若文件存在但未跑过，则照旧归 `NOT_RUNNABLE`。原文与退出码都要能同时看到 `passed=0 registered_pending=20` 这类真实组合；
   - 汇总行与 `RT gate evaluation:` 文案必须同时呈现 `passed` / `failed` / `not_runnable` / `path_missing` / `registered_pending` 五个数，**不得让任何一项因为别人存在而显示 0**；
   - **不动** `registered_pending` 块的内容（path / reason / 到期日 / 数量），**不动** `rt_gates.json` 的这个块本身。
4. 测试（加在 `scripts/ci/test_check_rt_gates.py`，≥4 条，必须能真跑）：
   - 20 条全部 `REGISTERED_PENDING` 且文件全不存在 → `path_missing=20`、`registered_pending=20`、**退出码非零**；
   - `REGISTERED_PENDING` 但文件存在且没跑过 → 归 `NOT_RUNNABLE`，仍非零；
   - `--run` 下真实通过的门禁 → 计入 `PASSED`，且**不会因为同文件里存在 registered_pending 项而被拉低或掩盖**；
   - 到期日过期 → 仍按既有语义报错（回归保护，别改坏）。
5. 验证（贴真实输出）：
```
python -X utf8 scripts/ci/check_rt_gates.py ; echo exit=$?
python -X utf8 scripts/ci/check_rt_gates.py --self-test
python -X utf8 -m pytest scripts/ci/test_check_rt_gates.py -q
python -X utf8 scripts/ci/check_test_reachability.py
```
当前树应变成 `path_missing=20 registered_pending=20`、**退出码非零**。
6. **AID**：在 **860–869** 号段内取最小空闲号（`git ls-remote origin "refs/heads/aid-claims/AID-2026-8*"` + `git grep "AID-2026-8" origin/main` 双检）。目录含 `manifest.yaml`（**必须有 `session_reference_status`**）、`session-evidence.md`、`prompt-v1.md`（本任务书逐字）。
7. `render_work_item_index.py --write` → 提交 → push（**严禁 force push**）→ 开 PR（base `main`）。
   标题 `fix(ci): REGISTERED_PENDING must not turn an unimplemented RT baseline green (AID-2026-8XX)`。
   正文：`## Summary`（含 `passed=0` 却 exit 0 的实测证据、`path_missing` 被抹成 0 的副作用）、`## What changes`、`## What does not change`（登记块的 path/reason/到期日与数量一字不动）、`## Verification`（真实输出）、`## Breaking change`（`rt-gates` required check 从绿转红，这是裁决要求的）、`## Not claimed`（"未实现任何 RT 测试"）、`## Related issue(s)`（`NONE` + 空映射表头）、三行 trailer（代码块外）；仓库路径全放 ``` 围栏。
8. claim：失败最多重试 6 次（多为 `IncompleteRead`，第 2 次常成功）。
9. 若 PR 变 `CONFLICTING`：`git merge origin/main`（**不 rebase、不 force push**）；`INDEX.md` 取 `origin/main` 版本后重跑渲染器。

## 边界
只改 `scripts/ci/check_rt_gates.py`、`scripts/ci/test_check_rt_gates.py`、自己的 work item 目录与 INDEX；**不碰 `crates/`**、不改 `rt_gates.json` 的 `registered_pending` 块与 20 条 gate 行、不改 `arch-gates.yml`、不 merge、不 force push。

## 回报（≤10 行）
AID、PR 号与 URL、head、改动的函数/行号与 diff 行数、四类测试各自结果、当前树修后的完整汇总行与退出码、`path_missing` 是否恢复真实值、claim 结果、mergeable 与红项归因。
