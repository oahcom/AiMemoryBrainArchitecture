---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Reconstructed implementation-task snapshot. Original platform-transmitted prompt bytes and provenance are not independently verified. Implementation and test measurements are operator-reported."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-568 — Distinguish incomplete Session Evidence reads from confirmed missing evidence

## Task

Correct the Session Evidence validator in:

`oahcom/AiMemoryBrainArchitecture`

Work Item ID: `AID-2026-568`

Pull request: #1953

Implementation branch:

`fix/session-evidence-quota-incomplete`

Base branch:

`main`

Exact base commit:

`6d2090fbbc3f3887e4d14fb3d207c5f82781dc11`

Exact implementation head:

`ae05a262785f24149a67171972983e5954dc893f`

Related issues: NONE.

No tracking Issue exists for this defect. Do not invent an Issue association.

## Observed defect

Session Evidence is the largest single blocker among open pull requests:
12 of 15 open pull requests are red on the Session Evidence required
context.

The validator reads Issue timelines and pull-request records through
GitHub REST.

When the REST API budget is exhausted, GitHub responds with:

```text
HTTP 403
API rate limit exceeded for user ID 81014746
```

The single-pull-request execution path catches
`IncompleteValidationError` through its `ValidationError` base class.
Consequently, an inability to complete remote validation was rendered as:

```text
MISSING: <some concrete evidence item>
AI-SESSION-EVIDENCE: MISSING
```

with exit code 1.

This is an incorrect classification. The validator had not established
that the evidence was missing; it had failed to retrieve the information
needed to decide.

The false MISSING verdict caused authors to edit already-correct pull-request
bodies, consume more API quota, and leave the gate red. The 12 affected
pull requests and the GraphQL-degradation blocker associated with #1921 /
AID-2026-503 and #1860 compounded the quota contention.

## Required implementation

### 1. Correct verdict classification

In `scripts/governance/session_evidence/validate.py`, update `main()`:

- Catch `IncompleteValidationError` before its `ValidationError` base class.
- Print `INCOMPLETE: <diagnostic>` for incomplete validation.
- Write `AI-SESSION-EVIDENCE: INCOMPLETE`.
- Exit with code 2.
- Ensure generic unexpected exceptions also produce INCOMPLETE and exit 2.
- Reserve MISSING and exit 1 for confirmed evidence-content violations.

A quota rejection, failed remote read or unexpected exception must never
be represented as a concrete missing evidence item.

### 2. Correct quota classification and retry behavior

- Classify HTTP 403 as a quota rejection when its response body contains
  `rate limit`.
- Preserve HTTP 429 quota-rejection handling.
- Honor `Retry-After`.
- Preserve bounded exponential backoff.
- When retries are exhausted, produce a diagnostic containing both
  `rate limit` and `retryable`.
- Do not retry indefinitely or convert exhausted quota into PASS or MISSING.

### 3. GraphQL degradation for remote reads

Issue timeline reads:

- Keep REST as the primary transport.
- When REST cannot complete the read, degrade to GraphQL:
  `timelineItems(itemTypes:[CROSS_REFERENCED_EVENT])`.
- Implement complete pagination.
- Preserve the semantics of the existing REST resolution.
- Emit a diagnostic beginning with:
  `SESSION-EVIDENCE SOURCE: GraphQL`

Pull-request record reads:

- Keep REST as the primary transport.
- When REST cannot complete the read, degrade to a GraphQL
  `pullRequest` query.
- Emit a diagnostic beginning with:
  `SESSION-EVIDENCE SOURCE: GraphQL`

REST and GraphQL have separate quota budgets.

If both transports fail, return INCOMPLETE and preserve both failure causes
in the diagnostic.

### 4. Preserve the evidence contract

Do not relax, remove or redefine any existing evidence rule.

The following behavior must remain unchanged:

- Required evidence fields remain required.
- Referenced resources must remain resolvable.
- `issue_refs` must remain a subset of the pull-request body's declared
  Issue references.
- `NONE` must remain paired with `NO`.
- `LEGACY_UNDECLARED` must remain paired with `N/A`.
- A non-empty `post_reference_edit_at` continues to produce permanent
  INCOMPLETE.
- Genuine missing evidence remains MISSING.
- No incomplete remote read may be converted into PASS.

Do not change thresholds, effective dates, baselines, workflows,
required-context declarations, branch protection or rulesets.

## Required regression coverage

Add:

`tests/session_evidence/test_quota_degradation.py`

Cover at least:

1. GraphQL timeline resolution matches REST resolution.
2. REST HTTP 429 followed by GraphQL succeeds.
3. GraphQL timeline pagination.
4. Pull-request record REST-to-GraphQL degradation.
5. GraphQL failure produces INCOMPLETE.
6. Quota rejection produces INCOMPLETE and never MISSING.
7. A genuine content gap still produces MISSING.
8. An unexpected exception produces INCOMPLETE.
9. A real fixture world containing an undeclared Issue still produces
   MISSING.
10. HTTP 403 with a rate-limit response body is classified as quota
    rejection.
11. HTTP 403 without a rate-limit response body is not classified as
    quota rejection.

Add further assertions where needed to establish that the existing
evidence semantics remain intact.

## Mutation check

Verify that replacing the quota-rejection verdict with PASS (exit 0
without judging evidence) causes:

`test_quota_rejection_is_incomplete_and_never_missing`

to fail.

Restore the correct implementation and verify that the suite returns to
OK.

Record the mutation check in the regression test module docstring.

## Verification

Execute:

```text
python -m unittest discover -s tests/session_evidence -p "test_*.py"
```

Record the actual test count and result.

Do not claim exact-Head CI, independent review or Owner acceptance unless
they have actually occurred.

## Scope boundaries

The implementation is limited to:

- `scripts/governance/session_evidence/validate.py`
- `tests/session_evidence/test_quota_degradation.py`
- This Work Item's governance records and INDEX entry.

Do not modify other pull-request branches.

Do not change:

- Workflow files or workflow triggers.
- Required-context declarations.
- Branch-protection settings or rulesets.
- Thresholds or effective dates.
- Existing evidence requirements.
- Existing baseline values.
- Other pull requests' evidence or content.

## Provenance

This prompt is a reconstructed task snapshot. The original platform prompt
transmission was not exported. Record its status as
`RECONSTRUCTED_NOT_FROZEN` and provenance as `NOT_VERIFIED`.

The prompt is committed unchanged after authoring. Its SHA-256, byte count
and Git blob SHA are populated from the committed bytes by the operator.
