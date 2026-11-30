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
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-389/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Executed-prompt provenance and implementation-session identity have not been independently established."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Task input and implementation requirements for AID-2026-389."
    canonical_scope_id: "ai-development/aid-2026-389-prompt"
    canonical_scope_keywords:
      - "AID-2026-389"
      - "Session Evidence"
      - "historical Issue"
      - "offline PR-body preflight"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Task: Enforce historical-Issue mapping in the offline PR-body preflight

## Repository and work-item identity

Repository: `oahcom/AiMemoryBrainArchitecture`

Work item: `AID-2026-389`

Related Issue: #1716

Pull request: #1734

Branch: `fix/preflight-historical-issue`

Base branch: `main`

## Problem statement

The repository has an authoritative Session Evidence CI gate and an
offline pull-request-body preflight.

The preflight validates the Session Evidence sections and Issue mapping
table before a pull request reaches CI. It reuses the existing parser and
validation contract but previously did not enforce the historical-Issue
mapping rule.

The effective-time boundary is:

`AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC=2026-12-01T00:00:00Z`

On 2026-11-30, Issues created before this effective instant are historical.
Their mapping must be:

- Issue AI-assisted work: `LEGACY_UNDECLARED`
- Evidence refs for this Issue: `N/A`

The previous preflight could accept `YES` together with a real evidence
path for a historical Issue. The authoritative CI gate subsequently
rejected that body with an error equivalent to:

`MISSING: Issue #1684: undeclared historical Issue must use LEGACY_UNDECLARED and N/A`

This discrepancy caused avoidable CI failures and a full CI round for
PR #1691.

## Required behavior

Extend `scripts/ci/precheck_pr_body.py` to enforce the same effective-time
boundary as the authoritative Session Evidence gate.

1. Read `AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC` from the environment.
2. Use `2026-12-01T00:00:00Z` as the default when the variable is absent.
3. Compare the effective instant with the current time using timezone-aware
   UTC datetime handling.
4. While the effective instant is in the future, treat Issues as
   historical for this rule.
5. Require every historical Issue mapping to use `LEGACY_UNDECLARED`
   and `N/A`.
6. Emit `ISSUE_MAPPING_HISTORICAL_RULE` when a historical Issue has an
   incompatible mapping status or evidence cell.
7. Once the effective instant has passed, do not assume an Issue is
   historical or non-historical. The offline preflight cannot determine
   an Issue's creation date without network access. Report the missing
   historical-Issue determination input instead of accepting either
   mapping status.
8. Preserve the existing CLI interface. The environment variable is the
   only new configuration input; no new required CLI argument is allowed.
9. Preserve existing parser behavior, validation behavior, and exit-code
   semantics.

## Network and authority constraints

The preflight must perform no network access.

It must not query GitHub, retrieve Issue metadata, inspect Issue creation
timestamps remotely, or introduce an API dependency.

The offline limitation after the effective instant is intentional.
The preflight must fail closed when it lacks the information needed to
determine historical status. It must not manufacture a determination or
silently accept an ambiguous mapping.

The authoritative Session Evidence CI gate remains authoritative.
This change must not weaken, replace, or modify that gate.

## Scope

Only these existing implementation files are in scope:

- `scripts/ci/precheck_pr_body.py`
- `scripts/ci/test_precheck_pr_body.py`

The implementation must not add new runtime dependencies or change the
required command-line arguments.

Regression tests must cover the historical mapping behavior and preserve
existing conformant and nonconformant input behavior.

## Out of scope

- Modifying the authoritative Session Evidence gate.
- Modifying GitHub workflows or branch protection.
- Changing required CI contexts.
- Changing the Session Evidence policy or its effective-time boundary.
- Adding GitHub API calls or other network access.
- Adding a new required CLI argument.
- Resolving Issue creation dates through an external service.
- Changing work-item claim ownership or registration policy.
- Changing runtime authorization or security boundaries.

## Acceptance criteria

- The preflight reads `AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC`.
- The default is `2026-12-01T00:00:00Z`.
- Before the effective instant, historical Issues require
  `LEGACY_UNDECLARED` and `N/A`.
- Incompatible historical mappings emit `ISSUE_MAPPING_HISTORICAL_RULE`.
- After the effective instant, missing historical-Issue determination
  input is reported rather than accepting either mapping status.
- The preflight performs no network access.
- No new required CLI argument is introduced.
- The existing test suite passes.
- Real PR-body positive and negative controls demonstrate the intended
  behavior.
