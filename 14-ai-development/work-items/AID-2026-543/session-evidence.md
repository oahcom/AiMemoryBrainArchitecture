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
      last_verification_note: "The implementation scope, prompt snapshot identity and local test measurements are recorded from the supplied task materials. Prompt provenance is NOT_VERIFIED; independent review, corrected-head CI and Owner acceptance are not asserted."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-543 Session Evidence

## Session role / use case

IMPLEMENTER — salvage and rebuild the bounded GitHub API retry and
transient-error classification implementation on the current `main` baseline.
Preserve fail-closed behavior, existing merge-group coverage判定条件,
baselines and workflow behavior.

The work is carried by PR #1864 in `oahcom/AiMemoryBrainArchitecture`,
branch `fix/api-read-resilience-v2`, targeting `main`. The recorded base
commit is `6e82646728e5d2e65c4fa92666fc431954878b35`.

This is a new work item and PR carrying forward the independently useful
API resilience changes identified in the SALVAGE closure of PR #1858.
The old PR was closed because its branch mixed the implementation with
checker changes already made on `main`. The implementation was therefore
rebuilt on the current baseline rather than proposing the old branch for
direct merge.

The PR work was initially registered under AID-2026-522. Its claim's
create-only B ledger row was created before the PR existed, leaving
`pull_request` as null and causing the work-item uniqueness gate to reject
the claim because it did not identify the current PR. The work was therefore
re-claimed under AID-2026-543 with PR #1864 supplied at claim creation.
The old AID-2026-522 claim ref remains unchanged; it was not deleted or
modified.

## Actual AI input

The executed prompt snapshot is committed at
`14-ai-development/work-items/AID-2026-543/prompt-v1.md`. Its recorded
identity is 57,101 bytes, SHA-256
`c8b863353b4a6bb3446f262f263cd9d5685e0449306056f5e3a02925d8006b07`,
Git blob `9eb810c3f9da838d5f25f2863596e4da214badff`. The prompt snapshot
contains the task materials supplied for this implementation. Its
platform-transmitted provenance is recorded as `NOT_VERIFIED`.

The task input required a bounded retry policy for `_request_json()` in
`scripts/governance/session_evidence/validate.py`, preserving immediate
failure for permanent 4xx responses and fail-closed behavior after retry
exhaustion. It also required separate classification of merge-group
protection 403 rate-limit exhaustion as `INCOMPLETE RATE_LIMITED`, while
preserving the existing `[5, 15, 45]` retry delays and four total calls.

The requested implementation boundaries were explicit: do not change
coverage判定条件, expand a baseline, or modify a workflow. Regression
coverage was required for transient incomplete reads, retryable server
errors, permanent client errors and protection rate-limit classification.

## AI-visible output

The implementation output rebuilt on the new baseline consists of these
changes:

- `scripts/governance/session_evidence/validate.py`:
  `_request_json()` uses a maximum of four attempts, with three
  exponential-backoff retries and jitter. The configured values are
  `API_MAX_ATTEMPTS=4`, `API_RETRY_BASE_SECONDS=0.5` and
  `API_RETRY_JITTER_RATIO=0.25`. It retries transient
  `http.client.IncompleteRead` / `HTTPException`, `OSError`,
  `TimeoutError`, `URLError` and HTTP 429/5xx failures. Other 4xx responses
  fail immediately. Exhaustion raises `IncompleteValidationError`; the
  diagnostic identifies the endpoint, HTTP status when available,
  `attempt N/4` and a bounded exception summary of no more than 300
  characters. The `gh_api()` pagination read path uses the same bounded
  retry policy.
- `scripts/ci/check_merge_group_coverage.py`:
  adds `ProtectionRateLimitedError` so a protection API 403 identified as
  rate-limit exhaustion is reported as `INCOMPLETE RATE_LIMITED`. The
  existing `[5, 15, 45]` backoff and four total fetch attempts are retained.
  HTTP 429/5xx responses receive bounded retries; other 4xx responses do
  not.
- `scripts/ci/test_check_merge_group_coverage.py`:
  adds four offline regression tests covering 403 rate-limit
  classification, ordinary 403 handling, HTTP 429 and HTTP 5xx behavior.
- `tests/session_evidence/test_validate_api_retry.py`:
  adds four tests covering transient `IncompleteRead` recovery,
  `IncompleteRead` exhaustion and fail-closed behavior, retry after HTTP
  5xx, and immediate failure for HTTP 404.

The following local test commands and results were reported on the new
baseline:

```text
python -m unittest tests.session_evidence.test_validate
Ran 158 tests in 0.261s | OK
```

```text
python -m unittest tests.session_evidence.test_validate_api_retry
Ran 4 tests in 0.005s | OK
```

```text
python -m unittest discover -s scripts/ci -p "test_check_merge_group_coverage.py"
Ran 24 tests in 0.086s | OK
```

```text
python -m unittest discover -s tests/session_evidence -p "test_*.py"
Ran 253 tests in 1.590s | OK
```

## Execution boundary

The implementation change set is limited to:

- `scripts/governance/session_evidence/validate.py`
- `scripts/ci/check_merge_group_coverage.py`
- `scripts/ci/test_check_merge_group_coverage.py`
- `tests/session_evidence/test_validate_api_retry.py`

The accompanying work-item records are:

- `14-ai-development/work-items/AID-2026-543/manifest.yaml`
- `14-ai-development/work-items/AID-2026-543/session-evidence.md`
- `14-ai-development/work-items/AID-2026-543/prompt-v1.md`
- `14-ai-development/work-items/INDEX.md`

This work adds bounded retries and transient-error classification only.
It does not change coverage判定条件, expand a baseline, or modify a
workflow. The new branch was tested against base commit
`6e82646728e5d2e65c4fa92666fc431954878b35`.

The local test results above are recorded as reported execution results.
They do not assert corrected-head CI status, independent review, or Owner
acceptance. The implementing AI session identity is not recorded.
