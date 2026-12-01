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
        - "14-ai-development/work-items/AID-2026-553/session-evidence.md"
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
      - "AID-2026-553"
      - "Protection fingerprint"
      - "REST 429 fallback"
      - "GraphQL branchProtectionRules"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

Implementation authoring and verification session for `AID-2026-553`.

The work closes the last remaining status hole in the `Protection fingerprint`
checker's degraded path. `AID-2026-503` (PR #1860, squash-merged as
`5e6c7d0bb`) added a GraphQL `branchProtectionRules` fallback for HTTP
401/403/404 and repaired a `compare()` false negative, but left HTTP 429
outside `FALLBACK_HTTP_STATUSES`. A REST quota exhaustion therefore exits 2
without ever attempting the fallback, even though GraphQL uses an independent
rate-limit bucket.

- Work item: `AID-2026-553`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `ff14b1b39a7d55715ac5cf2070d9ca7728dc2c76`
- Implementation branch: `fix/aid-2026-553-protection-429-fallback`
- Session date: `2026-12-01`

# Actual AI input

The task snapshot is recorded in
`14-ai-development/work-items/AID-2026-553/prompt-v1.md` (two rounds, verbatim).

- Prompt snapshot SHA-256: `1cbb3a2be79f02ec1504b61a1a78f4e5940fda4b8a8cb96357278a23a13e11b3`
- Prompt snapshot bytes: `14575`
- Prompt provenance: `NOT_VERIFIED` — reconstructed from the operator's
  instruction; no original platform export exists.

The measurements supplied with the request, and re-measured before authoring,
were:

- `FALLBACK_HTTP_STATUSES = {401, 403, 404}`; `429` absent.
- With `payload_fetcher` raising `ApiError(..., 429)`, the checker exited 2,
  printed `INCOMPLETE: HTTP 429`, and never called `graphql_payload_fetcher`.
- `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` with
  the repository read credential returned HTTP 200, so the defect was latent.
- The live run reported `0 field(s) changed, 0 loosened, 0 tightened`.

# AI-visible output

The authored change consists of:

1. `scripts/ci/check_protection_fingerprint.py` — `FALLBACK_HTTP_STATUSES`
   gains `429`; the marker branch becomes `if exc.status in (403, 429)` and
   prints `REST_QUOTA_EXHAUSTED` with the observed status code, so 429 is no
   longer mislabelled `REST_DEGRADED`.
2. `scripts/ci/test_check_protection_fingerprint.py` — two regression tests:
   - `test_auto_429_degrades_to_graphql_success` asserts a REST 429 reaches the
     GraphQL fallback, prints `REST_QUOTA_EXHAUSTED` and
     `PROTECTION SOURCE: GraphQL`, reports no `LOOSENED` field, exits 0.
   - `test_auto_429_graphql_failure_fails_closed` asserts a REST 429 with a
     failing GraphQL read exits 2 with `GRAPHQL_DEGRADED` and `INCOMPLETE`.
3. `14-ai-development/work-items/AID-2026-553/manifest.yaml`, `prompt-v1.md`,
   `session-evidence.md` and the `INDEX.md` registration row.

Unchanged by design: the GraphQL verifiable-field set, the `UNVERIFIABLE`
reporting, the summary-only exit 2, the `--write` partial-baseline refusal, and
`compare()`'s rule that only fields actually present in the `unverifiable` set
are skipped. A null live value is never treated as unverifiable, so deleting
required reviews entirely still reports `LOOSENED` and exits 1.

# Unavailable / not recorded

- Implementing platform session identity: `NOT_RECORDED`.
- Original prompt transmission provenance: `NOT_VERIFIED`.
- Exact-Head CI, independent review and Owner acceptance: `NOT_RUN` /
  `NOT_ASSIGNED` at authoring time.
- The 429 path is not exercised by the live GitHub API in this session; it is
  covered by the two offline regression tests and by a local probe against the
  pre-change checker.

# Verification record

Before push, on base `ff14b1b39a7d55715ac5cf2070d9ca7728dc2c76`:

| Check | Exit code | Result |
|---|---:|---|
| `python -m unittest -v test_check_protection_fingerprint` (in `scripts/ci`) | 0 | 70 tests, `OK` (68 before the change) |
| `python -m unittest tests.session_evidence.test_protection_graphql_fallback` | 0 | 3 tests, `OK` |
| `python scripts/ci/check_protection_fingerprint.py --repo oahcom/AiMemoryBrainArchitecture --branch main` | 0 | `0 field(s) changed, 0 loosened, 0 tightened` |
| `git diff --check` | 0 | clean |

These are operator-reported local results, not exact-Head CI results.
