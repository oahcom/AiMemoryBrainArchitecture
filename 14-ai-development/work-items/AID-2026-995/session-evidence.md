---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-03"
      last_verification_note: null
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session role / use case

Implementation session for AID-2026-995 (RT-13 lane, decidable half only). The lane was given the measured
defect that `crates/memory-storage-sqlite/src/forget.rs` ran `PRAGMA wal_checkpoint(TRUNCATE)`, read the
`(busy, log, checkpointed)` tuple, and dropped it — so a checkpoint blocked by a long reader was reported as
a successful T2. It is also the site of the same drop in `crates/memory-storage-sqlite/src/fts5.rs`
(`erase_and_reindex`, called by `forget_t2` first).

implementing_ai_session: 9router-hermes-subagent (RT-13 lane)

## Actual AI input

`prompt-v1.md` in this directory. The reproduction, the failing output and the constraint set (no
`uow.rs` / `forget_fence.rs`, no durable worker) were handed to a ChatGPT session, which returned the
minimal fix implemented here.

## AI-visible output

- `crates/memory-storage/src/lib.rs`: `StorageError::WalCheckpointBusy { busy: i64 }` appended after
  `WriteTransactionFailed`; no existing variant changed.
- `crates/memory-storage-sqlite/src/forget.rs`: `validate_wal_checkpoint((busy, log, checkpointed))`
  returns `WalCheckpointBusy` when `busy != 0`, otherwise the two frame counters in
  `WalCheckpointCounters`.
- `crates/memory-storage-sqlite/src/fts5.rs`: `checkpoint_truncate` (the single checkpoint owner since
  #2475) uses that validator and returns the counters; `checkpoint_wal_truncate()` exposes one checkpoint
  for tests. A blocked checkpoint no longer proceeds to `VACUUM` or returns success.
- `crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs`: three tests over a real file
  database and a real second connection holding a read transaction.

This branch was rebased onto main after #2475 landed the same half with a generic
`StorageError::TransactionUnavailable`. The delta kept here is the dedicated variant carrying the busy
count and the observable frame counters; `ForgetT2Outcome` itself is untouched.

## Reproduction before the fix (measured)

Test: seed one memory + version + FTS row, open a second connection, `BEGIN` + `SELECT COUNT(*) FROM
memories`, then `forget_t1` and `forget_t2`.

```text
rt13_blocked_t2_outcome=Ok(ForgetT2Outcome { erased_documents: 0, canary_hits: 3 })
thread 't2_checkpoint_blocked_by_long_reader_reports_busy' panicked at ...:
T2 must report the blocked wal_checkpoint instead of reporting success: Ok(ForgetT2Outcome { erased_documents: 0, canary_hits: 3 })
test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out
```

`canary_hits: 3` is the proof: the WAL still held the forgotten bytes while T2 reported success.

## Coordinator verification (measured, not asserted)

- `cargo test -p memory-storage-sqlite --test rt_13_maintenance_reader_contention`: 3 passed, 0 failed,
  exit 0.
- `cargo test -p memory-storage-sqlite`: exit 0.
- `cargo test --workspace --no-fail-fast`: exit 0.
- `cargo clippy -p memory-storage-sqlite --all-targets -- -D warnings`: exit 0.
- `cargo fmt --all --check`: exit 0.

## Blocking surface

- No durable worker, background thread, scheduler or automatic retry was added. #2475 gives T2 a consumer
  (`brain-cli forget-t2`), but nothing drains `forget_cleanup_tasks` on its own: a blocked checkpoint is now
  decidable and retryable, and the retry still has to be scheduled by the caller.
- `crates/memory-storage-sqlite/src/uow.rs`, `crates/memory-storage-sqlite/src/lib.rs` and
  `crates/memory-event-store-sqlite/src/forget_fence.rs` are untouched; another lane owns them.

## Not verified

- Exact-Head CI, independent review and Owner acceptance are not asserted here.
- The `VACUUM` between the two checkpoints in `erase_and_reindex` may still return
  `TransactionUnavailable` under some reader configurations; that path is pre-existing and not measured by
  this change.
