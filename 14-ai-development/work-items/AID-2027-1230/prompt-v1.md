---
document_metadata:
  domain: ai-development
  role: work-record
  steward: USER-PRINCIPAL-DELEGATED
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
        - "14-ai-development/work-items/AID-2027-1230/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-12"
      last_verification_note: "Prompt snapshot for Issue #4068 (AID-2027-1230)."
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
    canonical_scope: "Executed prompt snapshot for Issue #4068 (AID-2027-1230)."
    canonical_scope_id: "ai-development/aid-2027-1230-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "manifest-base-pointers"
      - "squash-provenance"
      - "repository-hygiene"
      - "issue-4068"
      - "aid-2027-1230"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Prompt Snapshot — AID-2027-1230 (Issue #4068)

## Executed Instruction

Replace the hardcoded 4-tuple exemption (`_HISTORICAL_SQUASHED_RELEASE_BASE_COMMITS`) in `scripts/ci/check_manifest_base_pointers.py` with a general, deterministic, fail-closed squash/release provenance check (`is_verified_squashed_release_base`) and optional `--base-commit` current-PR protection wired into `.github/workflows/repository-hygiene.yml`. Update `scripts/ci/test_check_manifest_base_pointers.py` with full regression coverage, claim and register Work Item `AID-2027-1230` bound to PR #4064 and Issue #4068, and verify all local unit and governance gates pass with zero edits to `crates/**`.
