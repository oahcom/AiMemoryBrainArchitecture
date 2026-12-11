---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Recorded at PR authoring time; live CI verification runs on pull request submission."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
    canonical_conflict_resolution: null
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session Evidence — AID-2027-1087

## Work item

- Work Item ID: `AID-2027-1087`
- Related Issue: `#1163` (`[DOMAIN MODEL] Define Relation lifecycle transitions and current-versus-historical visibility`)
- Base Branch / Commit: `release/2026-12-12` (`c72d25639571977d978ce85e9683b10e2ee5b4bd`)
- Source Branch: `docs/issue-1163-relation-lifecycle-visibility`

## Session role / use case

- Role: Normative architecture specification authoring and local governance gate verification on `vm-43-ubuntu`.
- Use case: Record the Owner Decision (2026-11-25) for Issue `#1163` as a standalone, zero-overlap, 3-way bilingual normative contract after `#1147` was detected as actively claimed by external worktree `/tmp/wt-b179-1147`.

## Session identity

- Operator: `oahcom`
implementing_ai_session: 420cd22e-5e27-4c51-abde-49bd01298bfa
- Execution host: `vm-43-ubuntu`
- Worktree: `/home/ubuntu/.worktrees/wt-ck7-1163`
- Date (UTC): `2026-12-11`

## Actual AI input

- Issue `#1163` full problem statement, required resolution points 1–8, acceptance criteria, and all comments including Owner Decision (`2026-11-25T21:01:23Z`) verified via `gh issue view 1163`.
- Work item prompt `14-ai-development/work-items/AID-2027-1087/prompt-v1.md` (`blob_sha: 7ba4a0099967db36225ce178ae400d284ea1e419`).

## AI-visible output

- Created canonical normative contract: `02-domain-model/relation-lifecycle-transitions-and-visibility-contract.md` (`blob_sha: a963b4f37a1149e4d4d43ea9c06fce2f45c50826`).
- Created English mirror: `docs/en/02-domain-model/relation-lifecycle-transitions-and-visibility-contract.md` (`blob_sha: 9f074a6860be4998f059c78f92919f9f9817a53f`, `Source revision: a963b4f37a1149e4d4d43ea9c06fce2f45c50826`).
- Created Chinese mirror: `docs/zh-CN/02-domain-model/relation-lifecycle-transitions-and-visibility-contract.md` (`blob_sha: 55278a91a823f52539431cf2b2c3d688e184c5a4`, `Source revision: a963b4f37a1149e4d4d43ea9c06fce2f45c50826`).
- Created work item bundle: `14-ai-development/work-items/AID-2027-1087/manifest.yaml`, `14-ai-development/work-items/AID-2027-1087/prompt-v1.md`, and `14-ai-development/work-items/AID-2027-1087/session-evidence.md`.
- Zero edits to any existing shared document, README, `14-ai-development/work-items/INDEX.md`, or `crates/**`.

## Verification boundary

- Local governance and hygiene checks executed in `/home/ubuntu/.worktrees/wt-ck7-1163`: repository hygiene, `pure-arch-guard`, bilingual sync, work-item registry, manifest base pointers, manifest schema, placeholder check, session identity preflight, source-revision pointers, document management metadata check, and post-PR live `session_evidence.validate` + `check_work_item_claims.py`.
- Implementation crates (`crates/**`) were intentionally not modified; contract status is explicitly recorded as `SPEC-DEFINED`.

## Acceptance and authority

- Normative rules directly record the controlling Owner Decision on Issue `#1163` (`2026-11-25`) and preserve B / D / I / F authority boundaries.
- Final merge approval remains exclusively with repository maintainers after remote CI gates pass.

## Final disposition

- Status: Ready for PR review on `release/2026-12-12` (`Closes #1163`), pending remote CI and maintainer review.
