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
      last_verification_note: "Records only the five local commands and results supplied for PR #1876. It does not assert PR CI completion, independent review, Owner acceptance, or merge."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Session Evidence — AID-2026-487

## Session role / use case

The AI session acted as the implementation engineer for the salvaged
base-tree ownership preflight work in `oahcom/AiMemoryBrainArchitecture`.
The replacement pull request is #1876, on branch
`fix/1772-preflight-base-ownership-r2`, with base commit
`3d39fdedb59f06a4d7568d8849ee3bcc98b0317f` and head commit
`ccd10125a921617b0b0abbca0e4d152f76b82bcd`. The implementation scope
contains only `scripts/ci/precheck_pr_body.py` and
`scripts/ci/test_precheck_pr_body.py`. The work addresses base-tree ownership
preflight only and does not provide the A+B dual-authority consistency
guarantee associated with Issue #1823.

## Actual AI input

The task was to retain the independent implementation and regression tests
salvaged from the closed PR #1852, revalidate the base-tree ownership behavior
against the current `origin/main`, and continue in the new PR #1876.

The supplied constraints required the manifest schema v2 fields, repository
documentation-management compliance, valid prompt blob-pin fields, and a
session-evidence section whose `## AI-visible output` contains substantive
body text before any following heading. The PR body must use the repository's
required attribution labels and per-issue mapping table.

The task also supplied the five local commands and their observed results.
Only those executions are recorded below. No additional test, CI, review,
acceptance, or merge result is inferred.

## AI-visible output

The following five commands were reported as actually executed for the
replacement PR branch. All five returned exit code 0. Their recorded results
are limited to the outputs supplied for this session; they do not establish
that hosted PR CI has completed or that the PR has been reviewed, accepted,
or merged.

### 1. PR-body preflight regression tests

Command:

```text
python -X utf8 -m scripts.ci.test_precheck_pr_body
```

Observed result: 33 tests, `OK`, exit 0. The final output line was:

```text
LOCAL PR BODY PREFLIGHT: PASS (...)
```

### 2. Incremental document-management check

Command:

```text
python -X utf8 scripts/check_document_management.py --require-changed origin/main
```

Observed result:

```text
PASS (incremental): no GOV-DOC-002 violations; 1204 classified, 365 unclassified
```

Exit code: 0.

### 3. Manifest blob-pin check

Command:

```text
python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit ccd10125a921617b0b0abbca0e4d152f76b82bcd
```

Observed result:

```text
manifests=255 pins=757 ok=757 mismatch=0 path_missing=0 incomplete=0 unbound=0 excluded=0 invalid=0
ledger_violations=0
```

Exit code: 0.

### 4. Repository hygiene check

Command:

```text
python -X utf8 scripts/ci/check_repository_hygiene.py --base 3d39fdedb59f06a4d7568d8849ee3bcc98b0317f --head ccd10125a921617b0b0abbca0e4d152f76b82bcd
```

Observed result:

```text
review_contract_new_findings=0
review_contract_baseline_growth=0
```

Exit code: 0.

### 5. A claim creation and B projection repair

Command:

```text
python -X utf8 scripts/ci/claim_work_item.py --id AID-2026-487 --pull-request 1876 --repository oahcom/AiMemoryBrainArchitecture --source-branch fix/1772-preflight-base-ownership-r2 --repair-projection
```

Observed result:

```text
CLAIMED AID-2026-487; existing A authority; B projection updated
```

Exit code: 0.

## Execution boundary

The replacement PR contains only these two implementation files:

- `scripts/ci/precheck_pr_body.py`
- `scripts/ci/test_precheck_pr_body.py`

The five recorded commands establish the local regression-test result, the
incremental document-management result, the manifest blob-pin result, the
repository-hygiene result, and the claim/projection command result stated
above. They do not establish hosted PR CI completion, independent review,
Owner acceptance, or merge.

This PR implements base-tree ownership preflight only. It does not claim to
provide the A+B dual-authority consistency guarantee associated with Issue
#1823.
