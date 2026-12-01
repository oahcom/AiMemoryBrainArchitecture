# AID-2026-703 — Authorized task (v1)

Eliminate the SQLite ForgetFence sequence fork so **D is the sole logical
Fence/Cursor issuer** and Storage only persists and validates D-issued values.

## Scope

In scope (only these files):

- `crates/memory-event-store-sqlite/src/forget_fence.rs`
- `crates/memory-event-store-sqlite/tests/forget_fence.rs`
- `crates/memory-event-store-sqlite/tests/forget_fence_real_schema.rs`

Out of scope / must not change: `authoritative_fence.rs`, crate `lib.rs`,
`crates/memory-event-store/src/lib.rs`.

## Requirements

- Storage must not allocate, increment, or reconstruct a logical generation.
  `record_forget` accepts the D-issued generation and persists it atomically.
- Idempotent on same namespace + generation + digest; conflict on a changed
  digest; regression rejected below the stored and global watermark.
- Remove the `fence_meta`/`next_seq` local authority; quarantine legacy
  locally-minted rows on open without promoting them to D authority.
- `open_existing` and restore fail closed on an unmigrated legacy database.

## Acceptance

- `cargo test -p memory-event-store-sqlite` green.
- `cargo clippy -p memory-event-store-sqlite --all-targets -- -D warnings` green.
- `cargo fmt -p memory-event-store-sqlite -- --check` green.
