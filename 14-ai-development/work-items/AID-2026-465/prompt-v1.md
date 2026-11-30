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
      last_verified_date: null
      last_verification_note: "Records the coordination brief supplied for AID-2026-465; it is not a byte-for-byte export of the complete chat input."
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
    canonical_scope: "Recorded task input for AID-2026-465 append-only PR_BOUND claim binding"
    canonical_scope_id: "ai-development/aid-2026-465-prompt-snapshot"
    canonical_scope_keywords:
      - "prompt"
      - "aid-claim"
      - "pull-request-binding"
      - "append-only"
      - "pr-bound-event"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# Coordination brief — AID-2026-465

## Objective

Implement append-only pull-request binding for an existing immutable AID
claim whose original record has `claim.pull_request_number: null`.

Repository: `oahcom/AiMemoryBrainArchitecture`

Related issue: #1750

## Required implementation behavior

1. Preserve the existing
   `refs/heads/aid-claims/<AID>` ref and its claim record. Do not amend,
   replace, delete, or force-update either.
2. Add a bind CLI at
   `scripts/ci/bind_claim_to_pull_request.py`.
3. The CLI accepts `--work-item-id`, `--pull-request`, `--reason`,
   `--repository`, `--api-url`, `--token-env`, and `--json`.
4. Before publishing anything, read the A claim ref and record, and verify
   that the record's `work_item_id` exactly matches the requested ID.
5. Publish a separate create-only event ref:
   `refs/heads/aid-claim-events/<AID>/<event_id>`.
6. Store its YAML event at:
   `scripts/ci/aid-claims/events/<AID>/<event_id>.yaml`.
7. Generate event IDs as a UTC basic timestamp, a hyphen, and twelve
   hexadecimal nonce characters. Restrict the ref path segment to ASCII
   letters, digits, and hyphens.
8. Bind only through a `PR_BOUND` event matching the work-item ID, PR
   number, and exact immutable claim ref object SHA.
9. Both `check_work_item_uniqueness.py` and `check_work_item_claims.py`
   enumerate event refs from origin using `git ls-remote`, fetch them,
   and validate event records.
10. Event records must be checked even when their event type does not
    provide PR binding. A non-`PR_BOUND` event cannot bind a PR.
    Malformed, unreadable, unknown, stale, mismatched, or ambiguous
    evidence cannot authorize a claim.
11. Keep claim occupancy permanent. Preserve the empty
    `RELEASED_STATUSES` and existing checker exit-code contracts.
12. Do not weaken CI gates, baselines, workflows, or required contexts.

## Work-item records

Create a repository-schema-conforming manifest with the required fields,
including `scope`, `evidence`, `documentation`, `session_evidence`,
`implementation`, prompt pins, approval scope, supersession, archival,
canonical scope keywords, acceptance, review, and carrier metadata.

Use Markdown `evidence.md` and `session-evidence.md` records with the
repository's `document_metadata` front matter shape.

The session evidence reference must point to the Markdown file
`14-ai-development/work-items/AID-2026-465/session-evidence.md`.

The evidence record must include substantive sections titled:

- Session role
- Actual AI input
- AI-visible output

The prompt snapshot must not contain session IDs or digest values.

## B-ledger projection

The uniqueness checker requires both the A claim ref and the corresponding
row in the `work-item-claims` ledger before claim authorization is reached.

Append the AID-2026-465 projection row to
`14-ai-development/work-items/registry/work-item-claims.yaml` on
`refs/heads/work-item-claims`.

The row must point to the existing A claim ref and its exact object SHA.
Publish the ledger update by ordinary fast-forward only. Do not rewrite
ledger history or modify the A claim ref.

The PR-bound event is not a substitute for the B-ledger row.

## Regression coverage

Add offline temporary-Git tests for event enumeration, fetching, validation,
exact PR and claim SHA matching, wrong-PR rejection, wrong-SHA rejection,
malformed evidence rejection, and ambiguous duplicate binding rejection.

Correct the bind CLI fake API so it supplies the repository identity used
in the event. Initialize the temporary Git fixture's working directory
before running Git commands.

## PR evidence requirements

The PR body must include:

- `Work Item ID: AID-2026-465`
- `Related issue(s): #1750`
- `AI-assisted work: YES`
- A Session Evidence reference naming
  `14-ai-development/work-items/AID-2026-465/session-evidence.md`
- A per-Issue mapping row:
  `#1750 | LEGACY_UNDECLARED | N/A`

## Verification and reporting

Run both corrected regression test files and the existing uniqueness suite.
Run both claim checkers with the B-ledger row and PR_BOUND event present.
Run the repository manifest, document-management, prompt-trace, and
Session Evidence gates, followed by all required CI contexts.

Report only measured results. Do not claim tests, ledger publication,
CI, independent review, acceptance, or merge before the corresponding
evidence exists.
