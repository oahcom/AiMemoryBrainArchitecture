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
      last_verification_note: "Implementation behavior and local test measurements are recorded from the executed task. The prompt snapshot is reconstructed; original platform-transmitted bytes, session identity and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-568 Session Evidence

## Session role / use case

IMPLEMENTATION SESSION — correct the Session Evidence validator's
classification of incomplete GitHub API reads and add REST-to-GraphQL
degradation for Issue timeline and pull-request record retrieval.

The task addresses a reproduced defect in which exhausted REST API quota
was incorrectly reported as a confirmed missing evidence item.

The implementation preserves the existing evidence contract. It does
not modify workflow configuration, thresholds, effective dates, baselines,
branch protection, rulesets or required-context declarations.

Related issues: NONE.

Pull request: #1953

Branch: `fix/session-evidence-quota-incomplete`

Base: `6d2090fbbc3f3887e4d14fb3d207c5f82781dc11`

Head: the exact pull-request head judged by the exact-Head CI run (pending)

## Actual AI input

The executed task snapshot is committed at:

`14-ai-development/work-items/AID-2026-568/prompt-v1.md`

Prompt byte count: `7207`

Prompt SHA-256: `278c50baf99c5e307adc17670d38a6e7125176de3ee12cc1c1cbbda00af7d0b5`

Git blob SHA: `e4224eda12d58729dea2a25dbbd1197d3227d748`

The prompt assigned the implementation session to:

1. Correct verdict mapping so `IncompleteValidationError` is handled
   before its `ValidationError` base class.
2. Ensure incomplete validation and unexpected exceptions produce
   `AI-SESSION-EVIDENCE: INCOMPLETE` with exit code 2.
3. Classify HTTP 403 responses containing `rate limit` as quota
   rejections, while preserving HTTP 429 handling, `Retry-After` and
   bounded exponential backoff.
4. Add paginated GraphQL fallback for Issue timeline reads.
5. Add GraphQL fallback for pull-request record reads.
6. Preserve both transport failure causes when neither transport can
   complete validation.
7. Add regression coverage for quota degradation and genuine missing
   evidence.
8. Mutation-check the quota-rejection verdict so an incorrect PASS
   implementation is detected.
9. Preserve every existing Session Evidence requirement and enforcement
   boundary.
10. Record actual verification without claiming unperformed CI,
    independent review or Owner acceptance.

The prompt was reconstructed from the implementation task. The original
platform-transmitted prompt bytes and session provenance were not exported
or independently verified.

## AI-visible output

The implementation produced the following changes:

- Updated `scripts/governance/session_evidence/validate.py`:
  - Added explicit handling of `IncompleteValidationError` before
    `ValidationError`.
  - Incomplete validation now prints `INCOMPLETE: <diagnostic>`,
    writes `AI-SESSION-EVIDENCE: INCOMPLETE` and exits 2.
  - Unexpected exceptions also produce INCOMPLETE and exit 2.
  - Confirmed content violations continue to produce MISSING.
- Updated HTTP quota classification:
  - HTTP 403 with a response body containing `rate limit` is classified
    as a quota rejection.
  - HTTP 429 quota handling remains supported.
  - `Retry-After` and bounded exponential backoff are preserved.
  - Exhausted diagnostics identify rate limiting and retryability.
- Added Issue timeline GraphQL degradation:
  - Uses `timelineItems(itemTypes:[CROSS_REFERENCED_EVENT])`.
  - Implements full pagination.
  - Preserves REST-equivalent evidence resolution.
  - Emits `SESSION-EVIDENCE SOURCE: GraphQL`.
- Added pull-request record GraphQL degradation:
  - Uses a GraphQL `pullRequest` query.
  - Emits `SESSION-EVIDENCE SOURCE: GraphQL`.
- Added dual-transport failure handling:
  - When REST and GraphQL both fail, validation is INCOMPLETE.
  - Both failure causes are included in the diagnostic.
- Added `tests/session_evidence/test_quota_degradation.py` with
  11 regression tests covering:
  - GraphQL timeline equivalence with REST.
  - REST 429 followed by successful GraphQL fallback.
  - GraphQL timeline pagination.
  - Pull-request record GraphQL fallback.
  - GraphQL failure classified as INCOMPLETE.
  - Quota rejection classified as INCOMPLETE and never MISSING.
  - Genuine content gaps remaining MISSING.
  - Unexpected exceptions classified as INCOMPLETE.
  - An undeclared Issue in a real fixture world remaining MISSING.
  - HTTP 403 with a rate-limit body classified as quota rejection.
  - HTTP 403 without a rate-limit body not classified as quota rejection.

### Verification

Executed:

```text
python -m unittest discover -s tests/session_evidence -p "test_*.py"
```

Result:

```text
Ran 267 tests, OK
```

The previous suite contained 256 tests. The new regression module
contributes 11 tests.

### Mutation result

The quota-rejection regression was mutation-checked.

Mapping quota rejection to PASS (returning exit code 0 without judging
evidence) causes:

`test_quota_rejection_is_incomplete_and_never_missing`

to fail.

Restoring the correct implementation returns the suite to OK.

The mutation check is recorded in the test module docstring.

### Execution boundary

No existing evidence rule was relaxed or redefined.

The following remain unchanged:

- Required evidence fields.
- Resolvable-reference requirements.
- `issue_refs` subset-of-body requirement.
- `NONE` with `NO`.
- `LEGACY_UNDECLARED` with `N/A`.
- Permanent INCOMPLETE when `post_reference_edit_at` is non-empty.
- MISSING for confirmed content violations.
- Required-context enforcement and workflow triggers.
- Thresholds, effective dates and baselines.
- Branch-protection settings and rulesets.

No other pull-request branch was modified.

Exact-Head CI verification remains pending. Independent review remains
pending. Owner acceptance remains unassigned.

Session identity: NOT_RECORDED.

Prompt provenance: NOT_VERIFIED.
