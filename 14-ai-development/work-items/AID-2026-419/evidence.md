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
        - "14-ai-development/work-items/AID-2026-419/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "This record preserves supplied implementation and local test evidence. It does not claim independent re-execution, successful full CI, independent review, Owner acceptance or merge."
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
    canonical_scope: "AID-2026-419 evidence record for PR #1677 path claim extraction correction and regression tests."
    canonical_scope_id: "ai-development/aid-2026-419-evidence-record"
    canonical_scope_keywords:
      - "AID-2026-419"
      - "Issue #1674"
      - "PR #1677"
      - "path claim extraction"
      - "evidence record"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-419 Evidence Record

## Baseline

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `354da02344df825d4eafe7aafff7552595c2bb45`
- Pull request: #1677
- Head branch: `fix/pr-body-path-claim-separators`
- Related Issue: #1674
- Work item: AID-2026-419

## Scope

Correct path claim tokenization so that Markdown and HTML separators do not merge independent repository paths into one extracted claim.

The implementation is confined to:

- `scripts/ci/check_pr_body_path_claims.py`
- `scripts/ci/test_check_pr_body_path_claims.py`

The change does not alter downstream Git tree verification, missing-path violation semantics, line-range validation, section-heading validation, fenced-code exclusion or claim-verification policy.

## Implementation evidence

The supplied complete implementation diff relative to `origin/main` contains exactly two files.

### Path extraction correction

`scripts/ci/check_pr_body_path_claims.py` replaces the permissive path-component blacklist with an explicit filename character allowlist.

The change prevents Markdown backticks, full-width punctuation and HTML line-break tags from being consumed as filename characters or path separators.

The supported filename characters remain:

- `-`
- `_`
- `.`
- `~`
- `@`
- `+`
- `(`
- `)`
- `[`
- `]`
- `{`
- `}`

The following extraction forms remain supported:

- `path:line`
- `path:line-end`
- `path §section`

Inline backticks do not exempt a path from verification. A single backticked path remains one path claim.

### Regression tests

`scripts/ci/test_check_pr_body_path_claims.py` adds six regression tests covering:

1. HTML `<br>` separation.
2. HTML `<br/>` separation.
3. HTML `<br />` separation.
4. Full-width semicolon separation.
5. A single backticked path remaining one claim.
6. Preservation of existing path syntax and supported filename characters.

## Local test evidence

The supplied local execution was:

- Working directory: `scripts/ci`
- Command: `python -m unittest test_check_pr_body_path_claims -v`
- Result: `Ran 19 tests`
- Final status: `OK`

This is local unittest evidence. It is not a CI run and does not establish that all PR checks pass.

## Repository hygiene evidence

The supplied branch history records the merge of `origin/main` at:

`96ddddb3725316a69c3cfd66e50db80f5ff61174`

This merge addressed the previously reported `Repository hygiene (hard gate)` violation:

`DECLARED CHECK CONTEXTS: VIOLATION`

The previously remaining reported failure was:

`Session Evidence: MISSING: PR: missing Session evidence reference(s)`

The PR body and session-evidence registration are prepared to address that missing reference. Successful execution of the final Session Evidence gate is not asserted here.

## Related Issue declaration status

Issue #1674:

- Title: `[CI] Fix Markdown and HTML separator handling in PR body path claims`
- Creation time: `2026-11-29T09:22:43Z`
- Issue body: contains no AI-assisted declaration.
- Session Evidence effective time: `2026-12-01T00:00:00Z`.

Issue #1674 predates the effective time and has no declaration. Its required PR per-Issue mapping is therefore:

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1674 | LEGACY_UNDECLARED | N/A |

The PR-level AI-assisted declaration and session-evidence reference are separate from the historical Issue-level declaration. The former does not retroactively change the latter.

## Session and prompt provenance

The implementing session is identified in the manifest and session-evidence document using `6b0bf4d2-4438-83ec-a535-c38bcf9ea926`.

The complete prompt snapshot is:

`14-ai-development/work-items/AID-2026-419/prompt-v1.md`

Its full-file SHA-256 is `d3667fac173d45923132d381a6961bca955350867f57effc2865083194cf3b38`, its Git blob OID is `c9daf9b7089960cf2f4588616012b057ce9f8b43`, and its byte count is 2754. These pins identify the committed snapshot bytes.

Prompt provenance remains `NOT_VERIFIED`. The snapshot's existence and recorded task declaration do not independently prove platform-side prompt identity or execution provenance.

## Outstanding states

| Item | State |
|---|---|
| Supplied implementation | IMPLEMENTED |
| Local unittest result | 19 tests; OK |
| Full CI | PENDING |
| Final Session Evidence gate | PENDING |
| Independent exact-Head review | PENDING |
| Reviewer identity | NOT_ASSIGNED |
| Owner acceptance | NOT_ASSIGNED |
| Merge | NOT_ESTABLISHED |

## Evidence limitations

This record distinguishes supplied execution facts from this implementing AI session's own outputs.

No CI success is asserted. No independent review or Owner acceptance is asserted. No merge is asserted. These states must be updated only when their respective authoritative evidence is available.
