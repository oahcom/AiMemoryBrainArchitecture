---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: work-record

  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-385/session-evidence-c4-append-only.md"
      revocation: null

    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "This file records what the implementing session ran locally on the code commit named below. Session provenance, exact-Head CI, independent review and Owner acceptance are not independently verified."

    usage_status: Active
    modification_status: Unchanged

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
    canonical_scope_keywords:
      - "AID-2026-385"
      - "append-only"
      - "event-store"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session role / use case

IMPLEMENTATION_SESSION for the append-only enforcement change in `crates/memory-event-store-sqlite`.

implementing_ai_session: 6b0ea2a4-f384-83ec-a10a-36498fce28f1

## Finding

`docs/en/04-memory-compiler/event-ingestion-engine.md:24` ("persist immutable source Event … as one recoverable unit"), `:68` ("recorded_at … is immutable"), `:74` (`event_record: ImmutableEvent`) and `docs/en/02-domain-model/typed-reference-and-scope-semantics.md:125` ("Event payload is immutable for a given digest/version … no in-place mutation") asserted immutability that the adapter did not enforce: `crates/memory-event-store-sqlite/src/lib.rs:136-164` created the tables with no constraint.

## Change

`BEFORE UPDATE` triggers on `accepted_events`, `event_payloads` and `compile_outbox` abort in-place updates. `DELETE` stays allowed because the governed forget path purges rows in `crates/memory-event-store-sqlite/src/forget_fence.rs:196-198`. Existing tamper tests drop the guard first to model a hostile writer.

## Executed verification

Tested code commit: `b673b8fdb`.

```
cargo test -p memory-event-store-sqlite
  unittests src/lib.rs                    33 passed; 0 failed
  tests/forget_fence.rs                    5 passed; 0 failed
  tests/forget_fence_real_schema.rs        2 passed; 0 failed
  tests/resilience.rs                      6 passed; 0 failed
cargo clippy -p memory-event-store-sqlite --tests -- -D warnings
  Finished `dev` profile [unoptimized + debuginfo] target(s)
```

Regression tests added: `accepted_event_and_payload_updates_are_rejected_without_changing_rows`, `rejected_accept_does_not_consume_sequence_and_cursor_is_exclusive`.

## Provenance limits

- The executed prompt is carried byte-for-byte as `14-ai-development/work-items/AID-2026-385/prompt-v2.md` behind its `document_metadata` block. The untrimmed prompt body digest `sha256=53aad820170db197c4f9db1220431a8395a748e60ebde91968874b7b0b0ea923` (21241 bytes) is the digest the send-side log recorded at delivery time, so the body text is the text that was sent, not a reconstruction. The shipped file digest `c5f54dc7da475594c3dc3c43fdece2e796d39a45e4eca68bcbcfaf1812c69d3d` (22795 bytes) covers the metadata block plus that body and is the value pinned in the manifest.
- The assistant reply is retained in the session archive (`reply-6b0ea2a4-183609.md`) outside this repository.
- Patch and test text were authored by the assistant; clippy's suggested rewrite to `Option::is_none_or` was applied mechanically in the sibling change.
