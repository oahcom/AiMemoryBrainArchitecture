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
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-568/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Records the task book the implementing session received and the artifacts it produced. It does not assert CI results, independent review, or Owner acceptance."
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
    canonical_scope: "AI session evidence for AID-2026-568 PR_BOUND claim binding"
    canonical_scope_id: "ai-development/aid-2026-565-session-evidence"
    canonical_scope_keywords:
      - "AID-claim"
      - "PR_BOUND"
      - "claim-rebind"
      - "session-evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-568 Session Evidence

## Session role / use case

The implementing AI session wrote the checker change, the workflow token wiring
and the offline tests for AID-2026-568. The user is the repository operator: the
operator supplied the task book, publishes the claim ref and its ledger
projection, runs the gates, and reports the measurements.

The session does not claim access to the operator's machine beyond the worktree it
was given, and it does not claim that any CI context passed.

## Actual AI input

The session received the task book reproduced verbatim at
`14-ai-development/work-items/AID-2026-568/prompt-v1.md` (1955 bytes,
SHA-256 `708131c9bf471983daa4d5a7f8abf03c642bc9ea70f9e508c5534f795903620f`).

Its operative constraints were:

- The claim record is create-only, so a binding that was written at claim time can
  never be rewritten. The append-only `PR_BOUND` event family is the only
  mechanism that may move a binding.
- Exactly one valid event replaces the record binding; zero leaves it in force;
  two or more fail closed and must never fall back to the record.
- `claim_ref_sha` must equal the current claim ref object SHA. An event from an
  older claim lifecycle is not evidence about this one.
- A transfer is authorised only from a verified closed-unmerged predecessor. An
  open predecessor would leave two pull requests holding one delivery; a merged
  one already delivered through that path.
- Do not widen any rule to make a gate green. Do not change branch protection. Do
  not call `PUT /merge`. Occupancy stays durable.

## Adjudication

The design questions were put to the ChatGPT adjudication session
`6b0e70bd-3bf8-83ec-a130-d04f5cba560c` before implementation. Its rulings, taken
as binding:

- One valid event outranks the record binding; neither "latest wins" nor the
  union of all bindings.
- OPEN and MERGED predecessors both forbid transfer; an unverifiable state
  refuses.
- A closed-unmerged predecessor keeps its old binding on record; the transfer is
  a new append-only fact, never a rewrite.
- `len(matching) == 1` stays; duplicates are an integrity error that must fail.
- The B ledger must project the A-side binding rather than hold an independent
  value. That is separate work and out of scope here.

## Observations recorded during implementation

- `refs/heads/aid-claim-events/*` holds 16 events, all `schema_version` 1 (one
  omits the field and is read as 1). `#1892` changed the writer to emit
  `schema_version` 2 with `issue_number` and `source_branch`, so the checker
  accepts both and imports the v2 identity predicate from
  `check_work_item_uniqueness` instead of restating it.
- `#1889` had already added `pr_state()` and the `_PR_STATES` test seam to this
  checker; the transfer rule reuses them rather than adding a second API layer.
- `#1889`'s in-base history branch reads a token that the workflow never exported.
  The workflow now maps `GITHUB_TOKEN`, which the transfer rule needs as well.
- `AID-2026-466` carries two `PR_BOUND` events, both pointing at `#1881`. Under
  the adjudicated rule that is a duplicate binding and it stays red. This change
  is not, and must not be read as, a way to turn that pull request green.

## What is not claimed

- No CI context result is claimed. The offline suite was run locally.
- No independent review and no Owner acceptance.
- No claim that the B-ledger projection tracks a transfer yet; that is explicitly
  out of scope.
