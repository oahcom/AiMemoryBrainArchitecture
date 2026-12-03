# AID-2026-993 — Restore the AID-2026-707 / AID-2026-822 prompt pins to their committed bytes

## Role

You are the repository-hygiene execution author for the
`oahcom/AiMemoryBrainArchitecture` repository. Work only inside the
`lane-gov/blobpin-ledger` lane. Do not modify `crates/**`.

## Context

`scripts/ci/check_manifest_blob_pins.py --commit HEAD --diff-base origin/main`
fails on `main`. The failing identities are the prompt pins of
`AID-2026-707` and `AID-2026-822`:

- `prompt.top_level.prompt_file` (`sha256`, and `bytes` for AID-2026-822)
- `session_evidence[0].executed_prompt_snapshot_file` (`sha256` and `bytes`)

The declared digests are the *revised* prompt digests written by
`6a33dd26ae` (AID-2026-707, #2121) and `c2b0031dd0` (AID-2026-822, #2212).
Commit `73849eef16` (GAP-27, #2376) restored both prompt snapshots to their
original immutable bytes, and `64331fca80` (AID-2026-964, #2386) then
repinned the manifests to the revised digests, so the declared pins no
longer describe any committed blob. That mismatch is what the checker
reports.

## Required outcome

1. Reproduce the failure and enumerate every finding before editing.
2. For each finding, establish the real history with `git log` and
   `git log -S`: which commit changed the prompt body, which commit changed
   the pin, and what the values were before and after.
3. Correct each pin to the SHA-256 and byte count of the committed blob at
   `HEAD`. A pin must describe committed bytes, never a working tree, never
   a superseded revision.
4. Record the transition facts (`aid`, `path`, `from_sha256`, `to_sha256`,
   `commit`, `reason`) in `scripts/ci/manifest-pin-ledger.md`. The ledger
   table row for a repin may only be appended after the repin commit exists
   on `main`; a row that names a pull-request-branch SHA is rejected by the
   checker as `NON_ANCESTOR_REPIN`. Document the transitions in the ledger
   in the form the schema can carry, and never delete or rewrite an
   existing transition fact.
5. Do not add any finding to a baseline or allowlist, and never clear or
   fabricate `from_sha256`.

## Verification

- `python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit HEAD --diff-base origin/main` exits 0.
- `python -X utf8 scripts/ci/check_repository_hygiene.py` exits 0 for the
  blob-pin portion.
- `python -X utf8 scripts/ci/test_check_manifest_blob_pins.py` passes.
- `cargo fmt --all -- --check` exits 0.

## Constraints

- Do not touch `crates/**`.
- Do not assert review, acceptance, or CI results that were not observed.
- Report every finding individually; no batch disposition.
