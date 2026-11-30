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
      last_verification_note: "Records supplied observations and AI-authored implementation/test blocks. Repository application and execution results are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-501 Session Evidence

## Session role / use case

IMPLEMENTER — add a minimal GraphQL fallback for REST branch-protection reads that fail because of authentication, visibility or REST quota exhaustion. Preserve full REST semantics and fail-closed behavior.

Repository: `oahcom/AiMemoryBrainArchitecture`.

Base: `main`, `BASE_COMMIT_PLACEHOLDER`.

Related Issue: #1845.

Implementing AI session: NOT_RECORDED.

## Actual AI input

The supplied task specified:

- Main branch protection is strict=true, administrator-enforced, and has nineteen required contexts matching the repository configuration.
- REST API core quota is exhausted intermittently by concurrent processes; the observed REST response is HTTP 403 with `X-RateLimit-Remaining: 0`.
- GraphQL has a separate rate-limit bucket and was observed with approximately 4900 remaining.
- `required-context-audit` exit 2 is INCOMPLETE due to inability to read protection, not configuration drift.
- PR #1839 already fixed the historical red-merge audit window. This work must not repeat that change.
- The sole implementation target is `scripts/ci/check_protection_fingerprint.py`.
- The required offline test file is `tests/session_evidence/test_protection_graphql_fallback.py`.
- GraphQL exposes only five selected fingerprint fields; all other fields must remain None and be excluded from comparison.
- REST 403 must produce `REST_QUOTA_EXHAUSTED`.
- GraphQL failure must fall back to the existing summary path.
- Partial GraphQL data must never be written as a complete baseline.

## AI-visible output

The AI-authored output contains:

1. A `GRAPHQL_VERIFIABLE_FIELDS` constant.
2. An injectable `fetch_graphql_payload` implementation using POST to the GitHub GraphQL endpoint.
3. Exact-pattern branch protection node selection and fail-closed response validation.
4. A GraphQL-to-fingerprint mapping function with None for unexposed fields.
5. A comparison extension that reports and excludes unverifiable fields.
6. An auto-fallback sequence of REST full, GraphQL and existing summary.
7. Explicit REST quota/degradation markers.
8. A GraphQL-source guard against `--write`.
9. An offline regression test file using injected fake fetchers and a schema-v4 temporary baseline.

This evidence records authored output only. It does not assert successful repository application, passing tests, CI success, independent review, or Owner acceptance.

Prompt digest, prompt byte count, Git blob pin, and implementing AI session identifier remain pending local coordinator verification.
