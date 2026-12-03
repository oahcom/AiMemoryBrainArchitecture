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

Repair authoring session for AID-2026-982. The session was given the measured defect that
`.github/workflows/bilingual-docs.yml` gained a `push: branches: [main]` trigger in #2375 while
`scripts/ci/pr_context.py` still rejected every event other than `pull_request` and `merge_group`, so the
GOV-DOC-001 job fails closed on every main push. The session produced the push event mode, the four
regression tests and the small testable extraction of the gate's declaration rule. The coordinator applied
the change mechanically, rebased it onto the current main and ran the commands below.

implementing_ai_session: 9router-hermes-subagent (AID-2026-982)

## Actual AI input

`prompt-v1.md` in this directory.

The session's stated rationale: a trigger without an event mode turns a missing check into a permanent red
on the branch it protects. Adding the mode must not buy green by weakening the verdict — with no pull
request there is no body, so every body-dependent exemption (`BILINGUAL-MANIFEST`, `BILINGUAL-EXCEPTION`)
must be treated as absent and the gate must take its strict path.

## AI-visible output

- `scripts/ci/pr_context.py`: `resolve_push_context()` derives the changed set from the payload's
  `before`/`after` (`git diff --name-status --no-renames`), degrades to `after^..after` when `before` is
  the all-zero branch-creation SHA, then to `HEAD~1..HEAD`, and fails closed when no range is readable.
  `resolve_context()` dispatches `pull_request`, `merge_group`, `push` and still rejects anything else.
  The push branch forces `PR_BODY=""` (an environment `PR_BODY` is ignored), leaves `PR_NUMBER` unset,
  and `write_github_env()` now writes only the fields the event resolved.
- `scripts/check_bilingual_docs.py`: `manifest_status()` and `declaration_errors()` extracted from `main()`
  verbatim, so the bodyless verdict is one testable rule instead of an inline block; no threshold changed.
- `scripts/ci/test_pr_context.py`: four regression tests over real fixture repositories.

## Coordinator verification (measured, not asserted)

- `python -X utf8 scripts/ci/test_pr_context.py`: `OK`, `Ran 13 tests`, exit 0 (9 pre-existing plus 4 new).
- `python -X utf8 scripts/check_bilingual_docs.py` with `BASE_SHA/HEAD_SHA` set to this branch's range:
  exit 0, `Bilingual documentation and prompt-library gate: PASS`.
- `cargo fmt --all -- --check`: exit 0 (no Rust source touched).

## Not verified

- Exact-Head CI, independent review and Owner acceptance are not asserted here.
- Main-branch pushes that modify a normative Markdown source will report a failure by design, because the
  push event carries no PR body to declare a manifest or an exception.
