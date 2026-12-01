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
        - "14-ai-development/work-items/AID-2026-514/session-evidence.md"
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
      - "AID-2026-514"
      - "Base branch health"
      - "Dated exemption"
      - "Fail-closed verdict"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

The ChatGPT session acted as the authoring engineer for the base-branch
health gate and its work-item records.

The operator was responsible for writing the produced artifacts to disk,
running the tests and local live check, driving CI, and carrying out any
subsequent repository operations.

The ChatGPT session produced the requested artifact contents verbatim.
The operator only wrote, ran, and merged the artifacts.

# Actual AI input

The authoring task required a fail-closed gate inspecting the latest check
runs of the base commit targeted by a pull request.

The input specified:

- Base-SHA resolution from explicit input, environment, and PR context.
- Healthy conclusions restricted to success, neutral, and skipped, with
  status required to be completed.
- Exact unhealthy-check output lines.
- Fail-closed handling for API, network, and payload errors.
- HTTP 403 rate-limit retries after 5, 15, and 45 seconds.
- A dated YAML exemption allowlist with expiry and stale-entry violations.
- Offline JSON fixtures and injectable HTTP and sleep functions.
- A GitHub Actions workflow covering pull requests, merge queues, and
  pushes to main.
- Four measured base revisions documenting the progression from one
  unhealthy check to two unhealthy checks, the removal of the Audit
  exemption, and finally the removal of the manifest-schema exemption
  after both checks became green.
- Work-item manifest, prompt snapshot, session-evidence record, INDEX row,
  issue description, and pull-request description.

The subsequent correction task specifically required:

1. Closing HTTPError response objects after reading their bodies.
2. Replacing speculative pr_context attribute probing with
   `resolve_context()["BASE_SHA"]`.

# AI-visible output

The ChatGPT session produced:

- `scripts/ci/check_base_branch_health.py`
- `scripts/ci/test_check_base_branch_health.py`
- `scripts/ci/config/base-health-allowlist.yaml`
- `.github/workflows/base-branch-health.yml`
- `14-ai-development/work-items/AID-2026-514/manifest.yaml`
- `14-ai-development/work-items/AID-2026-514/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-514/session-evidence.md`
- An INDEX row for `14-ai-development/work-items/INDEX.md`
- An Issue description
- A pull-request description

The corrected checker closes HTTPError responses in a finally block and
uses the actual `pr_context.resolve_context()` interface for fallback
base-SHA resolution.

The allowlist initially carried the Audit exemption. When the
038d9ea50 pull-request measurement found both Audit and manifest-schema
checks unhealthy, the allowlist was extended to include the second
dated entry.

At `6d2090fbbc3f3887e4d14fb3d207c5f82781dc11`, Audit red required merges
was green. Its exemption was reported stale and removed in the change
observing that green result. The manifest-schema exemption remained
because its check was still unhealthy.

At `7115dd1df652e263f96546431e0bd4c6b67d5706`, the API returned 21
latest check runs with no unhealthy check. Both the manifest-schema
and Audit checks were success. The remaining manifest-schema exemption
was reported stale and removed in the change observing its green result.

The shipped allowlist is therefore `entries: []`. Both checks were
repaid on main before this pull request merged. The empty file is the
correct completed state, not an unfinished exemption record.

The repository hygiene hard gate rejected the new allowlist file with:

`new-file admission violation: no allowlist rule for 'scripts/ci/config/base-health-allowlist.yaml'`

The response was a single exact-path admission in
`ALLOWED_DATA_PATHS` in `scripts/ci/check_repository_hygiene.py`, naming
AID-2026-514 and the sole consumer
`scripts/ci/check_base_branch_health.py`. No directory-wide YAML allowance
was added.

# Unavailable / not recorded

- Implementing AI session identity: `NOT_RECORDED`.
- Original platform prompt transmission: not exported.
- Prompt provenance: `NOT_VERIFIED`.
- Original platform session identity: `NOT_RECORDED`.
- CI verification at exact Head: `NOT_RUN` at authoring time.
- Independent review: `NOT_ASSIGNED` at authoring time.
- Owner acceptance: `NOT_ASSIGNED`.
- Actual merge status: `NOT_MERGED` at authoring time.

# Verification record

The following results were supplied as operator observations. They are not
assertions of independent review or Owner acceptance.

