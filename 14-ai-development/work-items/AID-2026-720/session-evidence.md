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

Builder implementation session for AID-2026-720. It produces **reproducible test evidence only** for SC-09 / SC-14 / SC-15 of `10-storage-consistency/storage-physical-consistency-contract.md` §8. It does not close those rows and is not Owner acceptance.

implementing_ai_session: 6b0eaf68-1498-83ea-92ef-0540c62c6178

## Actual AI input

Produce the verbatim Rust body of one new integration test file, `crates/brain-cli/tests/sc_isolation_and_domain_boundary.rs`, holding three deterministic tests:

1. `sc_09_conflicting_cas_writes_serialize_or_conflict_deterministically`
2. `sc_14_storage_persists_only_supplied_cursor_and_identity`
3. `sc_15_compile_acceptance_is_not_promoted_by_storage_commit`

Constraints given to the model: no new dependencies, no `rusqlite` in the test, no `src/` changes, temp SQLite files named from `std::env::temp_dir()` plus pid and nanos with `-wal`/`-shm` cleanup, no sleeps or timing assumptions, 20 CAS rounds over two real connections, a 400-line ceiling for `crates/` code, and a file-header comment stating the evidence does not establish PASS.

## AI-visible output

- New test source `crates/brain-cli/tests/sc_isolation_and_domain_boundary.rs`: 389 lines after `rustfmt`.
- `cargo test -p brain-cli --test sc_isolation_and_domain_boundary`: 3 passed, 0 failed, 0 ignored.
- `cargo test -p brain-cli` through `oc_tools.py cargo-check --test -p brain-cli`: exit 0.
- `cargo clippy --workspace --all-targets -- -D warnings`: exit 0.
- `cargo fmt --all -- --check`: the added file is `rustfmt` clean.
- `cargo test --workspace --all-targets --no-fail-fast`: exit 0, 862 passed / 0 failed / 0 ignored across 59 test binaries, plus 2 doc tests.

## What each test pins

- SC-09: two independent SQLite connections race one compare-and-swap pointer over 20 rounds with a distinct starting version each round; exactly one writer commits, the loser returns `StorageError::StaleVersion`, the current pointer equals the winning version, and a stale expectation after the race never silently overwrites the advanced pointer.
- SC-14: the `identity`, `change-log` (`outbox`) and `cursor` values read back equal the caller-supplied values; empty `idempotency_key`, empty `request_digest`, a missing `expected_current_version` and an empty `publication_id` are rejected instead of fabricated, and no current pointer, change record, receipt or publication state is minted for the rejected attempts.
- SC-15: an Event Store acceptance (`ProcessingState::Pending`) and its durable compile intent are unchanged by an independent D storage commit — same intent snapshot, same status, same stored event rows, same compiler-side `AcceptedEvent`.

## Explicit non-claims

- SC-09 / SC-14 / SC-15 remain `DOCUMENTED_ONLY`. Passing these tests MUST NOT close them; Owner acceptance is still required.
- Coverage is single-process, local SQLite only: no cross-database atomicity, power-loss durability, multi-process linearizability, restore/anti-rollback, replica or production-conformance evidence.
- The D fence-projection path (`authoritative_fence`) and the change-log/idempotency replay under contention are not asserted in this file. They are covered elsewhere or remain open.
- No `src/` file changed, no dependency added, and no owned domain fact is re-derived by the repository.
