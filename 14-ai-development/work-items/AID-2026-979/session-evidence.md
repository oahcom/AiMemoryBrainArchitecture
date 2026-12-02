# AID-2026-979 — Session evidence

## Lane

- Work item: `AID-2026-979`
- PR: #2357 (`refactor/2026-12-02-uow-tighten` → `main`)
- Base commit: `487b96b4fcd6e5d5f8ee5cd9e119d8a8ce53e31e`
- Contract: `ARCH_FREEZE_2180_2186_V3.md` line 50 (`BR-01` / `NT-06`)
- Prompt snapshot: `prompt-v1.md` — SHA-256
  `d6fa4f4e30e4a526a57c6fbbc2e2bddc42c0db8939e37e2a53c54eb2a9574f35` — 2732 bytes

## What was decided

The lane was dispatched against `origin/main` at `c70edbf8e6`, where `uow.rs` still owned a
`rusqlite::Transaction` and exposed `pub fn connection()` and `pub fn begin_nested()`. While the
PR was open, `#2345` merged and rewrote `uow.rs` (`+200/-22`): bounded `BEGIN IMMEDIATE` retries,
`ActiveWriteTx` holding `&'conn Connection` instead of a `Transaction`, `commit()` via
`execute_batch("COMMIT")` plus a hand-written `Drop` rollback — **and it kept both violations
unchanged**, while adding a 20th `connection()` call inside `tests/uow_atomicity.rs`.

The branch was rebased onto `487b96b4fc` and the patch was re-derived against the new file rather
than reused. The two violations are the same two violations; only the surrounding implementation
moved.

## Caller inventory (measured on `origin/main`, not inferred)

`ActiveWriteTx::connection()` — 20 call sites, **zero outside `crates/memory-storage-sqlite/`**:

- library (`pub(crate)` reachable): `src/authority.rs:97`; `src/forget.rs:91,104,118,119,125,132,158,160,468,492,500`;
  `src/fts5.rs:426,529,588,695`; `src/vector_index.rs:240,342,566`.
- integration tests (separate compilation units): `tests/uow_atomicity.rs:158` (pre-rollback row
  count) and `tests/uow_atomicity.rs:352` (`read_busy_timeout_ms(tx.connection())`, added by `#2345`).

`ActiveWriteTx::begin_nested()` — one call site: `tests/rt02_single_uow_fence.rs:81`. No caller in
`src/`; `#2345`'s retry loop calls `connection.execute_batch("BEGIN IMMEDIATE")` directly, so
deletion cannot break it.

Excluded on inspection: `tests/vector_index_contract.rs:94,107` call
`SqliteVectorIndex::connection()` (`src/vector_index.rs:213`), a different method.

## What was changed

- `connection()` → `pub(crate)`. `#[doc(hidden)]` was rejected: it does not narrow visibility, and
  the accessor is not part of the public surface any more, so hiding it would be noise.
- `begin_nested()` → deleted. A method that always errors still advertises nesting as a supported
  capability; absence is enforced by the compiler instead. An in-crate lookalike error type was
  rejected because `StorageError` lives in `memory-storage`, which this PR must not touch.
- Both lost integration-test assertions were re-established **inside** the crate, where the
  accessor legitimately exists: transaction-local visibility plus drop rollback, and
  in-transaction `PRAGMA busy_timeout == 5000`.
- `compile_fail,E0624` doctest on `ActiveWriteTx` pins the reason external access fails, so an
  unrelated compile error cannot satisfy it.

## Verification (real output, `cmd /c` exit codes)

| Command | Result |
|---|---|
| `cargo test -p memory-storage-sqlite` | exit 0 — 91 lib, 17 `sc_physical_evidence`, 6 `uow_atomicity`, 15 `vector_index_contract`, 1 doc-test (`compile fail ... ok`) |
| `cargo test --workspace --no-fail-fast` | exit 0 |
| `cargo clippy -p memory-storage-sqlite --all-targets -- -D warnings` | exit 0 |
| `cargo fmt --all --check` | exit 0 |

## Registered, deliberately not fixed here

1. A failed `execute_batch("COMMIT")` leaves `committed == false`, so `Drop` fires a second
   `ROLLBACK` whose error is swallowed; "commit failed and we rolled back", "commit failed and
   SQLite rolled back" and "commit failed and rollback also failed" all collapse into
   `TransactionUnavailable`.
2. `&'conn Connection` no longer gives the type-level single-transaction guarantee that
   `rusqlite::Transaction` gave. Narrowing the accessor removes the cross-crate half of that
   exposure only; the crate-internal half needs a statement-level facade.
3. `lib.rs:47` self-owned `Connection`, the eight `transaction_with_behavior(Immediate)` sites,
   and `forget_fence.rs:87,122` raw `BEGIN IMMEDIATE` are the next PR.

## Not claimed

- No repository-wide completion of the single-writer migration.
- No independent review.
- `public-api-snapshot`, `rt-gates` and `Repository hygiene` are red on `main` itself
  (`487b96b4fc`) and are not introduced here.
