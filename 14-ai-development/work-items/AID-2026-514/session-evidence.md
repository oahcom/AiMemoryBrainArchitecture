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
- Measured base check-run facts, initially two dated exemptions and now
  one surviving manifest-schema exemption expiring 2026-12-08.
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

The allowlist was first extended to two dated entries after the pull-request
job observed the manifest-schema check red again on the advanced base.
After a later measurement showed the Audit check green, its now-stale entry
was removed. The surviving manifest-schema entry remains dated through
2026-12-08.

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
| First live base check | Check against `main@ada32fbb7...` | `EXEMPTED_BASE Audit red required merges 2026-12-08`; `BASE_BRANCH_HEALTH PASS 0 ada32fbb7...`; exit 0 | LOCAL |
| Advanced-base pull-request job | `Base branch health` at `BASE_SHA 038d9ea500e5f45279acf9e01d2335eedbecba82` | Two `UNHEALTHY_BASE` lines (Audit at `2026-12-01T06:59:57Z`; manifest schema at `2026-12-01T06:58:54Z`); `EXEMPTED_BASE Audit red required merges 2026-12-08`; `BASE_BRANCH_HEALTH VIOLATION 1 038d9ea500e5f45279acf9e01d2335eedbecba82`; exit 1 | CI |
| Later-base pull-request job | `Base branch health` at `BASE_SHA 6d2090fbbc3f3887e4d14fb3d207c5f82781dc11` | `UNHEALTHY_BASE failure Work Item manifest schema (read-only baseline) 2026-12-01T08:21:52Z`; `STALE_BASE_HEALTH_EXEMPTION Audit red required merges 2026-12-08`; `EXEMPTED_BASE Work Item manifest schema (read-only baseline) 2026-12-08`; `BASE_BRANCH_HEALTH VIOLATION 1 6d2090fbbc3f3887e4d14fb3d207c5f82781dc11`; exit 1 | CI |
| Repository hygiene hard gate | `Repository hygiene (hard gate)` | `new-file admission violation: no allowlist rule for 'scripts/ci/config/base-health-allowlist.yaml'` | CI |

The first live base check against `ada32fbb7...` passed with the Audit
exemption. The later `038d9ea50` pull-request run found two unhealthy checks;
the Audit entry was exempted, while the manifest-schema entry had not yet
been added, so the gate correctly exited 1. The allowlist was extended with
the second dated entry in response.

At `6d2090fb`, the manifest-schema check remained unhealthy, but
`Audit red required merges` was green on main. The job therefore reported
the Audit entry as stale and exited 1. The Audit entry was removed in this
change, exactly as the removal rule requires; the manifest-schema entry
remains and is the sole surviving exemption.

The hygiene hard gate's admission failure was addressed by adding only
`scripts/ci/config/base-health-allowlist.yaml` to `ALLOWED_DATA_PATHS` in
`scripts/ci/check_repository_hygiene.py`, with a comment identifying
AID-2026-514 and `scripts/ci/check_base_branch_health.py` as its sole
consumer. The gate's other lines and its prohibition on directory-wide
YAML allowances remain unchanged.

Exact-Head CI, independent review, and Owner acceptance remain pending.
