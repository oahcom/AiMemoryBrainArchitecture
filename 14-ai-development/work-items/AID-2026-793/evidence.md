---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Records the supplied PR implementation scope, successful local integration test execution, remote CI observations, and PR-bound claim state; review and acceptance remain unasserted."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-793 Evidence

## Pull request identity

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Pull request: #1977
- Title: `test(memory-store): pin storage consistency invariants against the SQLite adapter`
- Base: `main`
- Branch: `test/store-consistency-invariants`
- Head: `8a65cebec2b73c191848463a7b54c124e5074b00`
- Branch creation point from `main`: `017cc3a90c3139d7347fcb5eb06af7aa3924e57b`

## Changed files and implementation evidence

The existing PR contains exactly three implementation-related changed files.

### `Cargo.lock`

This file records the dependency lockfile changes associated with the SQLite-backed storage consistency integration test development dependencies.

### `crates/memory-store/Cargo.toml`

The development dependencies added are:

- `memory-storage-sqlite` (path dependency)
- `rusqlite 0.43.0` with the `bundled` feature

These dependencies support the integration tests and are development-side dependencies.

### `crates/memory-store/tests/storage_consistency.rs`

This is a 378-line Rust integration test file containing six storage consistency invariant tests.

| Test function | Assertion subject |
|---|---|
| `current_pointer_tracks_latest_committed_version` | The current-version pointer identifies the latest committed version rather than a stale or uncommitted version. |
| `version_numbers_and_commit_sequences_are_contiguous` | Version numbering and commit sequence values remain contiguous across committed versions. |
| `idempotent_replay_preserves_the_original_receipt_and_rows` | Replaying an idempotent operation preserves its original receipt and persisted rows rather than creating divergent duplicate state. |
| `idempotency_rejects_digest_and_memory_identity_conflicts` | Idempotency conflict detection rejects reuse with a conflicting digest or memory identity. |
| `prepared_versions_remain_hidden_until_atomic_publication` | Prepared versions remain invisible until the atomic publication operation makes them committed and visible. |
| `committed_version_ids_are_immutable` | A committed version identifier cannot be mutated after commitment. |

The test names and file scope identify the invariant areas exercised by the PR. The table describes the assertion subjects and does not claim additional tests or implementation changes.

## Local execution evidence

The following command was executed in `D:\code\wt-store-consistency`, on branch `test/store-consistency-invariants`, head `8a65cebec`:

```bash
cargo test -p memory-store --test storage_consistency
```

The environment prerequisite was to put the WinLibs mingw64 `bin` directory at the front of `PATH` and set `CC=gcc`. Without that setup, `libsqlite3-sys` fails with `gcc.exe: fatal error: cannot execute 'cc1': CreateProcess: No such file or directory`. This is an environment prerequisite, not a test failure.

Compilation completed:

`Finished \`test\` profile [unoptimized + debuginfo] target(s) in 16.56s`

Observed result:

```text
running 6 tests
test current_pointer_tracks_latest_committed_version ... ok
test version_numbers_and_commit_sequences_are_contiguous ... ok
test idempotency_rejects_digest_and_memory_identity_conflicts ... ok
test committed_version_ids_are_immutable ... ok
test prepared_versions_remain_hidden_until_atomic_publication ... ok
test idempotent_replay_preserves_the_original_receipt_and_rows ... ok

test result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.31s
```

## Remote CI observations

The following check-run conclusions were observed on 2026-12-01 for PR #1977 head `8a65cebec`:

| Check | Result |
|---|---|
| `rust-workspace-test` | SUCCESS |
| `Rust clippy (hard gate)` | SUCCESS |
| `Rust format (hard gate)` | SUCCESS |
| `Rust doctests (hard gate)` | SUCCESS |
| `GOV-DOC-002 metadata checks` | SUCCESS |
| `GOV-DOC-001 structural checks` | SUCCESS |
| `Work Item manifest schema (read-only baseline)` | SUCCESS |
| `Work Item registry validator (hard gate)` | SUCCESS |
| `Prompt-to-commit trace (ratchet)` | SUCCESS |
| `Work-item claim uniqueness` | SUCCESS |
| `Base branch health` | FAILURE |
| `Claim authority drift` | FAILURE |
| `Repository hygiene (hard gate)` | FAILURE |
| `Required context drift` | FAILURE |
| `Session Evidence` | FAILURE |

`Session Evidence` is the check targeted by this work-item evidence update. `Base branch health` is fail-closed and remains red until `main` turns green; this PR does not modify that condition. The other contextual failures are recorded as observed and are not claimed as fixed.

## Claim and acceptance boundaries

The AID-2026-793 claim ref is `refs/heads/aid-claims/AID-2026-793`, at claim commit `04ed0e19e9d32b350b89f473b539b6594bf12f06`.

The claim is `CLAIMED` and bound to PR #1977, with source branch `test/store-consistency-invariants`. The B ledger projection has been updated, with the existing A authority retained.

No new unbound claim or A_ONLY reference was created.

This evidence does not claim independent review or Owner acceptance. It records the supplied PR scope and the stated local and remote execution observations only.

