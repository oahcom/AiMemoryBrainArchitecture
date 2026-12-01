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
      last_verification_note: "Prompt snapshot identity, change set and local cargo test/clippy output are recorded from the executed lane. Prompt provenance is NOT_VERIFIED; corrected-head CI, independent review and Owner acceptance are not asserted."
    usage_status: Active
    modification_status: Added
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-550 supplementary session evidence — ADR-RUN-001 storage drift

## Session role / use case

IMPLEMENTER — implement the two code-side drifts that `ADR-RUN-001` states and
`crates/memory-storage-sqlite` did not satisfy on `main`, and correct the two
ADR passages that the code falsifies.

The work follows the merged AID-2026-550 subject area (SQLite Forget Fence and
the canonical `MemoryStorage` port) without restating or superseding that
work item's own records. It is carried by a separate branch targeting `main`.

## Actual AI input

implementing_ai_session: 6b0ea9d3-3ec4-83ec-9b54-e808efe23199

The executed prompt snapshot is committed at
`14-ai-development/work-items/AID-2026-550/prompt-c1-20261201.md`. Its recorded
identity is 14,555 bytes, SHA-256
`fe2918ae14cad01bbe18231bdaafa4f3ff21654554dfa323552aa53873c19366`.
Its platform-transmitted provenance is recorded as `NOT_VERIFIED`.

The prompt supplied the ADR-RUN-001 text, the measured code anchors, the
disputed findings and the requirement to prefer code changes over documentation
edits, with a per-finding instruction to state why a code change is impossible
when the adjudication selects documentation. The adjudication returned two code
findings and two documentation findings:

1. `ADR-RUN-001` §4 lists `schema_migration` as a required logical record.
   `SqliteMemoryStorage::initialize` created the DDL with no ordered schema
   version, no integrity metadata and no idempotent version registration.
2. `ADR-RUN-001` TX-03 requires one authoritative clock, preferring database
   time. Both Forget Fence writers stamped `recorded_at` from the process clock
   and emitted a non-RFC3339 value.
3. `ADR-RUN-001` §13 still declared `Implementation | NOT STARTED` and
   `Fault tests | NOT RUN` although a SQLite implementation and crash-recovery
   tests exist.
4. `ADR-RUN-001` §4 and TX-06 described `audit_event` as a requirement with no
   implementation status. The storage API carries no actor, correlation or
   causation context, so a partial audit table was adjudicated as a false
   witness and TX-06 was documented as NOT IMPLEMENTED instead.

## AI-visible output

`crates/memory-storage-sqlite/src/lib.rs`:

- Adds `SCHEMA_V1_SQL`, `SCHEMA_VERSION = 1`,
  `SCHEMA_MIGRATION_NAME = "initial_memory_storage_schema"` and
  `schema_migration_checksum()` (FNV-1a 64-bit, drift detection only).
- Reworks `initialize()` to run inside one `BEGIN IMMEDIATE` transaction:
  create `schema_migrations`, apply the frozen v1 DDL, register the version row
  once with `INSERT OR IGNORE`, verify the recorded checksum matches and reject
  a recorded version above the supported one before committing.
- Stamps `canonical_forget_fences.recorded_at` from
  `strftime('%Y-%m-%dT%H:%M:%fZ','now')` in both `forget_memory` and
  `forget_version`, and removes the process-clock `recorded_at()` helper.
- Adds `schema_migration_is_idempotent_and_integrity_checked` and
  `forget_fence_timestamp_uses_database_utc_clock`.

`crates/memory-storage-sqlite/src/authoritative_fence.rs` stamps
`authoritative_canonical_fences.recorded_at` from the same SQLite UTC clock.

`14-ai-development/adr/ADR-RUN-001-durable-store-and-transaction-boundaries.md`
records the implementation and fault-test status, marks `audit_event` as
NOT IMPLEMENTED with the missing audit-context reason, and records TX-06's
implementation status without weakening its requirement.

Local execution results on the rebased head, with a private `CARGO_TARGET_DIR`:

```text
cargo test -p memory-storage-sqlite
test result: ok. 64 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.61s

cargo test -p memory-storage
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s

cargo test -p memory-store
test result: ok. 15 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
test result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.38s
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s

cargo clippy -p memory-storage-sqlite --all-targets -- -D warnings
Finished `dev` profile [unoptimized + debuginfo] target(s)

cargo clippy -p memory-storage --all-targets -- -D warnings
(no diagnostics)

cargo clippy -p memory-store --all-targets -- -D warnings
(no diagnostics)
```

## Execution boundary

Changed files:

- `crates/memory-storage-sqlite/src/lib.rs`
- `crates/memory-storage-sqlite/src/authoritative_fence.rs`
- `14-ai-development/adr/ADR-RUN-001-durable-store-and-transaction-boundaries.md`
- `14-ai-development/work-items/AID-2026-550/manifest.yaml`
- `14-ai-development/work-items/AID-2026-550/session-evidence-c1-20261201.md`
- `14-ai-development/work-items/AID-2026-550/prompt-c1-20261201.md`

No dependency, Cargo.toml, CI workflow, governance script, `memory-storage` or
`memory-store` source change is included. No PostgreSQL implementation is
claimed, and neither storage-profile ADR is modified.

The local results above are reported execution results. They do not assert
corrected-head CI status, independent review or Owner acceptance. The
implementing AI session identity is recorded in the manifest entry.
