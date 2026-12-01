---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval: { decision_status: Draft }
    evidence_verification: { verification_status: Unverified, last_verification_note: "Executor-reported local Rust results; exact-Head CI, independent review and Owner acceptance were not established." }
  authority: { canonical_status: Non-Canonical, normative_status: Informative, canonical_conflict_status: None }
  steward: "Architecture Governance"
---

# AID-2026-715 Session Evidence

IMPLEMENTER — reproducible evidence for SC-07, SC-08 and SC-11
(`10-storage-consistency/storage-physical-consistency-contract.md` §8). Branch
`test/sc-07-08-11-reproducible-evidence`, base
`d448fd6f657c70e6748870745848e81989e65983`.

- `conv_id`: `6b0eacc9-ea10-83ec-9807-2d48af91604c`, account `acct5`, ChatGPT conversation.
- Executed prompt record: `AID-2026-715/prompt-v1.md` (condensed; provenance NOT_VERIFIED).

The conversation produced `crates/brain-cli/tests/sc_receipt_and_fence_authority.rs`; the
executor applied it mechanically (import correction, payload-path correction, two size
reductions, same conversation) and ran the build and tests.

## Reproducible facts produced
1. SC-07 — the E acceptance receipt carries exactly five binding fields
   (`event_id`, `receipt_id`, `accepted_at`, `payload_digest`, `processing_state`),
   state `Pending`, and no `Committed`/`owner` token; `InvalidEnvelope` and
   `PayloadIntegrityMismatch` rejections leave zero intents and zero stored
   events; unknown `event:999` gives `status == None` and
   `replay == NotFoundOrNotVisible`.
2. SC-08 — three identical (actor, idempotency key, digest) acceptances return
   field-identical receipts with one intent and one stored event; a changed
   digest yields `IdempotencyConflict` with still one intent, one stored event
   and the original receipt unchanged.
3. SC-11 — `apply_authoritative_forget_fence` records D's
   `d_fence_generation = 7` / `i_permission_epoch = 2`; a changed
   `d_commit_cursor` conflicts; an identical replay is idempotent; a lower
   generation on a new target is rejected (`StaleVersion`). The same test
   reproduces the deviation: `forget_memory` returns local sequence `1`
   irrespective of D's values.

## Explicit non-claims
- The three rows remain `DOCUMENTED_ONLY`; nothing here closes §9 or asserts PASS.
- No public accessor exposes a stored projection row, so SC-11 cursor equality is
  shown through the conflict predicate, not by reading the cursor back.
- `ProcessingState` has no `Committed` variant; COMMITTED/ABORTED/UNKNOWN are
  receipt-present / rejection-without-receipt / absent-receipt.
- The local sequence deviation is reproduced, not remediated; `src/` is untouched.
- Local results only: no GitHub Actions run, no independent exact-Head review, no Owner acceptance.
