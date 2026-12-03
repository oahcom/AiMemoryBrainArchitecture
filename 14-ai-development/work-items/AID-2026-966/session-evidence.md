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

# Session role / use case

Implementation-authoring session for AID-2026-966, lane V3-D, V3 contract item 4, issue #2185.

The session was given the measured state of `crates/memory-storage-sqlite/src/uow.rs`: one `BEGIN IMMEDIATE`
under `SqliteUnitOfWork`, an `ActiveWriteTx` whose `commit()` executed `COMMIT` unconditionally, and eight
self-owned transactions still in `lib.rs`. The defect under repair: a unit of work that opened under one
PermissionEpoch / ForgetFence generation / aggregate revision could commit its writes after that authority
had moved, because nothing re-read the authority inside the transaction at the commit boundary.

implementing_ai_session: 9router-hermes-subagent (AID-2026-966)

## Actual AI input

`prompt-v1.md` in this directory (sha256 `2c0ab8ad3ca7d080ed91dd1bc28fca6f8d167923cb24b34d86f29b1b9727f6ee`,
21042 bytes). The session returned the implementation and, in two follow-up turns on the same conversation,
a size-reduced equivalent and the pull-request body. The coordinator applied the returned code, discovered
four latent tail-position `tx.commit()` sites that the reply's file had not accounted for, fixed them
mechanically (`Ok(tx.commit()?)`, `Ok::<_, StorageError>(...)`), and ran the commands below.

## What the coordinator changed relative to the reply

- The reply's `verify_commit_boundary` iterated `&self.expectations.revisions` while calling a `&mut self`
  rollback helper; the borrow does not compile. The final shape makes `verify_commit_boundary` a `&self`
  read-only check and rolls back once in `commit`.
- The reply's revision test appended both versions inside the guarded transaction, so a successful rollback
  left `MAX(version_number) = 0`, not 1. The final test seeds revision 1 in a committed unit of work first.
- `forget.rs`, `fts5.rs` and `gid_ledger.rs` needed one-line error-type adaptations; `gid_ledger.rs` needed a
  `Ok::<TerminalRecord, StorageError>` annotation because the new `From` impl made inference ambiguous.

## Evidence, in the order it was produced

1. Reproduction on the unmodified tree. Three tests in `commit_boundary_tests.rs` asserted that `commit()`
   must be refused; all three failed because `commit()` returned `Ok(())`:

   ```
   running 3 tests
   test commit_boundary_tests::revision_mismatch_inside_the_transaction_refuses_commit ... FAILED
   test commit_boundary_tests::forget_fence_advance_inside_the_transaction_refuses_commit ... FAILED
   test commit_boundary_tests::permission_epoch_advance_inside_the_transaction_refuses_commit ... FAILED
   ```

   Each failure carried its dimension's message: "commit must be refused once PermissionEpoch advanced
   inside the transaction", "... once the ForgetFence watermark advanced ...", "... when the CAS revision
   moved away from the expected revision".

2. After the implementation, the same tests assert the exact variant. `cargo test -p memory-storage-sqlite
   --lib commit_boundary -- --test-threads=1`:

   ```
   running 4 tests
   test commit_boundary_tests::forget_fence_advance_inside_the_transaction_refuses_commit ... ok
   test commit_boundary_tests::matching_authority_expectations_allow_commit_and_preserve_data ... ok
   test commit_boundary_tests::permission_epoch_advance_inside_the_transaction_refuses_commit ... ok
   test commit_boundary_tests::revision_mismatch_inside_the_transaction_refuses_commit ... ok
   test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 92 filtered out; finished in 0.36s
   ```

   The refusal tests assert `Err(UowCommitError::PermissionEpochMismatch { expected: 0, actual: 2 })`,
   `Err(UowCommitError::ForgetFenceMismatch { expected: 0, actual: 7 })` and
   `Err(UowCommitError::RevisionMismatch { memory_id: "m-rev", expected: 1, actual: 2 })`, then read the
   file back through an independent connection: `SELECT COUNT(*) FROM memories` is 0 for both refused
   commits and `MAX(version_number)` is 1 after the CAS conflict.

3. Four local gates, all exit 0: `cargo test -p memory-storage-sqlite`; `cargo test --workspace
   --no-fail-fast`; `cargo clippy -p memory-storage-sqlite --all-targets -- -D warnings`; `cargo fmt --all
   --check`.

## What this record does not claim

- No production write path was rewired: the eight self-owned transactions in `lib.rs`, the one each in
  `authoritative_fence.rs` and `context_version_store.rs`, the three in `conflict_store.rs`, and the
  separate `memory-event-store-sqlite` transactions still commit without declaring expectations. The
  `Blocking surface` section of the pull request lists them and reads them as follow-up scope.
- The task prerequisites named `crates/memory-event-store-sqlite/src/forget_fence.rs:87,122` as bare
  `BEGIN IMMEDIATE` sites. On this base commit that file contains `BEGIN IMMEDIATE` only inside its test
  module, so the file was not touched.
- Exact-Head CI, independent review and Owner acceptance are not asserted here.
