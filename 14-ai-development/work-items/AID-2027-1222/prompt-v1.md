---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-1222/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-12"
      last_verification_note: "Prompt snapshot for PR #4054 (AID-2027-1222)."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "Executed prompt snapshot for PR #4054 (AID-2027-1222)."
    canonical_scope_id: "ai-development/aid-2027-1222-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "prompt-commit-trace"
      - "pr-4054"
      - "aid-2027-1222"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Prompt Snapshot — AID-2027-1222 (PR #4054)

## Executed Instruction

Remediate PR #4054 (`fix/prompt-trace-staging-force-push-base`): update `.github/workflows/gates.yml` (`jobs.prompt-commit-trace`) so force-pushed `release-staging/*` events with an unreachable `EVENT_BEFORE` fall back to `git merge-base HEAD_SHA origin/main` while preserving strict fail-closed exit 2 on `main` and `release/*`, add tests in `scripts/ci/test_check_prompt_commit_trace_base_resolution.py`, and register work item `AID-2027-1222` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) to satisfy Session Evidence.
