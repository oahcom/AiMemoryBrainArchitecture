---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2026-523/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Initial evidence authoring record. Local verification, CI, independent review, merge, and Owner acceptance are not recorded."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-523"
      - "Protection Fingerprint"
      - "HTTPError response cleanup"
      - "ResourceWarning"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Evidence — AID-2026-523

## 1. Work item and change identity

- Work item: `AID-2026-523`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `3d39fdedb59f06a4d7568d8849ee3bcc98b0317f`
- Implementation branch: `fix/aid-2026-523-protection-fingerprint-httperror`
- Tracking Issue: `NOT_ASSIGNED`
- Work item status: `IN_PROGRESS`
- Claim status: `CLAIMED`
- Claim principal: `oahcom`
- Claim actor: `oahcom`
- Claim created at: `2026-11-30T21:02:14Z`
- Claim expires at: `2026-12-14T21:02:14Z`
- Claim nonce: `68ae7c795b82b99f5b4e336675e109fb`
- Claim ref: `refs/heads/aid-claims/AID-2026-523`
- Claim ref object SHA: `ed8b064e99ebae9970716a31c5ff0a3ec36528e5`
- Claim commit derivation: `ref_object_sha`
- Pull request: `NOT_ASSIGNED`
- PR_BOUND event: `NOT_PUBLISHED`

The claim ref and claim record are existing immutable allocation evidence.
This implementation does not amend or replace either object.

## 2. Changed paths

The authorized implementation paths are:

1. `scripts/ci/check_protection_fingerprint.py`
2. `scripts/ci/test_check_protection_fingerprint.py`

The work-item record paths are:

3. `14-ai-development/work-items/AID-2026-523/manifest.yaml`
4. `14-ai-development/work-items/AID-2026-523/prompt-v1.md`
5. `14-ai-development/work-items/AID-2026-523/evidence.md`
6. `14-ai-development/work-items/AID-2026-523/session-evidence.md`
7. `14-ai-development/work-items/INDEX.md`

No other implementation path is authorized by this work item.

## 3. Failure diagnosis

The REST JSON handler `_request_json` catches `urllib.error.HTTPError` and
immediately raises `ApiError`. The GraphQL handler
`fetch_graphql_payload` has the same resource-lifecycle omission.

An `HTTPError` is also a response object. Its response body must be closed
when the exception is handled. Raising `ApiError` without closing the
`HTTPError` leaves the response body to implicit cleanup.

The reported failing Protection Fingerprint test emitted a
`ResourceWarning` for implicit cleanup of an HTTPError 401 response. The
warning appeared on stderr and violated the existing test's assertion that
stderr is empty.

The existing test
`test_auto_401_403_404_fail_closed_and_list_unverifiable_fields` exercises
the checker-level fallback and exit-code behavior by injecting `ApiError`.
It does not exercise the real `urllib.error.HTTPError` response cleanup path.

## 4. Authorized correction

Both HTTPError handlers are to perform the same lifecycle sequence:

1. Capture `exc.code`.
2. Capture `exc.reason`.
3. Call `exc.close()`.
4. Raise the existing `ApiError` using the captured status and reason.
5. Preserve the original HTTPError as the chained cause.

The REST diagnostic remains:

`GitHub {label} API HTTP {status}: {reason}`

The GraphQL diagnostic remains:

`GitHub GraphQL API HTTP {status}: {reason}`

The ApiError status remains the original HTTP status.

The URLError handlers are unchanged. HTTP status classification,
fallback behavior, summary-only handling, full-mode handling, comparison
semantics, and exit-code behavior are unchanged.

## 5. Regression test requirements

The new regression test exercises the real HTTPError exception path in
both API handlers.

For each handler, it creates an `urllib.error.HTTPError` whose response
body is an `io.BytesIO` instance. The test patches
`checker.urllib.request.urlopen` to raise that exception, invokes the
handler, verifies that `checker.ApiError` is raised with status 403, and
asserts that the response body is closed.

The existing 401/403/404 fail-closed test and its assertions remain intact.

## 6. Verification and disposition

At the time this initial evidence record is authored:

- `python scripts/ci/test_check_protection_fingerprint.py`:
  `NOT_RECORDED`.
- `python -W error::ResourceWarning scripts/ci/test_check_protection_fingerprint.py`:
  `NOT_RECORDED`.
- Repository manifest-schema gate: `NOT_RECORDED`.
- Document-management gate: `NOT_RECORDED`.
- Prompt-trace gate: `NOT_RECORDED`.
- Session Evidence gate: `NOT_RECORDED`.
- Protection Fingerprint workflow on the final PR Head: `NOT_RECORDED`.
- Other platform-required PR checks: `NOT_RECORDED`.
- Independent review: `NOT_ASSIGNED`.
- Owner acceptance: `NOT_ASSIGNED`.
- Merge: `NOT_RECORDED`.

No local test pass, CI success, review approval, merge, or Owner acceptance
is asserted by this initial evidence record.
