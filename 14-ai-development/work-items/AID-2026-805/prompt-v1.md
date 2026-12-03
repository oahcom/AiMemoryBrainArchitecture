You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。**一个 CI PR，不碰 `crates/`。**

## 缺陷（已实测）
`#2341` 把 `scripts/ci/check_rt_gates.py` 改成四态：`PATH_MISSING(5)` / `NOT_RUNNABLE(4)` / `FAILED(3)` / `PASSED(0)`，且**只有 `--run` 能产出 `PASSED`**。
但 `.github/workflows/arch-gates.yml:49` 是：
```yaml
run: python scripts/ci/check_rt_gates.py        # 没有 --run
```
后果：即使 20 条 RT 测试全部写完并全绿，CI 也只会报 `not_runnable=20` → exit 4 → `rt-gates` **永远红**。这条门禁目前没有通往绿的合法路径。

## Owner 裁决（`D:\code\chatgpt-session-ops\scripts\accounts\acct3\replies\reply-6b0ce1c9-110828.md` Q1=A）
原约束：
- `arch-gates.yml` 的 `rt-gates` 作业**安装所需 Rust 工具链**，并调用 `python scripts/ci/check_rt_gates.py --run`；
- 只有**实际执行成功**的测试才记 `PASSED`；`PATH_MISSING` / `NOT_RUNNABLE` / `FAILED` 各自保持状态与非零退出；
- **运行记录形式：JSON 报告，作为 CI artifact 保存，不提交进仓库**；
- **写入时机：每次 PR CI 运行，以及 main 更新触发的 CI 运行**；由 `check_rt_gates.py --run` 在测试执行后生成，作业负责上传 artifact；
- 报告至少记录 **commit SHA、RT ID、测试路径、执行命令、退出码、最终状态**；
- **不允许消费其他 commit 的历史报告**来判定当前提交通过。

## 任务
1. 从最新 `origin/main` 起分支 `fix/2026-12-03-rt-gates-run-and-report`。
2. 先读 `scripts/ci/check_rt_gates.py` 弄清现有 `--run` 的实现边界（它已经存在，但可能只是逐个跑 `run_test_path()`）：确认它现在能跑 Rust 集成测试（`cargo test -p <crate> --test <name>`）与 Python 测试（`pytest`）两类，且**只对当前树真实执行**。
3. 给 `check_rt_gates.py --run` 增加 **JSON 报告输出**（参数例如 `--report <path>`；不要改变默认人类可读输出与退出码语义）：
   - 顶层：`schema_version`、`commit_sha`（用 `git rev-parse HEAD`；无 git 时填 `UNKNOWN` 并照常产出，不得伪造）、`generated_at`（UTC ISO8601）、`summary{passed,failed,not_runnable,path_missing}`、`exit_code`；
   - `gates[]`：每条 `id`、`planned_test_path`、`command`（实际执行的命令字符串，未执行则为 `null`）、`exit_code`（未执行为 `null`）、`state`、`duration_ms`；
   - **不得**读取任何既有报告做判定；报告是输出，不是输入。
4. 改 `.github/workflows/arch-gates.yml` 的 `rt-gates` 作业：
   - 加 Rust 工具链（与本仓库其它 Rust 作业保持一致的 action/版本，去 `.github/workflows/` 里找现成的用同一个）；
   - 跑 `python scripts/ci/check_rt_gates.py --run --report rt-gates-report.json`；
   - **即使该步失败也要上传** artifact：`actions/upload-artifact`，`if: always()`，`name: rt-gates-report`，`path: rt-gates-report.json`；
   - 保持其余步骤不变（`--self-test` 与 pytest 仍在）。
5. 测试（加在 `scripts/ci/test_check_rt_gates.py`，≥5 条）：
   - `--report` 产出的 JSON 结构合法，且 `commit_sha` 等于当前 `git rev-parse HEAD`（fixture 里用临时 git 仓库或允许注入，但**不得**在无 git 时伪造 SHA）；
   - 未执行任何测试时 `gates[].command` 与 `exit_code` 为 `null`，`state` 不为 `PASSED`；
   - 真实执行一个必过的小测试 → `PASSED` 且 `exit_code=0`；
   - 真实执行一个必失败的测试 → `FAILED` 且 `exit_code!=0`，且整体退出码为 3；
   - **反例**：把一份 `PASSED` 的历史报告放到工作目录，断言检查器**不**因此把当前状态判为 `PASSED`。
6. 验证（贴真实输出）：
```
python -X utf8 scripts/ci/check_rt_gates.py --self-test
python -X utf8 -m pytest scripts/ci/test_check_rt_gates.py -q
python -X utf8 scripts/ci/check_rt_gates.py --run --report rt-gates-report.json ; type rt-gates-report.json
python -X utf8 scripts/ci/check_test_reachability.py
```
`--run` 在当前树会大量 `PATH_MISSING`，这是预期；**不要为了让退出码好看而放宽任何一态**。
7. AID：`git ls-remote origin "refs/heads/aid-claims/AID-2026-8*"` + `git grep "AID-2026-8" origin/main` 双检取最小空闲号（避开 803/804/826/829/830/831/833/834/835/836/837/838）。目录含 `manifest.yaml`（**必须有 `session_reference_status`**）、`session-evidence.md`、`prompt-v1.md`（本任务书逐字）。
8. `render_work_item_index.py --write` → 提交 → push（**严禁 force push**）→ 开 PR（base `main`）。
   标题 `fix(ci): give the RT gate a legal path to PASSED by running it in CI with a JSON artifact (AID-2026-8XX)`。
   正文：`## Summary`（含"没有 --run 就永远无法 PASSED"这个因果）、`## Report schema`、`## Why reports are never inputs`、`## Verification`（真实输出）、`## Breaking change`（`rt-gates` 作业现在需要 Rust 工具链、耗时增加）、`## Not claimed`（"未实现任何 RT 测试；当前仍 path_missing 为主"）、`## Related issue(s)`（`NONE` + 空映射表头）、三行 trailer（代码块外）；仓库路径全放 ``` 围栏。
9. claim：`$env:GITHUB_TOKEN=(Get-Content D:\code\_aimb\.ghtok -Raw).Trim(); python -X utf8 scripts/ci/claim_work_item.py --id <AID> --pull-request <PR号>`，失败最多重试 6 次（失败多为 `IncompleteRead`，重试通常第 2 次成功）。
10. 若 PR 变 `CONFLICTING`：`git merge origin/main`（不 rebase、不 force push），`INDEX.md` 冲突按「取 `origin/main` 版本 + 重跑 `render_work_item_index.py --write`」解决，再 push。

## 边界
只改 `scripts/ci/check_rt_gates.py`、`scripts/ci/test_check_rt_gates.py`、`.github/workflows/arch-gates.yml`、自己的 work item 目录与 INDEX；**不碰 `crates/`**、不写任何 RT 测试、不改 `rt_gates.json` 的 gate 行、不 merge、不 force push。

## 回报（≤10 行）
AID、PR 号与 URL、head、`--run` 现在支持哪几类测试、report JSON 的字段清单、artifact 配置（`if: always()` 是否到位）、5 条测试的结果（含"历史报告不得被消费"那条）、`--run` 在当前树的真实汇总与退出码、claim 结果、mergeable 与红项归因。
