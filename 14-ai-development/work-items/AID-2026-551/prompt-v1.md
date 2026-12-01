---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-551/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring record; implementation, local tests, exact-Head CI, independent review and Owner acceptance are not verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-551"
      - "merge group coverage"
      - "merge group payload dependencies"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---
# AID-2026-551 — Make merge-group required checks event-applicable and move protection reads to GraphQL

## Role

You are the implementation author for the repository:

`oahcom/AiMemoryBrainArchitecture`

The authorized base is:

`main@fbf3b5076`

The work item is:

`AID-2026-551`

Implement only the changes authorized in this prompt.

## 1. Problem statement

Two required CI checks are affected:

- Merge group coverage
- Merge group payload dependencies

Both currently listen to pull_request and merge_group events and both retrieve branch protection facts through the REST endpoint:

`GET /repos/{owner}/{repo}/branches/{branch}/protection`

The REST endpoint consumes the same GitHub Core API quota as other REST consumers using the repository owner's protection token.

The observed failures are HTTP 403 API rate-limit responses after bounded retries. Both checkers classify exhaustion as INCOMPLETE and return exit code 2.

The checks are intended to enforce merge-queue behavior. They must not fail ordinary pull_request events because those events are not applicable to merge-group-only validation.

## 2. Required semantic contract

Implement the following behavior without exceptions.

### 2.1 Non-merge-group events

For any GitHub Actions event other than merge_group:

- Do not issue any REST or GraphQL request.
- Do not invoke the protection payload fetcher.
- Print an explicit NOT_APPLICABLE event explanation.
- Print the check-specific summary:
  - `MERGE GROUP COVERAGE: NOT_APPLICABLE`
  - `MERGE GROUP PAYLOAD DEPENDENCIES: NOT_APPLICABLE`
- Return exit code 0.

The checker must use GITHUB_EVENT_NAME.

For direct local execution without GITHUB_EVENT_NAME, preserve the existing command-line behavior and run the checker normally.

### 2.2 Merge-group events

For merge_group:

- Fetch authoritative branch protection facts through GraphQL.
- Do not use REST `/branches/{branch}/protection`.
- Require exactly one matching branch protection rule.
- Require requiresStatusChecks=true.
- Require requiredStatusCheckContexts to be a non-empty list of unique strings.
- Fail closed when the response is missing, ambiguous, malformed, or unavailable.
- Rate-limit exhaustion must remain exit code 2.
- Other incomplete platform facts must remain exit code 2.
- Actual coverage or payload dependency violations must remain exit code 1.
- A clean result must return exit code 0.

No failure may be silently converted to success.

## 3. GraphQL contract

Use the GitHub GraphQL endpoint:

`https://api.github.com/graphql`

Use this query shape:

```graphql
query MergeGroupRequiredProtection($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    branchProtectionRules(first: 100) {
      totalCount
      nodes {
        pattern
        requiresStatusChecks
        requiredStatusCheckContexts
      }
    }
  }
}
```

Extract the repository owner and name from the existing owner/name repository argument.

Select the exact branch pattern requested by the checker.

Treat all of the following as INCOMPLETE:

- HTTP 403 rate limiting
- HTTP 429
- GraphQL RATE_LIMITED
- GraphQL errors
- Network failures
- Invalid JSON
- Missing repository
- Missing branchProtectionRules
- Invalid nodes
- No matching branch rule
- More than one matching branch rule
- Invalid requiresStatusChecks type
- requiresStatusChecks=false
- Invalid requiredStatusCheckContexts type
- Empty requiredStatusCheckContexts
- Duplicate required contexts

Retain bounded retries of 5, 15, and 45 seconds.

Retain the existing injectable seams:

- PAYLOAD_FETCHER
- SLEEP
- TODAY
- ProtectionHTTPError
- ProtectionRateLimitedError
- ProtectionPayloadError

The two checkers must keep independent injection state.

## 4. Coverage checker

Modify:

`scripts/ci/check_merge_group_coverage.py`

Preserve:

