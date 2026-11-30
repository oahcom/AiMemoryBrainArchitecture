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

## Remaining verification

The following implementation and verification work is complete:

- Both corrected test files were run locally:
  - `test_bind_claim_to_pull_request`: 6 tests OK.
  - `test_work_item_uniqueness_pr_bound`: 6 tests OK.
  - `test_work_item_uniqueness`: 28 tests OK.
- The B-ledger row for AID-2026-465 is present on the remote
  `refs/heads/work-item-claims` ref. Its second append-only fast-forward sets
  `pull_request: 1844` and updates `updated_at`; it does not change the
  allocation identity, status, reservation, or evidence.
- Both claim checkers passed with the real remote ledger and the PR-bound event
  available.
- Operator-run local gates passed on final branch head `4face6f74`, with base
  `main` at `2b308d158`:
  - `check_work_item_uniqueness.py` with the base, head, remote ledger ref,
    remote, PR number, and repository arguments: exit 0.
  - `check_work_item_claims.py`: exit 0.
  - `check_work_item_manifest_schema.py`: exit 0; zero new regressions.
  - `check_work_item_documentation_links.py`: exit 0; zero violations.
  - `check_document_management.py --require-changed`: exit 0.
  - `check_manifest_base_pointers.py`: exit 0.
  - `check_session_identity.py --preflight`: exit 0.
  - Prompt-trace, line-ending, test-reachability, and the other previously
    reported local gates: exit 0.

The test and gate results above are operator-run local results for the stated
head. The presence of the B-ledger row on the remote ledger ref, and the
published claim/event refs described above, are remote-ref facts; they are not
CI results.

Still pending:

- All required CI contexts completing successfully against the exact PR head
  `4face6f74`.
- Independent review.
- The applicable acceptance decision.

Do not treat the local gate results or remote-ref facts as substitutes for
required CI, independent review, or acceptance.

## Conclusion

The AID-2026-465 PR-binding implementation and its recorded evidence have been
updated to reflect the corrected event contract, authenticated actor derivation,
the authorized one-time repair of the existing PR-bound event ref, and the
B-ledger projection's PR association.

The current branch head is `4face6f74`. Operator-run local verification on that
head, using `main` at `2b308d158` as the base, passed the reported claim,
manifest, documentation-link, document-management, base-pointer, prompt-trace,
line-ending, test-reachability, and session-identity gates. The corrected test
suites also passed. The B-ledger row and the repaired event ref are present on
their respective remote refs.

This establishes the reported local verification and remote-ref state; it does
not establish CI completion or acceptance. Required CI contexts on the exact
head `4face6f74`, independent review, and the applicable acceptance decision
remain pending. The change must not be treated as accepted or ready to merge
until those outstanding requirements are satisfied.
