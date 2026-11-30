# Session Evidence — PR #1801

## Session role / use case

This document records the AI-assisted authoring session for PR #1801, `fix/main-health-push-claim`, in `oahcom/AiMemoryBrainArchitecture`.

The session addressed a false-positive work-item uniqueness violation on post-merge push events when an authoritative A-side claim originated from an Issue and therefore had `claim.pull_request_number: null`.

## Actual AI input

The user supplied the repository identity, the exact failing required-context output, the relevant implementations of `a_claim_authorises()` and `is_own_claim()`, the current `check()` loop, the A-side and B-side records for AID-2026-438, and the contrasting AID-2026-439 record.

The user instructed the AI to preserve the existing authorization functions, preserve PR and merge-group identity checks, reject terminal claim states, avoid workflow changes, and provide a minimal patch plus regression tests. The user also supplied the complete current offline fixture and the actual `invoke(repo, base, head, extra=...)` test executor so the final test code could match the repository's test harness.

The task required the AI to be the sole decision and text source. The operator applies the authored content mechanically and independently runs the repository checks.

## AI-visible output

The AI authored the post-merge authorization correction in `scripts/ci/check_work_item_uniqueness.py`.

The correction requires an existing A-side record and approval from `a_claim_authorises()`. For push events, an A-side claim with no PR binding may authorize its B-side projection. If the A-side claim is bound to a PR, that PR must equal the B-side reservation's PR. The existing authorization functions and workflow configuration remain unchanged.

The AI also authored regression-test code covering issue-origin claims with a null PR binding and rejection when the A-side PR binding differs from the B-side PR. The final test code uses the repository's existing `invoke()` helper and the offline A/B fixture.

The operator reported that the pinned AID-2026-438 push reproduction changed from `VIOLATION` to `WORK-ITEM UNIQUENESS: PASS`, and that the local test command completed with 35 tests passing before the PR was created. The PR head reported for this change is `6ef2fac6d5a08c585fe32b83d553bd43e6b690c0`.

This record distinguishes AI-authored implementation and test proposals from operator-executed application and verification. It does not claim that this evidence document is an original platform transcript or that it establishes a stable platform session identifier.
