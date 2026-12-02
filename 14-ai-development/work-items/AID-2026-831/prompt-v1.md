You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。**一个 PR：把 L0 类型去重 + 建立唯一 watermark 转换 + 交付 RT-05/RT-07 的真实测试。**

## 0. REST 配额告警（影响最后一步，不影响你写代码）
GitHub REST core 目前 **0/5000**，`reset` 约 `2026-12-02T13:35:25Z`。`git push` 不受影响；**建 PR 与 claim 会让你撞 403**。做到 `commit + push` 就停，另附两条配额恢复后可直接执行的命令。**不要写重试循环。**

## 1. 已有可用基础（必读，别重做）
- 本地 worktree **`D:\code\_aimb\wt-l0`**，分支 **`refactor/2026-12-02-l0-types-to-domain`**（基于 `d73bd1df7e`），里面已有**未提交**的去重编辑，涉及 11 个文件：`memory-authorization/src/lib.rs`、`memory-runtime/src/{lib,evidence_verify,index_healing,verified_read}.rs`、`memory-runtime/tests/{activation_policy_contract,retrieval_suppression,verified_read_context}.rs`、`brain-cli/src/main.rs`、`memory-{event-store,storage}-sqlite/src/authoritative_fence.rs`。
- **先在那个 worktree 里 `git add -A && git commit -m "wip: l0 dedup (pre-rebase)"` 保住这批改动**，再 `git fetch origin main && git rebase origin/main`（若冲突，按下面第 3 步的口径取舍）。不要丢弃、不要 reset。
- 若那个 worktree 已不存在，就从最新 `origin/main` 新开分支 `refactor/2026-12-02-rt05-rt07-type-identity` 自己做。

## 2. 事实（`origin/main` 实测，直接采信）
**五个 L0 类型已在 `memory-domain`**：`crates/memory-domain/src/domain_value_objects.rs` 的 `PermissionEpoch:70`、`ForgetFenceCursor:89`、`CanonicalCommitCursor:110`、`LifecycleEventCursor:129`、`CanonicalFenceTargetKind:145`（`#2278` 已合）。
**但旧定义没删，类型身份仍重复**：
- `memory-authorization/src/lib.rs:182` 仍有 `PermissionEpoch`
- `memory-runtime/src/lib.rs:28/32/34` 仍有三个 cursor（且是 `pub u64` 另一套字段可见性）
- `CanonicalFenceTargetKind` 有 **3 份**：`memory-domain:145`、`memory-event-store-sqlite/src/authoritative_fence.rs:77`、`memory-storage-sqlite/src/authoritative_fence.rs:6`
- 全仓唯一 re-export 是 `memory-runtime/src/lib.rs:25` 的 `pub use memory_authorization::PermissionEpoch;` —— **指向 authorization 的副本，不是 domain**

**`IndexWatermark` 的现状**：`memory-storage` 里**零定义**；有**两份不同形状**——`memory-runtime/src/lib.rs:30`（字段 `applied_through: CanonicalCommitCursor`、`has_gap`）与 `memory-storage-sqlite/src/fts5.rs:10`（字段 `generation`、`applied_canonical_cursor: i64`、`schema_version`）。`DerivedIndexWatermark` 在 `memory-runtime/src/verified_read.rs:62`。
**转换函数不存在**：`git grep "impl From<" origin/main -- crates | grep -E "Watermark|Evidence|Epoch|Cursor"` = **0 命中**。

## 3. 要做的事
### (a) 类型身份归一（RT-05 的类型级部分）
- 五个 L0 类型**唯一权威定义在 `memory-domain`**；旧位置**删除定义**，改为 `pub use memory_domain::<Type>;`（允许保留旧路径，但**不得保留第二套定义、不得产生第二套类型身份**）。
- `CanonicalFenceTargetKind` 三份收敛为一份（domain），两个 sqlite crate 各自 re-export 或改 canonical import。
- **RT-05 的语义要求**：四个 cursor/epoch 域**严格不可互换、不可比较、不可用 `max`/`default`/别名合成**。若现状存在 `Ord`/`PartialOrd`/`Default`/`From<u64>` 允许混用，**必须移除**或用负例断言证明不可混用；`index generation` 不得被当作 `CanonicalCommitCursor`。
- 迁移**不得**为了旧路径反向增加依赖边（`check_crate_layering.py` 必须仍 PASS）；`memory-domain` 的 `[dependencies]` **不得新增任何一项**（它是 L0）。

