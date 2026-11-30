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
        - "14-ai-development/work-items/AID-2026-462/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Reconstructed implementation prompt snapshot. Original prompt transmission provenance is NOT_VERIFIED. The snapshot is not frozen, has not received independent review, and has not received Owner acceptance. Its reconstructed content must not be represented as the original executed prompt."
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
    canonical_scope: "Reconstructed implementation prompt snapshot for work item AID-2026-462 and PR #1812. Not the verified original executed prompt."
    canonical_scope_id: "ai-development/aid-2026-462-prompt-v1"
    canonical_scope_keywords:
      - "AID-2026-462"
      - "PR #1812"
      - "Session Evidence"
      - "reconstructed prompt"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# RECONSTRUCTED SNAPSHOT — AID-2026-462 / PR #1812

**Snapshot status:** RECONSTRUCTED_NOT_FROZEN  
**Executed prompt provenance:** NOT_VERIFIED  
**Original implementing session:** NOT_RECORDED  
**Tracking Issue:** #1350  
**Pull request:** #1812  
**Base branch:** `main`

This document is a reconstructed snapshot of the implementation task represented by PR #1812. It is not asserted to be the original prompt transmission or an exact copy of the original prompt bytes.

## Task

Correct the residual Session Evidence parser and historical Issue mapping defects in:

- `scripts/governance/session_evidence/validate.py`
- `tests/session_evidence/test_validate.py`

The implementation must make evidence reference parsing robust to Markdown formatting, distinguish canonical issue declarations from aliases, and apply the historical Issue mapping rule before attempting to parse evidence paths.

The work is associated with Issue #1350. Issue #1350 predates the effective timestamp:

`AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC=2026-12-01T00:00:00Z`

It is therefore a historical Issue for this validation rule.

## Required implementation behavior

### 1. Evidence reference parsing

Update evidence reference line parsing to:

- Support indented fenced code blocks.
- Mask inline code so text inside inline code is not incorrectly interpreted as an evidence reference declaration.
- Preserve the existing duplicate evidence reference detection behavior.
- Avoid introducing false evidence references from Markdown formatting or code examples.

### 2. Canonical issue declaration counting

Separate canonical `Related issue(s)` declarations from aliases.

In particular:

- Count the canonical `Related issue(s)` field according to the repository's validation rules.
- Do not treat `Owning Issue` as a canonical `Related issue(s)` declaration.
- Preserve the intended handling of aliases without allowing an alias to satisfy or duplicate the canonical declaration requirement.

### 3. Historical Issue mapping

Apply the historical Issue rule before parsing evidence paths.

For Issue #1350:

- Treat the Issue as historical because it predates `2026-12-01T00:00:00Z`.
- Require the mapping status `LEGACY_UNDECLARED`.
- Require the evidence reference value `N/A`.
- Do not parse `N/A` as an evidence path.
- Do not require a current Session Evidence declaration for this historical Issue.

The expected mapping row is:

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| #1350 | LEGACY_UNDECLARED | N/A |

### 4. Regression coverage

Add or update tests in `tests/session_evidence/test_validate.py` to cover:

- Indented fenced blocks during evidence reference parsing.
- Inline-code masking during evidence reference parsing.
- Canonical `Related issue(s)` declaration counting independently of aliases.
- `Owning Issue` not being counted as a canonical declaration.
- Historical `LEGACY_UNDECLARED` mapping validation requiring `N/A` before evidence path parsing.
- Continued detection of duplicate evidence references.

Preserve existing validator behavior outside the intended corrections.

## Constraints

- Keep the implementation changes scoped to:
  - `scripts/governance/session_evidence/validate.py`
  - `tests/session_evidence/test_validate.py`
- Do not change GitHub Actions workflows.
- Do not change branch protection, rulesets, or required contexts.
- Do not change work-item claim authority, claim refs, or the work-item claims registry.
- Do not rewrite Issue #1350 or alter its historical status.
- Do not represent Issue #1350 as subject to the Session Evidence effective-time requirements.
- Do not fabricate an implementing session identifier, original prompt bytes, session reference, or prompt transmission provenance.
- Do not claim CI success based only on local test execution.
- Do not claim merge, independent review, or Owner acceptance unless separately verified.

## Acceptance criteria

The implementation is acceptable for this task when all of the following are true:

1. Evidence reference parsing supports indented fenced blocks.
2. Inline code is masked during evidence reference parsing.
3. Canonical `Related issue(s)` declarations are counted separately from aliases.
4. `Owning Issue` is not treated as a canonical `Related issue(s)` declaration.
5. Historical `LEGACY_UNDECLARED` mapping rows require `N/A` before evidence paths are parsed.
6. Duplicate evidence reference detection remains intact.
7. Regression tests cover the corrected behavior.
8. The Session Evidence validator test suite completes with the measured result:
   `tests.session_evidence.test_validate = 134 tests OK`.
9. The PR precheck test suite completes with the measured result:
   `scripts.ci.test_precheck_pr_body = 25 tests OK`.
10. The manifest blob pin audit completes with the measured result:
    `manifests=225 pins=394 mismatches=0 errors=0`.

## Recorded implementation measurements

- `scripts/governance/session_evidence/validate.py`: +501/-104
- `tests/session_evidence/test_validate.py`: +212
- `python -m unittest tests.session_evidence.test_validate` -> 134 tests OK
- `python -m unittest scripts.ci.test_precheck_pr_body` -> 25 tests OK
- `manifest_blob_pin_tool audit` -> manifests=225 pins=394 mismatches=0 errors=0

These are local measurements recorded for the PR. They are not a claim that GitHub Actions passed.

## Provenance statement

This is a reconstructed implementation prompt snapshot based on the task requirements and implementation facts available during work-item registration. The exact original prompt bytes and the original implementing AI session were not verified.

- `executed_prompt_provenance`: NOT_VERIFIED
- `implementing_ai_session`: NOT_RECORDED
- `session_reference_status`: NOT_RECORDED
