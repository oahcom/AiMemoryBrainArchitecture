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
        - "14-ai-development/work-items/AID-2026-396/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Measurements are operator-supplied execution results; independent reproduction and review are not claimed."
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
    canonical_scope: "Execution and audit evidence for AID-2026-396."
    canonical_scope_id: "ai-development/aid-2026-396-execution-evidence"
    canonical_scope_keywords:
      - "AID-2026-396"
      - "offline preflight"
      - "Session Evidence"
      - "negative controls"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-396 — implementation evidence

## Finding

Pull-request body formatting and bookkeeping failures consumed CI rounds across four pull requests on 2026-11-29.

The observed counts were:

| Pull request | CI rounds |
|---|---:|
| #1581 | 3 |
| #1593 | 6 |
| #1620 | 3 |
| #1645 | 2 |
| Total | 14 |

Every lost round was attributed to body-format or bookkeeping failures rather than implementation logic failures.

The new offline preflight detects the relevant failures before a pull request is opened.

## Implementation

Exactly two production/test files are added:

- `scripts/ci/precheck_pr_body.py`
- `scripts/ci/test_precheck_pr_body.py`

The preflight imports the existing authoritative Session Evidence parsing and validation functions.

It does not create a second implementation of the parser contract.

The preflight validates:

- Pull-request body fields.
- Related Issue declarations.
- Per-Issue mapping tables.
- AI-assisted work declarations.
- Session evidence references.
- Local evidence-file existence and regular-file requirements.
- The work-item claim ledger from the remote-tracking ref when available.

The implementation is offline and does not make GitHub API requests.

## Test evidence

Operator-reported command:

```text
python -X utf8 -m unittest scripts.ci.test_precheck_pr_body
```

Result:

```text
Ran 11 tests in 8.715s
OK
```

## Negative controls

Four real negative-control bodies were evaluated.

| Negative control | Exit code | First output line |
|---|---:|---|
| Missing mapping table | 1 | `ISSUE_MAPPING: PR description: missing per-Issue mapping table` |
| Two Issues on one Related Issues line with a two-row mapping table | 1 | `ISSUE_MAPPING_MISSING: no mapping row for issue(s) 1139` |
| One declared Related Issue with an extra mapping row | 1 | `ISSUE_MAPPING_EXTRA: mapping contains issue(s) not listed under Related Issues: 1139` |
| `YES` with `N/A` evidence | 1 | `ISSUE_MAPPING: Issue #1128: YES requires evidence references` |

These reproduce the categories of formatting and bookkeeping failures that caused previously lost CI rounds.

## Positive control

The real body of PR #1620 was submitted to the preflight.

The authoritative gate accepted that body on the measurement date.

Operator-reported result:

```text
rc=0
LOCAL PR BODY PREFLIGHT: PASS (body parsing and local evidence paths only)
```

## Related Issue parser limitation

Issue #1684 is the Issue this change answers. It records the still-real parser limitation that rejects an empty Related Issues list and empty mapping table. This change does not alter that parser contract.

## Scope and non-claims

- No existing validator implementation is modified.
- No authoritative CI behavior is changed.
- No workflow, required context, or branch-protection configuration is changed.
- No network access is introduced.
- No claim is made that the preflight proves full CI acceptance.
- No independent review is claimed.
- No Owner acceptance is claimed.

The reported test and control results have not been independently reproduced.
