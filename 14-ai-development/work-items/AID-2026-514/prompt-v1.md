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

Original measured base SHA:
`ada32fbb74a113f61e650b9b4dd8dbc87afd7968`

The latest check-runs API payload for the original measured base contained
21 runs:

- 18 success
- 2 skipped: `Required context drift` and `Session identity preflight`
- 1 failure: `Audit red required merges`
- The failure completed at `2026-12-01T06:00:21Z`

The `Work Item manifest schema (read-only baseline)` check failed at
`main@ff14b1b39` and was success at `main@ada32fbb7`. A later measurement
at `main@038d9ea50` showed it failing again for manifests merged by other
work items `AID-2026-550` and `AID-2026-560`, which are missing `scope`,
`evidence`, `documentation`, and `implementation`.

At `BASE_SHA 038d9ea500e5f45279acf9e01d2335eedbecba82`, the pull-request
Base branch health job printed:

```text
UNHEALTHY_BASE failure Audit red required merges 2026-12-01T06:59:57Z
UNHEALTHY_BASE failure Work Item manifest schema (read-only baseline) 2026-12-01T06:58:54Z
EXEMPTED_BASE Audit red required merges 2026-12-08
BASE_BRANCH_HEALTH VIOLATION 1 038d9ea500e5f45279acf9e01d2335eedbecba82
```

It exited 1. The allowlist was subsequently extended to date both reds.

At `BASE_SHA 6d2090fbbc3f3887e4d14fb3d207c5f82781dc11`, the gate printed:

```text
UNHEALTHY_BASE failure Work Item manifest schema (read-only baseline) 2026-12-01T08:21:52Z
STALE_BASE_HEALTH_EXEMPTION Audit red required merges 2026-12-08
EXEMPTED_BASE Work Item manifest schema (read-only baseline) 2026-12-08
BASE_BRANCH_HEALTH VIOLATION 1 6d2090fbbc3f3887e4d14fb3d207c5f82781dc11
```

`Audit red required merges` was green on main again. Its allowlist entry
was therefore removed in this change, as required: an entry is removed in
the change that observes its check green, and a stale entry is a violation.
The manifest-schema entry remains because that check is still unhealthy.

The repository hygiene hard gate also reported the exact admission failure:

```text
new-file admission violation: no allowlist rule for 'scripts/ci/config/base-health-allowlist.yaml'
```

The hygiene gate admits new non-code data files only through exact paths
in `ALLOWED_DATA_PATHS`; directory-wide YAML allowances are forbidden.
The answer is one exact-path admission for
`scripts/ci/config/base-health-allowlist.yaml`, consumed only by
`scripts/ci/check_base_branch_health.py`, with no other change to that gate.

The shipped allowlist contains only the still-unhealthy manifest-schema
entry:

```yaml
entries:
  - context: "Work Item manifest schema (read-only baseline)"
    reason: "Manifests merged on main by AID-2026-550 and AID-2026-560 fail the schema ratchet and are being repaid under those work items; this exemption dates the red without hiding it."
    work_item_id: "AID-2026-514"
    expires_on: "2026-12-08"
```

A dated exemption is carried while its matching check is unhealthy.
It is removed in the change that observes that check green. Keeping an
entry after the check turns green makes the entry stale and is itself
a violation.

## Local verification facts supplied by the operator

The 13 unit tests pass locally.

The first local live check against `main@ada32fbb7...` printed:

`EXEMPTED_BASE Audit red required merges 2026-12-08`

followed by:

`BASE_BRANCH_HEALTH PASS 0 ada32fbb7...`

It exited 0.

The pull-request job at `BASE_SHA 038d9ea500e5f45279acf9e01d2335eedbecba82`
printed both unhealthy lines, the Audit exemption, and
`BASE_BRANCH_HEALTH VIOLATION 1 038d9ea500e5f45279acf9e01d2335eedbecba82`.
It exited 1. The second exemption was added in response.

The subsequent pull-request job at
`BASE_SHA 6d2090fbbc3f3887e4d14fb3d207c5f82781dc11` printed the schema
unhealthy line, the stale Audit exemption, the schema exemption, and
`BASE_BRANCH_HEALTH VIOLATION 1 6d2090fbbc3f3887e4d14fb3d207c5f82781dc11`.
It exited 1. This run demonstrated that the Audit exemption had become
stale after the check turned green. The Audit entry was removed in this
change; the manifest-schema exemption remains.

Repository hygiene failed with:
`new-file admission violation: no allowlist rule for 'scripts/ci/config/base-health-allowlist.yaml'`.
The exact path was then added to `ALLOWED_DATA_PATHS` for the single
consumer `scripts/ci/check_base_branch_health.py`.

These are local and pull-request job observations, not independent-review
or Owner-acceptance evidence.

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
