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
      last_verification_note: "Local gate measurements are coordinator-reported and were captured on the tree of commit f28e23cbcd3530118bc39b9c91bab6cc9bf1e139. They are a pre-validation snapshot, not CI results."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-908 — Local cargo pre-validation snapshot

Purpose: a baseline of the three gates on this branch, so the same three gates can be re-run on a
new `main` after the **candidate** Pillar A baseline is accepted by the Owner lane (see
`authority-status-register.md` — BMCP 1.2.17 is not an approved baseline, and a PR number is not
approval), and the two results
can be diffed instead of re-argued.

Measured on: `f28e23cbcd3530118bc39b9c91bab6cc9bf1e139`
(`test(storage): close SC-17 cross-store authority and SC-10 multi-replica convergence`),
base `origin/main` = `d448fd6f657c70e6748870745848e81989e65983`.

Scope caveat: these three gate results correspond to head `f28e23cbcd`. Every later commit on this
branch is documentation only (`9355fb56e4`, `36dbe78b8e` and successors under
`14-ai-development/work-items/AID-2026-908/`), so the code tree is unchanged and these results still
apply to it; they do **not** apply to any later commit that touches `crates/`.

## Build environment (required on this machine)

```
$env:PATH="C:\Users\Administrator\AppData\Local\Microsoft\WinGet\Packages\BrechtSanders.WinLibs.POSIX.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe\mingw64\bin;C:\Users\Administrator\.cargo\bin;"+$env:PATH
$env:CC="gcc"
```

Without the WinLibs `mingw64\bin` prefix and `CC=gcc`, `libsqlite3-sys` fails at `cc1` lookup and
every crate in the workspace fails to build. No WSL is used; every command runs through
PowerShell.

## Gate 1 — formatting

Command:

```
cargo fmt --all
cargo fmt --all -- --check
```

Result: **exit 0**, no diff emitted. `cargo fmt --all` was run first because the delivered files
were not rustfmt-shaped; the subsequent `--check` is the gate.

## Gate 2 — workspace tests

Command:

```
cargo test --workspace --no-fail-fast
```

Result: **exit 0**.

- 76 `test result: ok.` lines, **0** `test result: FAILED` lines.
- Sum of passing tests across those binaries: **891**.
- Captured raw output: `C:\Users\Administrator\AppData\Local\Temp\opencode\gate-test.txt` (local
  only, not committed).

Crate-level breakdown for the crate this work item touches
(`cargo test -p memory-storage-sqlite`):

- `src/lib.rs` unit tests: 62 passed.
- `tests/sc10_replica_visibility.rs`: 6 passed.
- `tests/sc12_projection_fail_closed.rs`: 5 passed.
- `tests/sc13_restore_anti_rollback.rs`: 4 passed.
- `tests/sc17_gid_ledger.rs`: 5 passed.
- `tests/sc17_cross_store_terminal_authority.rs`: 5 passed.
- `tests/sc18_backup_restore_profile.rs`: 4 passed.
- `tests/sc10_multi_replica_convergence.rs`: 4 passed.

## Gate 3 — clippy

Command:

```
cargo clippy --workspace --all-targets -- -D warnings
```

Result: **exit 0**, no `warning:` or `error` line. Captured raw output:
`C:\Users\Administrator\AppData\Local\Temp\opencode\gate-clippy.txt` (local only).

## Anti-vacuity checks recorded in the same snapshot

Two deliberate mutations were applied to the tree, the corresponding test files were executed, and
the tree was restored:

- `ProjectionGateReason::Stale` replaced with `Fresh` in the stale branch of
  `src/projection_gate.rs` → `stale_projection_blocks_read` **FAILED**.
- The D-fence / I-epoch watermark comparison in `src/restore_gate.rs` replaced with `if false` →
  `pre_fence_backup_cannot_resurrect_forgotten_data` and
  `rejected_restore_leaves_live_database_unchanged` **FAILED**.

Restoration note that matters for anyone repeating this: `Copy-Item` preserves the source file's
`LastWriteTime`, so a restored file can be older than its build artifact and cargo will silently
reuse the mutated binary. After restoring, touch the files (or `git checkout --` them) before
re-running.

## What this snapshot is not

- It is not CI. No GitHub Actions result is recorded here, and none is claimed.
- It is not a statement about `main`. It is this branch's tree only.
- It does not declare any contract checkpoint PASS.

## Re-run procedure after the candidate Pillar A baseline is accepted

1. `git fetch origin main`
2. Re-run the three commands above on the rebased tree.
3. Diff the three outcomes against this snapshot: `fmt` must stay exit 0; the test count must be
   `891 + (new tests added by the baseline)`; clippy must stay exit 0.
4. Any new failure is attributed by re-running the failing binary alone, not by re-reading this
   document.
