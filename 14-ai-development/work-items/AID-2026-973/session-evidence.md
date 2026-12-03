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

# Session evidence — AID-2026-973

## 1. What was observed before anything changed

Deduplication on `main` at `ca5d965a91`:

```text
$ git grep -n -E "revalidat|EpochAdvanced|FenceAdvanced|RevisionMismatch|EpochMismatch|FenceMismatch" \
    -- crates/memory-storage-sqlite crates/memory-event-store-sqlite
crates/memory-storage-sqlite/src/vector_index.rs:18:    PermissionEpochMismatch,
crates/memory-storage-sqlite/src/vector_index.rs:43:            Self::PermissionEpochMismatch => write!(f, "vector index permission epoch mismatch"),
crates/memory-storage-sqlite/tests/vector_index_contract.rs:293:        Err(VectorIndexError::PermissionEpochMismatch)
```

Those hits belong to the vector-index contract; nothing in the unit of work
re-verified anything. `commit(self)` was:

```rust
pub fn commit(mut self) -> Result<(), StorageError> {
    self.connection
        .execute_batch("COMMIT")
        .map_err(|_| StorageError::TransactionUnavailable)?;

    self.committed = true;
    Ok(())
}
```

Open pull requests at `2026-12-03T06:47Z`: 16. The only one with the same
scope is `#2460` (draft, `fix/2185-commit-boundary-reverify`, AID-2026-991,
`mergeable_state: dirty`, 1122 additions), which the earlier V3-D lane produced
before it was cancelled. No other open pull request touches `uow.rs`.

## 2. Red, before the boundary check existed

The three reproduction tests were written first and run against a
`commit_verified` that still committed unconditionally:

```text
running 5 tests
test uow::commit_boundary_tests::revision_mismatch_inside_the_transaction_refuses_commit ... FAILED
test uow::commit_boundary_tests::forget_fence_advance_inside_the_transaction_refuses_commit ... FAILED
test uow::commit_boundary_tests::matching_authority_expectations_allow_commit_and_preserve_data ... ok
test uow::commit_boundary_tests::concurrent_mismatches_are_reported_one_dimension_at_a_time ... FAILED
test uow::commit_boundary_tests::permission_epoch_advance_inside_the_transaction_refuses_commit ... FAILED

thread 'uow::commit_boundary_tests::permission_epoch_advance_inside_the_transaction_refuses_commit' panicked:
commit must be refused once PermissionEpoch advanced inside the transaction, got Ok(()), probe rows visible after the call: 1
thread 'uow::commit_boundary_tests::forget_fence_advance_inside_the_transaction_refuses_commit' panicked:
commit must be refused once the ForgetFence watermark advanced inside the transaction, got Ok(()), probe rows visible after the call: 1
thread 'uow::commit_boundary_tests::revision_mismatch_inside_the_transaction_refuses_commit' panicked:
commit must be refused once the CAS revision moved away from the expected revision, got Ok(()), probe rows visible after the call: 1

test result: FAILED. 1 passed; 4 failed; 0 ignored; 0 measured; 104 filtered out; finished in 0.01s
```

`probe rows visible after the call: 1` is a real `SELECT COUNT(*)` on the
storage connection after the call returned; the stub committed and the write
leaked. The positive control passed in the same run, which is what makes the
three failures attributable to the missing check rather than to a broken
fixture.

## 3. Green, after the check

```text
running 5 tests
test uow::commit_boundary_tests::revision_mismatch_inside_the_transaction_refuses_commit ... ok
test uow::commit_boundary_tests::forget_fence_advance_inside_the_transaction_refuses_commit ... ok
test uow::commit_boundary_tests::matching_authority_expectations_allow_commit_and_preserve_data ... ok
test uow::commit_boundary_tests::permission_epoch_advance_inside_the_transaction_refuses_commit ... ok
test uow::commit_boundary_tests::concurrent_mismatches_are_reported_one_dimension_at_a_time ... ok
test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 104 filtered out; finished in 0.01s
```

Each refusal is matched on its own variant and on its concrete values:
`PermissionEpochMismatch { expected: 0, actual: 1 }`,
`ForgetFenceMismatch { expected: 0, actual: 4 }`,
`RevisionMismatch { expected: 0, actual: 1 }`. The all-match test asserts the
committed row id `7` and the watermark values, not `is_ok()`. The triple test
proves that when all three dimensions move at once the error still names a
dimension, and that satisfying the epoch surfaces the fence, so the three are
not collapsed into one generic error.

## 4. Gates

| Command | Exit |
|---|---:|
| `cargo test -p memory-storage-sqlite --no-fail-fast` | 0 |
| `cargo test --workspace --no-fail-fast` | 0 |
| `cargo clippy -p memory-storage-sqlite --all-targets -- -D warnings` | 0 |
| `cargo fmt --all --check` | 0 |

`cargo test -p memory-storage-sqlite` ran 25 test binaries with
`0 failed`. Toolchain: `CC=gcc` from WinLibs `mingw64\bin` plus `.cargo\bin`.

## 5. What this change deliberately does not do

- `ActiveWriteTx::commit()` keeps its old behaviour, so the eight
  `transaction_with_behavior` sites in `memory-storage-sqlite/src/lib.rs` and
  the bare `BEGIN` sites in the event store do not declare expectations yet.
  They are listed in the pull request's `Blocking surface`.
- Revision is the per-memory `MAX(versions.version_number)` watermark. It is
  the only revision counter the storage schema exposes today; a row-level CAS
  token would need a schema change, which is out of scope.
