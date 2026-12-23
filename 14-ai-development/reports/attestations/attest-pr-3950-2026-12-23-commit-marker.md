---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/attestations/attest-pr-3950-2026-12-23-commit-marker.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/attestations/attest-pr-3950-2026-12-23-commit-marker.md"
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
        - "14-ai-development/reports/attestations/attest-pr-3950-2026-12-23-commit-marker.md"
        - "14-ai-development/reports/attestations/attest-pr-3950-2026-12-21.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-23"
      last_verification_note: "1-to-1 canonical v1 retroactive attestation marker repair for historical commit a36c675db317fcd6d68529ceed2d7e8904271d22 (PR #3950, Issue #3947) on release/2026-12-23 (base c631797fb39538b44a75080ed5dfe7484f95d7bc)."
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
    canonical_scope: "1-to-1 canonical v1 retroactive attestation marker repair for PR #3950 on release/2026-12-23."
    canonical_scope_id: "ai-development/retroactive-attestation-pr-3950-2026-12-23-commit-marker"
    canonical_scope_keywords:
      - "retroactive-attestation"
      - "pr-3950"
      - "release-2026-12-23"
      - "release-train"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Retroactive Attestation Marker Repair — PR `#3950` (`release/2026-12-23`)

## 1. Base Verification

- Tracking issue: `#4543` (`Refs #3947`)
- Base branch: `release/2026-12-23`
- Verified base HEAD: `c631797fb39538b44a75080ed5dfe7484f95d7bc`
- Target historical PR: `#3950` (`align fence_generation and ForgetOperation 8-state enum (#3947)`)
- Target historical commit SHA: `a36c675db317fcd6d68529ceed2d7e8904271d22`
- Historical merge timestamp: `2026-12-12T16:13:58Z`
- Prior attestation record PR: `#4437` (`691fcbaaa5e4687ed08eec665986d12e24910bae`, `2026-12-21`)
- Scope cardinality: **1 commit per PR** (compliant with `#4432` strict 1-to-1 attestation boundary).

## 2. Repair Rationale

Prior attestation PR `#4437` recorded `Aimba-Attests-Commit:` and `<!-- aimba-attests-commit: ... -->` in its commit message (`691fcbaaa5e4687ed08eec665986d12e24910bae`), but omitted the canonical v1 JSON HTML comment marker (`aimba-retroactive-attestation`) required by `parse_retroactive_attestation_commits()` in `oahcom/aimba-release-train` (`scripts/ci/_release_train_attestation_helpers.py`). This dated addendum re-issues the strict 1-to-1 canonical v1 JSON marker in both the commit message and PR body.

## 3. Attested Strict-Ancestor Commit (1)

| Target SHA | Historical PR | Strict Ancestor of `c631797f` | Files Changed / Subsequent Commits | Scope Summary |
| :--- | :--- | :--- | :--- | :--- |
| `a36c675db317fcd6d68529ceed2d7e8904271d22` | `#3950` | YES | 29 files / 443 later commits | Aligns `fence_generation` and the `ForgetOperation` 8-state enum across `03-memory-brain/`, `04-memory-compiler/`, EN/zh-CN mirrors, and `AID-2027-1012`. |

## 4. Boundaries

- Zero modifications to existing files, `crates/**`, `scripts/**`, or `.github/workflows/**`.
- Does not touch `main` and does not claim Owner ratification.
- Canonical v1 JSON attestation marker is carried in both the commit message body and the PR body (outside code fences and inline backticks, strict 1-to-1 scope).
