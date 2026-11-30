---
document_metadata:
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
        - "14-ai-development/work-items/AID-2026-389/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Session identity and executed-prompt provenance have not been independently established."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Implementation-session identity, input/output provenance, and validation record for AID-2026-389."
    canonical_scope_id: "ai-development/aid-2026-389-session-evidence"
    canonical_scope_keywords:
      - "AID-2026-389"
      - "Session Evidence"
      - "historical Issue"
      - "offline preflight"
      - "execution provenance"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Session role / use case

Implementation session for AID-2026-389: extend the offline Session
Evidence PR-body preflight to enforce the historical-Issue mapping rule
without network access.

# Actual AI input

The task specification is preserved in `prompt-v1.md`.

It describes the historical-Issue mapping defect, the effective-time
boundary, the required environment variable, the offline limitation,
the CLI compatibility requirement, and the implementation scope.

The implementing AI session identity is NOT_RECORDED.

The authenticity and completeness of the original platform input are
not independently established.

# AI-visible output

The implementation modifies:

- `scripts/ci/precheck_pr_body.py`
- `scripts/ci/test_precheck_pr_body.py`

The preflight reads `AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC`, defaults to
`2026-12-01T00:00:00Z`, and enforces the historical-Issue mapping rule
before that effective instant.

Incompatible historical mappings emit
`ISSUE_MAPPING_HISTORICAL_RULE`.

After the effective instant, the offline preflight reports missing
historical-Issue determination input because it cannot establish Issue
creation dates without network access.

The existing CLI contract is preserved. No new required CLI argument
or network dependency is introduced.

# Execution evidence

The operator reports:

```text
python -X utf8 -m unittest scripts.ci.test_precheck_pr_body
Ran 19 tests in 5.033s
OK
```

The operator also reports four real-body CLI controls.

Positive controls:

1. The real PR #1691 body, with Issue #1684 mapped to
   `LEGACY_UNDECLARED` and `N/A`, returned exit code 0.
2. The real PR #1712 body, with Issue #1134 mapped to
   `LEGACY_UNDECLARED` and `N/A`, returned exit code 0.

Negative controls:

3. The PR #1691 body with Issue #1684 mapped to `YES` and a real evidence
   path returned exit code 1 and emitted `ISSUE_MAPPING_HISTORICAL_RULE`.
4. The PR #1712 body with Issue #1134 mapped to `YES` and a real evidence
   path returned exit code 1 and emitted `ISSUE_MAPPING_HISTORICAL_RULE`.

These results are operator-supplied and have not been independently
reproduced.

# Related Issue

Issue #1716 is the Issue answered by AID-2026-389.

The change addresses the offline-preflight enforcement gap for the
historical-Issue mapping rule. It does not modify the authoritative
Session Evidence gate or the underlying historical-Issue policy.

# Provenance boundary

`implementing_ai_session` is `NOT_RECORDED`.

`executed_prompt_provenance` is `NOT_VERIFIED`.

`session_reference_status` is `NOT_RECORDED`.

No independent review or Owner acceptance is asserted.