### (b) `IndexWatermark` 归一到 `memory-storage` + 唯一转换（RT-07）
- 按 V3:36「`memory-storage` 是 `IndexWatermark` 的唯一所有者」：在 `memory-storage` 里给出**唯一** `IndexWatermark` 定义；`memory-runtime` 与 `memory-storage-sqlite` 各自的副本删除并改为依赖它。
- 实现**唯一一个**显式、可审计的纯转换：`IndexWatermark -> DerivedIndexWatermark`。
  - `has_gap = true` 的输入，转换后必须仍为 `true`；
  - **禁止伪造** `verified_generation`：无法确定时返回 `None`/`Unknown`，**不得**落到 `Generation(0)`；
  - 失衡态（例如 `applied_through < applied_fence_cursor`）**不得静默 max 合成**，必须显式报错或标 unknown；
  - 全仓 `impl From<IndexWatermark> for DerivedIndexWatermark` **计数必须为 1**。
- 若需要新增 `memory-runtime -> memory-storage` 依赖边（L4→L1，方向上允许），**显式登记**并在 PR 正文说明；不得借机加别的边。

### (c) 测试（RT-05、RT-07，真实断言，不许空壳）
位置按 V3 定性结论（**不是** `rt_gates.json` 原来的路径）：
- `crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs`
  - 四个 newtype 两两不可比较/不可相加/不可 `From` 互转（`compile_fail` 负例 **×6 对**）
  - 无 `Default`、无 `max()/min()` 混用合成（API 表面断言）
  - `index generation` 不能赋给 `CanonicalCommitCursor`（负例）
- `crates/memory-runtime/tests/rt_05_replay_rejection.rs`
  - tenant-A 的 evidence 去请求 tenant-B 的候选 → **fail-closed**，且不得部分返回；principal、scope 维度同样各一条负例
  - 重放同一游标到不同 scope 时不得出现"游标命中即放行"的短路
- `crates/memory-runtime/tests/rt_07_watermark_conversion.rs`
  - 纯函数（同输入两次调用结果相等，无 DB/时钟/环境读取）
  - `has_gap` 保持、不伪造 `verified_generation`、失衡态不静默合成
  - 全仓唯一实现（grep 计数 = 1）
- 改 `scripts/ci/rt_gates.json`：**只改 RT-05、RT-07 两条**的 `planned_test_path` 指向上述真实文件（其余 18 条一字不动）。

## 4. 验证（必须贴真实输出）
```
cargo test -p memory-domain
cargo test -p memory-runtime
cargo test -p memory-storage
cargo test -p memory-storage-sqlite
cargo build --workspace
cargo clippy --workspace --all-targets -- -D warnings
cargo fmt --all -- --check
python -X utf8 scripts/ci/check_crate_layering.py
python -X utf8 scripts/ci/check_rt_gates.py
```
若某条既有测试因为"移除 `Default`/`Ord`"而变红，**不要为了绿灯把它们加回来**；改为修正调用方或如实标注并停下回报。

## 5. 交付
- AID：`git ls-remote origin "refs/heads/aid-claims/AID-2026-8*"` + `git grep "AID-2026-8" origin/main` 双检取最小空闲号（**避开 826/829/830/833/834/835/836/837/838**，已被占）。目录含 `manifest.yaml`（**必须有 `session_reference_status`**）、`session-evidence.md`、`prompt-v1.md`（本任务书逐字）。
- `render_work_item_index.py --write` → 提交 → `git push`（**严禁 force push**）。
- **不要**在配额耗尽时死磕建 PR；push 完就回报，附上配额恢复后要跑的两条命令。

## 边界
只改上述 crate 的源码/测试、`scripts/ci/rt_gates.json` 的 RT-05/RT-07 两条、自己的 work item 目录与 INDEX；**不碰 `crates/memory-compiler/`**（另一条 lane 独占）、不动其余 18 条 RT 登记、不 merge、不 force push。

## 回报（≤12 行）
AID 与取号方式、head sha、`memory-domain/Cargo.toml` 的 `[dependencies]` 原文、五个类型各自旧定义是否已删（逐条）、`CanonicalFenceTargetKind` 归一结果、`IndexWatermark` 归一位置与新依赖边、转换函数位置、三个测试文件的用例数与结果、`check_crate_layering` 与 `check_rt_gates` 对 RT-05/07 的输出、clippy/fmt、diff 行数（超 400 说明原因）、PR 是否已建（未建则给命令）。
