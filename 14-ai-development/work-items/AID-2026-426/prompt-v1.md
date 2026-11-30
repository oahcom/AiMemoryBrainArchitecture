---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-426/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Prompt snapshot authored from the supplied task; repository application and execution are not verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-426"
      - "PR-GOVERNANCE-001-ENFORCEMENT"
      - "Branch-protection fact synchronization"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-426 — DEF-gates-25: Correct branch-protection facts

Repository: `oahcom/AiMemoryBrainArchitecture`

Branch: `docs/aid-2026-426-protection-fact-sync`

Base branch: `main`

Base commit: `5da5425e47077e8aec0c8618b198e56fdb454225`

Date: `2026-11-30`

## Objective

Correct the factual drift in the English and Chinese mirror documents `PR-GOVERNANCE-001-ENFORCEMENT.md`. The measured `main` branch protection state on 2026-11-30 is:

- `strict = false`
- 19 required contexts
- `enforce_admins = true`

The prior document statements of sixteen required contexts, `strict: true`, and a 2026-11-25 read-back date are stale or false.

## Required changes

1. Replace exactly the three supplied English source lines at L73, L147, and L160.
2. Replace exactly the three corresponding Chinese mirror lines at L73, L147, and L160.
3. Update the measured context count from sixteen to nineteen, the protection read-back date to 2026-11-30, and `strict: true` to `strict: false`.
4. Preserve the conditional rule in all six replacements: if a future change reintroduces a `paths` filter on a workflow whose context is required, the required check may be skipped on non-matching pull requests; add an always-running aggregate gate before making that context required.
5. Keep the English and Chinese documents semantically equivalent.

## INDEX correction

Correct the AID-2026-423 row using the supplied verified facts:

- Prompt SHA-256: `b8c8821443e3527d783147dc7bbcdffe1a5c445807435d102cc77330dc00ce3c`
- Git blob SHA: `8deb25b4581539b93f20a505e11f4e71ab39462f`
- Tracking Issue: #1714
- Local `tests/session_evidence`: 163 tests OK
- PR #1715 merged at `5da5425e4`

Add the AID-2026-426 row immediately after the AID-2026-423 row, using the nine-column index format.

## Scope and exclusions

- Modify only the two specified governance documents, `14-ai-development/work-items/INDEX.md`, and the AID-2026-426 work-item records.
- Do not change check evaluation criteria, workflows, branch protection, or any other documentation.
- Do not add a required-context list or introduce context names beyond those already present in the supplied source lines.
- Do not claim that edits have been applied, tests have run, or review/Owner acceptance has occurred for AID-2026-426.

## Validation

Local validation remains to be executed by the implementing operator:

- Confirm all six exact old lines are replaced.
- Confirm both mirror documents express the same updated facts and retain the conditional rule.
- Confirm the AID-2026-423 INDEX correction matches the supplied digest, blob SHA, Issue, test, and merge facts.
- Confirm the AID-2026-426 INDEX row has nine columns.
- Run the applicable bilingual mirror-pairing and document-management checks.
- Review the final diff to ensure no workflow, branch-protection, check logic, or unrelated documentation changed.

## Evidence and provenance

The user supplied the measured branch-protection read-back, exact six old lines, AID-2026-423 prompt digests, Issue number, test result, and merge facts. This prompt snapshot records those supplied facts; it does not independently verify or claim execution of the repository changes.

The prompt digest and byte count are to be mechanically populated by the implementing operator after this snapshot is finalized.
