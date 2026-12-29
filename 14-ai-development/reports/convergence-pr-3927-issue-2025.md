---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-3927-issue-2025.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-3927-issue-2025.md"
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
        - "14-ai-development/reports/convergence-pr-3927-issue-2025.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Explicit-parent replay for PR #3927 onto main 35c6b43491: 7 conflicts (4/7 exact main/release parity), 1 merge-back path aligned to release, final replay and merge-back clean; 130 targeted tests passed."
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
    canonical_scope: "Conflict-resolved combine replay verification record for PR #3927 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-3927-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-3927"
      - "release-2026-12-29"
      - "cherry-pick-conflict-after-main-hotfix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Convergence Verification Record: PR #3927

- **Target Historical PR**: `#3927` (`742d5c3ed4de7c02f1e0f6dc4baa8f97124ae360`) — `chore(ci): retire in-tree ledger bootstrap and solidify origin/work-item-claims (#2025)`
- **Attestation PR**: `#4666` (merged)
- **Related issue(s)**: `#2025`
- **Track classification**: `cherry_pick_conflict_after_main_hotfix`
- **Verification baseline**: `origin/main` @ `35c6b4349110cf4fee387dc93c4865f2f19a03d7`; `origin/release/2026-12-29` @ `581c0aedec106ed79f073c2f8a256d673cc77664`
- **Source parent**: `f5fb9444fe9b1b80b78c75b23f25af98ad74dd4a`
- **Direct cherry-pick**: exit `1`; 7 conflicted paths: `.github/workflows/ci-docs-protocol-hygiene.yml`, `14-ai-development/work-items/AID-2027-083/manifest.yaml`, `14-ai-development/work-items/AID-2027-083/session-evidence-pr3927.md`, `14-ai-development/work-items/AID-2027-083/session-evidence.md`, `scripts/ci/run_pr_gate_segments_456.sh`, `scripts/ci/test_work_item_manifest_ownership.py`, `scripts/ci/test_work_item_uniqueness_baselines.py`.
- **Conflict-path comparison**: exact `(mode, blob)` parity between main and release on `4/7` paths. The mismatches were `.github/workflows/ci-docs-protocol-hygiene.yml`, `scripts/ci/run_pr_gate_segments_456.sh`, and `scripts/ci/test_work_item_manifest_ownership.py`; the current main-side versions were preserved on all conflicted paths without reverting any main-side security or workflow hardening.
- **Incremental merge-back**: the main-side synthetic merge initially conflicted on 1 path: `scripts/ci/test_work_item_uniqueness_authority.py`. It was aligned to its current release-side blob to preserve later release updates; the final merge-back against release had `0` conflicts (tree `d2e164f3249b32421f2f2c940c82660a3d20ca2c`).
- **Combined main-side net diff**: synthetic commit `1fe7a55a3b2c2c246e6bb2d9d729ee73cefb1e59`, tree `d12f08a857cd362d436a4c6f3153a563465b4fcc`; 5 files changed, `1367` insertions, `208` deletions: `.github/workflows/document-management.yml`, `scripts/ci/test_work_item_claims.py`, `scripts/ci/test_work_item_uniqueness_authority.py`, `scripts/ci/test_work_item_uniqueness_workflow_and_history.py`, and `scripts/ci/work_item_claims_test_helpers.py`.
- **Replay verification**: `git diff --binary origin/main <synthetic-commit> | git apply --check --cached` succeeded; applying the patch reproduced the exact synthetic tree `d12f08a857cd362d436a4c6f3153a563465b4fcc`. No conflict markers or bypasses were used.
- **Targeted tests**: `test_work_item_claims.py`, `test_work_item_uniqueness_authority.py`, `test_work_item_uniqueness_baselines.py`, `test_work_item_uniqueness_workflow_and_history.py`, and `test_work_item_manifest_ownership.py` — 130 tests passed (21.204s).
- **Carrier scope**: the reconciliation PR adds only this trilingual verification record. The synthetic main-side net diff above is replay evidence, not a production-code edit in the carrier branch.
