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
    canonical_scope: "Execution and audit evidence for AID-2026-389."
    canonical_scope_id: "ai-development/aid-2026-389-execution-evidence"
    canonical_scope_keywords:
      - "AID-2026-389"
      - "historical-Issue mapping"
      - "Session Evidence"
      - "effective-time boundary"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---
# Implementation evidence — AID-2026-389

## Identity

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Work item: `AID-2026-389`
- Related Issue: #1716
- Pull request: #1734
- Branch: `fix/preflight-historical-issue`
- Base branch: `main`
- Base commit: `786e2af1d1c6e55f0250ccbf835e429aa578243f`

## Change summary

The offline Session Evidence PR-body preflight previously did not enforce
the historical-Issue mapping rule.

Before the effective instant, historical Issues must use
`LEGACY_UNDECLARED` with `N/A` evidence. The authoritative CI gate enforced
this requirement, but the offline preflight could accept an incompatible
`YES` mapping and a real evidence path.

This change brings the offline preflight into alignment with the
authoritative gate's effective-time behavior.

### Files modified

1. `scripts/ci/precheck_pr_body.py`
2. `scripts/ci/test_precheck_pr_body.py`

No new implementation files or runtime dependencies were introduced.

### Implementation behavior

The preflight now:

- Reads `AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC`.
- Uses `2026-12-01T00:00:00Z` when the environment variable is absent.
- Compares the configured instant with the current time.
- Before the effective instant, requires historical Issues to use
  `LEGACY_UNDECLARED` and `N/A`.
- Emits `ISSUE_MAPPING_HISTORICAL_RULE` for incompatible historical
  mappings.
- After the effective instant, reports missing historical-Issue
  determination input because Issue creation dates cannot be established
  by the offline tool.
- Preserves the existing CLI contract without introducing a new required
  argument.

The preflight performs no network access. The authoritative Session
Evidence gate remains unchanged and authoritative.

## Test evidence

The operator reports the following execution:

```text
$ python -X utf8 -m unittest scripts.ci.test_precheck_pr_body
Ran 19 tests in 5.033s
OK
```

<badge-placeholder/>

## Real PR-body controls

Four real PR-body controls were executed against the actual CLI.

| Body | Work item | PR | Exit | First line |
|---|---|---:|---:|---|
| Real #1691 body, #1684 mapped `LEGACY_UNDECLARED`, `N/A` | AID-2026-396 | 1691 | 0 | `LOCAL PR BODY PREFLIGHT: PASS` |
| Real #1712 body, #1134 mapped `LEGACY_UNDECLARED`, `N/A` | AID-2026-422 | 1712 | 0 | `LOCAL PR BODY PREFLIGHT: PASS` |
| #1691 body with #1684 mapped `YES` and a real evidence path | AID-2026-396 | 1691 | 1 | `ISSUE_MAPPING_HISTORICAL_RULE: Issue #1684 is historical before AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC (2026-12-01T00:00:00+00:00); …` |
| #1712 body with #1134 mapped `YES` and a real evidence path | AID-2026-422 | 1712 | 1 | `ISSUE_MAPPING_HISTORICAL_RULE: Issue #1134 is historical before AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC (2026-12-01T00:00:00+00:00); …` |

### Positive controls

The actual #1691 and #1712 bodies both passed when their historical
Issues were correctly declared as `LEGACY_UNDECLARED` with `N/A`.

### Negative controls

Both corresponding bodies failed when the historical Issue was incorrectly
mapped as `YES` with a real evidence path.

Both failures emitted `ISSUE_MAPPING_HISTORICAL_RULE` and returned exit
code 1.

## Defect closed

The previous preflight could accept a historical Issue as `YES` with a
real evidence path. The authoritative gate then rejected the same body:

```text
MISSING: Issue #1684: undeclared historical Issue must use LEGACY_UNDECLARED and N/A
```

This discrepancy cost PR #1691 a full CI round.

The new preflight detects the incompatible mapping locally, before the
pull request reaches the authoritative CI gate.

## Evidence limitations

All test and control results above are operator-reported measurements.
They have not been independently reproduced.

The evidence establishes the reported test execution and CLI control
results. It does not establish independent reviewer approval, AI session
identity, or executed-prompt provenance.

No Owner acceptance is asserted.
