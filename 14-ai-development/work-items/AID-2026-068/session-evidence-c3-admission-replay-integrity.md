---
document_metadata:
  domain: ai-development
  steward: "Architecture Governance"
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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-01"
      last_verification_note: "Command results are local measurements only; they do not constitute CI success, independent review, or Owner approval."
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
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session Evidence — Admission Replay Integrity

## Session role

Implementer session in the `c3` lane: it produced the admission replay-integrity
patch, its integration tests, the AID-2026-068 scope extension, and this carrier.

## Identity

- Work item: `AID-2026-068`
- Base: `d448fd6f6`
- Code commit: `81bf530121752e0267f798d011bf6babafee816b`
- Branch: `c3/p1-admission-replay-integrity`
- ChatGPT conversation: `6b0eae00-bbf0-83ec-8aac-931d830bebfa`

implementing_ai_session: 6b0eae00-bbf0-83ec-8aac-931d830bebfa
- Provenance: `NOT_VERIFIED`

## Actual AI input

The executed prompt that produced this document's source reply is committed at
`14-ai-development/work-items/AID-2026-068/prompt-c3-admission-replay-integrity.txt`
(1439 bytes). It asks for this carrier to be compressed to 150 lines so the pull
request stays inside the 400-line budget. The earlier turns of the same
conversation are not committed, so `executed_prompt_provenance` stays
`NOT_VERIFIED`: the committed bytes are the prompt this document quotes, not an
attested copy of everything the session saw.

## AI-visible output

NOT_AVAILABLE
The session reply was captured to a local reply file outside the repository.
This document is the committed excerpt of that reply, not its full bytes.

## Change boundary

`admission.rs` replay integrity changes and new `admission_request_integrity.rs` tests; D1/D2/D3 only. D4 is excluded.

## Test cases

| Test | Property |
|---|---|
| `same_key_with_different_payload_is_rejected` | Same idempotency key with a different payload is rejected. |
| `same_key_with_same_payload_is_idempotent` | Same key and payload are idempotent. |
| `identical_request_produces_identical_digest` | Identical requests produce identical digests. |
| `empty_digest_is_rejected` | Empty caller digest is rejected. |
| `oversized_request_is_rejected` | Oversized request body is rejected. |
| `oversized_caller_digest_is_rejected` | Oversized caller digest is rejected. |

## Local verification evidence

Windows PowerShell, local runs; not CI:

| Command | Observed result |
|---|---:|
| `cargo test -p memory-compiler` — `src/lib.rs` | `120 passed; 0 failed` |
| `cargo test -p memory-compiler` — `admission_request_integrity.rs` | `6 passed; 0 failed` |
| `authorization_authority.rs` | `5 passed` |
| `event_store_digest_compat.rs` | `1 passed` |
| `evidence.rs` | `24 passed` |
| `feature_matrix.rs` | `4 passed` |
| `cargo test -p memory-domain` — test binaries | `93 passed`; `22 passed`; `3 passed` |

- `cargo test -p brain-cli`: 12 test binaries green.
- `cargo clippy -p memory-compiler --all-targets -- -D warnings`: no warnings.
- `cargo fmt -p memory-compiler -- --check`: no differences.

## Falsification

Revert `admission.rs` to base: `3 passed; 3 failed` → apply patch: `6 passed`.

## Deferred D4

`publication_receipts.request_json`, v1→v2 migration, and opening an old database are split into a second PR under the same AID. This PR does not contain or claim D4.

## Governance boundary

This evidence does not claim Owner approval, independent review, CI success, merge, or completion of acceptance criteria C1–C7.
