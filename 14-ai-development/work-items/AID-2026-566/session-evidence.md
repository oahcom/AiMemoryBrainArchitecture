---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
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

This record documents the AI-assisted authoring session for AID-2026-566.

The task is to add a static regression guard for the existing Work Item manifest schema workflow job. It does not authorize changing branch protection or promoting the target check to a required status context.

## implementing_ai_session

`@@SESSION@@`

## Actual AI input

The requested change is to protect the `work-item-manifest-schema` job in `.github/workflows/gates.yml` with a static regression test.

The test must protect the job ID, exact display name, `pull_request` targeting `main`, `push` targeting `main`, and `merge_group` `checks_requested` coverage. It must reject path filters that could suppress the workflow.

The test is to be invoked after `Test the stage-2 proposal applier` and before `Enforce manifest schema and legacy ratchet`.

Explicit exclusions are branch-protection changes, required-context inventory changes, protection fingerprint changes, PR-GOVERNANCE-001 changes, and repairs to AID-2026-550 or AID-2026-545.

The current main schema check is recorded as failed. PR #1924 must merge and the main check must pass before this hardening PR is merged.

## AI-visible output

The AI supplied the static regression test, the workflow insertion, and the AID-2026-566 work-item record contents. The output preserves the target job's existing identity and does not promote the check to a required context.

The promotion condition is separately deferred until ten consecutive successful main push runs span at least 24 hours, with no missing, cancelled, skipped, or failed target check.

This record documents the authoring exchange only. It does not claim independent review, CI success, or Owner acceptance.
