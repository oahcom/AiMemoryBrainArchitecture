You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。**数据清理 PR，只改 `scripts/ci/rt_gates.json` 的一个块。**

## 背景
`#2438` 给 `scripts/ci/rt_gates.json` 加了顶层 `registered_pending` 块（每条 gate 一条，带 `path`/`reason`/到期日），用于登记"已批准但未实现"的门禁。检查器自带一个**自清洁棘轮**：

```python
# scripts/ci/check_rt_gates.py:1412 / 2047-2059
result["stale_registration"] = True   # 当该门禁现在真的 PASSED
# "PASSED: delete the stale entry"
# 触发 E_BASELINE_STALE，exit 1
```

也就是说：**门禁一旦真的跑通，它那条 `registered_pending` 登记就变成假话，必须删掉，否则检查器报 `E_BASELINE_STALE` 并非零退出。**

## 实测：哪些条目已经 stale
在 `origin/main` 干净 worktree 上 `--run` 后报 `E_BASELINE_STALE`，涉及 **RT-05 / RT-07 / RT-15 / RT-19 / RT-20**。其中：

- **RT-05**（`crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs`）— 已由 `#2390` 合入并通过
- **RT-07**（`crates/memory-runtime/tests/rt_07_watermark_conversion.rs`）— 已由 `#2390` 合入并通过
- **RT-19**（`scripts/ci/test_rt_19_crate_layering.py`）— 已由 `#2342` 合入并通过
- **RT-20**（`scripts/ci/test_rt_20_crate_graph.py`）— 已由 `#2342` 合入并通过
- **RT-15** — **先自己核实**：它的 `planned_test_path` 现在是否存在、跑起来是否真的 PASSED。若不存在或未通过，**不要删它那条**，在回报里说明。

## 任务
1. 从最新 `origin/main` 起分支 `fix/2026-12-03-drop-stale-rt-registrations`。
2. 逐条**实测**（不要凭上面的列表照抄）：对 RT-05/07/15/19/20 各自
```
git cat-file -e origin/main:<planned_test_path>
python -X utf8 scripts/ci/check_rt_gates.py --run --report /tmp/x.json
```
用报告里这几条的 `state` 判断。**只有 state 为 `PASSED` 的条目才删。**
3. 改 `scripts/ci/rt_gates.json`：**只删**上述确认 stale 的 `registered_pending` 条目，其它条目、20 条 gate 行、`exclusions` 块**一字不动**。改完 `python -X utf8 -c "import json;json.load(open(r'scripts/ci/rt_gates.json',encoding='utf-8'))"` 验合法。
4. 验证（贴真实输出）：
```
python -X utf8 scripts/ci/check_rt_gates.py --run --report rt-gates-report.json ; echo exit=$?
python -X utf8 scripts/ci/check_rt_gates.py --self-test
python -X utf8 -m pytest scripts/ci/test_check_rt_gates.py -q
python -X utf8 scripts/ci/check_test_reachability.py
```
期望：`E_BASELINE_STALE` **消失**；`registered_pending` 计数**下降**；退出码变成"剩余未实现门禁"对应的非零值（**这是对的，不要为了让 exit 0 而删不该删的条目**）。
5. **AID**：在 **870–879** 号段内取最小空闲号（`git ls-remote origin "refs/heads/aid-claims/AID-2026-8*"` + `git grep "AID-2026-8" origin/main` 双检）。目录含 `manifest.yaml`（**必须有 `session_reference_status`**）、`session-evidence.md`、`prompt-v1.md`（本任务书逐字）。
6. `render_work_item_index.py --write` → 提交 → push（**严禁 force push**）→ 开 PR（base `main`）。
   标题 `fix(ci): delete the RT baseline entries whose gates now pass (AID-2026-8XX)`。
   正文：`## Summary`（自清洁棘轮的机制 + 每条被删条目的实测 state 证据）、`## Which entries and why`（逐条：RT 号 / 测试路径 / `--run` 的 state / 删除依据）、`## Verification`（真实输出，含 `E_BASELINE_STALE` 前后对比）、`## Breaking change`（无）、`## Not claimed`（"未实现任何新 RT 测试；RT-15 若未删请说明原因"）、`## Related issue(s)`（`NONE` + 空映射表头）、三行 trailer（代码块外）；仓库路径全放 ``` 围栏。
7. claim：失败最多重试 6 次（多为 `IncompleteRead`，第 2 次常成功；必要时先 `git fetch origin <base_sha>` 补缺失对象）。
8. 若 PR 变 `CONFLICTING`：`git merge origin/main`（**不 rebase、不 force push**）；`rt_gates.json` 是单行 JSON，冲突时保留 `origin/main` 全量内容再叠加你的删除；`INDEX.md` 取 `origin/main` 版本后重跑渲染器。

## 边界
只改 `scripts/ci/rt_gates.json` 的 `registered_pending` 条目、自己的 work item 目录与 INDEX；**不碰 `crates/`**、不改 `check_rt_gates.py`（另一条 lane 正在改它的退出码语义）、不改 `arch-gates.yml`、不 merge、不 force push。

## 回报（≤9 行）
AID、PR 号与 URL、head、RT-05/07/15/19/20 各自实测 state 与是否删除、删除前后 `registered_pending` 计数、`E_BASELINE_STALE` 是否消失、修后完整汇总行与退出码、claim 结果、mergeable 与红项归因。
