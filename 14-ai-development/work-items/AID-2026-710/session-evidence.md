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
      last_verification_note: "Test names and local measurements are coordinator-reported; prompt provenance is not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-710 Session Evidence

## Session role / use case

IMPLEMENTER - produce reproducible evidence for SC-04 and SC-05. ChatGPT session
`6b0eaad6-d59c-83ec-961a-7d64c06a5505` (acct3) emitted the Rust file verbatim; the coordinator applied it, ran it
locally and collected these measurements.

## Actual AI input

Task snapshot: `14-ai-development/work-items/AID-2026-710/prompt-v1.md`. The session received the
contract clauses for SC-04 and SC-05, the `MemoryStorage` signatures, the `versions`/`commit_log`
schema, the existing crash-child pattern from
`crates/memory-event-store-sqlite/tests/resilience.rs`, and the rule that `brain-cli` has no
`rusqlite` dependency.

## AI-visible output

crates/brain-cli/tests/sc_durability_commit_recovery.rs:

- `sc_04_commit_receipt_never_precedes_durable_flush` - a child commits and aborts without dropping its connection; the parent reads the version, the current pointer and one commit_log record, while an initialization-only child leaves nothing observable.
- `sc_05_restart_recovery_replays_contiguous_committed_prefix` - five chained commits abort; the parent replays 1..=5 with no gap, continues from a cursor and commits a sixth version.

Local: `cargo test -p brain-cli --test sc_durability_commit_recovery` -> 2 passed, 0 failed, exit 0 (isolated target directory).
Local: `cargo test --workspace --no-fail-fast` -> 70 targets, 862 passed, 0 failed, exit 0.
No checkpoint PASS is claimed; SC-04 and SC-05 stay `EVIDENCE_REQUIRED` pending owner acceptance.
