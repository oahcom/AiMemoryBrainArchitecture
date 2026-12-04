# AID-2026-839 session evidence

## What this session did

- Read `D:\code\_aimb\gap_now.md` §1/§3 and `crates/memory-storage-sqlite/src/uow.rs` at the
  recorded baseline `07bbce171b9727b293a47616eb4456a47642e5be` (`origin/main`, #2418).
- Confirmed the five ports were still absent at the baseline:
  `git grep -n -E "pub trait (EventAcceptance|CanonicalCommit|CompileOutbox|PublicationDecision|GidDecision)Port"` → no matches.
- Confirmed `ActiveWriteTx` exposes `&Connection` (crate-private `connection()`), `commit()`
  and a rollback-on-drop guard, and no `&Transaction`; the trait signature therefore takes
  `&mut ActiveWriteTx<'_>` behind a `UnitOfWorkWriteTx` marker so the bound can live in L1.
- Implemented the five ports in `memory-event-store::uow_ports` and their SQLite adapters in
  `memory-storage-sqlite::uow_ports`, extending `DAuthorityPort` with an in-tx entry point and
  extracting three `*_in` helpers so no business logic is duplicated.
- Wrote `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs` (6 tests) at the registry's
  `planned_test_path`; no change to `scripts/ci/rt_gates.json` was needed.
- Owner ruling (2026-12-03, `reply-6b0ce1c9-130509.md` Q2=D) re-assigned RT harness ownership
  to the #2450 lane. Overlap check against `origin/feat/rt-harness`: that branch adds
  `rt_02_fts_authority.rs`, `benchmarks/brain-bench/benches/concurrency.rs`,
  `scripts/ci/check_rt_contract.py` + tests; it does **not** add `rt_01_single_uow.rs` and
  asserts none of RT-01 (a)–(e). This work item therefore continues, and it does not touch
  `scripts/ci/check_rt_gates.py` or `.github/workflows/arch-gates.yml`.

## Verification actually performed (before the toolchain broke)

All commands run in this lane's own worktree with its own `target/` (empty at first run, 29
packages compiled from scratch):

- `cargo test -p memory-storage-sqlite` — all suites green, including
  `rt_01_single_uow` 6/6.
- `cargo test -p memory-store` — green (35 tests across suites).
- `cargo test -p memory-event-store -p memory-event-store-sqlite` — green.
- `cargo build --workspace` — `Finished dev`.
- `cargo clippy --workspace --all-targets -- -D warnings` — no warning, no error.
- `python -X utf8 scripts/ci/check_crate_layering.py` — `RESULT: PASS` (14 dev edges
  unchanged, no cycle).
- `python -X utf8 scripts/ci/check_rt_gates.py` — `RT-01 NOT_RUNNABLE` (path exists, no
  recorded run), summary `passed=0 failed=0 not_runnable=7 path_missing=13`.
- `python -X utf8 scripts/ci/check_rt_gates.py --run` — `RT-01 PASSED`; also `RT-05/07/15/17/20
  PASSED`, `RT-19 FAILED` (pre-existing: #2410 removed `memory-compiler -> rusqlite` while
  `rt19_pending_removal.json` still registers it), `RT-01..20` overall `NOT READY` because 13
  paths are still missing.

## Toolchain status at the end of the session

`rustc --version` → `error: missing manifest in toolchain 'stable-x86_64-pc-windows-gnu'`, with
26 concurrent `rustup` processes on the machine. No `rustup` command was run by this session.
The final edits after the last successful compile are comments/formatting only; they were
formatted with the toolchain's `rustfmt` binary directly and re-checked clean. Local
re-verification of the final tree is deferred to CI.

## Files

- `crates/memory-event-store/src/uow_ports.rs` (new)
- `crates/memory-storage-sqlite/src/uow_ports.rs` (new)
- `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs` (new)
- `crates/memory-storage-sqlite/src/authority.rs`, `forget.rs`, `gid_ledger.rs`,
  `projection_gate.rs`, `lib.rs`, `Cargo.toml`
- `crates/memory-event-store/src/lib.rs`
- `scripts/ci/crate_layers.json` (one declared normal edge: L2 adapter -> L1 port crate)
- `14-ai-development/work-items/AID-2026-839/`, `14-ai-development/work-items/INDEX.md`
