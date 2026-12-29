---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-3929-no-issue.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-3929-no-issue.md"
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
        - "14-ai-development/reports/convergence-pr-3929-no-issue.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Explicit-parent replay for PR #3929 onto main 35c6b43491: 6 conflicts (2/6 exact main/release parity), 0 merge-back conflicts, final replay clean; 79 targeted tests passed."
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
    canonical_scope: "Conflict-resolved combine replay verification record for PR #3929 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-3929-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-3929"
      - "release-2026-12-29"
      - "cherry-pick-conflict-after-main-hotfix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Convergence Verification Record: PR #3929

- **Target Historical PR**: `#3929` (`bd5dc5aa1664d9efb3f1e8c3eabc343156b3cd40`) — `fix(ci): fail-closed rollup PR work-item claim inheritance`
- **Attestation PR**: `#4710` (merged)
- **Related issue(s)**: `NONE` (`no-issue-required`; see the historical attestation record)
- **Track classification**: `cherry_pick_conflict_after_main_hotfix`
- **Verification baseline**: `origin/main` @ `35c6b4349110cf4fee387dc93c4865f2f19a03d7`; `origin/release/2026-12-29` @ `581c0aedec106ed79f073c2f8a256d673cc77664`
- **Source parent**: `51365149f2b4e9611b53e854caf693699264a8a4`
- **Direct cherry-pick**: exit `1`; 6 conflicted paths: `.github/workflows/pr-gate.yml`, `.github/workflows/work-item-id-claim.yml`, `scripts/ci/check_work_item_claims.py`, `scripts/ci/check_work_item_uniqueness.py`, `scripts/ci/run_pr_gate_segments_456.sh`, `scripts/ci/work_item_claim_events.py`.
- **Conflict-path comparison**: exact `(mode, blob)` parity between main and release on `2/6` paths. The mismatches were `.github/workflows/pr-gate.yml`, `.github/workflows/work-item-id-claim.yml`, `scripts/ci/check_work_item_claims.py`, and `scripts/ci/run_pr_gate_segments_456.sh`; the current main-side versions were preserved on all conflicted paths without reverting any main-side security or workflow hardening.
- **Incremental merge-back**: the final merge-back of the main-side synthetic commit against release had `0` conflicts directly (tree `d2e164f3249b32421f2f2c940c82660a3d20ca2c`).
- **Combined main-side net diff**: synthetic commit `5b2284817c7ff73df0605e2136913009a5107d8e`, tree `b69a7460b648474a43ccb2c69892a27d28bfa8a2`; 8 files changed, `2079` insertions, `5` deletions: the three `AID-2027-884` work-item records, `scripts/ci/pr_context.py`, `scripts/ci/test_pr_context.py`, `scripts/ci/test_rollup_fetch_open_pr_work_items.py`, `scripts/ci/test_rollup_work_item_claim_inheritance.py`, and `scripts/ci/test_rollup_work_item_claim_inheritance_legacy.py`.
- **Replay verification**: `git diff --binary origin/main <synthetic-commit> | git apply --check --cached` succeeded; applying the patch reproduced the exact synthetic tree `b69a7460b648474a43ccb2c69892a27d28bfa8a2`. No conflict markers or bypasses were used.
- **Targeted tests**: `test_pr_context.py`, `test_rollup_fetch_open_pr_work_items.py`, `test_rollup_work_item_claim_inheritance.py`, and `test_rollup_work_item_claim_inheritance_legacy.py` — 79 tests passed (3.788s).
- **Carrier scope**: the reconciliation PR adds only this trilingual verification record. The synthetic main-side net diff above is replay evidence, not a production-code edit in the carrier branch.
