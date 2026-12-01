---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "USER-PRINCIPAL-DELEGATED"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-546/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authored task snapshot; the original platform prompt transmission was not exported, so provenance is not independently verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-546"
      - "Protection fingerprint"
      - "HTTPError resource closure"
      - "Offline GraphQL test isolation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-546 — Protection fingerprint HTTPError closure and offline GraphQL test isolation

## Task

Remove the `Protection fingerprint` failure on the `main` branch of:

`oahcom/AiMemoryBrainArchitecture`

Base branch:

`main`

Exact base commit:

`25b95678c5b7411bc50532c1beb9a5d2de9c7ebc`

Implementation branch:

`fix/2026-12-01-protection-fingerprint-http-error-close`

The failure must be removed without weakening the gate, without changing the
recorded protection fingerprint baseline, and without touching branch
protection, rulesets or the required-context list.

## Observed failure

Workflow run `46510704156`, job `142172919332`, step `Run offline tests`
(`python3 -m unittest -v test_check_protection_fingerprint` in
`scripts/ci`, Python `3.15.2`), verbatim:

```text
FAIL: test_auto_401_403_404_fail_closed_and_list_unverifiable_fields (test_check_protection_fingerprint.ProtectionFingerprintTests.test_auto_401_403_404_fail_closed_and_list_unverifiable_fields) (status=401)
  File ".../scripts/ci/test_check_protection_fingerprint.py", line 142, in test_auto_401_403_404_fail_closed_and_list_unverifiable_fields
    self.assertEqual(err, "")
AssertionError: "/opt/hostedtoolcache/Python/3.15.2/x64/l[154 chars]g)\n" != ''
- /opt/hostedtoolcache/Python/3.15.2/x64/lib/python3.15/tempfile.py:538: ResourceWarning: Implicitly cleaning up <HTTPError 401: 'Unauthorized'>
-   _warnings.warn(self.warn_message, ResourceWarning)
Ran 66 tests in 1.314s
FAILED (failures=1)
```

Diagnosis supplied with the task:

1. `ProtectionFingerprintTests.run_main` injects only `payload_fetcher` and
   `summary_payload_fetcher`; `checker.main` therefore falls back to the real
   `fetch_graphql_payload`, and the harness performs a real request to
   `api.github.com` that returns HTTP 401.
2. `_request_json` and `fetch_graphql_payload` both do
   `except urllib.error.HTTPError as exc: raise ApiError(...) from exc` and never
   close `exc`.
3. Python 3.15 emits a `ResourceWarning` when an unclosed `HTTPError` is
   garbage-collected; the warning lands inside the `contextlib.redirect_stderr`
   capture window, so `err` is no longer empty and the existing assertion fails.
4. The failure is a pre-existing defect exposed by the runner's Python 3.15.2,
   not a content defect of the preceding protection-fingerprint change.

## Required change

1. `scripts/ci/check_protection_fingerprint.py`: close the `HTTPError` in both
   handlers (`_request_json` and `fetch_graphql_payload`) before raising the
   existing `ApiError`; keep the message, status code and exception chain.
2. `scripts/ci/test_check_protection_fingerprint.py`: make `run_main` inject a
   deterministic offline GraphQL fake by default (`graphql_fetcher=None`), so
   the unit tests never reach the network; the fake raises
   `checker.ApiError("GraphQL fallback disabled by offline test harness", 401)`
   so the existing degraded/summary-fallback paths keep their semantics.
3. Add one regression test proving the REST and GraphQL `HTTPError` branches
   close the underlying response stream, and one proving the default harness
   uses the offline GraphQL fallback.
4. Keep every existing `self.assertEqual(err, "")` assertion. Do not filter or
   ignore `ResourceWarning`.

## Constraints

- Do not modify `scripts/ci/baselines/protection-fingerprint.json`.
- Do not modify branch protection, rulesets or the required-context list.
- Do not modify the bilingual normative sources; this change touches Python
  files and operational work-item records only.
- Files must be UTF-8 without BOM with LF line endings.
- No test result may be recorded before it was actually executed.

## Operator-reported verification (post-rebase, before push)

- `python -m unittest -v test_check_protection_fingerprint` in `scripts/ci`:
  68 tests, `OK`, exit code 0.
- `git diff --check`: clean.

## Provenance

This snapshot is a reconstruction of the operator's task statement. The
original platform prompt was not exported, so the file is recorded as
`RECONSTRUCTED_NOT_FROZEN` with provenance `NOT_VERIFIED`.
