---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Records the supplied reproducible branch-protection observations and the proposed documentation-only correction. Final repository application and independent verification remain pending."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

## Session role / use case

Role: Architecture and governance reviewer; documentation-correction author.

Use case: Correct stale `strict: false` assertions in the English and Chinese PR governance documentation using the supplied observed GitHub branch-protection configuration as the authoritative factual basis.

Repository: `oahcom/AiMemoryBrainArchitecture`

Base branch: `main`

Base commit: `99c035a0a402f97203f026d69489f53a7686a89c`

Work item: AID-2026-492

Related issue: #1720

Implementing AI session identity: NOT_RECORDED. The local coordinator is responsible for session identity backfill.

## Actual AI input

The AI was supplied with the following material:

1. Reproducible GraphQL branch-protection observation:
   - Rule ID `BPR_kwDOVwHcdc4FK6Gu`.
   - Pattern `main`.
   - `isAdminEnforced=true`.
   - `requiresStrictStatusChecks=true`.
   - `requiresStatusChecks=true`.
   - Nineteen required contexts matching `scripts/ci/config/main-required-contexts.json`.
   - Observation at approximately 2026-11-30T15:4xZ.
   - Main tip `99c035a0a402f97203f026d69489f53a7686a89c`.

2. Historical transition evidence:
   - Strict protection became effective between 2026-11-30 07:13Z and 07:48:37Z.
   - Eight documentation occurrences of `strict: false` were identified as stale.
   - AID-2026-435 / PR #1728 correctly updated the required-context count to nineteen but retained an incorrect strict value.

3. Merge behavior:
   - All 26 open PRs had `mergeStateStatus=BEHIND`.
   - Merge requests against behind heads returned HTTP 405 with `19 of 19 required status checks are expected`.

4. Check-run evidence:
   - Protection fingerprint exit 2 represents INCOMPLETE.
   - Required-context-audit exit 2 represents INCOMPLETE.
   - The observed token exhaustion and REST 403 responses explain the API-read failures.
   - The nineteen required contexts match the configured set.

5. Explicit execution constraints:
   - Correct documentation only.
   - Preserve dates, context counts, and administrator-enforcement statements.
   - Use ASCII-only replacement anchors for the Chinese document.
   - Do not modify thresholds, baselines, tokens, CI implementation, or unrelated PRs.
   - Create the work-item records and INDEX entry.
   - Keep the implementing session identity as `NOT_RECORDED`.

## AI-visible output

The AI-produced author-side output consists of:

1. Mechanical replacement blocks for the eight stale documentation occurrences across:
   - `14-ai-development/PR-GOVERNANCE-001.md`
   - `docs/en/14-ai-development/PR-GOVERNANCE-001-ENFORCEMENT.md`
   - `docs/zh-CN/14-ai-development/PR-GOVERNANCE-001-ENFORCEMENT.md`

2. A bilingual historical-read-back clarification distinguishing the authoritative later observation from earlier same-day historical readings.

3. The AID-2026-492 work-item manifest and prompt snapshot.

4. This session-evidence record.

5. A proposed nine-column INDEX registration row.

This record describes AI-visible author-side output, not independently verified repository application. Local execution, final file hashes, prompt byte count, blob pin, session identifier backfill, and independent review remain pending.
