# RT-01 七 Port 收敛与单 UoW 原子性（AID-2026-839）

> 本文件是本工作项的逐字任务书快照（prompt-v1）。

You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。**crates 代码 PR，单 PR ≤400 行（仅 `crates/` 代码计入；work-items 文档与测试文件不计入该上限，但请如实报告业务代码行数）。**

## 背景：这是 `RT-01` 的唯一阻塞项
`D:\code\_aimb\gap_now.md` 是刚跑完的全量实测（main `c98d1d9c63`）。**已确认：7 个 Port 里 5 个完全不存在，且没有任何其他 lane 在做。** 这 5 个 Port 是 `RT-01` 的唯一阻塞项。

| Port | 现状 |
|---|---|
| `DAuthorityPort` | **已存在**：`crates/memory-storage-sqlite/src/authority.rs:39`（impl `:86`；方法 `is_fenced :41`、`advance_fence_for_target :72`），有生产调用者 |
| `AdmissionLedgerPort` | **已存在**：`crates/memory-event-store/src/admission.rs:224`（6 方法），impl 在 `memory-event-store-sqlite/src/admission_ledger.rs:541`，有生产调用者 |
| `EventAcceptancePort` | **ABSENT** |
| `CanonicalCommitPort` | **ABSENT** |
| `CompileOutboxPort` | **ABSENT** |
| `PublicationDecisionPort` | **ABSENT** |
| `GidDecisionPort` | **ABSENT** |

UoW 已就位：`crates/memory-storage-sqlite/src/uow.rs:84` `SqliteUnitOfWork`、`:211` `ActiveWriteTx<'conn>`、入口 `begin :89` / `begin_with_config :101` / `begin_write :191`、`Drop :238` 未提交即回滚。已有 `&mut ActiveWriteTx` 接收者：`authority.rs:54,125`、`fts5.rs:432,539,606,727`、`vector_index.rs:264,362,595`。

**注意**：`MemoryReadPort`（`crates/bmcp-server/src/memory_read.rs:148`，`#2406` 加的）不在 7 Port 之内，别把它算进去。

## RT-01 的契约（V3 原文）
> `RT-01 | D Fence + Storage Projection + 7 Ports in single UoW; no 2nd conn / nested tx / full rollback proof | #2180, #2181, #2182`
> One coordinator creates `SqliteUnitOfWork` and opens a single `BEGIN IMMEDIATE` producing `&mut ActiveWriteTx`; adapters MUST NEVER open nested transactions, implicit second connections, or commit separately.
> 固定写入顺序：`1. Validate → 2. Write/Advance D Fence → 3. Sync Storage Fence Projection → 4. Apply fenced Canonical mutation → 5. Record Index invalidation → 6. COMMIT`

## 任务
1. 从最新 `origin/main` 起分支 `feat/2026-12-03-rt01-seven-ports`。
2. **先读** `gap_now.md` 的第 1、3 节与 `crates/memory-storage-sqlite/src/uow.rs`，确认 `ActiveWriteTx` 能提供什么（`&Connection`? `&Transaction`?），再定 trait 签名。
3. **补齐 5 个 Port**（`EventAcceptancePort` / `CanonicalCommitPort` / `CompileOutboxPort` / `PublicationDecisionPort` / `GidDecisionPort`）：
   - trait **定义在后端中立层**（`memory-store` 或 `memory-event-store`，与 `AdmissionLedgerPort` 同层；**不要**定义在 sqlite crate 里）；
   - 每个 trait 的**写入方法必须只接受 `&mut ActiveWriteTx`**（这是 RT-01 的编译期断言主体）；纯读方法可接受 `&Connection` 或只读句柄，但要在 doc 注释里说明为什么；
   - 为已有实现补 `impl`：能给现成函数薄薄代理的就代理，**不要重写业务逻辑**；确实还没有实现的，让 trait 方法返回明确错误（例如 `Unsupported`），**不得静默成功**，并在 PR 正文列出"哪些方法尚无实现、由哪条 issue 落地"。
   - **警告**：trait 里留 `todo!()`/`unimplemented!()` 是禁止的；返回显式错误是允许的。
