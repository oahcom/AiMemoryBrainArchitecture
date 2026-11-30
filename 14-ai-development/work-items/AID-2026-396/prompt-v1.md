---
document_metadata:
  domain: ai-development
  role: reference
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
      last_verification_note: "Implementation and test results are operator-supplied; independent reproduction and review are not claimed."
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
    canonical_scope: "Task input for AID-2026-396: offline Session Evidence PR-body preflight."
    canonical_scope_id: "ai-development/aid-2026-396-prompt"
    canonical_scope_keywords:
      - "AID-2026-396"
      - "Session Evidence"
      - "PR body preflight"
      - "offline validation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-396-PROMPT v1 — Offline Session Evidence PR-body preflight

## Authoritative task

Repository: `oahcom/AiMemoryBrainArchitecture`

Base branch: `main`

Base commit:

`148655417d42c5da63180af9d178deda7c33112c`

Implement an offline preflight for the existing Session Evidence pull-request body validation contract.

The implementation already exists and has been tested. This record preserves its intended behavior and scope.

## Problem statement

Four pull requests consumed the following CI rounds on 2026-11-29:

| Pull request | CI rounds |
|---|---:|
| #1581 | 3 |
| #1593 | 6 |
| #1620 | 3 |
| #1645 | 2 |

Every lost round resulted from pull-request body formatting or bookkeeping failures rather than implementation logic failures.

The failures included:

- Missing per-Issue mapping tables.
- Missing mapping rows for Related Issues.
- Mapping rows for Issues not declared under Related Issues.

These failures were not discoverable locally before a pull request existed.

## Required implementation

Add exactly two new files:

1. `scripts/ci/precheck_pr_body.py`
2. `scripts/ci/test_precheck_pr_body.py`

Do not modify existing files.

### 1. Offline preflight

Implement a command-line preflight that determines whether a proposed pull-request body satisfies the existing Session Evidence body-parsing requirements.

The preflight must:

- Operate without network access.
- Import the real parser and validator functions from `scripts/governance/session_evidence/validate.py`.
- Reuse `_extract_field`.
- Reuse `_parse_status`.
- Reuse `_parse_reference_lines`.
- Reuse `_validate_regular_file`.
- Reuse `parse_related_issues`.
- Reuse `parse_pr_issue_table`.
- Check every declared evidence path against the local working tree.
- Require every evidence path to resolve to a regular, non-empty file.
- Read the work-item claim ledger from `refs/remotes/origin/work-item-claims` at `14-ai-development/work-items/registry/work-item-claims.yaml` when that ref exists.
- Report violations individually, with one line per violation.
- Return exit code 0 for a conformant body.
- Return exit code 1 when violations exist.

The preflight must not reimplement the authoritative parsing rules or claim to replace the CI gate.

### 2. CLI

Support exactly these documented options:

- `--body`
- `--work-item`
- `--pull-request`
- `--repo-root`

The command must be usable against a local repository checkout without GitHub API access.

### 3. Regression tests

Add eleven tests in:

`scripts/ci/test_precheck_pr_body.py`

Cover the preflight's conformant and nonconformant behavior, including parser integration, evidence-path validation, and claim-ledger handling.

## Measured verification

The operator reports the following test execution:

```text
$ python -X utf8 -m unittest scripts.ci.test_precheck_pr_body
Ran 11 tests in 8.715s
OK
```

## Negative controls

The following real pull-request bodies were submitted to the CLI.

| Input | Exit code | First output line |
|---|---:|---|
| Missing mapping table | 1 | `ISSUE_MAPPING: PR description: missing per-Issue mapping table` |
| `#1128, #1139` on one line with a two-row mapping table | 1 | `ISSUE_MAPPING_MISSING: no mapping row for issue(s) 1139` |
| First Related Issues section declares one Issue while the table contains two rows | 1 | `ISSUE_MAPPING_EXTRA: mapping contains issue(s) not listed under Related Issues: 1139` |
| `YES` with `N/A` as the evidence cell | 1 | `ISSUE_MAPPING: Issue #1128: YES requires evidence references` |

## Positive control

The real body of PR #1620, which the authoritative gate accepted on the measurement date, was submitted to the CLI.

Result:

```text
rc=0
LOCAL PR BODY PREFLIGHT: PASS (body parsing and local evidence paths only)
```

## Related Issues boundary

Issue #1684 is the Issue this change answers and records the still-real limitation: the authoritative parser rejects an issue-free PR body. This implementation does not change that behavior.

## Scope limitations

- No existing authoritative Session Evidence validator is modified.
- No GitHub workflow is modified.
- No branch protection or required context is changed.
- No network access is introduced into the preflight.
- No Issue number is invented.
- No independent review is claimed.
- No Owner acceptance is claimed.
- The work item remains IN_PROGRESS pending integration, independent review, and acceptance.
