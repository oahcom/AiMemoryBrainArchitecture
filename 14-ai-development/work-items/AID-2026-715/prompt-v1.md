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
      last_verification_note: "Task snapshot records the authorized scope and coordinator-reported measurements. Original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-715 — executed prompt (condensed record)

**Condensed record, not the byte-exact transmitted prompt.** Full text is the
initial message of ChatGPT conversation `6b0eacc9-ea10-83ec-9807-2d48af91604c`
(account `acct5`); replies archived under
`D:\code\chatgpt-session-ops\scripts\accounts\acct5\replies\reply-6b0eacc9-*`.

Request: author exactly one Rust file,
`crates/brain-cli/tests/sc_receipt_and_fence_authority.rs`, with
`sc_07_receipt_distinguishes_committed_aborted_unknown`,
`sc_08_same_digest_replays_same_receipt_conflicting_digest_conflicts`,
`sc_11_storage_projection_carries_d_exact_cursor_without_local_sequence`; header
must state verbatim that the file produces reproducible evidence for
SC-07/SC-08/SC-11 only and does not establish PASS; test-only, no new dependency
(no `rusqlite`), deterministic, self-cleaning temp sqlite files incl. `-wal`/`-shm`;
assertions must reflect observable behaviour including the reproduced
Storage-local fence-sequence deviation. API surface supplied: `memory_event_store`,
`memory_event_store_sqlite` (`SqliteEventStore`, `PayloadEventStoreExt`,
`pending_compile_intents`), `memory_storage`, `memory_storage_sqlite`
(`apply_authoritative_forget_fence`, `canonical_authority_watermarks`). Same-conversation
follow-ups: import correction (E0603), payload-backed acceptance
(`accept_with_payload`, `PayloadIntegrityMismatch`), two size reductions.
