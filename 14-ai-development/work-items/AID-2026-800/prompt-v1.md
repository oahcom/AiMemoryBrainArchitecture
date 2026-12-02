# M12-01 — 新增 benchmarks 分区：可合入的 Rust 基准工程（clippy/fmt/test 全绿）

## 0. 你的分区与硬约束

- 你（M12）独占：`benchmarks/`、根 `Cargo.toml`。其他 crate 的源码**不要改**。
- 产出必须是可直接合入的真实 Rust 代码，不是计划、不是矩阵、不是审计报告。
- 仓库硬门：`cargo clippy --workspace --all-targets -- -D warnings`、`cargo fmt --all -- --check`、`cargo test --workspace --all-targets --no-fail-fast`、`cargo test --workspace --doc`。你的新增代码必须让这四门保持绿。
- 仓库新增文件准入门禁（`scripts/ci/check_repository_hygiene.py`）按后缀放行：`.rs` 源码、`.md` 文档、`.toml` 仅在 `ALLOWED_CONFIG_PATHS` 白名单内。所以新 crate 的 `Cargo.toml` **不能**随手放在任意路径——见第 2 节的处理方式。
- 不要写性能结论、不要声称任何基线数字。基准只提供可复现测量入口。

## 1. 仓库现状（事实）

根 `Cargo.toml` 全文只有三行：

```toml
[workspace]
resolver = "2"
members = ["crates/bmcp-server", "crates/memory-domain", "crates/memory-authorization", "crates/memory-storage", "crates/memory-storage-sqlite", "crates/memory-event-store", "crates/memory-event-store-sqlite", "crates/memory-store", "crates/memory-context", "crates/memory-compiler", "crates/agent-integration", "crates/bmcp-protocol", "crates/brain-cli"]
```

仓库内**没有任何** `benches/` 目录，也**没有** `criterion` 依赖（我扫过全部 `*.toml`）。

可基准化的稳定公开面（现存签名，逐字来自源码）：

```rust
// crates/memory-store/src/lib.rs — MemoryStore<S> 门面
pub fn new(storage: S) -> Self
pub fn create_memory(...)
pub fn read_current(...)
pub fn read_memory(...)
pub fn read_revision(...)
pub fn write_revision(...)
pub fn prepare_version(...)
pub fn publish_prepared(...)
pub fn publication_state(...)
pub fn resolve_idempotency(...)
pub fn forget_memory(...)
pub fn forget_version(...)

// crates/memory-compiler/src/lib.rs
pub fn run(event: AcceptedEvent, generation: u64) -> Result<IngestedEvent, CompilerError>

// crates/bmcp-server/src/lib.rs
pub fn handle_request_body(bytes: &[u8]) -> RequestOutcome
```

E2E-VS-01 的集成测试在 `crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs`，里面有现成的 `temp_path` / `commit_memory` 夹具写法可参考（不要改它）。

## 1.1 新增文件准入的真实规则（我读了 `scripts/ci/check_repository_hygiene.py` 原文，直接给你结论）

- 允许的后缀：`.rs`（源码）、`.md`（文档）；`.toml` 只按**精确路径白名单** `ALLOWED_CONFIG_PATHS` 放行，里面只有根 `Cargo.toml`、`pyproject.toml` 等固定名字。
- crate 清单**只**允许 `crates/<name>/Cargo.toml`：

```python
CRATE_MANIFEST_RE = re.compile(r"crates/[^/]+/Cargo\.toml")
```

- 也就是说：`benchmarks/brain-bench/Cargo.toml` 会被准入检查**拒绝**，除非同时把这条准入规则扩展一行（`benchmarks/[^/]+/Cargo\.toml`）并接到准入函数里。

## 1.2 因此请你二选一并明说选了哪个

- **方案 A（守住分区）**：bench crate 放 `benchmarks/brain-bench/`，同 PR 内给 `scripts/ci/check_repository_hygiene.py` 的**最小准入扩展**（新增 `BENCHMARK_MANIFEST_RE` 并在准入判定处按既有风格接入），以及它的回归测试用例（`scripts/ci/test_check_repository_hygiene*.py` 里加一条新路径放行 + 一条 `benchmarks/x/y/Cargo.toml` 拒绝）。
- **方案 B（不动准入）**：bench 目标放进现有 crate（`crates/<name>/benches/*.rs`），但那要改那个 crate 的 `Cargo.toml`——**超出 M12 分区**，你必须显式标注这是越区，并说明为什么方案 A 不可行。

默认按方案 A 出代码；只有你确认 A 会破坏某条既有不变量时才切 B。

## 2. 需要你决定并给全文的两件事

1. **新 crate 的落地形态**：在 `benchmarks/` 下新建 crate（例如 `benchmarks/brain-bench/`），并在根 `Cargo.toml` 的 `members` 里登记。请确认 `benchmarks/brain-bench/Cargo.toml` 是否会被 `check_repository_hygiene.py` 的 `ALLOWED_CONFIG_PATHS` 放行；如果不放行，给出你选择的替代形态（例如把 bench 目标放进现有 crate 的 `benches/`，或把 `Cargo.toml` 放在白名单路径），并说明理由。**不要假设白名单内容**——先给结论，再给代码。
2. **基准目标清单**：至少覆盖
   - `MemoryStore` 门面的写入/读取/遗忘路径（用现成的 SQLite storage 实现，落 `tempdir`）；
   - `MemoryCompiler::run` 的单事件摄入；
   - `bmcp_server::handle_request_body` 的 `tools/call` 热路径；
   - 如果 `memory-domain` 有公开的规范化摘要函数，也纳入。
   每个 bench 一个 `#[bench]`-style 函数（criterion 的 `c.bench_function`），不带断言、不写阈值、不写"更快/更慢"的结论。

## 3. 输出格式

- 整文件：`## N. `path`` + 一个 ```rust / ```toml 块（完整内容，不要 diff、不要省略号）。
- 需要改根 `Cargo.toml`：给**整文件新全文**。
- 若新增 `benchmarks/brain-bench/src/lib.rs`，保持最小可用（bench 目标用 `[[bench]]` 指向 `benches/*.rs`，`harness = false`）。
- 最后附一节 `## 验收`：逐条列出你新增/修改的文件、`cargo clippy/fmt/test` 在你看来会怎样（只说你确定的事实，不预测数字）。

## 4. 禁止

- 不改任何现有 crate 的源码或测试。
- 不新增除 `criterion` 以外的依赖（`criterion` 版本用 `0.5`，`features = ["html_reports"]` 不要开）。
- 不写 CI workflow 改动（那是别人的分区）。
