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

This record documents the AI-assisted authoring and coordinator verification
associated with work item AID-2026-997.

The work concerns the default SQLite database selection shared by the
brain-cli memory and event adapters, together with SQLite-specific path
preflight classification.

The repository is based on `origin/main` at:

```text
77d679e8fd8db49494c2d59581a1e4ac9ff8224f
```

The commit has not been pushed.

## Actual AI input

The executed prompt snapshot is recorded at:

`14-ai-development/work-items/AID-2026-997/prompt-v1.md`

Measured snapshot properties:

- SHA-256: `57b788fbc427f2109c1690fb94fa7272ccaafea1330392d9e100ea08aa519797`
- Bytes: `3917`
- Git blob: `1e2f76a9c42140ea02356c70f126e7e29a93856d`

The task scope supplied the following requirements:

1. Share one per-run temporary `brain.sqlite` when neither
   `--store` nor `--event-store` is explicitly supplied.
2. Preserve caller ownership of explicitly supplied database paths.
3. Preserve the existing event persistence decision from 2026-11-22.
4. Classify SQLite path failures before adapter database opening.
5. Use SQLite result codes for classification rather than flattened
   port errors.
6. Keep the L1 StorageError port unchanged.
7. Add regression coverage for the shared default database and the
   diagnostic identifying a database held by another writer.

The prompt snapshot's digest and byte count are coordinator-measured.
The provenance of the prompt snapshot as an independently authenticated
record of model execution is NOT_VERIFIED.

## AI-visible output

The resulting implementation commit has the subject:

`feat(brain-cli,storage): one default brain.sqlite for both adapters (OD-01-A)`

The implementation changes four code paths:

- `crates/brain-cli/src/main.rs`
- `crates/brain-cli/tests/sqlite_preflight.rs`
- `crates/memory-storage-sqlite/src/lib.rs`
- `crates/memory-storage-sqlite/src/path_preflight.rs`

The resulting behavior, as described by the implementation change, is:

- Both adapters use the same default temporary `brain.sqlite`.
- The default database is removed on exit.
- Explicit paths remain caller-owned.
- SQLite preflight errors have distinct variants for unwritable parent
  directories, non-database files, databases locked by another writer,
  and SQLITE_READONLY.
- SQLite-specific classification resides in memory-storage-sqlite.
- The L1 StorageError port is unchanged.

The commit also includes a CLI regression test that checks that a
database held by another writer is named in the error output.

The implementing AI session identifier is:

`9router-hermes-subagent`

## Coordinator verification (measured, not asserted)

The coordinator reports that the following commands were executed on
a Windows development machine, using PowerShell, `$env:CC=gcc`, and
`--offline` where applicable.

### 1. brain-cli tests

Command:

`cargo test -p brain-cli --offline`

Result:

- Exit code: 0.
- Final test binary: `tests/sqlite_preflight.rs`.
- Result: `test result: ok. 1 passed`.
- Passing test: `a_database_held_by_another_writer_is_named_in_the_error`.

Other suites in the same run also passed:

- `forget_excludes_from_context`: 2 passed.
- `forget_is_reachable`: 3 passed.
- `ma_job_terminal_event`: 4 passed.

### 2. memory-storage-sqlite tests

Command:

`cargo test -p memory-storage-sqlite --offline`

Result:

- Exit code: 0.
- `vector_index_*` tests: 15 passed.
- Doc-tests: 1 passed.

### 3. Clippy

Command:

`cargo clippy -p brain-cli --all-targets --offline -- -D warnings`

Result:

- Exit code: 0.
- `Finished dev profile`.
- No warnings reported.

### 4. Rust formatting

Command:

`cargo fmt --all -- --check`

Result:

- Exit code: 0.

### 5. Crate layering

Command:

`python scripts/ci/check_crate_layering.py --mode ratchet`

Result:

- Exit code: 0.
- `RESULT: PASS`.
- `REMOVED_DEV_EDGES: 0`.

### 6. Work-item manifest schema

Command:

`python -X utf8 scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline "14-ai-development/reports/work-item-manifest-ac4-baseline.json"`

Result:

- Exit code: 0.
- `regressions: 0`.

The coordinator reports that origin/main also produces
`regressions: 0`. The previously anticipated regression count of 1
does not match the measured baseline.

### 7. Documentation links

Command:

`python -X utf8 scripts/ci/check_work_item_documentation_links.py --root . --tree HEAD --all`

Result:

- Exit code: 0.
- `violations=36`.

The coordinator reports that origin/main also produces 36 violations.
The measured result is therefore unchanged from baseline. The previously
anticipated baseline count of 28 is outdated.

### Rebase and usage text

The branch was rebased onto `origin/main` at `77d679e8fd8db49494c2d59581a1e4ac9ff8224f`.

During the rebase, `main` had rewritten `usage()` into a structured layout with separate `Commands:` and `Compile options:` sections. The conflict was resolved by retaining `main`'s new structure and adding only the following sentence under the `--event-store` entry:

> Without it both adapters share one temporary brain.sqlite, which is removed on exit.

The previous `--recall-partition` description was no longer present in `main`'s rewritten usage text and was not reintroduced.

The `prompt-v1.md` snapshot is:
- SHA-256: `57b788fbc427f2109c1690fb94fa7272ccaafea1330392d9e100ea08aa519797`
- Bytes: `3917`
- Git blob: `1e2f76a9c42140ea02356c70f126e7e29a93856d`

## Not verified

The following items are explicitly not established by this record:

- Exact-Head CI execution.
- Independent review.
- Owner acceptance.
- A pushed branch or published pull request.
- The final commit Head SHA.
- Independent authentication of prompt execution provenance.
- Any verification beyond the coordinator-reported local commands
  and results listed above.

The branch is reported as one commit on feat/brain-db and has not
been pushed.

The local test results are not represented as exact-Head CI results.
A successful local test run does not establish independent review,
Owner acceptance, production readiness, or deployment success.
