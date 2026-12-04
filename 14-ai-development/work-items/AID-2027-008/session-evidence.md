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
      last_verified_date: "2026-12-04"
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

# AID-2027-008 Session Evidence - RT-13 contract registration

## Measured run

Worktree `D:\code\.tmp-rt11b\rt13`, base `e71f89de11`, Windows, rustc 1.100.1, `--offline`.

```
cargo test --offline --manifest-path crates/memory-storage-sqlite/Cargo.toml --test rt_13_maintenance_reader_contention t2_retry_scheduler_completes_after_reader_releases_during_backoff -- --exact --nocapture
```

rc=0:

```
running 1 test
RT13_MAINTENANCE_RETRY_AFTER_READER_RELEASE
test t2_retry_scheduler_completes_after_reader_releases_during_backoff ... ok
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 5 filtered out; finished in 0.19s
```

Whole file, same Head:

```
cargo test --offline --manifest-path crates/memory-storage-sqlite/Cargo.toml --test rt_13_maintenance_reader_contention
```

rc=0, `6 passed; 0 failed`, cases: `t2_checkpoint_blocked_by_long_reader_reports_busy`,
`t2_checkpoint_success_reports_truncated_wal`, `t2_checkpoint_succeeds_after_reader_releases`,
`t2_retry_scheduler_alerts_and_returns_pending_when_reader_remains`,
`t2_retry_scheduler_completes_after_reader_releases_during_backoff`,
`t2_pending_cleanup_resumes_after_database_reopen`.

`cargo fmt --all --check` -> rc=0.

## What changed and what did not

Only the marker line in the retry-after-release case and the RT-13 contract entry changed. Every
assertion, the storage implementation and `scripts/ci/rt_gates.json` are untouched. `check_rt_gates.py`
still reports RT-13 `not_runnable` because it counts recorded runs only; this slice makes the
criterion evaluable and does not claim the gate.

## Boundary

The contract command pins the single case that proves containment under a live reader plus a
mid-backoff release. The other five cases stay covered by the file-level run recorded above.