| Verification | Command or measurement | Result | Evidence classification |
| --- | --- | --- | --- |
| Dedicated unit tests | `python -m unittest discover -s scripts/ci -p 'test_check_base_branch_health.py' -v` | 13 tests, OK | LOCAL |
| Original measured base | Latest check runs at `main@ada32fbb74a113f61e650b9b4dd8dbc87afd7968` and local live check | 21 runs: 18 success, 2 skipped, 1 Audit failure; `EXEMPTED_BASE Audit red required merges 2026-12-08`; `BASE_BRANCH_HEALTH PASS 0 ada32fbb7...`; exit 0 | LOCAL |
| Advanced-base pull-request job | `Base branch health` at `BASE_SHA 038d9ea500e5f45279acf9e01d2335eedbecba82` | `UNHEALTHY_BASE failure Audit red required merges 2026-12-01T06:59:57Z`; `UNHEALTHY_BASE failure Work Item manifest schema (read-only baseline) 2026-12-01T06:58:54Z`; `EXEMPTED_BASE Audit red required merges 2026-12-08`; `BASE_BRANCH_HEALTH VIOLATION 1 038d9ea500e5f45279acf9e01d2335eedbecba82`; exit 1 | CI |
| Audit exemption addition | Response to the 038d9ea50 measurement | The manifest-schema exemption was added because the schema check was unhealthy and not yet exempted | CI |
| Later-base pull-request job | `Base branch health` at `BASE_SHA 6d2090fbbc3f3887e4d14fb3d207c5f82781dc11` | `UNHEALTHY_BASE failure Work Item manifest schema (read-only baseline) 2026-12-01T08:21:52Z`; `STALE_BASE_HEALTH_EXEMPTION Audit red required merges 2026-12-08`; `EXEMPTED_BASE Work Item manifest schema (read-only baseline) 2026-12-08`; `BASE_BRANCH_HEALTH VIOLATION 1 6d2090fbbc3f3887e4d14fb3d207c5f82781dc11`; exit 1 | CI |
| Audit exemption removal | Audit check observed green at `6d2090fbbc3f3887e4d14fb3d207c5f82781dc11` | The stale Audit exemption was removed in the change observing Audit green; the manifest-schema exemption remained | CI |
| Final-base pull-request job | `Base branch health` at `BASE_SHA 7115dd1df652e263f96546431e0bd4c6b67d5706` | `STALE_BASE_HEALTH_EXEMPTION Work Item manifest schema (read-only baseline) 2026-12-08`; `BASE_BRANCH_HEALTH VIOLATION 1 7115dd1df652e263f96546431e0bd4c6b67d5706`; exit 1 | CI |
| Final check-runs API measurement | `GET /repos/oahcom/AiMemoryBrainArchitecture/commits/7115dd1df.../check-runs?filter=latest&per_page=100` | 21 check runs; no unhealthy check; both Work Item manifest schema (read-only baseline) and Audit red required merges were success | CI |
| Manifest-schema exemption removal | Schema check observed green at `7115dd1df652e263f96546431e0bd4c6b67d5706` | The stale manifest-schema exemption was removed in the change observing schema green; shipped allowlist became `entries: []` | CI |
| Shipped allowlist | `scripts/ci/config/base-health-allowlist.yaml` | `entries: []`; both formerly unhealthy checks were observed green, so retaining either exemption would be a stale-entry violation | CI |
| Repository hygiene hard gate | `Repository hygiene (hard gate)` | `new-file admission violation: no allowlist rule for 'scripts/ci/config/base-health-allowlist.yaml'` | CI |
| Repository hygiene admission correction | Exact-path entry in `ALLOWED_DATA_PATHS` | Added only `scripts/ci/config/base-health-allowlist.yaml`, identifying AID-2026-514 and `scripts/ci/check_base_branch_health.py` as its sole consumer | CI |

The four measurements demonstrate the complete repayment lifecycle.

At `ada32fbb7`, Audit red required merges was the sole unhealthy check
and was temporarily represented by a dated exemption. The local live
check passed.

At `038d9ea50`, the pull-request job observed both Audit and
manifest-schema checks unhealthy. The Audit exemption was recognized,
but the missing manifest-schema exemption correctly caused a violation.
The second dated entry was added in response.

At `6d2090fb`, the manifest-schema check remained unhealthy while Audit
was green. The job identified the Audit entry as stale. That entry was
removed in the change observing Audit green.

At `7115dd1df`, the API returned 21 latest check runs without any
unhealthy check. Both previously exempted checks were success. The
remaining manifest-schema entry was therefore stale and was removed
in the change observing schema green.

The shipped allowlist is empty because the measured base is green.
This does not mean the exemption mechanism is untested: the 13 offline
unit tests continue to exercise expiry, staleness, declared exemptions,
undeclared unhealthy checks, and the valid empty-list state. The rules
are tested deterministically rather than depending on a live red check
remaining on main.

The hygiene hard gate's admission failure was addressed by adding only
`scripts/ci/config/base-health-allowlist.yaml` to `ALLOWED_DATA_PATHS`
in `scripts/ci/check_repository_hygiene.py`, with a comment identifying
AID-2026-514 and `scripts/ci/check_base_branch_health.py` as its sole
consumer. The gate's other lines and its prohibition on directory-wide
YAML allowances remain unchanged.

Exact-Head CI, independent review, and Owner acceptance remain pending.
