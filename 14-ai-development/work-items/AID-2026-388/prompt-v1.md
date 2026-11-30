---
document_metadata:
  domain: ai-development
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-388/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The prompt snapshot is pinned in the adjacent manifest after its bytes are finalized; execution provenance is NOT_VERIFIED."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Task input for AID-2026-388: hide existence of scope-invisible SQLite memory records on read paths."
    canonical_scope_id: "ai-development/aid-2026-388-prompt-snapshot"
    canonical_scope_keywords:
      - "AID-2026-388"
      - "SQLite memory storage"
      - "ScopeMismatch"
      - "Ok(None)"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-388-PROMPT v1 — SQLite memory read-path existence hiding

## Authoritative task

Repository: `oahcom/AiMemoryBrainArchitecture`

Base branch: `main`

Work item: `AID-2026-388`

Implement the bounded SQLite memory read-path correction described below.

Related issue: `#1138`. This issue predates the AI-declaration policy. Its issue mapping status is `LEGACY_UNDECLARED`; the evidence reference for that mapping is `N/A`.

## Measured baseline

A probe on pristine `origin/main` at `9d60851cd` established:

```text
PROBE read_current(absent) => Ok(None)
PROBE read_version(absent) => Ok(None)
PROBE read_current(disjoint) => Err(ScopeMismatch)
PROBE read_version(disjoint) => Err(ScopeMismatch)
PROBE read_version(disjoint_nonexistent_version) => Ok(None)
PROBE read_current(forgotten_memory) => Ok(None)
test result: ok. 69 passed
```

The SQLite read APIs therefore distinguished an existing memory outside the caller's supplied Scope set from an absent memory.

## Required behavior

1. In the SQLite memory read paths `read_current`, `read_version_row` (and therefore `read_version`), and `read_memory`, when the memory row exists but the supplied scope does not intersect the stored scope, return `Ok(None)`.
2. Apply the same absence result to `publication_state` when its referenced memory exists but is outside the supplied scope.
3. Preserve `scope.is_empty() -> Err(InvalidSchema)` on read paths that already enforce that validation. Add the corresponding empty-scope guard to the in-repository `FakeStorage::read_version` implementation so the fake matches the adapter.
4. Preserve the existing fenced/forgotten behavior and `NotFoundOrNotVisible` behavior. Do not change how fenced memories, fenced versions, forgotten records, or missing publication memory records are handled.
5. Update the `memory-storage` trait documentation and `MemoryStore::publication_state` documentation so they describe the corrected read contract.
6. Update `FakeStorage` read behavior to agree with the SQLite adapter. Its `read_memory`, `read_current`, `read_version`, and `publication_state` paths must return `Ok(None)` for a disjoint scope.
7. Update in-repository tests to assert the shared contract, including the cross-crate contract test and SQLite integration test.
8. Preserve `Err(ScopeMismatch)` on write and idempotency paths, including `create_memory`, `commit_version`, `prepare_version`, `publish_prepared`, and `resolve_idempotency`.

## Implementation boundary

The production and test changes are limited to the following implementation files:

- `crates/memory-storage-sqlite/src/lib.rs`
- `crates/memory-storage/src/lib.rs`
- `crates/memory-store/src/lib.rs`
- `crates/memory-store/tests/cross_crate_contract.rs`
- `crates/memory-store/tests/sqlite_integration.rs`
- `crates/memory-context/tests/e2e_negative_paths.rs`

The work does not introduce Principal identity validation, an I-issued authorization decision, or a new authorization capability. It changes the observable result of read paths only; it does not make caller-supplied Scope values proof of authorization.

## Regression coverage

The implementation and test updates establish these contracts:

| API/path | Existing record outside supplied scope |
|---|---|
| SQLite `read_current` | `Ok(None)` |
| SQLite `read_version` | `Ok(None)` |
| SQLite `read_memory` | `Ok(None)` |
| SQLite `publication_state` | `Ok(None)` |
| FakeStorage `read_current` | `Ok(None)` |
| FakeStorage `read_version` | `Ok(None)` |
| FakeStorage `read_memory` | `Ok(None)` |
| FakeStorage `publication_state` | `Ok(None)` |
| MemoryStore `read_current` | `Ok(None)` |
| Context negative path | no candidate; context remains empty |
| Write and idempotency paths | retain `Err(ScopeMismatch)` where previously specified |

