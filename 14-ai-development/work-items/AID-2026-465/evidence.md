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
        - "14-ai-development/work-items/AID-2026-465/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Records the authorized implementation scope and operator-reported partial verification. Corrected fixtures and records are proposed here; their subsequent execution and repository gates are not asserted."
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
    canonical_scope: "Implementation and verification evidence for append-only PR binding of immutable AID claim refs"
    canonical_scope_id: "ai-development/aid-2026-465-evidence"
    canonical_scope_keywords:
      - "AID-claim"
      - "immutable-claim-ref"
      - "PR_BOUND"
      - "append-only-event"
      - "work-item-claims-ledger"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-465 evidence

**Attribution:** user-authorized operator (delegated by account owner)  
**Date:** 2026-11-30  
**Repository:** `oahcom/AiMemoryBrainArchitecture`  
**Base commit:** `393fccece2c4fb757464d3a256cbc7bde00fb825`  
**Related issue:** #1750  
**Work item:** AID-2026-465

## Purpose

Record the implementation and verification state for binding an existing,
immutable AID claim ref to a pull request when the claim record's
`claim.pull_request_number` is null.

The claim ref object SHA supplied for this work item is:

`d31001493bc5064e2cdc2641d95e30cf0f19ab49`

The A claim ref remains:

`refs/heads/aid-claims/AID-2026-465`

The separate B-ledger projection is required at:

`refs/heads/work-item-claims`

The append-only event mechanism does not create or replace that ledger row.

## Change scope

The implementation scope comprises:

- `scripts/ci/bind_claim_to_pull_request.py`
- `scripts/ci/check_work_item_uniqueness.py`
- `scripts/ci/check_work_item_claims.py`
- `scripts/ci/test_bind_claim_to_pull_request.py`
- `scripts/ci/test_work_item_uniqueness_pr_bound.py`
- The AID-2026-465 manifest, evidence, session evidence, prompt snapshot,
  and work-item index entry.
- The AID-2026-465 row in the B-ledger file on
  `refs/heads/work-item-claims`.

The immutable A claim ref and its record are not to be rewritten.

## Session role

The AI assistant authors the implementation artifacts, regression-test
fixtures, work-item records, and exact ledger projection row. The repository
operator applies the emitted content, runs the local checks, publishes the
append-only ledger update, and reports measured outcomes.

The AI assistant does not claim to have directly modified the operator's
working tree, pushed refs, opened or merged a pull request, or executed the
operator's local commands.

## Actual AI input

The task supplied the repository identity, the existing A claim ref object
SHA, the two test failure traces, the manifest's required top-level schema
keys, the Session Evidence filename and document-management requirements,
and the B-ledger projection shape.

The requested correction was limited to:

1. Supplying the missing `repository` attribute in the bind-tool fake API.
2. Initializing the temporary Git fixture's working directory before
   invoking Git.
3. Replacing the invalid manifest structure with the repository's
   work-item manifest structure.
4. Replacing YAML evidence/session-evidence records with Markdown records
   carrying the required document metadata front matter.
5. Including the required Session Evidence headings and substantive content.
6. Providing the B-ledger projection row and an append-only publication
   procedure.
7. Providing the mandatory PR-body Session Evidence declarations and
   historical-Issue mapping.

## AI-visible output

The AI-authored output consists of:

- A corrected complete `test_bind_claim_to_pull_request.py`.
- A corrected complete `test_work_item_uniqueness_pr_bound.py`.
- A schema-shaped `manifest.yaml` with the required top-level fields and
  prompt/session pin placeholders.
- Markdown `evidence.md` and `session-evidence.md` records with document
  metadata front matter.
- A normalized `prompt-v1.md` coordination brief.
- An INDEX row.
- A B-ledger row for the exact supplied A claim ref SHA.
- A PR body containing the required Session Evidence labels and the
  `#1750 | LEGACY_UNDECLARED | N/A` mapping.

The output does not assert that the corrected tests have already passed,
that the ledger row has been published, or that the PR has passed CI.

## Verification state

The initial implementation was tested before the event-contract corrections.
Those tests exposed fixture and validation defects: the PR-bound event fixtures
did not consistently satisfy the authoritative event schema, and the
implementation's event validation was stricter than the schema contract in
some respects while failing to enforce the required authenticated actor.
Those were genuine pre-correction findings and are retained here as historical
verification results, not as the status of the corrected implementation.

The corrections aligned event validation with the schema, scoped event
validation problems to the relevant AID, and required the event actor. The bind
tool now derives the actor from the authenticated GitHub identity endpoint
rather than accepting caller-supplied actor text. The PR-bound fixtures were
updated to include the actor, and regression coverage was added for a missing
actor and authenticated-actor failure.

The corrected tests were subsequently run on final branch head
`4face6f74`:

- `test_bind_claim_to_pull_request`: 6 tests OK, including the
  authenticated-actor failure case.
- `test_work_item_uniqueness_pr_bound`: 6 tests OK, including the
  missing-actor case.

The broader `test_work_item_uniqueness` suite also passed on that head:
28 tests OK.

These are operator-run local test results measured on the branch immediately
before the subsequent evidence-only commit, not CI results. No code, test,
manifest-pin, or workflow files changed in that evidence-only commit. Required
CI contexts against the current PR head remain pending.

## B-ledger projection

