---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-3984-issue-1763.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-3984-issue-1763.md"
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
        - "14-ai-development/reports/convergence-pr-3984-issue-1763.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Explicit-parent replay for PR #3984 onto main 35c6b43491: 3 conflicts (1/3 exact main/release parity), 0 merge-back conflicts; replay clean and 458 targeted tests passed."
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
    canonical_scope: "Conflict-resolved combine replay verification record for PR #3984 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-3984-issue-1763-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-3984"
      - "issue-1763"
      - "issue-1850"
      - "issue-1855"
      - "release-2026-12-29"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Convergence Verification Record: PR #3984 (Issue #1763)

- **Target Historical PR**: `#3984` (`ae88ff90e106f7e87d6de8c0b79b514c38554310`) — `fix(ci): harden issue_refs dedupe, live GOV-DOC-001 capture, and batched blob pins (#1763, #1850, #1855)`
- **Attestation PR**: `#4717` (merged)
- **Related issue(s)**: `#1763`, `#1850`, `#1855` (unit references also include `#991`, `#1548`, `#1759`, `#1764`, `#1779`, `#1804`, `#1842`, and `#1875`)
- **Track classification**: `cherry_pick_conflict_after_main_hotfix`
- **Verification baseline**: `origin/main` @ `35c6b4349110cf4fee387dc93c4865f2f19a03d7`; `origin/release/2026-12-29` @ `1c03425c2fdd65b71c10414f4dd5c52feff49e5e`
- **Source parent**: `709823d3b2f06f8eac14ce1c7bb0674be2ebbf55`
- **Direct cherry-pick**: exit `1`; 3 conflicted paths: `.github/workflows/repository-hygiene.yml`, `scripts/ci/manifest_blob_pin_types.py`, and `scripts/ci/run_gov_doc_001_step.sh`.
- **Conflict-path comparison**: exact `(mode, blob)` parity between main and release on `1/3` paths. The two mismatches were `.github/workflows/repository-hygiene.yml` and `scripts/ci/run_gov_doc_001_step.sh`; the current main-side versions were retained. `manifest_blob_pin_types.py` had exact parity.
- **Incremental merge-back**: `0` conflicts against `origin/release/2026-12-29` after preserving the current main-side versions on the three source-conflict paths. Merge-back tree: `17678e3a1303bdec52195769174778e3fe9bc3e6`.
- **Combined main-side net diff**: synthetic commit `350f1c3b0a210d3af0ceb108858a3f09c34ca904`, tree `ae70c84d7f5b53148ecdf4614491ad6cf7a8bd30`; 14 files changed, `3,138` insertions and `2,629` deletions. The net diff carries session-evidence validator/helper changes, the test-suite split, the `run_pr_gate_segments_456.sh` delta, and the one-line `red-required-merges.yml` adjustment.
- **Replay verification**: `git diff origin/main <synthetic-commit> | git apply --check --index` succeeded; applying the patch produced the exact synthetic tree `ae70c84d7f5b53148ecdf4614491ad6cf7a8bd30`. Merge-back had `0` conflicts.
- **Targeted tests**: 315 `tests/session_evidence` tests, 30 GOV-DOC-001 input tests, 14 live-capture tests, 92 manifest-blob-pin tests, and 7 batched-blob tests passed (458 total).
- **File-size check**: the split session-evidence test modules are each below the repository's 1,000-line ceiling.
- **Carrier scope**: the reconciliation PR adds only this trilingual verification record. The synthetic main-side net diff above is replay evidence, not a production-code edit in the carrier branch.
