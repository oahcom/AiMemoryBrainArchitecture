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
        - "14-ai-development/work-items/AID-2026-546/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring-session record; original platform session identity and transmission provenance have not been independently verified."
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

# Session role / use case

Implementation authoring and verification session for `AID-2026-546`.

The work removes the `Protection fingerprint` failure on `main` by closing the
`HTTPError` responses the checker already raised on, and by making the
protection-fingerprint unit tests hermetic: the test harness now injects an
offline GraphQL fallback instead of reaching `api.github.com` through the
production default fetcher. The failure itself was exposed by the runner's
Python 3.15.2 `ResourceWarning` finalizer for unclosed `HTTPError` objects.

- Work item: `AID-2026-546`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `25b95678c5b7411bc50532c1beb9a5d2de9c7ebc`
- Implementation branch: `fix/2026-12-01-protection-fingerprint-http-error-close`
- Session date: `2026-12-01`

# Actual AI input

The task snapshot is recorded in
`14-ai-development/work-items/AID-2026-546/prompt-v1.md`.

- Prompt snapshot SHA-256: `aa851eaba18d6b692e067d192bdd90ecd5578b8b502f554668ec691108214065`
- Prompt snapshot bytes: `5403`
- Prompt provenance: `NOT_VERIFIED` — reconstructed from the operator's
  instruction; no original platform export exists.

The measurements supplied with the request were:

- Workflow run `46510704156`, job `142172919332`, step `Run offline tests`
  failed on Python `3.15.2` with
  `ResourceWarning: Implicitly cleaning up <HTTPError 401: 'Unauthorized'>`
  captured into the `contextlib.redirect_stderr` buffer, so the existing
  `self.assertEqual(err, "")` assertion failed.
- `checker.main` received no `graphql_payload_fetcher` from the test harness and
  therefore used the production `fetch_graphql_payload`, which performed a real
  request with the harness token `test-token` and received HTTP 401.
- Neither `except urllib.error.HTTPError` branch closed the caught response.

# AI-visible output

The authored change consists of:

1. `scripts/ci/check_protection_fingerprint.py` — `exc.close()` before
   re-raising `ApiError` in both `_request_json` and `fetch_graphql_payload`.
2. `scripts/ci/test_check_protection_fingerprint.py` — `run_main` gains a
   `graphql_fetcher` parameter whose default is an offline fake that raises
   `checker.ApiError("GraphQL fallback disabled by offline test harness", 401)`;
   `checker.main` is now called with `graphql_payload_fetcher=graphql_fetcher`.
3. Two regression tests:
   - `test_http_errors_close_response_for_rest_and_graphql` asserts that both
     handlers close the response stream (REST and GraphQL, HTTP 401).
   - `test_run_main_uses_offline_graphql_fallback_by_default` asserts the
     default harness enters the offline fallback and keeps the fail-closed
     degraded output.
4. `14-ai-development/work-items/AID-2026-546/manifest.yaml`,
   `prompt-v1.md`, `session-evidence.md` and the `INDEX.md` registration row.

Every existing `self.assertEqual(err, "")` assertion is preserved; no warning
filter, no assertion relaxation and no `ResourceWarning` suppression is added.
No baseline value, branch-protection setting, ruleset or required-context list
is modified.

# Unavailable / not recorded

- Implementing platform session identity: `NOT_RECORDED`. The operator did not
  capture the agent session identifier, so only the work-item and prompt
  identifiers are recorded.
- Original prompt transmission provenance: `NOT_VERIFIED`. The snapshot is a
  reconstruction, not a platform export.
- Python 3.15.2 reproduction: `NOT_RUN` in this environment. The fix is verified
  by the assertion that the response stream is closed and by the exact-Head CI
  run on the 3.15.2 runner, not by a local 3.15 interpreter.
- Exact-Head CI, independent review and Owner acceptance: `NOT_RUN` /
  `NOT_ASSIGNED` at authoring time.

# Verification record

Post-rebase, before push, on base `25b95678c5b7411bc50532c1beb9a5d2de9c7ebc`:

| Check | Exit code | Result |
|---|---:|---|
| `python -m unittest -v test_check_protection_fingerprint` (in `scripts/ci`) | 0 | 68 tests, `OK` |
| `git diff --check` | 0 | clean |

These are operator-reported local results on Python 3.12, not exact-Head CI
results on Python 3.15.2.
