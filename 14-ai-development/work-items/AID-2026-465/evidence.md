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

The operator reported these pre-correction measurements:

- `python -m unittest test_work_item_uniqueness`: 28 tests passed.
- `scripts/ci/bind_claim_to_pull_request.py` parsed and imported.
- The bind CLI tests had two errors because the fake API omitted
  `repository`.
- The PR-bound uniqueness tests had five errors because the Git fixture
  used `self.cwd` before assigning it.

The corrected test files above address those reported fixture defects.
Their post-correction test results are not yet available.

The operator also reported that the original four work-item records did
not conform to the repository's manifest, Session Evidence, and
document-management requirements. The replacements above use the
manifest key structure exemplified by AID-2026-434 and the Markdown
front matter structure used by the repository's work-item records.

## B-ledger projection

The AID-2026-465 projection row must be appended to
`14-ai-development/work-items/registry/work-item-claims.yaml` on
`refs/heads/work-item-claims`.

The row's reservation reference and object SHA must identify the
pre-existing A claim ref. Publication must be a normal fast-forward push.
No force push, claim-ref update, or ledger-history rewrite is authorized.

The row has not been represented as published by this evidence record.

## Remaining verification

The following remain pending:

- Run both corrected test files.
- Confirm the B-ledger row is present on the remote ledger ref.
- Run both claim checkers with the ledger row and PR-bound event available.
- Run the manifest, document-management, prompt-trace, and Session Evidence
  gates.
- Run all required CI contexts against the final exact PR head.
- Obtain independent review and the applicable acceptance decision.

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

## Conclusion

This record documents the authored correction and the operator-reported
pre-correction test results. It does not represent pending verification,
ledger publication, CI, review, acceptance, or merge as complete.
