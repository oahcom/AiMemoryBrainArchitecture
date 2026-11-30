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
        - "14-ai-development/work-items/AID-2026-396/manifest.yaml"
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
    canonical_scope: "Implementation-session identity, input/output provenance, and validation record for AID-2026-396."
    canonical_scope_id: "ai-development/aid-2026-396-session-evidence"
    canonical_scope_keywords:
      - "AID-2026-396"
      - "Session Evidence"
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

Implementation session for AID-2026-396: add an offline preflight that detects Session Evidence pull-request body parsing and local evidence-path failures before CI.

# Actual AI input

The task specification is preserved in `prompt-v1.md`.

It describes the existing Session Evidence parser integration, the CLI contract, the local evidence-path checks, the claim-ledger lookup, the regression tests, and the measured positive and negative controls.

The implementing AI session identity is NOT_RECORDED.

The authenticity and completeness of the original platform input are not independently established.

# AI-visible output

The implementation consists of:

- `scripts/ci/precheck_pr_body.py`
- `scripts/ci/test_precheck_pr_body.py`

The preflight imports the authoritative parser and validator functions rather than implementing a parallel parsing contract.

It checks local evidence paths and the work-item claim ledger without network access.

# Execution evidence

The operator reports:

```text
python -X utf8 -m unittest scripts.ci.test_precheck_pr_body
Ran 11 tests in 8.715s
OK
```

The operator also reports four negative controls:

1. Missing mapping table: exit code 1.
2. Multiple Related Issues encoded on one line with a two-row table: exit code 1.
3. Extra mapping row not declared under Related Issues: exit code 1.
4. YES declaration with N/A evidence: exit code 1.

The reported positive control used the real body of PR #1620:

```text
rc=0
LOCAL PR BODY PREFLIGHT: PASS (body parsing and local evidence paths only)
```

These results are operator-supplied and have not been independently reproduced.

# Related Issue limitation

Issue #1684 is the Issue answered by AID-2026-396. It records the still-real empty-Issue parser limitation; this change does not resolve or alter it.

# Provenance boundary

`implementing_ai_session` is `NOT_RECORDED`.

`executed_prompt_provenance` is `NOT_VERIFIED`.

`session_reference_status` is `NOT_RECORDED`.

No independent review or Owner acceptance is asserted.