## Red-before evidence

The new and updated SQLite assertions against the original implementation produced three failures:

```text
test result: FAILED. 59 passed; 3 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.57s
```

The failures were:

```text
thread 'tests::sqlite_publication_state_honours_scope_and_forget_fences' (49744) panicked at crates\memory-storage-sqlite\src\lib.rs:3445:9:
  left: Err(ScopeMismatch)
 right: Ok(None)
thread 'tests::sqlite_read_paths_hide_disjoint_scope_records_like_absent_records' (36588) panicked at crates\memory-storage-sqlite\src\lib.rs:2346:9:
  left: Err(ScopeMismatch)
 right: Ok(None)
thread 'tests::sqlite_scope_checks_cover_current_history_and_idempotency_receipt_reads' (44148) panicked at crates\memory-storage-sqlite\src\lib.rs:2310:9:
  left: Err(ScopeMismatch)
 right: Ok(None)
```

The dependent crates also exposed old-contract assertions as the change propagated:

```text
thread 'foreign_scope_cannot_read_or_populate_context' (40228) panicked at crates\memory-context\tests\e2e_negative_paths.rs:179:5:
assertion `left == right` failed
  left: Ok(None)
 right: Err(Storage(ScopeMismatch))
test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 7 filtered out
```

```text
thread 'tests::fake_storage_matches_sqlite_scope_semantics' panicked at crates\memory-store\src\lib.rs:1186:9:
assertion `left == right` failed
  left: Ok(None)
 right: Err(ScopeMismatch)
test result: FAILED. 14 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out
```

```text
thread 'tests::create_and_read_are_scope_checked' (43136) panicked at crates\memory-store\src\lib.rs:847:9:
assertion failed: matches!(store.read_current(&id("m1"), &[other]),
    Err(MemoryStoreError::Storage(StorageError::ScopeMismatch)))
test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 14 filtered out
```

These failures identified the adapter, fake, context, and store assertions that needed to be brought into agreement with the corrected read contract.

## Green-after evidence

The operator reports the following results after applying the implementation and test changes:

```text
cargo test -p memory-storage-sqlite

test result: ok. 62 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.56s
```

```text
cargo test -p memory-storage -p memory-store -p memory-context -p memory-compiler -p brain-cli -p memory-storage-sqlite

40 suites, 462 passed, 0 failed
```

```text
cargo test --workspace

66 suites, 831 passed, 0 failed, 0 ignored
```

```text
cargo fmt --all -- --check
rc=0
```

These are operator-reported execution results; this record does not claim independent reproduction.

## Compatibility disclosure

Before the change, read paths could return `Err(ScopeMismatch)` for an existing memory outside the caller's supplied scope, while an absent memory returned `Ok(None)`.

After the change, the affected read paths return `Ok(None)` for both cases. This is an externally observable error-result change for callers that previously distinguished `ScopeMismatch` from absence on these read paths.

The write and idempotency behavior is deliberately unchanged. `create_memory`, `commit_version`, `prepare_version`, `publish_prepared`, and `resolve_idempotency` retain their existing `ScopeMismatch` behavior.

## Security and scope limitations

- This change reduces existence disclosure through the affected memory read APIs.
- It does not introduce Principal identity validation.
- It does not introduce an I-issued authorization decision or capability.
- It does not prove that caller-supplied Scope values represent an authorized principal.
- It does not close Issue #1138.
- It does not change write-path or idempotency authorization behavior.
- No independent review or Owner acceptance is claimed.

## Constraints

- Keep the change limited to the six implementation and test files listed above.
- Preserve empty-scope validation, fenced/forgotten behavior, and `NotFoundOrNotVisible` behavior.
- Do not change write paths.
- Do not claim complete memory-store authorization.
- Keep the work item `IN_PROGRESS` until integration and acceptance occur.
