# AID-2026-964 — Session evidence

Role: coordination-assigned repair session (`lane-gov/manifests`).
Attribution: user-authorized operator, delegated by the account owner.
Implementing AI session identity: NOT_RECORDED for this subagent session; the coordination
session that dispatched the assignment is recorded in the pull request body.

## Base

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `d970cf3ba2843eacbe89bd58e9e43c097991b6c1`
- The branch was first prepared on `c70edbf8e6dd6e85c9b8e404ee581da3130eee57` and rebased onto
  `d970cf3ba2843eacbe89bd58e9e43c097991b6c1` after `c65b7b71b8` (#2353) landed and resolved the
  AID-2026-388 and AID-2026-802 declarations on `main`; those two edits were dropped during the
  rebase.
- Worktree: a detached worktree created with
  `git worktree add <path> origin/main --detach`.

## What was measured before any change

`python -X utf8 scripts/ci/check_work_item_manifest_schema.py` on the base tree:

```
Manifest schema v2: total=353 compliant=232
AC4 violations: 3 manifest(s)
  AID-2026-044  documentation[2].path not in git tree: crates/bmcp-server/tests/protocol_parity.rs
  AID-2026-388  documentation[5].path not in git tree: crates/memory-context/tests/e2e_negative_paths.rs
  AID-2026-802  documentation[2].path not in git tree: crates/memory-context/tests/authoritative_fence_context_suppression.rs
```

`python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit c70edbf8e6dd6e85c9b8e404ee581da3130eee57`:

```
manifests=353 pins=1041 ok=1026 mismatch=11 path_missing=0 incomplete=4 unbound=0 excluded=0 invalid=0
ledger_violations=0
```

`python -X utf8 scripts/ci/check_repository_hygiene.py --base 718122d8066b8fbb2d1a066ae851291c60ca1759
--head c70edbf8e6dd6e85c9b8e404ee581da3130eee57` exited 0 with
`review_contract_violation_count=0`, `directories=363 linked=363`, `violations=0`.

## What was changed

1. `AID-2026-044`, `AID-2026-388`, `AID-2026-802`: the three dangling `documentation[*].path`
   entries were repointed at the artefacts that still exist in the committed tree and carry the
   same tests.
2. `AID-2026-600`, `AID-2026-707`, `AID-2026-822`, `AID-2026-920`: prompt pins recomputed from the
   committed blob bytes; the three manifests whose prompt bytes were genuinely revised also record
   `prompt_revised_by`.
3. `AID-2026-828`: the four `NOT_AVAILABLE` pin declarations were replaced with `NOT_VERIFIED`,
   the declaration the checker accepts for an unrecorded prompt snapshot.
4. `AID-2026-823`, `AID-2026-946`: the nested `evidence` entries dropped by `f9daafeb8b` (#2306)
   were restored; every restored path was verified to exist in the committed tree.

## Verification performed

All commands were run from the repair worktree against the committed tree. Results are recorded
in the pull request body, including the exact exit codes.
