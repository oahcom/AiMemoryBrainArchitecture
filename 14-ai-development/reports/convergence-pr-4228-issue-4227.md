---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-4228-issue-4227.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-4228-issue-4227.md"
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
        - "14-ai-development/reports/convergence-pr-4228-issue-4227.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Verified #4228 (db375bfcd6) 3-way convergence onto origin/release/2026-12-29: §11.2 hotfix lineage anti-smuggling guard and #4814 allow-main-base removal both intact (0 bypass hits); 79/79 guard + 19/19 boarding tests PASS."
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
    canonical_scope: "3-way convergence verification record for PR #4228 onto release/2026-12-29."
    canonical_scope_id: "ai-development/convergence-pr-4228-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-4228"
      - "release-2026-12-29"
      - "cherry-pick-conflict-after-main-hotfix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Convergence Verification Record: PR #4228

- **Target Historical PR**: `#4228` (`db375bfcd6bbeaac3171ba372d3a61ec5ec2ac46`) — `ci(governance): harden hotfix/* lineage anti-smuggling guard and codify §11.2 rules (#4227)`
- **Related issue(s)**: `#4227`
- **Track classification**: `cherry_pick_conflict_after_main_hotfix` (`REAL_ORI=0`)
- **Verification baseline**: `origin/main` @ `1708328fe0f65dd84aa6a0f6d6261d8f68dee3b8`; `origin/release/2026-12-29` @ `c0c375c4ee0044c0b4669a7a4a3726326333a10a`
- **Lineage check**: `is_ancestor(db375bfcd6, origin/release/2026-12-29)=True`, `is_ancestor(origin/main, origin/release/2026-12-29)=True`, `is_ancestor(db375bfcd6, origin/main)=False`.
- **Conflict analysis (5 paths on direct cherry-pick to `origin/main`)**:
  - `.github/workflows/pr-gate.yml`, `scripts/ci/check_pr_base_release_guard.py`, `scripts/ci/test_check_pr_base_release_guard.py`, `14-ai-development/PR-GOVERNANCE-001.md`: `content` conflicts with `origin/main` hotfixes (`#4814` `d6a93da9b1` removing `allow-main-base` bypass and hardening trusted-base PR gate and §11.2 hotfix lineage, plus `#4701`/`#4722`). On `origin/release/2026-12-29`, `#4814` was synced via `#4843` (`b49c59933b`) and `#4844` (`5435dfa624`), preserving both `#4228`'s §11.2 anti-smuggling guard and `#4814`'s strict fail-closed removal of `allow-main-base` (`0` active bypass hits across all three files), plus `PR-GOVERNANCE-001.md`'s bilingual manifest structural-completeness clause.
  - `scripts/ci/test_check_release_boarding_preflight.py`: `modify/delete` because the file was added on `release/*` prior to `#4228` and has not yet promoted to `origin/main`; intact on `origin/release/2026-12-29` (19/19 tests PASS).
- **Safety & non-regression verdict**: Zero `origin/main` security fixes or guardrails are reverted; `#4228` and `#4814` invariants both hold cleanly on `origin/release/2026-12-29`.
- **Verification checks**: `python3 scripts/ci/test_check_pr_base_release_guard.py` (79/79 PASS), `python3 -m unittest scripts/ci/test_check_release_boarding_preflight.py` (19/19 PASS), `python3 scripts/ci/check_test_reachability.py` (278/278 reachable), `python3 scripts/check_document_management.py --require-changed origin/release/2026-12-29` (PASS), `python3 scripts/ci/check_line_endings.py` (0 violations).
- **Carrier scope**: Adds this pure-LF trilingual GOV-DOC-002 verification record with `Aimba-Combine-With-Commit: db375bfcd6bbeaac3171ba372d3a61ec5ec2ac46` (`0` `crates/**` changes).
