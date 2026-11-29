---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Reconstructed task snapshot; not the original platform-transmitted bytes."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-414 — Require the Work-item claim uniqueness context

## Repository and work item

Repository: `oahcom/AiMemoryBrainArchitecture`

Work item: `AID-2026-414`

Base branch: `main`

Base commit: `d34f06467f03eb17755b3ae31df9522f7a2ab309`

## Objective

Update only the §7 required-check declaration in `14-ai-development/PR-GOVERNANCE-001.md` so `Work-item claim uniqueness` is declared. Preserve `Protection fingerprint` as a declared but not platform-required context. The live protection payload measured immediately before the proposed protection write contains 16 required contexts; after the separately authorized addition, the target payload contains 17.

## Evidence supplied for this task

On `main` at `d34f06467`, workflow run `46239639963` in `document-management.yml` produced the exact job display name `Work-item claim uniqueness` with conclusion `completed/success`. In the same run, `GOV-DOC-002 metadata checks` also completed successfully.

The protection payload read immediately before this change listed exactly 16 required contexts, with `strict: false`, `enforce_admins: true`, and no `required_pull_request_reviews` key. The new context is not yet platform-required. A successful workflow run proves production of the context, not its inclusion in branch protection.

## Required documentation change

Replace the English and Chinese status-check bullets to report 17 platform-required contexts and `strict: false`, while preserving the measured `enforce_admins: {enabled: true}`, `allow_force_pushes: {enabled: false}`, and `allow_deletions: {enabled: false}` values. Replace the §7 declaration fence with all 17 required contexts plus the extra declared `Protection fingerprint` context. The final declaration therefore contains 18 names: 17 required and one extra.

Append a dated `2026-11-29` sentence to the existing English and Chinese count-history paragraphs. Do not rewrite their historical account.

## Scope boundary

This work item changes one governance declaration and records one required-context grant. It does not change workflows, job names, check logic, any other required context, branch-protection payloads, or protection settings. Do not execute a protection write as part of this work item.

## Completion and reporting constraints

Record the supplied measurement only. Do not claim a CI pass for this PR, merge, independent review, Owner acceptance, or that the platform-required context has already been added. The PR is not yet opened. The implementation and documentation status remain pending until observed.
