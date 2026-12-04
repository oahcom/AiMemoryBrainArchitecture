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

# AID-2026-1011 Session Evidence - accepted-event mutation and cursor exclusivity

## Session role / use case

This record documents the AI-assisted authoring and coordinator verification of
work item AID-2026-1011: porting the two regression tests that are still
missing from PR #1972 (`fix/c4-event-store-append-only`, tip
`eb54f2fba62fba1676f98bf76fe6d4eff6c12b1f`) into the current
`memory-event-store-sqlite` API, without moving the rest of that branch.

The repository is based on `origin/main` at:

```text
e71f89de11239c79d0e002896a125bc581fbad48
```

## Actual AI input

The executed prompt snapshot is recorded at
`14-ai-development/work-items/AID-2026-1011/prompt-v1.md`.

Measured snapshot properties:

- SHA-256: `647f267644313f6a41395decfbc421db6f0181a04d984e2bbce1701aaef842c6`
- Bytes: `28631`
- Git blob: `c9528cd2e72c96d9c35d69a8d609b32cd46b1af1`

The prompt carried the two original test bodies and their helpers from
`eb54f2fba62f`, the current main sources of `lib.rs` and `payload.rs`
(`initialize`, the accept path, the read paths, and the existing test module
headers), and the measured finding that main carries no append-only triggers.
The test code was produced by a ChatGPT session
(`6b127297-de00-83ec-b4a0-2b6891edd892`, acct2) and applied verbatim. The
provenance of the prompt snapshot as an independently authenticated record of
model execution is NOT_VERIFIED.

## What is not expressible, and why

PR #1972's original assertion is that SQLite itself rejects `UPDATE
accepted_events` / `UPDATE event_payloads`. Current main never merged those
triggers (`git grep 'CREATE TRIGGER' origin/main -- crates/memory-event-store-sqlite`
has no hit; the only commits that added them, `20f23c5800` / `4f306ae313`,
exist only on the unmerged branch), and it cannot install them without a
production change: `ActiveWriteTx` exposes only `execute`, `query_row`,
`query_collect`, `last_insert_rowid`, `commit` and `commit_verified`, and
#2457 explicitly rejects multi-statement SQL, so `CREATE TRIGGER ... BEGIN ...
END` returns `EventStoreError::TransactionUnavailable`. Three existing tests
(`payload.rs`'s two `read_after_fails_closed_*` cases and `forget_fence.rs`'s
`malformed_scope_refuses_activation_without_partial_change`) also perform raw
`UPDATE`s on those tables and depend on them succeeding.

Restoring PR #1972's test body on this tree proves the gap: it exits `101` at
`crates/memory-event-store-sqlite/src/lib.rs:1228` on the
`assert!(...execute("UPDATE accepted_events ...").is_err())` line.

## Evidence

Red control 1 - PR #1972 test body on this tree: exit `101`, panicked at
`crates/memory-event-store-sqlite/src/lib.rs:1228`, `assertion failed:
store.connection.execute("UPDATE accepted_events SET scope_json = '[]' WHERE
event_row = ?1", ...)`.

Red control 2 - digest re-verification removed from `read_after`: the ported
test fails at `crates/memory-event-store-sqlite/src/lib.rs:1266`, `left: Ok([
StoredEvent { sequence: 1, ... payload_bytes: [116, 97, 109, 112, 101, 114, 101,
100] ... }])`, `right: Err(PayloadIntegrityMismatch)`.

Red control 3 - `read_after` filter changed from `e.event_row > ?1` to `>=`:
the ported sequence test fails at
`crates/memory-event-store-sqlite/src/payload.rs:598`, `left: 2`, `right: 1`.

Green, after applying the patch:

- `cargo test -p memory-event-store-sqlite --lib`: 60 passed, 0 failed (58
  before the patch).
- `cargo test -p memory-event-store-sqlite`: all unit, integration and doc
  test targets pass.

## Scope boundary

Only `#[cfg(test)]` code inside `crates/memory-event-store-sqlite/src/lib.rs`
and `crates/memory-event-store-sqlite/src/payload.rs` is added. No production
function, public API, SQL schema, dependency or `Cargo.lock` entry changes.

## Not asserted

Exact-Head CI, independent review and Owner acceptance are not asserted by this
record.
