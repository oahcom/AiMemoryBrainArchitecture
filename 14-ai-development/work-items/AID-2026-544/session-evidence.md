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
        - "14-ai-development/work-items/AID-2026-544/manifest.yaml"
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
    canonical_scope: "AI session evidence for AID-2026-544 PR_BOUND issue and branch checks"
    canonical_scope_id: "ai-development/aid-2026-544-session-evidence"
    canonical_scope_keywords:
      - "AID-claim"
      - "PR_BOUND"
      - "issue-association"
      - "source-branch"
      - "session-evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-544 Session Evidence

## Session role / use case

The implementing AI session wrote the code, tests, schema, and protocol text for
AID-2026-544. The user is the repository operator: the operator supplies the task
book, creates the work-item Issue, publishes the claim ref and its ledger
projection, runs the gates, and reports the measurements.

The session does not claim access to the operator's machine beyond the worktree it
was given, and it does not claim that any CI context passed.

## Actual AI input

The session received the task book reproduced verbatim at
`14-ai-development/work-items/AID-2026-544/prompt-v1.md` (3605 bytes,
SHA-256 `d15bbf6322d50cb0481afa2b93cfea12712de93777f3e8dfb5476737f445e2aa`).

Its operative constraints were:

- `#1844` is already merged and is the canonical claim-to-PR binding mechanism:
  append-only `PR_BOUND` events that bind the claim ref object SHA, where exactly
  one matching event authorizes and several matching events are ambiguous.
- Two additions are required, as separate work: an issue association that the
  writer must verify against the target pull request, and a branch-consistency
  negative check where a mismatch refuses binding and equality never authorizes.
- `issue_number` must not become unconditionally required, because that could
  invalidate the `PR_BOUND` events already published on main. The existing events
  had to be inventoried first, and the rule had to be backward compatible.
- Tests must cover same branch with the wrong issue, correct issue with the wrong
  branch, an issue that is not linked to the pull request, and a regression for
  the existing events.
- Do not reopen `#1859`; do not rewrite any existing A claim; do not hand-edit the
  B ledger.

The operator also supplied the observed state of the live event refs. The session
then inventoried `refs/heads/aid-claim-events/*` itself: twelve `PR_BOUND` events,
all `schema_version: 1`, none carrying `issue_number` or `source_branch`
(`AID-2026-448 → #1795`, `AID-2026-465 → #1844`, `AID-2026-466 → #1881`,
`AID-2026-477 → #1895`, `AID-2026-478 → #1896`, `AID-2026-488 → #1907`,
`AID-2026-489 → #1902`, `AID-2026-493 → #1908`, `AID-2026-494 → #1912`,
`AID-2026-522 → #1864`, `AID-2026-540 → #1882`, `AID-2026-546 → #1893`).

One of them decides the compatibility rule: `AID-2026-466`'s claim records
`issue_number: 1701`, while the v1 event binding it records no issue at all.
Applying "a claim that records an issue must be matched by an event that records
it" to v1 events would have retroactively revoked a binding that already decided
the merge of #1881. The rule was therefore scoped to v2 events, where the field
is mandatory by contract.

## AI-visible output

The session produced:

- `scripts/ci/bind_claim_to_pull_request.py`: a GraphQL binding-facts read
  (`headRefName`, `closingIssuesReferences`, issue existence) and the two negative
  checks, executed before any blob, tree, commit or ref is written; the published
  event is `schema_version: 2` and always records `issue_number` and
  `source_branch`.
- `scripts/ci/check_work_item_uniqueness.py`: version-aware event validation (v2
  requires both new fields; v1 stays valid) and
  `event_matches_claim_identity`, applied inside `event_binds_claim` so the
  authorization path inherits the same checks. Both identity comparisons are
  scoped to v2 events: a v1 event asserts neither field, so it is never compared
  against the claim.
- `scripts/ci/aid-claims/schema.yaml`: the v2 `PR_BOUND` contract, the two rules,
  the twelve-event compatibility inventory, and the compatibility rationale.
- `scripts/ci/claim_work_item.py` is **not** part of this change: main already
  carries the `--issue` passthrough, so the merge took main's version.
- Tests: `test_bind_claim_to_pull_request.py` and
  `test_work_item_uniqueness_pr_bound.py` (36 tests together), including v1
  regressions that reproduce `AID-2026-448`, `AID-2026-465` and `AID-2026-466`
  from the live event records, and the malformed-v2 cases.
- Protocol text in `WORK-ITEM-ID-CLAIM-CONSISTENCY-PROTOCOL-v1.md` and its English
  mirror: R4.1 and R4.1.1, with the real inventory and the `AID-2026-466` case
  that forces the version-scoped rule.

## Claim and pull request

The operator created Issue #1888, Draft PR #1892 and the A claim
`refs/heads/aid-claims/AID-2026-544` through the controlled writer
(`claim_work_item.py --id AID-2026-544 --pull-request 1892 --issue 1888`). The
claim records `issue_number: 1888`, `pull_request_number: 1892` and
`source_branch: feat/aid-2026-544-pr-binding-issue-branch`; the B projection row
was written by the same tool.

## Execution boundary

The measurements the session can stand behind are the ones it ran itself in its own
worktree: `python -m unittest test_bind_claim_to_pull_request`,
`python -m unittest test_work_item_uniqueness_pr_bound`, and
`python -m unittest test_work_item_uniqueness`. CI, independent review, and the
acceptance decision are outside what this record asserts.

The platform did not expose a session identifier in a form the session-identity
checker accepts (UUID v4/v8 or `conv_<32+ hex>`), so the manifest records
`implementing_ai_session: NOT_EXPOSED_BY_PLATFORM` with
`session_reference_status: NOT_RECORDED` rather than claiming a recorded identity
it cannot prove.
