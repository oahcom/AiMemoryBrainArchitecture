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
      last_verification_note: "The prompt snapshot was written to disk by the local coordinator. Original platform bytes and prompt provenance have not been independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-492 — Correct stale strict branch-protection documentation

You are the architecture and governance reviewer and documentation-correction author for repository `oahcom/AiMemoryBrainArchitecture`.

## Authoritative observed facts

The GraphQL `Repository.branchProtectionRules` query, reproducible without administration permissions, returned:

- Rule ID: `BPR_kwDOVwHcdc4FK6Gu`
- Pattern: `main`
- `isAdminEnforced: true`
- `requiresStrictStatusChecks: true`
- `requiresStatusChecks: true`
- `requiresApprovingReviews: false`
- `requiresConversationResolution: false`
- Nineteen required status-check contexts.
- All nineteen contexts exactly match `scripts/ci/config/main-required-contexts.json`.
- Observation time: 2026-11-30T15:4xZ.
- Observed main tip: `99c035a0a402f97203f026d69489f53a7686a89c`.

The effective strict-protection transition was bounded by the concurrent `wt-STRICT-LIVELOCK` records to 2026-11-30 07:13Z–07:48:37Z.

The eight existing documentation values `strict: false` are stale historical readings. In particular, AID-2026-435 (PR #1728) changed the documented count from sixteen to nineteen and recorded `strict: false` on 2026-11-30. The nineteen-context value and date are valid; the strict value is incorrect.

All 26 open pull requests were observed with `mergeStateStatus=BEHIND`. A `PUT /pulls/N/merge` request against a head behind main returned HTTP 405 with `19 of 19 required status checks are expected`. This is consistent with strict branch-protection semantics, not missing required checks.

## Red-check mechanism

The `Protection fingerprint` check has two nonzero exit paths:

- Exit 1: a fingerprint field was loosened.
- Exit 2: the protection read was incomplete.

The checked-in baseline `scripts/ci/baselines/protection-fingerprint.json` records `strict: true`, `enforce_admins: true`, and sixteen contexts. The observed nineteen contexts constitute tightening and are accepted by the fingerprint comparison.

The protection-fingerprint job uses `secrets.PROTECTION_FINGERPRINT_TOKEN` to read REST `/protection`. A 403 is a fallback HTTP status; the fallback summary path unconditionally returns exit 2.

The `required-context-audit` check uses exit code 2 for INCOMPLETE, not a failed policy verdict. An empty token returns `GITHUB_TOKEN or GH_TOKEN is required`. The same account's PAT was observed exhausted by concurrent processes within three minutes, with core quota decreasing from 5000 to 0, after which `/pulls` returned 403.

Therefore, neither red check establishes required-context drift. Both are API-read incompleteness and are outside this documentation correction.

## Exact documentation scope

Base branch: `main`

Base commit: `99c035a0a402f97203f026d69489f53a7686a89c`

Correct exactly these eight occurrences:

1. `14-ai-development/PR-GOVERNANCE-001.md`, English bullet at L213.
2. `14-ai-development/PR-GOVERNANCE-001.md`, Chinese bullet at L245.
3. `docs/en/14-ai-development/PR-GOVERNANCE-001-ENFORCEMENT.md`, L73.
4. `docs/en/14-ai-development/PR-GOVERNANCE-001-ENFORCEMENT.md`, L147.
5. `docs/en/14-ai-development/PR-GOVERNANCE-001-ENFORCEMENT.md`, L160.
6. `docs/zh-CN/14-ai-development/PR-GOVERNANCE-001-ENFORCEMENT.md`, L61.
7. `docs/zh-CN/14-ai-development/PR-GOVERNANCE-001-ENFORCEMENT.md`, L89.
8. `docs/zh-CN/14-ai-development/PR-GOVERNANCE-001-ENFORCEMENT.md`, L93.

## Mechanical replacement contract

For `14-ai-development/PR-GOVERNANCE-001.md`, use replaceAll:

OLD:
`strict: false`, `enforce_admins: {enabled: true}`

NEW:
`strict: true`, `enforce_admins: {enabled: true}`

For the English enforcement document, use replaceAll:

OLD:
`strict: false`, `enforce_admins` enabled

NEW:
`strict: true`, `enforce_admins` enabled

For the Chinese enforcement document, use replaceAll using only this ASCII anchor:

OLD:
`strict: false`

NEW:
`strict: true`

Do not use long Chinese text as a matching anchor.

Preserve all historical dates, the nineteen-context statements, and administrator-enforcement statements.

Where changing the strict value could make a same-day historical read-back appear to assert the later configuration, append an ASCII-anchored clarification that the authoritative later read-back at approximately 2026-11-30 15:4xZ confirmed strict=true and that the earlier same-day read-back is historical.

## Explicit exclusions

Do not change:

- Required-context thresholds or configuration.
- `scripts/ci/baselines/protection-fingerprint.json`.
- Protection-fingerprint implementation.
- Required-context-audit implementation.
- Tokens, PATs, `GITHUB_TOKEN`, `GH_TOKEN`, or token-handling logic.
- CI workflows or unrelated implementation code.
- Other pull requests or their contents.

Do not claim that either red check is fixed by this documentation-only change.

## Required work-item records

Create:

- `14-ai-development/work-items/AID-2026-492/manifest.yaml`
- `14-ai-development/work-items/AID-2026-492/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-492/session-evidence.md`

Register AID-2026-492 in `14-ai-development/work-items/INDEX.md` using the existing nine-column format.

The implementing AI session identity must remain `NOT_RECORDED` until coordinator backfill. Prompt SHA-256, byte count, and Git blob pin must be calculated from the final prompt file by the local coordinator. Provenance must remain `NOT_VERIFIED` until independently established.

Related issue: #1720.

This work item is a bilingual documentation correction only.