---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

Repair authoring session for AID-2026-978. The session was given the three measured CI defects (a
quota-exhausted required-context drift check that reported INCOMPLETE, a documentation workflow with no
main-push trigger, and a rust-workspace-test push filter that omitted `benchmarks/**`, `scripts/ci/**` and
`tests/**`) plus the constraint set, and produced the checker change, the four regression tests and the two
workflow edits. The coordinator applied them mechanically and ran the commands below.

implementing_ai_session: 94e016e2-5e76-4ec9-83a1-acc16054b62e

## Actual AI input

`prompt-v1.md` in this directory.

The session's stated rationale: installation-level quota exhaustion is a transport condition, not missing
evidence, so INCOMPLETE must be reserved for the case where retries and every fallback failed; and a
required check that never runs on the branch it protects cannot detect drift at all.

## AI-visible output

The complete edited `scripts/ci/check_required_context_drift.py` (retry helper, GraphQL fallback, rewritten
`_fetch_required_contexts`), four added tests in `scripts/ci/test_check_required_context_drift.py`, the
`push: branches: [main]` trigger in `.github/workflows/bilingual-docs.yml`, and the three added
`push.paths` entries in `.github/workflows/rust-phase1.yml`.

## Coordinator verification (measured, not asserted)

- Mock API answering `HTTP 403 API rate limit exceeded for installation` twice and then succeeding:
  the `origin/main` copy of the checker exits 2 with `REQUIRED CONTEXT DRIFT: INCOMPLETE`; the repaired
  checker exits 0 with `source=protection` after the 1s + 4s backoff.
- `python -X utf8 scripts/ci/test_check_required_context_drift.py`: `OK`, `Ran 45 tests`, exit 0.
- `python -X utf8 scripts/ci/test_bind_gov_doc_001_input.py`: `OK`, `Ran 28 tests`, exit 0.
- `yaml.safe_load` over both edited workflows: exit 0.
- `cargo fmt --all -- --check`: exit 0.
- `cargo metadata --no-deps --format-version 1`: 15 workspace members, `brain-bench` among them at
  `benchmarks/brain-bench`.

## Quota-exhaustion follow-up

The GOV-DOC-001 input binder failed with
`input binding failed: … HTTP 403 … API rate limit exceeded for installation`. Its retry loop and the
drift checker's now share one transport (`scripts/ci/github_api.py`): 1s/4s/16s, three retries, and a
`RateLimitExhausted` failure that says `QUOTA EXHAUSTED (retryable transport failure, not a binding
defect)`. The live PR-body read tries GraphQL `pullRequest.body` first and uses REST only as the
fallback. `capture` still calls no API at all.

## Not verified

- The prompt digest is recorded from the committed snapshot; the relay does not prove model identity.
- Exact-Head CI, independent review and Owner acceptance are not asserted here.