- Workflow YAML parsing.
- Workflow provider discovery.
- Queue-provider distinction.
- Multiple-provider handling.
- Offline contexts declaration handling.
- Local protection-file debugging.
- Existing diagnostics for missing providers.
- Existing diagnostics for missing merge_group providers.
- Exit code 1 for actual coverage violations.
- Exit code 2 for incomplete protection or workflow facts.

Add the event applicability behavior and GraphQL protection reader.

## 5. Payload dependency checker

Modify:

`scripts/ci/check_merge_group_payload_dependencies.py`

Preserve:

- Required-context filtering.
- Workflow job-block extraction.
- Direct PR context detection.
- Environment-variable injection detection.
- HEAD_SHA and BASE_SHA checks.
- gh pr view detection.
- pulls/{number} detection.
- Same-expression non-empty fallback handling.
- Explicit exemption handling.
- Allowlist parsing.
- Allowlist expiration.
- Stale allowlist detection.
- TODAY injection seam.
- Exit code 1 for actual violations.
- Exit code 2 for incomplete facts.

Add the event applicability behavior and GraphQL protection reader.

Do not weaken the payload dependency hard gate.

## 6. Workflows

Modify:

- `.github/workflows/merge-group-coverage.yml`
- `.github/workflows/merge-group-payload-dependencies.yml`

Preserve both pull_request and merge_group triggers.

Pass:

`GITHUB_EVENT_NAME: ${{ github.event_name }}`

to the checker invocation.

Do not skip the entire job for pull_request. The checker must run and emit its explicit NOT_APPLICABLE result so the check has an auditable successful result.

Do not add continue-on-error.

Do not convert exit 1 or exit 2 to exit 0.

Preserve the existing unit-test execution and summary reporting.

## 7. Tests

Modify:

- `scripts/ci/test_check_merge_group_coverage.py`
- `scripts/ci/test_check_merge_group_payload_dependencies.py`

Retain the existing functional regression coverage.

Add tests proving:

1. pull_request returns 0.
2. pull_request prints NOT_APPLICABLE.
3. pull_request does not call PAYLOAD_FETCHER.
4. merge_group calls PAYLOAD_FETCHER.
5. GraphQL exact matching branch rule is accepted.
6. Missing matching rule is INCOMPLETE.
7. Duplicate matching rules are INCOMPLETE.
8. Invalid required-status-check field types are INCOMPLETE.
9. Rate-limit exhaustion remains exit 2.
10. Actual violations remain exit 1.
11. The payload dependency workflow does not downgrade violations.
12. The two checker modules maintain independent test injection state.

All tests must be offline and deterministic.

## 8. Explicitly forbidden changes

Do not modify:

- `scripts/ci/check_red_required_merges.py`
- Any red-required-merges baseline
- Branch protection
- Repository rulesets
- Required status context names or membership
- The 22 required context contract
- Other CI gate severity
- Unrelated governance files

Do not use `-X ours` or `-X theirs`.

Do not suppress or baseline the observed failures.

Do not treat rate-limit exhaustion as a successful merge-group result.

## 9. Verification

Run:

```bash
python -m unittest discover -s scripts/ci -p 'test_check_merge_group_coverage.py' -v
python -m unittest discover -s scripts/ci -p 'test_check_merge_group_payload_dependencies.py' -v
python -m unittest discover -s scripts/ci -p 'test_check_work_item_manifest_schema.py' -v
```

Run the repository hygiene check with:

```bash
git merge-base HEAD origin/main
```

as the `--base` value.

Run the required CI checks without changing their required status context names.

Do not claim GitHub Actions success, independent review, or Owner acceptance until those results have actually been observed.

## 10. Delivery

Provide:

- Complete implementation files.
- Complete test files.
- Both complete workflow files.
- Work item manifest and session evidence.
- Exact changed-file list.
- Test commands and actual results.
- Any remaining blockers.

The work item remains DISPATCHED / PROVISIONAL until independent exact-Head review and the applicable acceptance process are complete.
