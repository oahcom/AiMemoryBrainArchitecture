# AID-2026-956 — session evidence

## Sessions

| Role | Session | Prompt | Provenance |
| --- | --- | --- | --- |
| design ruling | ChatGPT `6b0fffbb-6cf4-83ee-8f1c-5e93dc9dbd9e` (acct9, via `chatgpt-session-ops`) | `brain1-consult.md` (design question, four sections A–D) | NOT_VERIFIED (server reply archived at `replies/reply-6b0fffbb-192520.md`) |
| implementation | subagent dispatch under the coordinator session for `#2180` | `14-ai-development/work-items/AID-2026-956/prompt-v1.md` | RECORDED_SNAPSHOT |

## What the design ruling said, and where this item deviates

The ruling (verbatim positions):

- **A**: choose A2 — with one path given, the other inherits it; with neither given, both use
  `brain.sqlite`.
- **B**: the existing test that pins "an unnamed run leaves no database behind" encodes the old
  contract and may be rewritten as a contract migration, keeping the repeated-run and
  no-collateral-damage assertions.
- **C**: `SqliteUnitOfWork` in `memory-storage-sqlite`, explicit transaction-state guard with a custom
  error, `Drop` rollback without `panic!`, tests that match the error variant rather than `is_err()`.
- **D**: register the pair in `baseline.declared_normal_edges` and delete it from `baseline.dev_edges`
  — and do not fabricate a normal edge that no production code uses.

Two deviations, both evidence-driven, both to be re-put to the same session:

1. **A1 instead of A2.** A2 (either path names both) contradicts an Owner ruling of 2026-11-22 that is
   pinned by `crates/brain-cli/tests/event_store_acceptance.rs::compile_leaves_no_durable_result_behind`:
   it runs `compile --event-store <x>` twice against the same database and expects both runs to succeed.
   Under A2 the second run would fail at `create_memory`, because the memory would already be in `<x>`.
   A1 (an unnamed path falls back to the one default) satisfies the dispatched requirement — "when
   `--store` / `--event-store` are not given, both point at the same file" — without contradicting that
   ruling or rewriting that test.
2. **D not applied.** `scripts/ci/crate_layers.json` is out of scope for this item by dispatch. The
   ratchet failure is therefore expected and is reported, not hidden.

The ruling's point that "the same path is not the same connection" is honoured: `brain-cli` opens the
database through a `SqliteUnitOfWork` for a writability/lock preflight and releases it, then each
adapter opens its own connection. Nothing here claims cross-adapter atomicity.

## Local verification (Windows, `powershell -NoProfile`, no WSL)

```
cargo test -p brain-cli --offline                                  exit 0
cargo test -p memory-event-store-sqlite --offline                   exit 0
cargo test -p memory-storage-sqlite --offline                       exit 0
cargo clippy -p brain-cli -p memory-event-store-sqlite --all-targets -- -D warnings   exit 0
cargo fmt --all -- --check                                          exit 0
python scripts/ci/check_crate_layering.py --mode ratchet            exit 1 (expected, see above)
python scripts/ci/check_crate_layering.py --mode hard               exit 1 (pre-existing DEP-ADAPTER-02)
```

## Known limits

- The default `brain.sqlite` is still process-scoped: it lives in one per-run directory that is removed
  on exit. Making it durable in the caller's working directory would collide with every test that
  invokes `compile` without a path, and would contradict the same 2026-11-22 ruling.
- OD-01-C is a skeleton. `SqliteEventStore` shares no connection with `SqliteMemoryStorage`; wiring them
  onto one connection needs a shared-ownership `Connection` plus `from_connection` constructors on both
  adapters. That is the prerequisite this item does not meet.
