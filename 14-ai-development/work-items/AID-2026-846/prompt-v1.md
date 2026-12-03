You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。**crates 测试 PR，尽量只写测试；确需改实现时单独说明。** 单 PR ≤400 行业务代码。

## 背景（`D:\code\_aimb\gap_now.md` 刚测完，main `c98d1d9c63`，请先读该文件第 2、4 节）
**旧结论已过期，别照旧结论做事：**

- `record_forget`（`crates/memory-event-store-sqlite/src/forget_fence.rs:128`）**仍是 stub**，但它属于 **legacy `ForgetFence`**（`:46`），`open()/open_existing()` **全仓没有生产构造点**（只有该文件的 `#[cfg(test)]` 与 `tests/*.rs`）。**它不再是生产路径**。
- **真正的 forget 链已经是 D 权威**：`crates/memory-storage-sqlite/src/forget.rs:82 forget_t1` → `:94 self.begin_write()`（UoW）→ `SqliteDAuthority.advance_fence_for_target`（`authority.rs:72` trait 方法，impl `:239`）→ 同一事务内写索引失效 + `forget_cleanup_tasks`（`forget.rs:167`）；`forget_t2` 在 `:188`。
- `canonical_forget_fences` **已退役为只读投影**：`forget.rs:152` 明写 "No `canonical_forget_fences` insert"，全仓 INSERT 只在测试里。
- fence 表实际 **9 张**，其中 6 张仍有生产写入。

## 你要交付的三条门禁
| Gate | 契约（V3 原文） | planned_test_path |
|---|---|---|
| `RT-02` | `FTS/production read path gated by D authority` | `crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs` |
| `RT-03` | `Concurrent Forget/Read/Index rebuild` | `crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs` |
| `RT-12` | `Online Forget` | `crates/memory-storage-sqlite/tests/rt_12_online_forget.rs` |

## 任务
1. 从最新 `origin/main` 起分支 `test/2026-12-03-rt02-rt03-rt12-forget`。
2. **先读**：`crates/memory-storage-sqlite/src/forget.rs`（`forget_t1`/`forget_t2`/`forget_cleanup_tasks`）、`authority.rs`（`DAuthorityPort`）、`fts5.rs`（生产读路径如何被 fence 门控：`authoritative_canonical_fences` 的 EXISTS 过滤在 `lib.rs` 附近，实测 `lib.rs:199/271/1209/1281`、`fts5.rs:280`、`forget.rs:352`）。**先确认这三条门禁今天各自缺什么**，再写断言。
3. 写三个真实测试文件（不许空壳；每条断言都要能真跑）：
   - **RT-02**：生产读路径必须被 D authority 门控。至少覆盖：未 fence 的目标可读；D 侧 fence 生效后同一目标在生产读路径上**不可见**；**只读旧表有行、D 无记录时 fail-closed**（如果当前实现是 deny-only 语义，就断言"更严"的那一侧，并在 PR 正文说明当前语义）；门控判断来自 D 权威而非旧表。
   - **RT-03**：并发 Forget / Read / Index rebuild。用真实线程或真实连接并发：一个线程 `forget_t1`，另一个线程同时读，断言**不出现"读到已忘数据"**、不出现 panic/deadlock、结果确定（要么读到要么被拒，不允许半态）。若现有实现用 `busy_timeout` 等待，断言等待上限行为并在 PR 正文记录实测值（**不要修改超时常量**，那属于 `#2184` 校准范围）。
   - **RT-12**：在线 forget 全链路。`forget_t1` → fence 前进 → 索引失效登记 → `forget_t2` 完成，断言每一步在库里的**可观测状态**（表行数/`d_fence_generation`/失效记录），并断言**退役的 `canonical_forget_fences` 没有新增行**。
4. **不要为了绿灯改实现**。若某条断言因为实现缺陷无法通过：**保留断言并让它红**，在 PR 正文 `## Known red` 一节写明是哪个实现缺陷、归属哪个 issue，并在回报里说明。禁止放宽断言、禁止 `#[ignore]`、禁止改超时常量。
5. 改 `scripts/ci/rt_gates.json`：**只改 RT-02 / RT-03 / RT-12 三行**的 `planned_test_path`（若你实测发现位置不合理才改，并在正文论证；不改则原样保留）。其余 17 行一字不动。
6. 验证（贴真实输出）：
```
cargo test -p memory-storage-sqlite --test rt_03_concurrent_forget_read_index
cargo test -p memory-storage-sqlite --test rt_12_online_forget
cargo test -p memory-event-store-sqlite --test rt_02_fts_authority
cargo test -p memory-storage-sqlite -p memory-event-store-sqlite
cargo clippy -p memory-storage-sqlite -p memory-event-store-sqlite --all-targets -- -D warnings
cargo fmt --all -- --check
python -X utf8 scripts/ci/check_rt_gates.py --run --report rt_forget.json
```
（若该 main 上 `--run` 还不存在，跳过最后一条并说明。）
7. **AID**：在你自己的号段 **846–852** 内取最小空闲号（`git ls-remote origin "refs/heads/aid-claims/AID-2026-8*"` + `git grep "AID-2026-8" origin/main` 双检）。目录含 `manifest.yaml`（**必须有 `session_reference_status`**）、`session-evidence.md`、`prompt-v1.md`（本任务书逐字）。
8. `render_work_item_index.py --write` → 提交 → push（**严禁 force push**）→ 开 PR（base `main`）。
   标题 `test(forget): make RT-02, RT-03 and RT-12 genuinely evaluable against the D-authority forget chain (AID-2026-8XX)`。
   正文：`## Summary`、`## What each gate now asserts`（三条逐条列断言）、`## Known red`（若有）、`## Verification`（真实输出，**含失败**）、`## Breaking change`（通常无）、`## Not claimed`（"未宣称任何 RT 通过；以 `--run` 真实输出为准"）、`## Related issue(s)`（`NONE` + 空映射表头）、三行 trailer（代码块外）；仓库路径全放 ``` 围栏。
9. claim：失败最多重试 6 次（多为 `IncompleteRead`，第 2 次常成功）。
10. 若 PR 变 `CONFLICTING`：`git merge origin/main`（**不 rebase、不 force push**）；`INDEX.md` 取 `origin/main` 版本后重跑渲染器；`rt_gates.json` 是单行 JSON，冲突时保留 `origin/main` 全部内容只叠加你自己那三行，改完用 `json.load` 验合法。

## 与其它 lane 的边界
- **不要碰** `crates/memory-storage-sqlite/src/authoritative_fence.rs`（open PR #2383 占用）；
- **不要碰** `crates/memory-runtime/src/verified_read.rs`（open PR #2398 占用）；
- 不要碰 `memory-compiler`、不要碰 7 个 Port 的定义（另一条 lane 正在补 `EventAcceptancePort` 等 5 个缺失 Port，**你只消费 `DAuthorityPort` 现有 API**）；
- 不 merge、不 force push。

## 回报（≤12 行）
AID、PR 号与 URL、head、三个测试文件的行数与用例数、每条门禁"今天缺什么"的一句话、`## Known red` 有无及归属、三条 `cargo test --test` 的真实结果、clippy/fmt、`rt_gates.json` 是否改动、claim 结果、mergeable 与红项归因。
