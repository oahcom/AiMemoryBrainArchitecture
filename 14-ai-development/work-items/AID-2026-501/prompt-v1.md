---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Implementation-task prompt snapshot authored for local coordinator application. Original platform-transmitted bytes and prompt provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-501 — GraphQL fallback for protection fingerprint reads

## Assignment

Implement a minimal GraphQL fallback in `scripts/ci/check_protection_fingerprint.py`.

Base: `oahcom/AiMemoryBrainArchitecture`, main, `BASE_COMMIT_PLACEHOLDER`.

Related Issue: #1845.

## Observed facts

- Main protection is strict=true and administrator enforcement is enabled.
- Nineteen required contexts match `scripts/ci/config/main-required-contexts.json`.
- REST core requests can return HTTP 403 with `API rate limit exceeded for user ID 81014746` and `X-RateLimit-Remaining: 0`.
- GraphQL has a separate rate-limit bucket with approximately 4900 remaining in the observed measurement.
- `required-context-audit` exit code 2 means INCOMPLETE because the REST protection read cannot complete.
- The failure is API-read incompleteness, not required-context drift.
- The independent activation-window correction has already landed in PR #1839. Do not repeat or modify it.

## Scope

Only modify:

- `scripts/ci/check_protection_fingerprint.py`
- `tests/session_evidence/test_protection_graphql_fallback.py`

Do not modify `check_required_context_drift.py`, any baseline, any workflow, thresholds, token handling, or the activation window.

## GraphQL contract

Implement:

`fetch_graphql_payload(repo: str, branch: str, token: str) -> dict[str, Any]`

Use POST `https://api.github.com/graphql`, `Authorization: bearer <token>`, JSON request body and variables owner, name and branch.

Query `repository(owner: $owner, name: $name).branchProtectionRules(first: 10)` and request:

- pattern
- isAdminEnforced
- requiresStrictStatusChecks
- requiresStatusChecks
- requiresApprovingReviews
- requiresConversationResolution
- requiredStatusCheckContexts

Reject non-empty GraphQL errors, invalid response structures, missing nodes and non-unique exact-pattern matches with `IncompleteError`.

Map the exact branch node into the existing twelve-field fingerprint shape. Only the following fields are GraphQL-verifiable:

`strict`, `contexts`, `enforce_admins`, `required_conversation_resolution`, `required_pull_request_reviews`.

Use the corresponding GraphQL fields and reuse `normalize_contexts`. Every other field must be None.

## Comparison contract

Add:

`GRAPHQL_VERIFIABLE_FIELDS = ("strict", "contexts", "enforce_admins", "required_conversation_resolution", "required_pull_request_reviews")`

Extend `compare(recorded, live, unverifiable=frozenset())` without breaking existing callers.

For each unverifiable field, print:

`UNVERIFIABLE <field> (GraphQL does not expose this field)`

Do not classify it as UNCHANGED, TIGHTENED or LOOSENED and do not include it in counters.

## Fallback order

1. REST full success: existing behavior.
2. REST 401, 403 or 404: emit an explicit REST_DEGRADED marker; for 403 emit REST_QUOTA_EXHAUSTED.
3. Attempt GraphQL.
4. GraphQL success: compare the GraphQL-derived fingerprint using only verifiable fields. Do not call summary.
5. GraphQL failure: use the existing summary fallback.
6. Both fallback reads failing: exit 2.

`--endpoint full` remains REST-only.

`--write` must refuse a GraphQL-derived partial fingerprint and return 2.

Do not change existing baseline schema, fallback status set, or verdict direction rules.

## Offline regression coverage

Create `tests/session_evidence/test_protection_graphql_fallback.py`.

Use pytest and `tmp_path`; construct a complete schema-v4 baseline with `fingerprint`, `summary_fingerprint` and `experiment` fields. Inject fake REST, GraphQL and summary fetchers. No network calls.

Required cases:

1. REST 403 plus GraphQL success. Make GraphQL strict false against recorded strict true. Assert exit code 1, REST_QUOTA_EXHAUSTED and LOOSENED.
2. REST 403 plus GraphQL IncompleteError. Assert exit code 2.
3. GraphQL-unverifiable fields, including allow_deletions, must be printed and must not affect the verdict.
4. Preserve the REST-only full endpoint and refuse GraphQL baseline writes.

## Completion boundary

Do not claim tests passed until executed on the corrected repository head. Keep implementing AI session identity NOT_RECORDED. Prompt digest, byte count and Git blob pin are assigned to the local coordinator.
