# Retroactive attestation — 27cfd2c on release/2026-12-17

This record re-attests direct-pushed commit `27cfd2cf2da0508a7efb6a5e746615be8608c1e1` on `release/2026-12-17`.

## Context

- The commit enabled concurrency `cancel-in-progress` on the PR lifecycle and fast-track train verification workflows on 2026-12-13.
- It was previously attested by PR #4187, which merged into `release/2026-12-15`.
- That attestation merge commit is not an ancestor of `release/2026-12-17`, so the release-train audit still treats `27cfd2c` as unverified and defers dependent PRs with `cherry_pick_blocked_by_missing_ancestor`.
- The workflow change is already reflected in the current contracts and covered by regression tests; this record only restores the attestation chain on the current release branch.

## Attestation

The machine-readable attestation is carried in the pull-request body so that the owner-gate squash merge preserves it in the merge commit message.
