---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2026-440/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Records the measured main-branch reconciliation and the remaining diagnostics-only scope. New implementation tests, exact-head CI, and independent review remain unverified."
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
    canonical_scope: "Implementation and verification evidence for AID-2026-440 required-context API diagnostics"
    canonical_scope_id: "ai-development/aid-2026-440-evidence"
    canonical_scope_keywords:
      - "required-context-audit"
      - "GitHub REST API"
      - "HTTP diagnostics"
      - "bounded response excerpt"
      - "CI"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-440 evidence

**Attribution:** user-authorized operator (delegated by account owner)  
**Date:** 2026-11-30  
**Repository:** `oahcom/AiMemoryBrainArchitecture`  
**Base commit:** `68ea15d87f83712bf723af41c6efff4aeb6b7d49`  
**Related issue:** #1555  
**Work item:** AID-2026-440  
**Implementation branch:** `fix/main-gate-token-and-diagnostics`  
**Carrier PR:** #1766

## Scope

This work item is reduced to diagnostic quality in the required-context
audit's GitHub API client. The existing array/object response split and
the protection-fingerprint credential repair are already present on main.
This PR changes only the API checker and its offline regression tests.

## Main-branch reconciliation evidence

The original two main-branch CI failures are closed by commits that landed
between the earlier work-item base and the current main state:

1. Commit `f56c80fe9` (PR #1757), "validate required-context API response
   types", split the API client into `_api_get`, `_api_get_object`, and
   `_api_get_list`. The pull-request listing uses the list validator;
   object endpoints use the object validator. The original array/dict
   response-type defect is therefore already fixed on main. The current
   implementation must retain that design rather than reintroducing an
   `allow_array` flag.
2. Commit `0085ca713` (PR #1755), "read the protection fingerprint with
   an administration-scoped token", wired the protection-fingerprint
   workflow to `PROTECTION_FINGERPRINT_TOKEN`. The measured workflow run
   `46377870840` at main head `10caf9276` concluded `success`. The
   protection-fingerprint failure is closed; this work item does not
   change the workflow, token mapping, or fingerprint baseline.

The current main head supplied for reconciliation is
`10caf9276`; the corresponding full base SHA for this PR is
`68ea15d87f83712bf723af41c6efff4aeb6b7d49`. The two implementation
files in this PR are byte-identical between those stated refs.

## Remaining measured defect: diagnostic quality

Main's response validators preserve the correct endpoint types, but
the current payload-type diagnostic is:

`GitHub API returned a non-object payload`

That message identifies neither the endpoint nor HTTP status nor the
response body. It cannot distinguish an unexpected API response from
an endpoint mistake or a server-side error without a log dive.

The same diagnostic gap applies to HTTP 403 responses, transport errors,
invalid JSON, Unicode decoding failures, and non-list payloads. The
remaining implementation task is to attach endpoint-specific evidence
to those failures without changing their incomplete/non-successful
classification.

## Authorized implementation

The checker must preserve main's `_api_get`, `_api_get_object`, and
`_api_get_list` shape and existing call sites.

- HTTPError becomes `IncompleteError` with endpoint path, `HTTP <code>`,
  reason, and a whitespace-collapsed response excerpt capped at 200
  characters, with `...` appended when truncated.
- URLError becomes `IncompleteError` with endpoint path and
  `exc.reason`.
- Invalid JSON and UnicodeDecodeError become `IncompleteError` with
  endpoint path, HTTP status, and bounded body excerpt.
- Non-object and non-list payload errors retain their existing
  classifications and add endpoint path, HTTP status, and bounded
  response excerpt. A payload may be re-serialized for the excerpt.
- Every API failure remains incomplete and must never become PASS or
  ABSENT.

## Regression coverage

The offline tests exercise the actual `urllib.request.urlopen` path:

1. A JSON array returned through `open_pull_requests` produces the
   expected pull-request numbers.
2. HTTP 403 from the first pulls-listing page includes `HTTP 403`,
   endpoint path, `page=1`, and a body excerpt no longer than 203
   characters; the diagnostic contains neither `PASS` nor `ABSENT`.
3. An object endpoint receiving a JSON array reports the endpoint,
   `HTTP 200`, and bounded response excerpt.

Existing tests are retained. No live API call is required for these
regressions.

## Explicit non-goals

- Do not change `.github/workflows/protection-fingerprint.yml`.
- Do not change `.github/workflows/required-context-audit.yml`.
- Do not change `PROTECTION_FINGERPRINT_TOKEN` wiring.
- Do not introduce `REPO_ADMIN_TOKEN` into either workflow.
- Do not change the protection fingerprint baseline.
- Do not change required contexts or branch protection.
- Do not change the required-context audit's list/object endpoint split.
- Do not add an `allow_array` parameter.
- Do not change CLI options, pagination behavior, or required-context
  audit verdict semantics.
- Do not turn an API error into PASS or ABSENT.
- Do not add third-party Python dependencies.

## Verification record

Required local commands:

```bash
python3 -m unittest -v scripts/ci/test_check_required_context_execution.py
python3 -m py_compile scripts/ci/check_required_context_execution.py
git diff --check
