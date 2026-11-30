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
      last_verified_date: "2026-11-29"
      last_verification_note: "Records measured failure causes and the authorized repair scope. Implementation, exact-head tests, live workflow outcomes, and independent review remain unverified."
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
    canonical_scope: "Implementation and verification evidence for AID-2026-440 main-branch CI gate repairs"
    canonical_scope_id: "ai-development/aid-2026-440-evidence"
    canonical_scope_keywords:
      - "required-context-audit"
      - "protection-fingerprint"
      - "GitHub REST API"
      - "administrator-token"
      - "CI"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-440 evidence

**Attribution:** user-authorized operator (delegated by account owner)  
**Date:** 2026-11-29  
**Repository:** `oahcom/AiMemoryBrainArchitecture`  
**Base commit:** `e7ecf40dc41850ddec3a853d6a32f17e93056e4a`  
**Related issue:** #1555  
**Work item:** AID-2026-440  
**Implementation branch:** `fix/main-gate-token-and-diagnostics`

## Scope

Repair two independently measured failures on the repository's main
branch without changing branch protection or required contexts.

### Failure A: required-context-audit

The workflow's offline tests passed, but its live all-open audit failed
with:

`INCOMPLETE: cannot list open pull requests: GitHub API returned a non-object payload`

The underlying defect is in `_api_get()`.

The function unconditionally requires the parsed JSON response to be a
dictionary. GitHub's `GET /repos/{owner}/{repo}/pulls?state=open`
endpoint returns a JSON array.

The existing `open_pull_requests()` function already expects a list,
but cannot receive the real response because `_api_get()` rejects it
first.

The existing offline pagination test injects a fake API function returning
a list. It therefore bypasses the HTTP parsing implementation and does
not cover the defect.

The repair must:

- Keep `_api_get()` strict by default.
- Permit arrays only for the open-pull-request listing.
- Preserve dictionary validation for individual pull requests, check
  runs, commits, and merge references.
- Include endpoint path and page in failure diagnostics.
- Include HTTP status and a bounded, whitespace-collapsed response
  excerpt for HTTP errors.
- Keep malformed JSON and invalid payload types incomplete.
- Return exit 2 for listing failures.
- Never classify API failures as PASS or ABSENT.

### Failure B: Protection fingerprint

The workflow currently supplies `secrets.GITHUB_TOKEN`.

The measured workflow token has Contents, Metadata, and other
read-only permissions, but does not have Administration read access.

The measured administrator credential successfully retrieves:

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`

with HTTP 200.

The administrator credential's repository permissions include:

`{"admin": true, "maintain": true, "push": true}`

The repository secret `REPO_ADMIN_TOKEN` has already been created.
Its value has the required `administration: read` access.

The repair must map that existing secret to the environment variable
already read by the checker, `GITHUB_TOKEN`.

The checker implementation and credential-resolution logic do not
need to change.

## Authorized implementation

### Credential decision

Use credential-resolution option (a):

`GITHUB_TOKEN: ${{ secrets.REPO_ADMIN_TOKEN }}`

The protection checker continues to read only `GITHUB_TOKEN`.

An absent or empty secret must remain a non-successful result.
No summary-only result may be converted into success.

The protection workflow retains exactly its existing triggers:

- push to main
- scheduled execution
- workflow_dispatch

It does not gain a pull_request trigger.

### Required-context API correction

The API client uses strict object validation by default.

Only the pull-listing call explicitly permits arrays.

The implementation must retain the existing injectable API function
behavior used by offline tests.

The HTTP implementation must produce diagnostics containing:

- Endpoint path and page.
- HTTP status for HTTP errors.
- A bounded response excerpt.
- The reason the response is incomplete.

Response excerpts must not contain unbounded server response bodies.

## Regression coverage

The required-context audit test suite must cover:

1. A real `_api_get()` HTTP response containing a JSON array for the
   pulls listing.
2. Rejection of a JSON array from an object endpoint.
3. HTTP 403 error diagnostics containing status, endpoint, page, and
   response excerpt.
4. Non-successful failure behavior without PASS or ABSENT verdicts.
5. Existing pagination behavior through the injectable API function.

The protection fingerprint suite must continue to pass without
credential-resolution changes.

## Explicit non-goals

- Do not modify required contexts.
- Do not add, remove, or rename required contexts.
- Do not change branch protection.
- Do not change `scripts/ci/baselines/protection-fingerprint.json`.
- Do not remove either CI job.
- Do not narrow `--require-test-merge`.
- Do not make summary-only protection verification successful.
- Do not suppress checker failures.
- Do not change existing CLI options.
- Do not add third-party Python dependencies.
- Do not introduce a pull_request trigger into the protection workflow.

## Verification record

Required local commands:

```bash
python3 -m unittest -v scripts/ci/test_check_required_context_execution.py
python3 -m unittest -v scripts/ci/test_check_protection_fingerprint.py
python3 -m py_compile scripts/ci/check_required_context_execution.py
git diff --check
