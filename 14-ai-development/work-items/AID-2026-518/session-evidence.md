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
      last_verification_note: "The implementation scope, prompt snapshot identity and local test measurements are recorded from the task materials. Prompt provenance is NOT_VERIFIED; independent review, corrected-head CI and Owner acceptance are not asserted."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-518 Session Evidence

## Session role / use case

IMPLEMENTER — add bounded retries to the GitHub API read path used by the
Session Evidence validator, and distinguish exhausted merge-group protection
rate limits from other incomplete API reads. Preserve fail-closed behavior,
existing coverage判定条件, baselines and workflow behavior.

The work applies to PR #1858 in `oahcom/AiMemoryBrainArchitecture`,
branch `fix/api-read-resilience`, targeting `main`. The recorded base commit
is `3a73326baaf91999d14fbe94f49e28e4bbb425d1`; the first commit is
`eca2edb074d16f9b127a6bc8f32f22add2b2ac9b`.

## Actual AI input

The executed prompt snapshot is committed at
`14-ai-development/work-items/AID-2026-518/prompt-v1.md`. Its recorded
identity is 56,449 bytes, SHA-256
`bb2dc145e3339440151406cb75cd34b2a9b3b3e1c1a35952df2bd670111cf1bc`,
Git blob `0a3d3c0a1bf3e6610b0c03ace65e7977862bbbb2`. The prompt snapshot
contains the two task materials supplied for this implementation. Its
platform-transmitted provenance is recorded as `NOT_VERIFIED`.

The task input required a bounded retry policy for `_request_json()` in
`scripts/governance/session_evidence/validate.py`, preserving immediate
failure for permanent 4xx responses and fail-closed behavior after retry
exhaustion. It also required separate classification of merge-group
protection 403 rate-limit exhaustion as `INCOMPLETE RATE_LIMITED`, while
preserving the existing `[5, 15, 45]` retry delays and four total calls.

The requested implementation boundaries were explicit: do not change
coverage判定条件, expand a baseline, or modify a workflow. The task also
specified regression coverage for transient incomplete reads, retryable
server errors, permanent client errors and rate-limit exhaustion.

## AI-visible output

The implementation output recorded for PR #1858 consists of these changes:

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
  characters.
- `scripts/ci/check_merge_group_coverage.py`:
  adds `ProtectionRateLimitedError` so a protection API 403 identified as
  rate-limit exhaustion is reported as `INCOMPLETE RATE_LIMITED`. The
  existing `[5, 15, 45]` backoff and four total fetch attempts are retained.
  HTTP 429/5xx responses receive bounded retries; other 4xx responses do
  not.
- `scripts/ci/test_check_merge_group_coverage.py`:
  appends four regression tests covering rate-limit exhaustion and
  permanent/retryable HTTP response behavior.
- `tests/session_evidence/test_validate_api_retry.py`:
  adds four tests covering transient `IncompleteRead` recovery,
  `IncompleteRead` exhaustion, retry after HTTP 5xx, and immediate failure
  for HTTP 404.

The following local test commands and results were reported:

```text
python -m unittest tests.session_evidence.test_validate
Ran 158 tests in 0.506s / OK
```

```text
python -m unittest tests.session_evidence.test_validate_api_retry
Ran 4 tests in 0.011s / OK
```

```text
python -m unittest discover -s scripts/ci -p "test_check_merge_group_coverage.py"
Ran 24 tests in 0.076s / OK
```

```text
python -m unittest discover -s tests/session_evidence -p "test_*.py"
Ran 253 tests in 2.052s / OK
```

## Execution boundary

The recorded PR change set is limited to:

- `scripts/governance/session_evidence/validate.py`
- `scripts/ci/check_merge_group_coverage.py`
- `scripts/ci/test_check_merge_group_coverage.py`
- `tests/session_evidence/test_validate_api_retry.py`
- `14-ai-development/work-items/AID-2026-518/manifest.yaml`
- `14-ai-development/work-items/AID-2026-518/session-evidence.md`
- `14-ai-development/work-items/AID-2026-518/prompt-v1.md`
- `14-ai-development/work-items/INDEX.md`

This work adds bounded retries and error classification only. It does not
change coverage判定条件, expand a baseline, or modify a workflow.

The local test results above are recorded as reported execution results.
They do not assert corrected-head CI status, independent review, or Owner
acceptance. The implementing AI session identity is not recorded.
