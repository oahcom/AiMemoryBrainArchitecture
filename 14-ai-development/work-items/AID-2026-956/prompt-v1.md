# AID-2026-956 — V3 #2180 OD-01 (B/C): one default `brain.sqlite`, storage dependency promoted to normal

## Dispatch

Subagent dispatch from the coordinator session for V3 review item `#2180`, `OD-01`
(`OD-01-A`, `OD-01-B`, `OD-01-C`). This work item carries the two parts that can
land independently:

- `OD-01-B`: `memory-storage-sqlite` is a `[dev-dependencies]` entry of
  `memory-event-store-sqlite`; V3 L41 requires a **normal** edge.
- `OD-01-A`: `git grep "brain.sqlite"` returns nothing; `brain-cli` resolves
  `--store` and `--event-store` as two independent paths, and with neither given
  each adapter creates its own process-scoped temporary database.
- `OD-01-C` (skeleton only): no `SqliteUnitOfWork` exists; three crates each call
  `Connection::open`, and `brain-cli` opens two databases per run.

## Measured facts at dispatch

- Base: `origin/main` @ `5958ff03824ca0424aba6557023164780b7f17c7` (the V3
  measurements were taken at `97f68978b7`; both facts re-verified here).
- `crates/memory-event-store-sqlite/Cargo.toml`: `memory-storage-sqlite` only in
  `[dev-dependencies]`; no production code in that crate referenced it.
- `crates/brain-cli/src/main.rs`: `TemporaryDatabase::new("event")` and
  `TemporaryDatabase::new("storage")` produced two different files per run.
- `scripts/ci/check_crate_layering.py --mode ratchet` baselines the pair as a
  dev edge (`baseline.dev_edges`, 16 entries).
- `--mode hard` already fails on this head for `memory-compiler ->
  memory-event-store-sqlite [DEP-ADAPTER-02] all-features`, which is
  pre-existing and unrelated to this item.

## Scope

1. Promote `memory-storage-sqlite` from `[dev-dependencies]` to `[dependencies]`
   in `memory-event-store-sqlite`, with a real production use so the edge is not
   a declaration-only artefact.
2. Introduce one default database resolution in `brain-cli`: a path not given
   falls back to a single `brain.sqlite` that both adapters share, plus a
   writability/lock preflight and the failure modes for it.
3. Define `SqliteUnitOfWork` (one connection, `begin_immediate`, refusal of
   nested begin, `Drop` rollback) and route `brain-cli`'s database open through
   it. Do **not** merge the two adapter crates and do **not** claim cross-adapter
   atomicity.

## Hard constraints

- Shared checkout is read-only; work in a `git worktree` off `origin/main`.
- Do not change baselines, allowlists, required contexts, `.github/**`, or
  `scripts/ci/crate_layers.json` (advice only).
- No push, no PR, no merge.
- Windows only: no WSL, no bash, no `/tmp`, no `/mnt/*`; `powershell -NoProfile`.
- If a step turns `cargo test` broadly red, stop and report rather than editing
  assertions to make it green.
- Design rulings go through the `chatgpt-session-ops` channel; a downgrade must
  state its reason.

## Verification

```
cargo test -p brain-cli
cargo test -p memory-event-store-sqlite
cargo clippy -p brain-cli -p memory-event-store-sqlite --all-targets -- -D warnings
cargo fmt --all -- --check
python scripts/ci/check_crate_layering.py --mode ratchet
```
