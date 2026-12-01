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
        - "14-ai-development/work-items/AID-2026-571/manifest.yaml"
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
    canonical_scope: "AI session evidence for AID-2026-571 PR_BOUND claim binding"
    canonical_scope_id: "ai-development/aid-2026-571-session-evidence"
    canonical_scope_keywords:
      - "AID-claim"
      - "PR_BOUND"
      - "claim-rebind"
      - "session-evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-571 Session Evidence

## Session role / use case

The implementing AI session wrote the checker change, the workflow token wiring
and the offline tests for AID-2026-571. The user is the repository operator: the
operator supplied the task book, publishes the claim ref and its ledger
projection, runs the gates, and reports the measurements.

The session does not claim access to the operator's machine beyond the worktree it
was given, and it does not claim that any CI context passed.

## Actual AI input

The implementing session received the operator-supplied CLAIM-REBIND task
book. Its required behaviour was to make the work-item claim checker consume
append-only PR_BOUND events while preserving the create-only claim record and
durable occupancy rules.

The task required:

- Zero valid PR_BOUND events to leave the record binding in force.
- Exactly one valid event matching the current claim ref object SHA to replace
  the effective binding.
- Two or more valid events to fail closed without falling back to the record.
- A transfer to be authorised only from a verified closed-unmerged predecessor.
- Binding changes to remain append-only and auditable.
- No relaxation of binding rules, branch-protection changes, or PUT /merge.

The current prompt snapshot is stored at
`14-ai-development/work-items/AID-2026-571/prompt-v1.md`.
Its current SHA-256 and byte count are recorded in the manifest. The original
prompt snapshot identity is historical evidence and is not asserted to be the
identity of the renumbered file.

The original prompt provenance remains NOT_VERIFIED.

## AI-visible output

The AI-assisted work produced the following observable validation results:

1. Before the claim rebinding, the claim validator rejected AID-2026-568 for PR #1951 because its claim was bound to PR #1953. The validator exited with status 1:

   `CLAIM_INVALID AID-2026-568 ... claim is bound to pull request 1953, this change is 1951`

2. After rebinding the work item to AID-2026-571, the PR #1951 CI check `Work item ID claim` completed successfully. The local claim validation also passed:

   `PASS (claim_refs=156 checked=1 violations=0)`

3. Independent positive and negative validation was performed using a temporary repository and the `_PR_STATES` test seam, without network access:
   - Positive case: when the A authority claim event exists, validation passed with zero violations and exit status 0.
   - Negative case: when the B projection has no corresponding event, validation rejected the claim with exit status 1, reporting that the claim was bound to pull request 1818 while the change was pull request 1951.

4. The offline claim validator test suite completed successfully:

   `Ran 70 tests ... OK`

These results establish the observed claim-binding behavior and the successful targeted validations. They do not establish that all CI checks are green, that an independent review has been completed, or that Owner acceptance has been granted.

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
