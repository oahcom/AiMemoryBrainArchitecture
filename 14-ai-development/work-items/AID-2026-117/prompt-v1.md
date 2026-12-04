You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。**禁止 `cmd /c`、禁止 `.cmd`/`.bat`**；重定向 `*>`；**禁止任何 `rustup` 命令**（本机工具链曾出现 `missing manifest`；编不了就如实标注 `BLOCKED_BY_TOOLCHAIN`，不要重试/clean/重装）。仓库 `D:\code\AiMemoryBrainArchitecture`，独占 worktree `C:\Users\Administrator\AppData\Local\Temp\opencode\lockgap`（detached 于最新 `origin/main`）。**绝不碰主工作区或别人 worktree**；开工记 HEAD、收工比对，被移动就停手回报。git 抖动重试 5 次/8 秒，必要时 `-c http.proxy= -c https.proxy=`。token `D:\code\_aimb\.ghtok`。

## 背景（已核实，先复现再动手）
PR `#2594`（RT-01）在合入前被外部进程强推并追加提交，其中 `81545001` 把测试里的 `max_attempts` 从**硬编码 1** 改成 `UowRetryConfig::default()`（3 次重试 × 500ms + 2×10ms）。

- 断言 `assert_eq!(attempts, 3)` 因此在改后成立，**断言本身没被削弱**；
- 但副作用是：原测试用 `max_attempts=1` 去压 `begin()` 的**锁竞争路径**，改后这条路径不再被覆盖。

先确认 `#2594` 是否已合入 main，以及 `crates/memory-storage-sqlite/tests/` 下 RT-01 测试文件的最终形态（可能已改名或仍在 `rt_01_single_uow.rs`）。

## 任务：只补覆盖缺口，不改任何既有断言
1. **复现**：找到 RT-01 测试文件与 `begin()` 的实现（`crates/memory-storage-sqlite/src/uow.rs`），读清楚 `begin()` 在 `max_attempts=1` 与 `default()` 下的行为差异，贴关键代码行号。
2. **写一条新用例**（新增，不改原有 5 条 a–e 任何一字），要求：
   - 显式构造**仅 1 次尝试**的配置（例如 `UowRetryConfig { max_attempts: 1, .. }` 或等价 API，按仓库真实字段名），
   - 制造**锁竞争**（第二个连接/事务在持有期间抢占 `BEGIN IMMEDIATE`），
   - 断言：**不重试**、立刻返回明确错误（busy/locked 类），且**不消耗第二次尝试**；
   - 若是 `max_attempts=1` 语义无法表达，改为断言"重试次数 == 配置值"（对 1 和 3 各跑一次，参数化），并说明为什么锁竞争无法在 1 次配置下区分。
3. **不许**：把 `default()` 改回 1；修改既有 5 条断言；放宽任何错误码断言；改门禁。
4. 判定 `begin()` 是否**允许**在持锁期间重试（读代码，不要猜）；若实现里锁竞争路径根本不可达（例如单连接 serde），停手回报 `NOT_REPRODUCIBLE` 并说明原因，**不写假测试**。

## 交付（仅当真能写出有意义用例）
分支 `fix/2026-12-04-rt01-lock-contention-coverage`，AID 取 **1000–1009** 区间内**最小空闲**（注意：AID 已用到 4 位数，取号前用 `git ls-remote origin "refs/heads/aid-claims/AID-2026-10*"` + `git grep "AID-2026-10" origin/main` 双检，**并确认 4 位号能被工具链接受**；若 `render_work_item_index.py` 对 4 位报错，改用 **930–939 之外的 3 位空段**并在正文注明原因）。manifest 必须有 `session_reference_status`，`prompt-v1.md` 用本任务书逐字。
PR 正文：`## Summary`、`## Coverage gap`（`81545001` 之前之后 bench 到的路径对比）、`## New test`（断言逐条）、`## Why existing assertions are untouched`、`## Verification`（本地跑结果或 `BLOCKED_BY_TOOLCHAIN`）、`## Not touched`、`## Breaking change`、`## Related issue(s)`（`#2594` + 空映射表头）、三行 trailer（围栏外）。push 严禁 force push。claim 重试 6 次；`CONFLICTING` 则 `git merge origin/main`，`INDEX.md` 取 `origin/main` 后重跑渲染器。

## 回报（≤9 行）
`#2594` 是否已合 / 测试文件与 `begin()` 行号 / 锁竞争路径是否可达 / 新用例断言一句 / 本地跑结果或 BLOCKED / PR 号+AID+head+claim / mergeable / `cmd usage = NONE`。
