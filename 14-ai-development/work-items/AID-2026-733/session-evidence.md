---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "Implementation behavior and local execution measurements are reported by the coordinating party; they were not independently reproduced for this record."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-733 — Non-vacuous forget-fence concurrency assertion

## Session role / use case

This record covers an AI-assisted test-strengthening delta in
`crates/memory-event-store-sqlite`. The production behavior is unchanged: the
delta replaces a concurrency assertion that could pass for the wrong reason
with one that names the refusal cause, and adds the matching positive control
and durability checks.

The delta concerns the pair of tests that prove a `record_forget` write waits
for the restore snapshot lock:

- `mod tests::concurrent_forget_waits_for_restore_snapshot_lock` in
  `crates/memory-event-store-sqlite/src/forget_fence.rs`
- `tests::concurrent_forget_waits_for_restore_snapshot_lock` in
  `crates/memory-event-store-sqlite/tests/forget_fence.rs`

The baseline is:

- Branch: `fix/forget-fence-non-vacuous-assertion`
- Base: `origin/main`
- Exact base commit at implementation: `1a271c6e1b`
- Merge of `origin/main` `818b700c93204d2b46ff1e95c2aea1269d21cfef` into the
  branch before the work-item carrier was added: clean, no conflicts.

## Actual AI input

The prompt snapshot is
`14-ai-development/work-items/AID-2026-733/prompt-v1.md`. It is not rewritten
after execution, so it describes the assignment as given, including the
requirement that the refusal be asserted as a reason code rather than as
elapsed time.

## AI-visible output

### The defect in the old assertion

The removed line was:

```rust
assert!(rx.recv_timeout(Duration::from_millis(150)).is_err());
```

That assertion only states that no message arrived within 150 ms. It is
satisfied by a slow scheduler, by a worker that never starts, and by a
`record_forget` that returns a permanent error instead of blocking. A store
that rejected every write would therefore keep the test green, which makes the
guard vacuous: it does not observe the lock, and it does not distinguish
"waiting" from "broken".

### The replacement: three legs

1. **Positive control, no lock held.** Before the guard is taken,
   `record_forget("user:alice", "sha256:before")` must return `1`. A
   `record_forget` that permanently errors or is an idempotent no-op cannot
   return the first sequence number, so this leg alone kills the permanent
   `Err` reading of the old test.
2. **Refusal with the lock held, asserted as a cause.** A second connection
   with `busy_timeout(Duration::ZERO)` issues `BEGIN IMMEDIATE`, and the
   assertion is on the error: `rusqlite::Error::SqliteFailure` whose code is
   `rusqlite::ErrorCode::DatabaseBusy`. The message
   `the snapshot lock must refuse the fence write with SQLITE_BUSY` names what
   is being proved. While the guard is up, `SELECT COUNT(*) FROM forget_fence`
   must return exactly `1`, asserted as
   `only the pre-lock fence may be durable` — that is, the blocked writer left
   no row behind.
3. **Exactly one advance after release.** After `ROLLBACK`, the queued write
   must complete with the next sequence number (`2` in the unit test, whose
   positive control already took `1`; `1 + committed` in the integration test,
   where the count is read rather than assumed), the row must exist with
   `fence_seq = 2` and `reason_digest = 'sha256:concurrent'`, and
   `fence_meta.next_seq` must be exactly `3`. A reported-without-writing
   sequence, or a double advance, fails here.

### Change size

Measured with `git diff --numstat 1a271c6e1b..e9c3e46072` (same counts against
`de079d0a2c`):

- `crates/memory-event-store-sqlite/src/forget_fence.rs`: 53 / 2
- `crates/memory-event-store-sqlite/tests/forget_fence.rs`: 67 / 2

### Deliberately red, to show the test is not vacuous

The mutation applied to demonstrate the assertion bites was to comment out the
`INSERT` and `UPDATE` statements that `record_forget` issues. With the writes
gone the suite fails, and the failure text is the message this delta added:

```text
only the pre-lock fence may be durable: left 0 right 1
FAILED
```

The observed test result was `FAILED` for the assertion, not a timeout and not
a green run, which is the property the removed `recv_timeout(...).is_err()`
line did not have.

## Local execution evidence

Reported test execution:

| Verification | Reported result |
|---|---|
| `cargo test --test forget_fence` | exit 0; 5 passed / 0 failed |
| `cargo test --lib forget_fence` | exit 0; 5 passed / 0 failed |
| `cargo fmt --all -- --check` | exit 0 |
| `cargo clippy --all-targets -- -D warnings` | exit 0 |

Re-measured in the exclusive carrier worktree `D:\code\_lcs\pr-A`
(`CARGO_TARGET_DIR=D:\code\_lcs\target-pr-A`, `CC`/`CXX` at WinLibs UCRT gcc)
after merging `origin/main` `818b700c93`:

| Verification | Measured result |
|---|---|
| `cargo metadata --locked --format-version 1` | `LOCKED_EXIT=101` |

`LOCKED_EXIT=101` is `main`'s pre-existing lock drift, not a delta defect:
commit `818b700c93` (#2132) added a `bmcp-server` dependency to
`crates/brain-cli/Cargo.toml` without regenerating `Cargo.lock`, so the
resolution step refuses before any test runs. `Cargo.lock` is deliberately not
edited, not regenerated, and not committed here; the repair is owned by a
separate line (`fix/cargo-lock-brain-cli-bmcp-server`). Without `--locked` the
workspace reports 1262 passed / 0 failed / 10 ignored on `main`.

These are local measurements, not independently reproduced verification.

## Not verified

1. No exact-Head CI run has been observed at the time this record was written.
2. No independent review has been completed.
3. No Owner acceptance has been obtained or asserted.
4. The counts above are reported, not re-measured by the author of this record.
5. The prompt snapshot provenance is `NOT_VERIFIED`; the SHA-256 and blob pins
   are recorded in `manifest.yaml` and in the INDEX row.
