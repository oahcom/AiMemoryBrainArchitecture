# AID-2026-979 — UoW tightening: seal `ActiveWriteTx` and drop `begin_nested`

Frozen task snapshot as dispatched to the implementing lane on 2026-12-02, plus the
re-derivation forced by the `#2345` merge.

## Contract (ARCH_FREEZE_2180_2186_V3.md line 50)

> 区分 `Same physical file` / `Same Connection` / `Same Transaction` / `Same logical authority`。
> **一个协调器**创建 `SqliteUnitOfWork` 并开启**单个 `BEGIN IMMEDIATE`** 产生 `&mut ActiveWriteTx`；
> 适配器**绝不允许**嵌套事务、隐式第二连接或各自提交。

`memory-storage-sqlite` 现役 `uow.rs` 把 `pub fn connection(&self) -> &Connection` 与
`pub fn begin_nested` 对外暴露。`&Connection` 上 `unchecked_transaction()` 与
`execute_batch("BEGIN ...")` 均可用，因此调用方可以绕过唯一协调器另开事务；`begin_nested`
更是直接违反「禁止嵌套」。

## Scope

In scope:

- `crates/memory-storage-sqlite/src/uow.rs`
- `crates/memory-storage-sqlite/tests/uow_atomicity.rs`
- `crates/memory-storage-sqlite/tests/rt02_single_uow_fence.rs`

Out of scope (deferred to the next PR):

- Wiring the eight self-starting `transaction_with_behavior(Immediate)` sites in `lib.rs`.
- `crates/memory-event-store-sqlite/src/forget_fence.rs:87,122` raw `BEGIN IMMEDIATE`.
- `lib.rs:47` self-owned `Connection`.

## Deliverables

1. `ActiveWriteTx::connection()` narrowed to `pub(crate)`; no public accessor to the raw
   connection remains.
2. `ActiveWriteTx::begin_nested()` deleted. It has no caller in `src/`, and `#2345`'s retry
   path calls `connection.execute_batch("BEGIN IMMEDIATE")` directly inside
   `begin_with_config`, so deletion cannot break the retry logic.
3. `#2345`'s bounded retry behaviour preserved unchanged: `UowRetryConfig`,
   `WriteLockBusy { attempts, timeout_ms }`, `WriteTransactionFailed { attempts }`,
   busy-timeout save/restore.
4. In-crate unit tests asserting concrete values (no `is_err()`):
   - uncommitted insert visible inside the transaction (`1`) and absent after `drop` (`0`);
   - `begin_with_config` restores the caller's `5000` ms busy timeout while the
     transaction is still alive.
5. `compile_fail,E0624` doctest on `ActiveWriteTx` proving an external crate cannot reach
   `connection()`.
6. Integration tests stop depending on the removed surface without losing coverage.

## Hard constraints

- No new dependency; no `Cargo.toml` change.
- No write-path wiring; no other crate touched.
- `cargo test -p memory-storage-sqlite`, `cargo test --workspace --no-fail-fast`,
  `cargo clippy -p memory-storage-sqlite --all-targets -- -D warnings`,
  `cargo fmt --all --check` must all exit 0.
- No `force push` without an explicit lease on the lane's own branch.
