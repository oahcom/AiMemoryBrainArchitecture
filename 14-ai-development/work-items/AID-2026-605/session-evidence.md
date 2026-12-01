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
---

# Session role / use case

Builder implementation session for AID-2026-605: reproducible evidence for SC-01, SC-02 and SC-03 of
`10-storage-consistency/storage-physical-consistency-contract.md` section 8. Test-only work.

implementing_ai_session: 6b0eacd2-67f4-83ec-ab27-3aefcfc7ed19

## Actual AI input

Author `crates/brain-cli/tests/sc_atomicity_linearization.rs` with three tests reading only the public
`MemoryStorage` API, with a header stating verbatim that the file produces evidence and does not
establish PASS.

## AI-visible output

- `cargo test -p brain-cli --test sc_atomicity_linearization`: 3 passed, 0 failed, exit 0.
- `cargo test --no-fail-fast` workspace: 861 passed, 0 failed across 70 suites; exit 0 (isolated per-worktree target).
- Observed: the six write-set items become visible together only after `commit_version` or
  `publish_prepared` returns; a `PreparedHidden` row is durable (`publication_state` reports it) yet
  invisible to `read_version`, `read_current`, `list_changes` and `resolve_idempotency`, including
  after a child process aborts before commit; a commit that returned before the abort is fully
  visible after reopen.
- Limits: assertions sit on the public read boundary. No raw-SQLite fault-injection trigger is used
  because `brain-cli` has no `rusqlite` dev-dependency and the adapters expose no SQL seam. SC-01,
  SC-02 and SC-03 remain `DOCUMENTED_ONLY`; no PASS, Owner acceptance or review is claimed.
