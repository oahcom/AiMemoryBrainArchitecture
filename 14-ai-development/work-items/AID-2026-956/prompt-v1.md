# V3-B lane — `BR-01` / `NT-06` single write coordinator (add-only)

Frozen task snapshot as dispatched to the implementing subagent on 2026-12-02.

## Contract (ARCH_FREEZE_2180_2186_V3.md line 50, verbatim)

> 区分 `Same physical file` / `Same Connection` / `Same Transaction` / `Same logical authority`。**一个协调器**创建 `SqliteUnitOfWork` 并开启**单个 `BEGIN IMMEDIATE`** 产生 `&mut ActiveWriteTx`；适配器**绝不允许**嵌套事务、隐式第二连接或各自提交。锁超时、busy retry 上限、WAL 初始化、迁移写锁、全表回滚验证为强制项（`[待实测校准]`）。

## Deliverables (add-only, new files under `crates/memory-storage-sqlite/src/`)

1. `SqliteUnitOfWork`: the only creator; owns `BEGIN IMMEDIATE`, busy/lock
   timeout parameters, WAL initialisation check, and fail-closed rejection of
   any nested open (runtime sentinel + type system double guarantee).
2. `ActiveWriteTx<'a>`: produced only by `SqliteUnitOfWork` (private
   constructor), exposes controlled methods only, no `Deref` to `Connection`.
3. Tests covering: second open inside one unit of work rejected with a
   distinguishable error; rollback verified by a real `SELECT` on the whole
   table; busy/lock timeout returning a specific error variant (no `is_err()`);
   `ActiveWriteTx` unusable after its lifetime ends.

## Hard constraints

- No existing `pub fn` signature and no existing write path
  (`fts5.rs`, `authoritative_fence.rs`, ...) may change; no second connection;
  no `Cargo.toml` dependency-graph change.
- Single PR <= 400 lines.
- Local gates: `cargo test -p memory-storage-sqlite`,
  `cargo test --workspace --no-fail-fast`,
  `cargo clippy -p memory-storage-sqlite --all-targets -- -D warnings`,
  `cargo fmt --all --check`, all exit 0.

## Scope of this PR

Add-only. Nothing is wired into `fts5.rs`, `memory-event-store-sqlite`, or any
caller: the coordinator exists, is tested, and is not yet the write path. The
wiring is the next PR.
