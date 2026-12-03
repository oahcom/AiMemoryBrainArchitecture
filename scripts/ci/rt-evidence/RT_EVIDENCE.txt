# RT execution-chain evidence — RT-01, RT-02

Recorded on 2026-12-03. Each `*.log` here is raw `cargo test` output; its header
records the exact command, capture time, and exit code.

## RT-01 — `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs` (new)
Command: `cargo test --manifest-path crates/memory-storage-sqlite/Cargo.toml --test rt_01_single_uow -- --include-ignored`
Exit 0 — 2 passed / 0 failed. Log: `rt-01-single-uow.log`.
- `rt01_second_writer_fails_closed`: a second storage handle's `begin_write`
  returns `StorageError::WriteLockBusy`, and the first handle still commits.
- `rt01_mid_transaction_failure_rolls_back_whole_batch`: a duplicate primary
  key inside the UoW fails, and dropping the uncommitted `ActiveWriteTx`
  leaves `memories`, `versions`, and `commit_log` with zero rows.
- The "no nested transaction entry point" boundary is not expressible from an
  integration test because `ActiveWriteTx::connection` is crate-private; it is
  proven by the `compile_fail` doctest on `ActiveWriteTx` in
  `crates/memory-storage-sqlite/src/uow.rs`.

## RT-02 — planned targets (3 files / 5 cases)
`planned_test_paths`:
- `crates/memory-storage-sqlite/tests/rt02_single_uow_fence.rs`
- `crates/memory-storage-sqlite/tests/uow_atomicity.rs`
- `crates/memory-storage-sqlite/tests/sc12_projection_fail_closed.rs`

Each target: `cargo test --manifest-path crates/memory-storage-sqlite/Cargo.toml --test <name> -- --include-ignored`
All three exited 0. Log: `rt-02-planned-targets.log`. Matching `case_names`
all report `... ok`:
- `rt02_d_fence_advanced_in_same_tx_fails_closed`
- `uow_atomicity_rolls_back_fence_and_index_together`
- `uow_fts_write_path_requires_active_write_tx`
- `rt02_stale_when_cursor_advances_without_generation_change`
- `rebuild_uses_d_authority_and_refuses_local_sequence_only_evidence`

## Not run in this slice
RT-03, RT-04, RT-05, RT-06, RT-07 remain `Pending`: their acceptance tests are
not executed here, so no state is changed for them.
