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
        - "14-ai-development/work-items/AID-2026-514/prompt-v1.md"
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
      - "AID-2026-514"
      - "Base branch health"
      - "Dated exemption"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Task snapshot — AID-2026-514

## Role and operating model

You are the authoring engineer for a repository change in
`oahcom/AiMemoryBrainArchitecture`. The operator writes the produced files to
disk, runs tests, and drives CI. Produce complete file contents. Do not request
repository access or uploads.

## Defect statement

The repository's main branch can carry failing check runs that are not required
contexts. Those failures block nothing, allowing red main to become normal and
leaving the underlying debt unrepaid.

The missing mechanism is a gate that requires the base branch targeted by a
pull request to be healthy. The gate must inspect the base branch's latest
commit check runs and refuse to certify an unhealthy base.

A dated exemption list permits the gate to be enabled without freezing the
repository. Every exemption is a dated repayment promise. Expired exemptions
and stale exemptions are themselves violations.

## Required files

1. `scripts/ci/check_base_branch_health.py`
2. `scripts/ci/test_check_base_branch_health.py`
3. `scripts/ci/config/base-health-allowlist.yaml`
4. `.github/workflows/base-branch-health.yml`

The checker must use Python standard-library networking through urllib.
PyYAML 6.0.2 is permitted for YAML allowlist parsing. Tests use unittest and
must be fully offline and deterministic.

## Checker behavioural contract

### Inputs

Support:

- `--base-sha`
- `--repo`, default `oahcom/AiMemoryBrainArchitecture`
- `--allowlist`, default `scripts/ci/config/base-health-allowlist.yaml`
- `--check-runs-file`
- `--offline`
- `--format text`
- `--today YYYY-MM-DD`

Resolve the base SHA in this order:

1. `--base-sha`
2. `BASE_SHA` environment variable
3. `pr_context.py`, when importable and resolvable

An offline test must never invoke network-dependent context resolution.
When no base SHA can be resolved, print
`BASE_BRANCH_HEALTH INCOMPLETE ...` and exit 2.

### GitHub API request

Request:

`GET {api}/repos/{repo}/commits/{base_sha}/check-runs?filter=latest&per_page=100`

Use:

- `Accept: application/vnd.github+json`
- `Authorization: Bearer $GITHUB_TOKEN` when set
- `X-GitHub-Api-Version: 2022-11-28`

`GITHUB_API_URL` overrides `https://api.github.com`.

### Health verdict

A check run is healthy only when:

- `status == completed`
- `conclusion` is one of `success`, `neutral`, or `skipped`

All other states and conclusions are unhealthy, including in-progress,
queued, failure, cancelled, timed out, action required, stale, null
conclusions, and startup failures.

For each unhealthy check, print exactly:

`UNHEALTHY_BASE <conclusion|status> <name> <completed_at>`

Use the literal status if the run is not completed. Use `n/a` when
`completed_at` is missing.

### Fail-closed behavior

HTTP 401, HTTP 404, any other non-200 response, network/TLS errors,
unparsable response bodies, or `check_runs` not being a list must produce:

`BASE_BRANCH_HEALTH INCOMPLETE <reason>`

Exit 2. Never certify an unread payload.

For HTTP 403 responses whose body contains `rate limit`, retry after 5,
15, and 45 seconds. Exhaustion produces INCOMPLETE and exit 2.

### Dated allowlist

The YAML file has a top-level `entries` list. Every entry has exactly:

- `context`
- `reason`
- `work_item_id`
- `expires_on`

The expiry is a UTC date in `YYYY-MM-DD` format. The expiry date itself
remains valid for the entire day.

Rules:

- A declared, unexpired unhealthy context is exempted and reported as
  `EXEMPTED_BASE <context> <expires_on>`.
- A declared but expired unhealthy context prints
  `EXPIRED_BASE_HEALTH_EXEMPTION <context> <expires_on>` and remains
  a violation.
- An entry matching no unhealthy check prints
  `STALE_BASE_HEALTH_EXEMPTION <context> <expires_on>` and is a violation.
- Missing, unreadable, malformed, or structurally invalid allowlists produce
  INCOMPLETE and exit 2.
