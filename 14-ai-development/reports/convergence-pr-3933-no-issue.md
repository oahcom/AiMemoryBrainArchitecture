---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-3933-no-issue.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-3933-no-issue.md"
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
        - "14-ai-development/reports/convergence-pr-3933-no-issue.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Explicit-parent replay for PR #3933 onto main 35c6b43491: 7 conflicts (3/7 exact main/release parity), 5 merge-back paths aligned to release, final replay and merge-back clean; 150 targeted tests passed."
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
    canonical_scope: "Conflict-resolved combine replay verification record for PR #3933 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-3933-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-3933"
      - "release-2026-12-29"
      - "cherry-pick-conflict-after-main-hotfix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Convergence Verification Record: PR #3933

- **Target Historical PR**: `#3933` (`56e2a2129c31d237d4409067b85ac2a7c12522dd`) — `fix(ci): verify merged release-branch claim ancestry on release/* -> main promotions`
- **Attestation PR**: `#4668` (merged)
- **Related issue(s)**: `NONE` (`no-issue-required`; see the historical attestation record)
- **Track classification**: `cherry_pick_conflict_after_main_hotfix`
- **Verification baseline**: `origin/main` @ `35c6b4349110cf4fee387dc93c4865f2f19a03d7`; `origin/release/2026-12-29` @ `581c0aedec106ed79f073c2f8a256d673cc77664`
- **Source parent**: `c49af4bfafa3216387a992361f677c0c4aa250bc`
- **Direct cherry-pick**: exit `1`; 7 conflicted paths: `.github/workflows/document-management.yml`, `scripts/ci/check_work_item_claims.py`, `scripts/ci/check_work_item_uniqueness.py`, `scripts/ci/test_work_item_uniqueness.py`, `scripts/ci/test_work_item_uniqueness_baselines.py`, `scripts/ci/test_work_item_uniqueness_ownership.py`, `scripts/ci/work_item_uniqueness_ledger_mixins.py`.
- **Conflict-path comparison**: exact `(mode, blob)` parity between main and release on `3/7` paths. The mismatches were `.github/workflows/document-management.yml`, `scripts/ci/check_work_item_claims.py`, `scripts/ci/test_work_item_uniqueness.py`, and `scripts/ci/test_work_item_uniqueness_ownership.py`; the current main-side versions were preserved on all conflicted paths without reverting any main-side security or workflow hardening.
- **Incremental merge-back**: the main-side synthetic merge initially conflicted on 5 paths: `.github/workflows/pr-gate.yml`, `.github/workflows/work-item-id-claim.yml`, `14-ai-development/work-items/AID-2027-950/manifest.yaml`, `14-ai-development/work-items/AID-2027-950/session-evidence.md`, and `scripts/ci/run_pr_gate_segments_456.sh`. Those 5 paths were aligned to their current release-side blobs to preserve later release updates; the final merge-back against release had `0` conflicts (tree `d2e164f3249b32421f2f2c940c82660a3d20ca2c`).
- **Combined main-side net diff**: synthetic commit `496423f1c377770950315991ddf975aef3e3572d`, tree `2e77f88a1f705c512896676bfc2e0d1b36549d4b`; 7 files changed, `1279` insertions, `8` deletions: `.github/workflows/pr-gate.yml`, `.github/workflows/work-item-id-claim.yml`, the three `AID-2027-950` work-item records, `scripts/ci/run_pr_gate_segments_456.sh`, and `scripts/ci/test_release_promotion_work_item_claims.py`.
- **Replay verification**: `git diff --binary origin/main <synthetic-commit> | git apply --check --cached` succeeded; applying the patch reproduced the exact synthetic tree `2e77f88a1f705c512896676bfc2e0d1b36549d4b`. No conflict markers or bypasses were used.
- **Targeted tests**: `test_release_promotion_work_item_claims.py`, `test_work_item_uniqueness.py`, and `test_work_item_uniqueness_ownership.py` — 150 tests passed (15.316s).
- **Carrier scope**: the reconciliation PR adds only this trilingual verification record. The synthetic main-side net diff above is replay evidence, not a production-code edit in the carrier branch.
