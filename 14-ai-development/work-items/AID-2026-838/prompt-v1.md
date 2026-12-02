You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。**独立 CI 门禁增强 PR，不混入架构功能代码。**

## 事实
`scripts/ci/rt_gates.json` 声明了 20 条 `RT-01..RT-20` 的 `planned_test_path`，**逐条实测全部 ABSENT**。而 `check_rt_gates.py` 目前无法区分"路径缺失 / 测试存在但不可执行 / 测试失败 / 测试通过"。

## Owner 裁决（`D:\code\chatgpt-session-ops\scripts\accounts\acct3\replies\reply-6b0ce1c9-193758.md`）
- Q1=C 执行约束原文：**`check_rt_gates.py` 必须区分路径缺失、测试不可执行、测试失败和测试通过；文件存在不等于门禁通过。在真实测试尚未落地前，门禁如实报告缺失或未就绪，不得把它们包装成合法通过态。**
- Q2=B 执行约束原文：**明确记录 `crates/bmcp-server/tests/rt_scenarios.rs` 中的 `rt_01..rt_17` 不对应 V3 的 `RT-01..RT-17`，不得被 RT 门禁发现逻辑、审计报告或验收记录计作 V3 证据。**

## 任务
1. 从最新 `origin/main` 起分支 `fix/2026-12-02-rt-gate-four-state`。
2. 先读 `scripts/ci/check_rt_gates.py` 与 `scripts/ci/rt_gates.json`，弄清现有判定逻辑与输出格式。
3. 改 `check_rt_gates.py`：为每条 RT 输出**四态之一**并给退出码语义：
   - `PATH_MISSING` —— `planned_test_path` 不存在（**当前 20 条全属此态**）；
   - `NOT_RUNNABLE` —— 路径存在但无法执行（需要外部服务/feature 未启用/被 `#[ignore]` 覆盖且未显式运行）；
   - `FAILED` —— 实际运行且失败；
   - `PASSED` —— 实际运行且通过（**只有真跑过才能是此态**）。
   要求：四态都有明确文案与汇总（例如 `RT SUMMARY: passed=0 failed=0 not_runnable=0 path_missing=20`），退出码区分"存在未就绪项"与"存在失败项"；**不得**把 `PATH_MISSING` 或 `NOT_RUNNABLE` 计入通过。
4. 改 `scripts/ci/rt_gates.json`（最小改动，只加注记字段，不动既有映射）：为 `bmcp-server/tests/rt_scenarios.rs` 增加排除声明（例如 `exclusions` 段：path + reason + `not_evidence_for` 列表 `RT-01..RT-17`），并在 `check_rt_gates.py` 的发现逻辑里主动跳过它——**即使它的测试名匹配也不得计为证据**。
5. 测试（≥5，加在既有测试文件里）：
   - 20 条全 `PATH_MISSING` → 汇总正确、退出码正确；
   - 路径存在但被排除的 `rt_scenarios.rs` → **不计入**任何 RT；
   - 路径存在但不可执行 → `NOT_RUNNABLE`，不计通过；
   - 存在失败 → 非零退出；
   - 全通过（用临时 fixture 模拟）→ `PASSED` 且仅此情况退出 0。
6. 验证：
```
python -X utf8 -m pytest <你加测试的文件> -q
python -X utf8 scripts/ci/check_rt_gates.py      # 当前应为 path_missing=20
python -X utf8 scripts/ci/check_test_reachability.py
```
7. AID：`git ls-remote origin "refs/heads/aid-claims/AID-2026-83*"` + `git grep "AID-2026-83" origin/main` 双检后取 **838**（被占顺延 839/840…，避开 826/829/830/833/834/835/836/837）。目录含 `manifest.yaml`（**必须有 `session_reference_status`**）、`session-evidence.md`、`prompt-v1.md`（本任务书逐字）。
8. `render_work_item_index.py --write` → 提交 → push（**严禁 force push**）→ 开 PR。标题 `fix(ci): make the RT gate checker distinguish missing, not-runnable, failed and passed (AID-2026-83X)`；
   正文含 `## Summary`、`## Verification`（当前 20 条的实际输出）、`## Breaking change`（若有，说明退出码语义变化）、`## Not claimed`（"未实现任何 RT 测试，当前仍 0 条可验收"）、`## Related issue(s)`（`NONE` + 空映射表头）、三行 trailer（代码块外）；仓库路径全放 ``` 围栏。
9. claim：`python -X utf8 scripts/ci/claim_work_item.py --id <AID> --pull-request <PR号>`；失败最多重试 6 次。
10. GraphQL 读 `mergeable` 与 `statusCheckRollup`。

## 边界
只改 `scripts/ci/check_rt_gates.py`、`scripts/ci/rt_gates.json`、它的测试、自己的 work item 目录与 INDEX；**不碰 `crates/`**、不写任何 RT 测试、不 merge、不 force push。

## 回报（≤10 行）
实际 AID、PR 号与 URL、新 head、四态判定规则与退出码、当前 20 条的实际汇总行、`rt_scenarios.rs` 排除机制的实现方式、5 类测试结果、claim 结果、mergeable 与红项归因。
