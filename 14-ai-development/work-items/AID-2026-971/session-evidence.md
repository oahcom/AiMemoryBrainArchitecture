# Session evidence — AID-2026-971

## What changed

V3 lane C slice LC-09 verifies evidence at the ActiveWriteTx commit boundary.

In `crates/memory-storage-sqlite/src/uow.rs`, `SqliteUnitOfWork::begin` uses `read_begin_authority_watermarks` to capture the authority watermark snapshot. `ActiveWriteTx::commit` uses `validate_commit_evidence` before issuing COMMIT and fails closed through ROLLBACK when evidence does not match.

The integration tests in `crates/memory-storage-sqlite/tests/uow_commit_boundary.rs` are:

- `consistent_watermark_advance_commits_and_is_visible_to_independent_reader`
- `watermark_regression_rolls_back_and_same_store_can_commit_again`

## Commands executed

