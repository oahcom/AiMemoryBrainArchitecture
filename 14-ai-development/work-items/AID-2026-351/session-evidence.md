---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2026-351/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Figures in this record were produced by operator-run commands on 2026-11-29; no independent reproduction is claimed."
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
    canonical_scope: "Record for AID-2026-351; this record does not establish normative requirements or acceptance."
    canonical_scope_id: "ai-development/aid-2026-351-record"
    canonical_scope_keywords:
      - "AID-2026-351"
      - "markdown link integrity"
      - "ratchet"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-351 — Session evidence

## Session role / use case

**Session role:** IMPLEMENTER.

**Use case:** Add a shrink-only ratchet that freezes the 20 pre-existing dangling Markdown
relative links and fails on any new one.

## Session identification

- Work item: `AID-2026-351`.
- Tracking issue: `#1575`.
- Repository: `oahcom/AiMemoryBrainArchitecture`.
- Branch: `ci/2026-11-28-aid351-markdown-link-integrity`.
- Implementing AI session identifier: `6b0aa073-d588-83ec-b6de-13b834ebf259`.
- Session role: `IMPLEMENTER`.

## Executed prompt snapshot

- Recorded snapshot destinations: `prompt-v1.md` (the initial brief) and `prompt-v2.md` (the
  test-reachability corrective).
- Recorded byte counts and SHA-256 values are pinned in `manifest.yaml`.
- Executed prompt provenance: `NOT_VERIFIED`.
- Session reference status: `RECORDED`.

Two further corrective messages were sent to the same conversation: one reporting the two
failing tests with their verbatim bodies, and one asking for a single test-expectation fix. They
are not recorded as separate snapshots because they quote the failing test text verbatim and
add no new instructions beyond "fix this".

## Execution scope

1. `scripts/ci/check_markdown_link_integrity.py` — new checker.
2. `scripts/ci/test_check_markdown_link_integrity.py` — new, 15 tests.
3. `scripts/ci/baselines/dangling-markdown-refs.txt` — new baseline.
4. `.github/workflows/markdown-link-integrity.yml` — new workflow.
5. Two existing workflows gained one step each so the new self-tests are reachable.

## Execution constraints

- The gate may only add failures; it must never turn a failing run green.
- The baseline may only shrink.
- Missing, empty or duplicated baseline is INCOMPLETE (exit 2), never a silent pass.
- Standard library only; no existing gate, baseline or allowlist changes.
- Every new `test_*.py` must be executed by a workflow.

## Actual AI input

The requester supplied:

- The exact extraction rules, including "blank fenced blocks and inline code spans first" and
  "resolve relative to the referencing file's directory".
- The 21-entry baseline produced by an independent generator.
- The exit-code contract and the shrink-only semantics, pointing at
  `scripts/check_bilingual_docs.py`'s `write_baseline()` as the model.
- The test-reachability rule, after the first push failed `Repository hygiene`.

## AI-visible output

The authoring session returned four `|CREATE` blocks, then, after the failing tests were
reported, one `|REPLACE` block fixing the template-skip and the `..` normalisation, then two
workflow blocks, then one test-expectation block.

The operator applied each round with `apply_blocks.py`, ran the tests after every round, and
regenerated the baseline with the checker's own `--write-baseline` rather than editing it by
hand.

## Verification and status

- `python -m unittest scripts.ci.test_check_markdown_link_integrity`: 15 tests, OK.
- `check_markdown_link_integrity.py --tree HEAD`: PASS (20 pre-existing).
- `check_test_reachability.py`: 89/89 reachable.
- `check_repository_hygiene.py`: exit 0.

Recorded status: pull request PENDING, CI NOT_CLAIMED, review NOT_ASSIGNED, acceptance
NOT_ASSIGNED, prompt provenance NOT_VERIFIED.