- `--offline` does not permit a missing allowlist.
- An empty `entries: []` is valid.

## Offline and testability requirements

`--check-runs-file` accepts either a raw API payload containing
`check_runs` or a bare list of check runs. A payload without `check_runs`
that is not a list is incomplete.

`--offline` and `--check-runs-file` must not touch the network.

Expose module-global `HTTP_FETCHER` with signature
`(url, headers, context, timeout) -> (status, bytes)` and `SLEEP`, defaulting
to `time.sleep`. Tests inject both so no network or real waiting is required.

## Output and exit codes

The summary line must always be last:

- `BASE_BRANCH_HEALTH PASS <n> <base_sha>` — exit 0
- `BASE_BRANCH_HEALTH VIOLATION <n> <base_sha>` — exit 1
- `BASE_BRANCH_HEALTH INCOMPLETE <reason>` — exit 2

Use text output only. Do not add stack traces on expected failure paths.

## Test requirements

Use unittest. Import the checker by plain module name:

`from check_base_branch_health import ...`

Support both:

`python scripts/ci/test_check_base_branch_health.py`

and:

`python -m unittest discover -s scripts/ci -p 'test_check_base_branch_health.py'`

Use inline JSON/YAML fixtures and tempfile for allowlist files. Never call the
network and never sleep.

Cover these 13 cases:

1. All-green runs pass.
2. A failure conclusion produces the exact unhealthy line and exit 1.
3. An in-progress run produces the unhealthy status line and exit 1.
4. Neutral and skipped conclusions pass.
5. Undeclared red with an empty allowlist violates.
6. An exemption is valid on its expiry date.
7. An expired exemption violates.
8. A stale exemption violates.
9. Missing allowlist fields and malformed expiry dates are incomplete.
10. HTTP 401 is incomplete.
11. Three rate-limit retries use exactly 5, 15, and 45 seconds.
12. A check-runs file without `check_runs` is incomplete.
13. Missing base SHA is incomplete.

## Workflow requirements

Create `.github/workflows/base-branch-health.yml` with:

- `pull_request`: opened, synchronize, reopened, ready_for_review
- `merge_group`: checks_requested
- `push`: main
- concurrency grouped by workflow and head SHA, cancelling in-progress runs
- permissions: contents read, checks read
- one job named `Base branch health`, on ubuntu-latest, timeout 10 minutes
- checkout with fetch-depth 1
- setup Python 3.13
- install pinned PyYAML 6.0.2
- run the dedicated unittest discovery command
- resolve pull-request and merge-queue context using
  `python3 scripts/ci/pr_context.py --github-env`
- run the live checker and write its output into GITHUB_STEP_SUMMARY
- map checker exit 0 to success, exit 1 to failure, and exit 2 to failure

The live checker must consume BASE_SHA from the environment populated by
`pr_context.py --github-env` for pull requests and merge queues. It must not
derive the merge-queue base from pull-request event JSON. For push to main,
BASE_SHA is the pushed SHA itself.

## Measured base facts

Repository: `oahcom/AiMemoryBrainArchitecture`

Base branch: `main`

Repository date: `2026-12-01`

The measured history is:

