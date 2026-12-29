---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-4171-issue-4159.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-4171-issue-4159.md"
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
        - "14-ai-development/reports/convergence-pr-4171-issue-4159.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Verified #4171 (b15fd31362) 3-way convergence onto origin/release/2026-12-29: all 25 workflows pinned to newer v7/v8 40-char SHAs, main hotfixes (#4814/#4843) preserved with zero regression; 79/79 guard tests PASS."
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
    canonical_scope: "3-way convergence verification record for PR #4171 onto release/2026-12-29."
    canonical_scope_id: "ai-development/convergence-pr-4171-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-4171"
      - "release-2026-12-29"
      - "cherry-pick-conflict-after-main-hotfix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Convergence Verification Record: PR #4171

- **Target Historical PR**: `#4171` (`b15fd313623fd2b1bb3249116f8e5e3a01cfe5cf`) — `ci(security): pin 25 legacy workflow_dispatch workflows to 40-char SHAs (PR-2)`
- **Related issue(s)**: `#4159`
- **Track classification**: `cherry_pick_conflict_after_main_hotfix` (`REAL_ORI=0`)
- **Verification baseline**: `origin/main` @ `1708328fe0f65dd84aa6a0f6d6261d8f68dee3b8`; `origin/release/2026-12-29` @ `c0c375c4ee0044c0b4669a7a4a3726326333a10a`
- **Lineage check**: `is_ancestor(b15fd31362, origin/release/2026-12-29)=True`, `is_ancestor(origin/main, origin/release/2026-12-29)=True`, `is_ancestor(b15fd31362, origin/main)=False`.
- **Conflict analysis (5 paths on direct cherry-pick to `origin/main`)**:
  - `.github/workflows/cm18-03-contract.yml` and `.github/workflows/protection-change-records.yml`: `modify/delete` because both workflows were introduced on `release/*` prior to `#4171` and are not yet promoted to `origin/main`.
  - `.github/workflows/fast-track-automerge.yml` and `.github/workflows/required-context-execution.yml`: `content` conflict with `origin/main` hotfixes (`#4706`, `#3995`). On `origin/release/2026-12-29`, both workflows strictly supersede `#4171` with newer verified 40-char SHA pins (`actions/checkout@3d3c42e5... # v7.0.1`, `actions/setup-python@6d4fd22b... # v7.1.0`, `actions/download-artifact@9000827c... # v8.0.2`, `actions/upload-artifact@cf430e03... # v7.0.2`), `persist-credentials: false`, and strict `INPUT_PR` validation.
  - `scripts/ci/test_check_pr_base_release_guard.py`: `content` conflict with `#4814` (`d6a93da9b1`, allow-main-base removal and §11.2 hardening). On `origin/release/2026-12-29`, `#4814` is already synced via `#4843` (`b49c59933b`) and `#4844` (`5435dfa624`) while preserving `#4171`'s 40-char SHA regex assertion.
- **Safety & non-regression verdict**: Zero `origin/main` security fixes or guardrails are reverted. All 25 workflows on `origin/release/2026-12-29` carry strictly newer 40-char SHA pins and hardening.
- **Verification checks**: `python3 scripts/ci/test_check_pr_base_release_guard.py` (79/79 PASS), `python3 scripts/ci/check_test_reachability.py` (278/278 reachable, 0 unreachable), `python3 scripts/check_document_management.py --require-changed origin/release/2026-12-29` (PASS), `python3 scripts/ci/check_line_endings.py` (0 violations).
- **Carrier scope**: Adds this pure-LF trilingual GOV-DOC-002 verification record with `Aimba-Combine-With-Commit: b15fd313623fd2b1bb3249116f8e5e3a01cfe5cf` (`0` `crates/**` changes).
