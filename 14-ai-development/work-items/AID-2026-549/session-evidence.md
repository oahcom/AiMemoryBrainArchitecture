---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "The prompt snapshot is committed in the work-item directory with the recorded LF-normalized measurements. The raw reply remains local; original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-549 Session Evidence

## Session role / use case

IMPLEMENTER — make the repository-hygiene review-contract scan
event-independent by anchoring its baseline and base-side findings on
`git merge-base(--base, --head)` instead of the event-supplied `--base`
tree.

This work was performed for repository
`oahcom/AiMemoryBrainArchitecture`, on branch
`fix/aid-2026-543-review-contract-merge-base`.

## Actual AI input

The ChatGPT session identifier is:

- `conv_id`: `6b0ddbc8-8a74-83ec-a113-463aea06f441`
- Account: `acct5`
- Channel: direct session connection, PoW channel

The executed prompt is a local snapshot named
`n30-hygiene-merge-base.md`, committed to the repository as
`14-ai-development/work-items/AID-2026-549/prompt-v1.md`.

Committed snapshot measurements, after LF normalization under the
repository's `.gitattributes` rules:

- Size: 10915 bytes
- SHA-256: `cac2b95fcd1aa54879376d0a12c94bf1506024a48ef870d2b07b8df9771b9b4d`
- Git blob: `36321d823bbddfea36e522cb5cc224735b00353b`

The prompt snapshot and its measurements were supplied by the executor.
The prompt itself is included in the repository at the path stated above.

## AI-visible output

The ChatGPT session produced the verbatim edit blocks for
`scripts/ci/check_repository_hygiene.py` and
`scripts/test_check_repository_hygiene.py`, plus the diff summary.

The raw ChatGPT response was saved locally by the executor as:

`scripts/accounts/acct5/replies/reply-6b0ddbc8-042656.md`

That raw reply has not been committed to the repository.

The executor mechanically applied the blocks, corrected one fixture
inconsistency in the new test (the head tree's `INDEX.md` had to list both
work-item directories for index membership), and ran the offline
verification.

## Execution boundary

The change is scoped to the review-contract anchor:

- The review baseline and base-side findings are read from the merge-base
  tree of the supplied base and head.
- `review_contract_base` prints the merge-base;
  `review_contract_event_base` prints the event-supplied `--base`.
- New-path admission, its allowlist, the `base=` admission log field, the
  ratchet decision logic, baseline files and thresholds are unchanged.

The executor environment was Windows PowerShell with Python 3.12. No WSL
was used.

## Verification

- `python -m unittest test_check_repository_hygiene.py`: all tests pass,
  including the new
  `test_review_contract_is_stable_across_two_base_commits`.
- Pre-fix control: with the unmodified checker, the new test fails under
  the advanced base with
  `review contract regression: '14-ai-development/work-items/AID-2099-999/manifest.yaml': REVIEW_STATUS_INVALID`,
  which is the reported "never turns green" failure mode.

This record documents the session and the executor-reported local
artifacts. It does not claim that the raw reply is committed to the
repository.