| Base SHA | Observed check-run state | Allowlist state at measurement | Result |
| --- | --- | --- | --- |
| `ada32fbb74a113f61e650b9b4dd8dbc87afd7968` | 21 runs: 18 success, 2 skipped (`Required context drift`, `Session identity preflight`), and 1 failure (`Audit red required merges`) completed at `2026-12-01T06:00:21Z` | One Audit exemption | Local live check printed `EXEMPTED_BASE Audit red required merges 2026-12-08` and `BASE_BRANCH_HEALTH PASS 0 ada32fbb7...`; exit 0 |
| `038d9ea500e5f45279acf9e01d2335eedbecba82` | Audit red required merges at `2026-12-01T06:59:57Z`; Work Item manifest schema (read-only baseline) at `2026-12-01T06:58:54Z` | Audit exemption; schema exemption not yet added | CI printed both `UNHEALTHY_BASE` lines, `EXEMPTED_BASE Audit red required merges 2026-12-08`, and `BASE_BRANCH_HEALTH VIOLATION 1 038d9ea500e5f45279acf9e01d2335eedbecba82`; exit 1. The schema exemption was subsequently added. |
| `6d2090fbbc3f3887e4d14fb3d207c5f82781dc11` | Work Item manifest schema (read-only baseline) unhealthy at `2026-12-01T08:21:52Z`; Audit red required merges green | Two exemptions before stale-entry removal | CI printed the schema `UNHEALTHY_BASE` line, `STALE_BASE_HEALTH_EXEMPTION Audit red required merges 2026-12-08`, `EXEMPTED_BASE Work Item manifest schema (read-only baseline) 2026-12-08`, and `BASE_BRANCH_HEALTH VIOLATION 1 6d2090fbbc3f3887e4d14fb3d207c5f82781dc11`; exit 1. The Audit exemption was removed in the change observing Audit green. |
| `7115dd1df652e263f96546431e0bd4c6b67d5706` | 21 latest check runs; no unhealthy check. Both Work Item manifest schema (read-only baseline) and Audit red required merges were success. | One remaining schema exemption, now stale | CI printed `STALE_BASE_HEALTH_EXEMPTION Work Item manifest schema (read-only baseline) 2026-12-08` and `BASE_BRANCH_HEALTH VIOLATION 1 7115dd1df652e263f96546431e0bd4c6b67d5706`; exit 1. The schema exemption was removed in the change observing schema green. |

The exemption-removal sequence is part of the measured behavior:

- The Audit exemption was removed in the change that observed
  `Audit red required merges` green at `6d2090fbbc3f3887e4d14fb3d207c5f82781dc11`.
- The manifest-schema exemption was removed in the change that observed
  `Work Item manifest schema (read-only baseline)` green at
  `7115dd1df652e263f96546431e0bd4c6b67d5706`.

The shipped allowlist is:

```yaml
entries: []
```

This empty list is the correct shipped state because both checks became green on main before this pull request merged, and an exemption must be removed in the change that observes its check green; retaining either entry would create a stale-exemption violation.

## Local verification facts supplied by the operator

The 13 offline unit tests pass locally:

`python -m unittest discover -s scripts/ci -p 'test_check_base_branch_health.py' -v`

Result: 13 tests, OK.

The exemption rules remain covered by those 13 offline tests, including:

- An exemption valid on its expiry date.
- An expired exemption remaining a violation.
- A stale exemption remaining a violation.
- An undeclared red check with an empty allowlist remaining a violation.
- An empty `entries: []` being structurally valid.

The live measurements are the four-base arc recorded above. The first live check against `ada32fbb7...` passed with the Audit exemption. The two advanced-base runs correctly reported violations while an unhealthy check was not yet exempted or a stale exemption remained. The final measured base at `7115dd1df...` had no unhealthy checks; its remaining exemption was stale and was removed.

Repository hygiene failed with:

`new-file admission violation: no allowlist rule for 'scripts/ci/config/base-health-allowlist.yaml'`.

The exact path was then added to `ALLOWED_DATA_PATHS` for the single consumer `scripts/ci/check_base_branch_health.py`.

These are operator-supplied local and pull-request job observations, not independent-review or Owner-acceptance evidence.

## Work-item record requirements

Work item: `AID-2026-514`

Sponsor and accountable owner: `USER-PRINCIPAL-DELEGATED`

Attribution: `user-authorized operator (delegated by account owner)`

Tracking issue: `#1925`

Original base commit SHA:
`ada32fbb74a113f61e650b9b4dd8dbc87afd7968`

Prompt provenance: `NOT_VERIFIED`

Implementing AI session identity: `NOT_RECORDED`

Independent review: `PENDING`

Acceptance authority: `NOT_ASSIGNED`

Do not create an `evidence.md`. The work item consists of manifest,
prompt snapshot, and session-evidence files.

The prompt hash, prompt blob hash, and prompt byte count use these
operator-computed placeholders until the operator calculates them:

- `__PROMPT_SHA256__`
- `__PROMPT_BLOB_SHA__`
- `__PROMPT_BYTES__`
