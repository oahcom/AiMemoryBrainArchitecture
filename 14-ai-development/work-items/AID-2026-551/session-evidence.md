---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

Work Item: AID-2026-551
Repository: oahcom/AiMemoryBrainArchitecture
Branch: fix/merge-group-red-32525ce
Base commit: fbf3b5076
Tracking issues: none assigned

implementing_ai_session: 6b0e7757-a864-83ec-bcb4-0cf25780a7a8

## Actual AI input

The authoring request is to remediate the simultaneous red status of Merge group coverage and Merge group payload dependencies.

The requested implementation changes the event applicability contract:

- Non-merge_group events return success with explicit NOT_APPLICABLE output.
- Non-merge_group events do not invoke any protection API.
- merge_group events remain fail-closed hard gates.
- Actual violations return exit 1.
- Unverifiable platform facts return exit 2.

The live protection reader is migrated from REST branch protection to GraphQL branchProtectionRules.requiredStatusCheckContexts.

The implementation must preserve the required status context names, branch protection, rulesets, existing audit baselines, and all unrelated CI gates.

## AI-visible output

This session provides the proposed complete replacement files for:

- scripts/ci/check_merge_group_coverage.py
- scripts/ci/check_merge_group_payload_dependencies.py
- scripts/ci/test_check_merge_group_coverage.py
- scripts/ci/test_check_merge_group_payload_dependencies.py
- .github/workflows/merge-group-coverage.yml
- .github/workflows/merge-group-payload-dependencies.yml

It also provides:

- AID-2026-551 manifest registration
- Executed prompt snapshot
- This session-evidence record
- Work-item index entry
- Proposed pull request description

The implementation design preserves independent checker injection points and uses bounded GraphQL rate-limit retries.

## Verification status

No local test execution is asserted by this authoring record.

No GitHub Actions success is asserted.

No independent exact-Head review is asserted.

No Owner acceptance is asserted.

The mechanical operator must record actual test output, exact implementation HEAD, and GitHub Actions results after applying the files.

## Review and acceptance

Reviewer identity: NOT_ASSIGNED

Review status: PENDING

Owner acceptance: NOT_ASSERTED
