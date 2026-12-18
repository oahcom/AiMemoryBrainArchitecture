---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/supersedes-ci-workflow-block-reconciliation-2026-12-18.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/supersedes-ci-workflow-block-reconciliation-2026-12-18.md"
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
        - "14-ai-development/reports/supersedes-ci-workflow-block-reconciliation-2026-12-18.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-18"
      last_verification_note: "Forward-convergence supersedes reconciliation record for the 5-commit CI workflow block (PR 4064, PR 4139, PR 4147, PR 4150, PR 4153) on release/2026-12-18."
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
    canonical_scope: "Forward-convergence supersedes reconciliation record for 5 historical CI workflow block commits (PR 4064, PR 4139, PR 4147, PR 4150, PR 4153) on release/2026-12-18."
    canonical_scope_id: "ai-development/supersedes-ci-workflow-block-reconciliation-2026-12-18"
    canonical_scope_keywords:
      - "conflict-reconciliation"
      - "supersedes"
      - "ci-workflow-block"
      - "release-2026-12-18"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Forward-Convergence Supersedes Reconciliation Record — CI Workflow Block (`#4064`, `#4139`, `#4147`, `#4150`, `#4153`)

## 1. Objective Verification Summary

- Target historical commits (all strictly after the 70-commit tree-equivalent prefix `3fe59d5f1497615d27bf487f44c187a13d528e49`, strictly ancestors of `origin/release/2026-12-18` `6e2696d510cd17dc0730ee2ae5dbbb745967ac8f`, and not yet ancestors of `origin/main` `bab7e998034a776d323d6f2224fb0c5bb0bb561e`):
  - `fa4dc538d27907714610c0504e13dacfc867c698` (PR 4064, merged `2026-12-13T17:38:21+08:00`): deterministic squash/release provenance in `scripts/ci/check_manifest_base_pointers.py` and `AID-2027-1230`.
  - `2eb476c385780d7b4ba3b63bfcb9ee2a8873b7b0` (PR 4139, merged `2026-12-13T18:04:27+08:00`): consolidated PR pipeline into 3 jobs with 1-to-1 blocking semantics and removed `retired-rust-contexts-shim.yml`.
  - `21a5cdb93329abb76d74fb3b9d251877d5a929a6` (PR 4147, merged `2026-12-13T20:15:39+08:00`): synced P0/P1 `pr-gate.yml`, debt ledger assertions (`test_red_required_merges_debt.py`), and `pr-issue-lifecycle.yml` (`pull_request_target`).
  - `78febcaf24700c3fd0e26daef2bafa8063cf7b93` (PR 4150, merged `2026-12-13T21:34:06+08:00`): hardened `pr-gate.yml` base-retarget, blocking PR-Issue linkage, parallel `GOV-DOC-001`, and manifest pointer/blob pin checks.
  - `55a7c8be500d5f32b8f4b2b3dee8e8c5a5afc574` (PR 4153, merged `2026-12-14T01:53:49+08:00`): externalized Segments 4, 5, 6 into `scripts/ci/run_pr_gate_segments_456.sh` keeping `.github/workflows/pr-gate.yml` under 1,000 lines.
- All substantive CI workflow and governance semantics from these 5 commits are verified intact on `origin/release/2026-12-18` (`6e2696d510cd17dc0730ee2ae5dbbb745967ac8f`):
  - `.github/workflows/pr-gate.yml` is `989` lines (`< 1,000` line contract preserved) and invokes `scripts/ci/run_pr_gate_segments_456.sh` (`310` lines).
  - `scripts/ci/check_manifest_base_pointers.py` and `scripts/ci/test_check_manifest_base_pointers_release_promotion.py` have zero diff vs `origin/main` and zero hardcoded `#4036` references; `14-ai-development/work-items/AID-2027-1230/` is preserved.
  - `.github/workflows/retired-rust-contexts-shim.yml` remains removed; CI test suites pass (`339 passed, 144 subtests passed`).
- Note: PR 4081 (`a3a16224686d6c91e326f868ec3b62c7a06ffc0b`) is already covered separately by PR 4313 and is intentionally excluded from this PR to avoid duplicate supersedes coverage.
- This PR adds only 3 new symmetric bilingual report files with zero conflicting paths and zero edits to `crates/**`, `*.rs`, `Cargo.*`, or `.github/workflows/pr-gate.yml`.

## 2. Supersedes Declaration

- `supersedes_commits`: `fa4dc538d27907714610c0504e13dacfc867c698, 2eb476c385780d7b4ba3b63bfcb9ee2a8873b7b0, 21a5cdb93329abb76d74fb3b9d251877d5a929a6, 78febcaf24700c3fd0e26daef2bafa8063cf7b93, 55a7c8be500d5f32b8f4b2b3dee8e8c5a5afc574`
- Verification baseline: `origin/release/2026-12-18` (`6e2696d510cd17dc0730ee2ae5dbbb745967ac8f`), `origin/main` (`bab7e998034a776d323d6f2224fb0c5bb0bb561e`).
- Local validation evidence: CI pytest suites (`339 passed, 144 subtests passed`), `check_test_reachability.py` (`239/239` reachable, `0` unreachable, `0` expired), `gov_doc_fail_closed.py` (`0` violations), `check_repository_hygiene.py` (`0` violations), `check_bilingual_docs.py` (`0` new gaps).
