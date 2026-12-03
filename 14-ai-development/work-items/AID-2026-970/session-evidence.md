# AID-2026-970 — Session evidence

Role: coordination-assigned repair session (`lane-gov/blobpin2`).
Attribution: user-authorized operator, delegated by the account owner.
Implementing AI session identity: NOT_RECORDED for this subagent session; the coordination
session that dispatched the assignment is recorded in the pull request body.

## Base

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `9b97a0a77c7e89ecbb1b9d4294707bd392ddca10`
- Worktree: `D:\code\_aimb_bp2`, branch `lane-gov/blobpin2`.

## What was measured before any change

`check_manifest_blob_pins.py --commit HEAD --diff-base origin/main` reports a transition only
when the target tree's declared pin differs from the committed bytes, or when a ledger row
already claims the identity. Both prompt files currently match their declared pins, so the two
transitions below are latent debt: they become `UNLEDGERED_TRANSITION` findings the moment a
candidate declares either intermediate value.

Walking the first-parent history of the two manifests since the ledger baseline
`695040001604bc7555a4cb763b1fe370b021b740` shows exactly two pin-changing commits:

| identity | commit | previous | new |
|---|---|---|---|
| AID-2026-707 prompt.top_level.prompt_file (sha256) | 64331fca80 | 484e56c9… | fa5ac1fc… |
| AID-2026-707 prompt.top_level.prompt_file (sha256) | e6fa679b8e | fa5ac1fc… | 484e56c9… |
| AID-2026-707 session_evidence[0].executed_prompt_snapshot_file (sha256) | 64331fca80 | 484e56c9… | fa5ac1fc… |
| AID-2026-707 session_evidence[0].executed_prompt_snapshot_file (sha256) | e6fa679b8e | fa5ac1fc… | 484e56c9… |
| AID-2026-707 session_evidence[0].executed_prompt_snapshot_file (bytes) | 64331fca80 | 14856 | 15586 |
| AID-2026-707 session_evidence[0].executed_prompt_snapshot_file (bytes) | e6fa679b8e | 15586 | 14856 |
| AID-2026-822 prompt.top_level.prompt_file (sha256) | 64331fca80 | e38abc9e… | 3cbbb630… |
| AID-2026-822 prompt.top_level.prompt_file (sha256) | e6fa679b8e | 3cbbb630… | e38abc9e… |
| AID-2026-822 prompt.top_level.prompt_file (bytes) | 64331fca80 | 3982 | 3977 |
| AID-2026-822 prompt.top_level.prompt_file (bytes) | e6fa679b8e | 3977 | 3982 |
| AID-2026-822 session_evidence[0].executed_prompt_snapshot_file (sha256) | 64331fca80 | e38abc9e… | 3cbbb630… |
| AID-2026-822 session_evidence[0].executed_prompt_snapshot_file (sha256) | e6fa679b8e | 3cbbb630… | e38abc9e… |
| AID-2026-822 session_evidence[0].executed_prompt_snapshot_file (bytes) | 64331fca80 | 3982 | 3977 |
| AID-2026-822 session_evidence[0].executed_prompt_snapshot_file (bytes) | e6fa679b8e | 3977 | 3982 |

`64331fca80` is "fix(work-items): resolve the AC4 dangling paths and repin the manifest prompt
digests (AID-2026-964) (#2386)". `e6fa679b8e` is "fix(work-items): repin AID-2026-707/822
prompt evidence to the restored bytes (GAP-27) (#2463)".

## What was changed

Fourteen rows were appended to the seven-column table in `scripts/ci/manifest-pin-ledger.md`,
two per identity, in chronological order. No pin, checker, baseline, workflow or crate file was
modified, and no `LEGACY_REMOVED` row was used: both prompt files exist and both byte strings
are reachable from the two commits above.

## What was verified

- Replaying every appended row against git: `previous_pin` equals the first-parent declaration,
  `new_pin` equals the repin declaration, each chain is continuous, and each chain's latest
  `new_pin` equals the target tree's declared pin.
- `check_manifest_blob_pins.py --commit HEAD --diff-base origin/main` exits 0.
- `cargo fmt --all -- --check` exits 0 (no Rust file changed).

Exact-Head CI, independent review and Owner acceptance are not asserted by this record.
