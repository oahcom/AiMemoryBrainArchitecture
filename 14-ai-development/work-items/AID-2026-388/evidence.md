---
document_metadata:
  domain: ai-development
  role: work-record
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
      last_verification_note: "Measurements are operator-supplied execution results; independent reproduction and review are not claimed."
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
    canonical_scope: "Execution and audit evidence for AID-2026-388."
    canonical_scope_id: "ai-development/aid-2026-388-execution-evidence"
    canonical_scope_keywords:
      - "AID-2026-388"
      - "SQLite memory storage"
      - "read-path existence disclosure"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-388 — implementation evidence

## Finding

The SQLite memory read paths exposed an existence oracle.

A memory that existed but was outside the caller's supplied Scope set returned
`Err(ScopeMismatch)`, while an absent memory returned `Ok(None)`. This allowed
a caller to distinguish an existing but scope-invisible memory from an absent
memory through read APIs.

The correction makes those cases indistinguishable on the affected read paths.

## Baseline evidence

A probe on pristine `origin/main` at `9d60851cd` reported:

```text
PROBE read_current(absent) => Ok(None)
PROBE read_version(absent) => Ok(None)
PROBE read_current(disjoint) => Err(ScopeMismatch)
PROBE read_version(disjoint) => Err(ScopeMismatch)
PROBE read_version(disjoint_nonexistent_version) => Ok(None)
PROBE read_current(forgotten_memory) => Ok(None)
test result: ok. 69 passed
```

The probe established that the original `read_current` and `read_version`
results distinguished disjoint-scope existing memories from absent memories.
It also recorded the existing forgotten-memory behavior.

## Implementation

The implementation changes the SQLite adapter, the storage trait documentation,
the in-repository fake, and dependent contract tests.

The six changed implementation and test files are:

- `crates/memory-storage-sqlite/src/lib.rs`
- `crates/memory-storage/src/lib.rs`
- `crates/memory-store/src/lib.rs`
- `crates/memory-store/tests/cross_crate_contract.rs`
- `crates/memory-store/tests/sqlite_integration.rs`
- `crates/memory-context/tests/e2e_negative_paths.rs`

The SQLite adapter maps a disjoint-scope existing record to `Ok(None)` in
`read_current`, `read_version_row` (and therefore `read_version`),
`read_memory`, and `publication_state`.

The `memory-storage` trait documentation now describes the corrected
absence behavior for `read_current`, `read_memory`, `read_version`, and
`publication_state`.

`FakeStorage` now agrees with the SQLite adapter on disjoint-scope read
results for `read_memory`, `read_current`, `read_version`, and
`publication_state`. Its `read_version` also gains the empty-scope guard
needed to match the other read paths.

The dependent tests now assert the shared contract:

- `sqlite_read_paths_hide_disjoint_scope_records_like_absent_records`
- `sqlite_scope_checks_cover_current_history_and_idempotency_receipt_reads`
- `sqlite_publication_state_honours_scope_and_forget_fences`
- `read_memory_invisible_scope_matches_read_current`
- `fake_storage_matches_sqlite_scope_semantics`
- `create_and_read_are_scope_checked`
- `c3_non_intersecting_scope_is_hidden_as_absent`
- `foreign_scope_cannot_read_or_populate_context`

The cross-crate test retains its `c3_` contract slot and changes the descriptive
suffix to identify the absence result rather than the retired rejection
contract.

## Read and write contract

| Path | Disjoint-scope existing record |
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

The following write and idempotency paths are unchanged and retain their
existing `ScopeMismatch` behavior:

- `create_memory`
- `commit_version`
- `prepare_version`
- `publish_prepared`
- `resolve_idempotency`

Empty-scope validation remains `Err(InvalidSchema)` on the paths that enforce
it. Fenced and forgotten records continue to return their existing absence
results. Missing publication memory records continue to use
`NotFoundOrNotVisible`.

## Red-before evidence

The updated SQLite assertions against the original implementation produced
three failures:

```text
test result: FAILED. 59 passed; 3 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.57s
```

The captured failures were:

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

The downstream crates then exposed assertions that still encoded the old
read-path contract. The operator reported these additional failures:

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

These were old-contract assertions discovered during propagation and updated
to assert the new read result.

## Green-after evidence

The operator reports:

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

66 suites, 831 passed; 0 failed; 0 ignored
```

```text
cargo fmt --all -- --check
rc=0
```

The green results are operator-reported. This record does not claim
independent reproduction.

## Compatibility consequence

The prior read-path behavior exposed `Err(ScopeMismatch)` when a memory
existed but was outside the caller's supplied Scope set. The corrected
read-path behavior returns `Ok(None)` for that case, matching the result for
an absent memory.

This is an externally observable result change for callers that previously
handled `ScopeMismatch` on these read paths. It is intentional and is
documented here as a compatibility consequence.

The write and idempotency paths are not included in that behavior change.
Their existing `ScopeMismatch` results are preserved.

## Related authorization boundary

Issue #1138 predates the AI-declaration policy and is recorded as
`LEGACY_UNDECLARED` in the PR issue mapping.

This implementation does not provide the broader Principal/I authorization
proof associated with that issue. The caller still supplies Scope references,
and this change does not establish that the caller is authorized to name
those scopes.

## Non-claims

- No Principal authentication or authorization decision is introduced.
- No I-issued authorization capability is validated.
- No claim is made that caller-supplied Scope values are authenticated.
- No write-path or idempotency behavior is changed.
- No independent review or Owner acceptance is claimed.
