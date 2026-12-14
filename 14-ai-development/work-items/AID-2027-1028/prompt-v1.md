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
        - "14-ai-development/work-items/AID-2027-1028/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-13"
      last_verification_note: "Executed prompt snapshot for AID-2027-1028 (Issue #4111 / PR #4113 successor remediation for ejected PR #3850)."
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
    canonical_scope: "Executed prompt snapshot for Issue #4111 / PR #4113 (AID-2027-1028)."
    canonical_scope_id: "ai-development/aid-2027-1028-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "issue-4111"
      - "pr-4113"
      - "aid-2027-1028"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Executed Prompt Snapshot — AID-2027-1028 (Issue #4111 / PR #4113)

Remediate PR #4113 (`release/2026-12-13` clean successor evidence remediation for ejected PR #3850 / `AID-2027-087`, tracked by Issue #4111):

1. Preserve `14-ai-development/work-items/AID-2027-087/**` (owned by merged PR #3850) and `14-ai-development/work-items/INDEX.md` untouched, and keep `#3850`'s `release-ejected` status unaltered.
2. Allocate an independent `AID-2027-1028` claim ref (`refs/heads/aid-claims/AID-2027-1028`) and ledger projection in `work-item-claims` bound to PR #4113 via `scripts/ci/claim_work_item.py`.
3. Author `14-ai-development/work-items/AID-2027-1028/manifest.yaml`, `prompt-v1.md`, `session-evidence.md`, and `executed-prompt-6b196b36.source.txt` with exact SHA-256, byte-count, and Git blob SHA pins, binding Issue #4111 and the verified convergence session `6b196b36-c854-83ee-b16b-04d869d3a85b` (`cgj_7ef15384-a0e8-4292-b8c7-75225279cb8d`).
4. Verify zero changes to `crates/**`, all files `< 1,000` lines, and all work-item uniqueness, claim, manifest schema, repository hygiene, and session evidence gates pass locally before pushing.
