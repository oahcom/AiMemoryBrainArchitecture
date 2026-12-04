# AID-2027-013 — Track 1 R5: admission_ledger.rs Single-UoW Migration

## Work item
- Work Item ID: `AID-2027-013`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `1a23a8f2b1ffeffe2bfe2c891882c3585036c68d`
- Target scope: `crates/memory-event-store-sqlite/src/admission_ledger.rs`, `scripts/ci/single_uow_allowlist.txt`, plus `AID-2027-013` work-item files and `INDEX.md`.

## Objective & Architectural Decision
Migrate `SqliteAdmissionLedger` / `AdmissionWriteTx` off raw `.transaction_with_behavior(TransactionBehavior::Immediate)` to canonical `SqliteUnitOfWork` (`ActiveWriteTx`), removing `crates/memory-event-store-sqlite/src/admission_ledger.rs:100` from `scripts/ci/single_uow_allowlist.txt`.
Keep **Option 1 (Zero public API changes)**: preserve `pub struct SqliteAdmissionLedger`, `pub struct AdmissionWriteTx<'a>`, `begin_immediate`, and `AdmissionLedgerPort::with_immediate_tx` signatures unchanged (`scripts/ci/api-snapshot/*.txt` untouched), implement internal `AdmissionWriteTxBacking::{Owned(ActiveWriteTx<'a>), Borrowed(&'a ActiveWriteTx<'a>)}` rejecting `commit()` on borrowed shared participants, route `dependency_edges_for_artifact` through `query_collect`, and add SQLite rollback tests for shared `ActiveWriteTx` participation via `pub(crate) fn from_active_write_tx`.

## Acceptance
- `cargo fmt --all -- --check` exits 0.
- `cargo clippy --offline -p memory-event-store-sqlite --all-targets --all-features -- -D warnings` exits 0.
- `cargo test --offline -p memory-event-store-sqlite` and `cargo test --offline -p brain-cli --test pub_gate_fence_e2e` pass.
- `python -X utf8 scripts/ci/check_single_uow.py` passes with 10 allowlist occurrences (one removed).
- Negative mutation probe reintroducing `.unchecked_transaction()` causes `check_single_uow.py` to exit nonzero before restore.
