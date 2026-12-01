Work Item ID: AID-2026-902
AI-assisted work: YES
Related issue(s): NONE
Session evidence reference(s): 14-ai-development/work-items/AID-2026-902/session-evidence.md

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |

## What this PR does

Adds reproducible, executable evidence for five `EVIDENCE_REQUIRED` checkpoints of
`10-storage-consistency/storage-physical-consistency-contract.md` section 8. All production and test
code is ChatGPT-session output; the coordinator applied it verbatim, fixed two `as u64 <` parse
ambiguities, and ran every gate locally.

Scope is additive and confined to `crates/memory-storage-sqlite/` plus this work item:

- `src/replica_visibility.rs` 鈥?SC-10 replica applied-position / current-Fence serving gate.
- `src/projection_gate.rs` 鈥?SC-12 projection fail-closed gate plus D-authority rebuild.
- `src/restore_gate.rs` 鈥?SC-13 restore gate bound to an independent anti-rollback anchor.
- `src/gid_ledger.rs` 鈥?SC-17 cross-resource GID prepare/terminal ledger with single terminal authority.
- `src/crash_recovery_profile.rs` 鈥?SC-18 declared RPO/RTO profile with deterministic reconciliation.
- `tests/sc10_replica_visibility.rs`, `tests/sc12_projection_fail_closed.rs`,
  `tests/sc13_restore_anti_rollback.rs`, `tests/sc17_gid_ledger.rs`,
  `tests/sc18_backup_restore_profile.rs` 鈥?24 tests.

No existing public signature changes, no new dependency, and no existing table is altered: the new
tables are created only by their own explicit initializer.

## Gate results (local, base d448fd6f6)

- `cargo fmt --all -- --check` 鈥?exit 0.
- `cargo test -p memory-storage-sqlite` 鈥?62 unit plus 24 integration tests, 0 failed.
- `cargo test --workspace --no-fail-fast` 鈥?74 test binaries, 882 tests, 0 failed, exit 0.
- `cargo clippy --workspace --all-targets -- -D warnings` 鈥?exit 0.

Anti-vacuity: forcing the projection stale branch to `Fresh` fails
`stale_projection_blocks_read`; disabling the restore watermark comparison fails two of the SC-13
tests.

## Not claimed

No checkpoint is declared PASS; section 8 stays authoritative. Multi-replica convergence, failover,
cross-store atomicity, power-loss durability and SC-04/05/06 remain open and are listed in
`session-evidence.md`. The section 8 table and the addendum evidence-closure mapping disagree; both
readings are recorded in the work item and the contract text is not edited.
