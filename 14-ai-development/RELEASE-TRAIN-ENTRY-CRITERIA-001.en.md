---
document_metadata:
  steward: "Architecture Governance"
  domain: "ai-development"
  role: "guide"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: null
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

# Release Train Entry Criteria — Single Source of Truth (SSoT)

- Document ID: RELEASE-TRAIN-ENTRY-CRITERIA-001
- Version: 1.0
- Status: ACTIVE
- Machine-readable config: [release-train-entry-criteria.yaml](release-train-entry-criteria.yaml)
- Chinese counterpart: [RELEASE-TRAIN-ENTRY-CRITERIA-001.zh-CN.md](RELEASE-TRAIN-ENTRY-CRITERIA-001.zh-CN.md)

This document and its companion `release-train-entry-criteria.yaml` form the **Single Source of Truth (SSoT)** for `oahcom/AiMemoryBrainArchitecture` Release Train admission criteria, continuously verified against drift by `scripts/check_release_train_entry_criteria.py` and `.github/workflows/release-train-entry-reminder.yml`.

## 1. Target Branch & Scope Red Lines
- PR `base` must target the active daily integration branch `release/YYYY-MM-DD`; **never** merge directly to locked `main` and **never** pre-create or use a future `release/YYYY-MM-DD+1` branch.
- Strictly uphold the `0 crates/**` pure-architecture red line (Rust runtime implementation changes are `rust-impl-out-of-scope`).

## 2. Required CI Checks (Exact Head, `app_id=15368`)
All required checks must be `SUCCESS` on the frozen 40-character `head_sha`:
1. `rust-workspace-test`
2. `BMCP conformance suite (hard gate)`
3. `GOV-DOC-001 structural checks`
4. `rt-gates`
5. `crate-layering`
6. `Test reachability`
7. `pure-arch-guard`

Definition: the first 6 contexts match `scripts/ci/config/main-required-contexts.json` (`app_id=15368`) 1:1; the 7th gate `pure-arch-guard` (`.github/workflows/pure-arch-guard.yml`) enforces the `0 crates/**` pure-architecture red line (7 exact-Head blocking gates total; advisory checks never substitute).

## 3. Independent Review & Evidence Contract
- **Two strictly independent cold-start reviewers** (distinct healthy sessions separate from the author/worker; never self-review or role-simulate) must complete **two consecutive** full 6-dimension rounds with 0 P0 / 0 P1 findings and each emit the exact plain-text line `Final Verdict: APPROVE`.
- Only after required CI is green and 2/2 consecutive approval is reached, post the single-line 11-field `AIMBA_REVIEW_EVIDENCE` comment (`verdict: "APPROVE_2X"`) bound to the exact 40-character `head_sha`; freeze the branch afterward (any push invalidates prior evidence).
- Populate `AI-assisted work`, `Session evidence reference(s)`, and the `Per-Issue AI session evidence` table in the PR body.

## 4. Label Gates
- **Required label**: `ready-for-release` (apply only after every gate passes).
- **Mutually exclusive blocking labels**: presence of `hold`, `release-ejected`, or `rust-impl-out-of-scope` blocks boarding.

## 5. Base Freshness & Zero Conflicts
- The PR must satisfy `behind_by == 0` against current `origin/release/YYYY-MM-DD` with zero merge conflicts.
- Verify **zero file overlap** between this PR's changed paths and all other OPEN PRs in the same batch before boarding.

## 6. Bidirectional PR–Issue Linkage
- Reference the related Issue(s) in `Related issue(s)` (or `NONE` with an empty table header when none apply), and record the pre-coding 6-question engineering audit in the Issue.

## 7. Multi-Touchpoint References & Drift Validation
All touchpoints below must stay synchronized with this SSoT and are validated by `scripts/check_release_train_entry_criteria.py`:
- `.github/PULL_REQUEST_TEMPLATE.md`
- `.ai/BASELINE_PROMPT.md` (must remain `<= 4096` bytes)
- `README.md`
- `.github/workflows/release-train-entry-reminder.yml` (in-place PR reminder comment without spam)