4. **写 `RT-01` 的真实测试**：位置以 `scripts/ci/rt_gates.json` 的 `planned_test_path` 为准（`crates/memory-storage-sqlite/tests/rt_01_single_uow.rs`）。若你实测发现该位置无法同时持有 D Authority 与 Storage 两侧句柄（分层限制），**可以**改到能同时持有两者的组合层（例如 `crates/memory-store/tests/rt_01_single_uow.rs`），但必须(a)在 PR 正文给出层级论证，(b)同时把 `rt_gates.json` 里 **RT-01 那一行**改到实际位置。断言至少覆盖：
   - a) 单个 `ActiveWriteTx` 内按固定 5 步顺序执行后，四条状态（D Fence / 投影 / 规范变更 / 索引失效登记）在**同一 `commit_cursor`** 下同批可见；
   - b) 事务内第二次 `SqliteUnitOfWork::begin()` 返回**明确错误**（不是阻塞、不是隐式复用）；
   - c) 第 5 步注入失败后，四者行数与内容与事务前**逐表相同**（真回滚，不是"没写"）；
   - d) 事务进行期间，用**独立连接**探测写入必须被 `busy` 拒绝（无第二条写入连接）；
   - e) **编译期断言**：5 个新 Port 的写入方法只接受 `&mut ActiveWriteTx`——用"能编译的正例 + 会编译失败的反例"证明（参考 `crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs` 已有的 `compile_fail` 探针写法）。
5. 验证（贴真实输出）：
```
cargo test -p memory-storage-sqlite
cargo test -p memory-store
cargo test -p memory-event-store -p memory-event-store-sqlite
cargo build --workspace
cargo clippy --workspace --all-targets -- -D warnings
cargo fmt --all -- --check
python -X utf8 scripts/ci/check_crate_layering.py
python -X utf8 scripts/ci/check_rt_gates.py
python -X utf8 scripts/ci/check_rt_gates.py --run --report rt01.json
```
（最后一条按当前 main 的 `--run` 能力来；若该 main 上还没有 `--run`，跳过并说明。）
6. **AID**：在你自己的号段 **839–845** 内取最小空闲号（`git ls-remote origin "refs/heads/aid-claims/AID-2026-8*"` + `git grep "AID-2026-8" origin/main` 双检）。目录含 `manifest.yaml`（**必须有 `session_reference_status`**）、`session-evidence.md`、`prompt-v1.md`（本任务书逐字）。
7. `render_work_item_index.py --write` → 提交 → push（**严禁 force push**）→ 开 PR（base `main`）。
   标题 `feat(ports): add the five missing ports and prove RT-01 single-UoW atomicity (AID-2026-8XX)`。
   正文：`## Summary`、`## Port inventory`（7 个逐个：定义位置/是否生产实现/哪些方法返回 Unsupported 及归属 issue）、`## RT-01 assertions`（a–e 逐条对应用例名）、`## Verification`（真实输出，**包括任何失败**）、`## Breaking change`、`## Not claimed`（"未宣称任何 RT 门禁通过；`RT-01` 状态以 `check_rt_gates.py --run` 的真实输出为准"）、`## Related issue(s)`（`NONE` + 空映射表头）、三行 trailer（代码块外）；仓库路径全放 ``` 围栏。
8. claim：`$env:GITHUB_TOKEN=(Get-Content D:\code\_aimb\.ghtok -Raw).Trim(); python -X utf8 scripts/ci/claim_work_item.py --id <AID> --pull-request <PR号>`，失败最多重试 6 次（多为 `IncompleteRead`，第 2 次常成功）。
9. 若 PR 变 `CONFLICTING`：`git merge origin/main`（**不 rebase、不 force push**）；`INDEX.md` 冲突取 `origin/main` 版本后重跑 `render_work_item_index.py --write`；**`scripts/ci/rt_gates.json` 是单行 JSON，必有冲突——解决方式是保留 `origin/main` 的全部内容，然后只应用你自己那几行的改动**（弹性：手工编辑后跑 `python -c "import json;json.load(open(...))"` 确认合法）。

## 与其它 lane 的边界（重要）
- **不要碰** `crates/memory-storage-sqlite/src/authoritative_fence.rs`（被 open PR #2383 占用）；
- **不要碰** `crates/memory-runtime/src/verified_read.rs`（被 open PR #2398 占用）；
- 不要碰 `memory-compiler`（历史 lane 归属）；
- 不 merge、不 force push。

## 回报（≤12 行）
AID、PR 号与 URL、head、5 个 Port 各自的定义位置与 impl 情况、哪些方法返回 `Unsupported`（逐条归属 issue）、RT-01 的 a–e 五条断言对应测试名、`check_rt_gates --run` 对 RT-01 的判定、测试总数与结果、clippy/fmt/layering、业务代码 +/− 行数、claim 结果、mergeable 与红项归因。