The AID-2026-465 B-ledger projection was published to the remote
`refs/heads/work-item-claims` ref by append-only fast-forward. It was
subsequently fast-forwarded a second time because the authoritative uniqueness
check requires the ledger row's `pull_request` value to match the PR when
recognizing the current PR's own claim. The second update set
`pull_request: 1844` and advanced `updated_at`; it did not change the
allocation identity, status, reservation, or evidence.

The second update is recorded as:

- Commit: `8b84a0e4b7175e399e5f0f9a03dbd0d623d780fb`
- Parent: `544be7b7a74e34662004ee8eebec807dda416e4e`
- Claim ref SHA: `d31001493bc5064e2cdc2641d95e30cf0f19ab49`
- Pull request: `1844`

The second fast-forward is a projection update to the existing allocation, not
a new allocation. The row is present on the remote ledger ref. The separate
one-time repair of the AID-2026-465 PR-bound event ref is documented in the
following subsection.

### One-time repair of the AID-2026-465 PR-bound event ref

A one-time repair was authorized for the existing event ref
`refs/heads/aid-claim-events/AID-2026-465/20261130T160429Z-7a805ac27601`.

The original event omitted `actor`, a field required by the event contract in
`scripts/ci/aid-claims/schema.yaml`. The event ref had been created minutes
earlier by the same operator, was not referenced by an accepted record, and
predated the binding decision. Under that narrowly scoped pre-acceptance
exception, the existing event ref was repaired in place rather than creating a
second `PR_BOUND` event that could make the binding ambiguous.

The repair preserved the event ID, ref name, work-item ID, pull request number,
claim ref SHA, and `created_at`. The only event-record change was the addition
of the authenticated actor field, `actor: oahcom`.

The event ref's previous commit was
`7a3b1283fc896bf5f9cca691ca49df3d329be712`. Its repaired commit is
`0b36749911b14415bb56d5f715b74bc91e44b56a`.

This is a specific, one-time exception for this pre-acceptance actor omission.
It does not establish a general event-ref overwrite or repair facility.
Ordinary event publication remains create-only: subsequent events must be
published under new event IDs and refs, and existing event refs are not
rewritten.

The AID-2026-465 B-ledger projection was subsequently fast-forwarded a second
time so its `pull_request` field names the owning pull request, `1844`, as
required by the authoritative uniqueness check's own-claim exemption. The
update changed only `pull_request: 1844` and `updated_at`; the claim status,
reservation, evidence, and allocation identity were unchanged. The ledger
update was published as commit
`8b84a0e4b7175e399e5f0f9a03dbd0d623d780fb`, whose parent was
`544be7b7a74e34662004ee8eebec807dda416e4e`. This was a projection update to
identify the owning PR, not a new allocation or claim.

## CI verification and final INDEX correction

CI was run on the current branch head
`183db4eca1ccca28d4aec0d932ee73ec2fb942dd`. The result was 27 successful
check runs out of 28. All 20 check contexts declared in
`PR-GOVERNANCE-001` §7 succeeded.

The sole failed run was `Owner governance traceability (advisory)`. This is
not a declared required check context and does not run on `main`. Its six
findings concern three report files and three AID-2026-490 work-item files
that came from `main`; no AID-2026-465 file appears in the findings. The
operator reproduced the same six-path failure locally. It is recorded as an
inherited advisory finding from `main`, not as a required-context failure or
a regression introduced by this change.

The current head also includes the final AID-2026-465 INDEX correction. After
`main` added the required `python3 scripts/check_traceability.py --index-only`
step to `repository-hygiene.yml`, that check detected two INDEX rows for
AID-2026-465. The stale row with the pre-front-matter prompt digest
`21ca938…` was deleted; the corrected row with digest `209d642…` was retained.
The resulting documentation-only commit removes the duplicate INDEX entry.

The CI result is for the exact current head
`183db4eca1ccca28d4aec0d932ee73ec2fb942dd`. The declared required CI contexts
have passed. Independent review and the applicable acceptance decision remain
separate pending governance requirements.

## Remaining verification

The implementation, evidence updates, and reported verification are complete.
The declared required CI contexts have succeeded on the exact current branch
head `183db4eca1ccca28d4aec0d932ee73ec2fb942dd`: all 20 contexts declared in
`PR-GOVERNANCE-001` §7 passed.

One advisory check run, `Owner governance traceability`, failed on six files
inherited from `main`. It is not a declared required context, does not run on
`main`, and reports no AID-2026-465 files. This inherited advisory finding is
documented separately and does not change the required-context result.

Still pending:

- Independent review.
- The applicable acceptance decision.

The successful CI result does not substitute for independent review or the
acceptance decision.

## Conclusion

The AID-2026-465 PR-binding implementation, its evidence, and the associated
B-ledger and INDEX records are updated. The PR-bound event ref received the
authorized one-time actor repair, and the B-ledger projection is present on
the remote ledger ref with `pull_request: 1844`. The duplicate AID-2026-465
INDEX row was removed while retaining the corrected row and prompt digest.

The current branch head is
`183db4eca1ccca28d4aec0d932ee73ec2fb942dd`. CI on that exact head reported
27 successful check runs out of 28. All 20 check contexts declared in
`PR-GOVERNANCE-001` §7 succeeded. The sole failure was the advisory
`Owner governance traceability` check, whose six findings are confined to
files inherited from `main`; it is not a required context and contains no
AID-2026-465 finding.

The required CI verification is complete. Independent review and the
applicable acceptance decision remain outstanding. Those governance steps,
rather than further implementation or evidence commits, are the remaining
requirements.
