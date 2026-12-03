---
document_metadata:
  steward: "Architecture Governance"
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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

This record documents the AI-assisted authoring session for AID-2026-566.

The task is to add a static regression guard for the existing Work Item manifest schema workflow job. It does not authorize changing branch protection or promoting the target check to a required status context.

## implementing_ai_session

implementing_ai_session: 6b0e7b83-580c-83ec-b0fb-7cab7a335e60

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
