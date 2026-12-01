---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-576 — session evidence

## Identity

| Field | Value |
|---|---|
| Work item | AID-2026-576 |
| Repository | oahcom/AiMemoryBrainArchitecture |
| Base branch | `main` |
| Base commit | `d448fd6f657c70e6748870745848e81989e65983` |
| Source branch | `fix/fence-issuer-api-seal-d448fd6` |
| Implementing AI session | `6b0eaca5-1390-83ec-a938-9df447a91807` |
| Prompt snapshot | `14-ai-development/work-items/AID-2026-576/prompt-v1.md` |

## Session role / use case

Implementation authoring. One delegated agent in a partitioned tree owns exactly
one file, `crates/memory-event-store-sqlite/src/lib.rs`, and must land a
type-level seal of the storage-local fence/cursor surface without touching the
three files owned by sibling agents and without breaking any caller.

A second use case: the plan and the PR body were to be authored by an external
review session rather than by the implementing agent, so the design decision is
separable from the mechanics.

## Actual AI input

The executed prompt is committed verbatim as
`14-ai-development/work-items/AID-2026-576/prompt-v1.md` (18896 bytes,
sha256 `880d0fadee608225ae4d3386edb06efc3c97f080be5a24a9c897cb2934e1a3b5`).

It carries: the eleven specification clauses with their line numbers; the hard
constraints (one file, no trait or struct definition changes, no `#[allow]`, no
deleted tests, ≤400 diff lines); the measured caller set from `git grep`; the
six bypass paths found by reading `lib.rs`; and four candidate designs with
their breakage analysis, one of which the reviewer was asked to refute.

Discussion-session id for the authoring turn: `6b0eaca5-1390-83ec-a938-9df447a91807`.

## AI-visible output

The review session declined the headline claim rather than inventing a seal it
could not build, and that refusal is the useful part of the output:

> 在当前约束下，B1/B2 无法通过仅修改 `lib.rs` 实现真正的编译期封堵。原因是
> `EventStore` trait 的 `accept(&mut self, EventEnvelope, &[ScopeRef])` 没有权威
> 证据参数，而且现有调用方直接依赖 `SqliteEventStore::open()` 返回的对象实现该
> trait。只要保留 trait 实现、构造签名和所有现有调用点，就不存在能够强制每次
> `accept` 都携带 D-issued Fence 与 I-issued PermissionEpoch 的类型级机制。

Its verdict table: B3 and B4 `SEALED-IN-THIS-PR`; B1, B2, B5, B6 `OUT-OF-SCOPE`
with the owning file named for each. Its delivered code was the two private-field
newtypes, the accessor return-type change, the `ORDER BY` replacement, the two
regression tests and the `compile_fail` doctests — all of which are in the diff.
Its PR body draft is the basis of the PR text, with the mapping table and the
path claims corrected against this tree.

## Scope actually executed

One file: `crates/memory-event-store-sqlite/src/lib.rs`.

## What was measured before the change

`git grep` over the base commit established the caller set that constrains the
public surface:

- `PendingCompileIntent::outbox_row()` — `crates/brain-cli/src/main.rs:598`
  (`eprintln!` → needs `Display`), `crates/brain-cli/tests/event_store_acceptance.rs:285`
  (`assert_eq!` → needs `Debug + PartialEq`).
- `PendingCompileIntent::event_row()` — `crates/brain-cli/tests/event_store_acceptance.rs:286`.
- `PendingCompileIntent::{receipt,payload_bytes,envelope}` —
  `crates/memory-compiler/src/lib.rs:297-315`, `crates/brain-cli/src/main.rs:586`.
- `SqliteEventStore::open` / `in_memory` — 40+ call sites across `brain-cli`,
  `memory-compiler`, `src/payload.rs`, `tests/`, and this crate's own test module.

## Defects found and disposition

| id | Finding | Disposition |
|---|---|---|
| B1 | `EventStore::accept` persists without observing a D-issued Fence generation/cursor or an I-issued PermissionEpoch. The trait signature has no slot for authority evidence, so the compiler guarantees the bypass. | OUT-OF-SCOPE. Belongs to `crates/memory-event-store/src/lib.rs` (trait) and `src/authoritative_fence.rs`. Not claimed as fixed. |
| B2 | `open` / `in_memory` produce a store with no authority attachment and no type-state distinction. | OUT-OF-SCOPE, same owner as B1. A compile-time seal here is impossible while both the constructor signature and the trait signature must stay unchanged: a value of an admitted type must be constructible from a path alone. |
| B3 | `outbox_row()` / `event_row()` returned the raw SQLite AUTOINCREMENT counter as `i64`. | SEALED. Private-field newtypes. |
| B4 | `pending_compile_intents()` used `ORDER BY o.created_at ASC` where `created_at` is `SystemTime::now().as_nanos()`. An NTP step backwards inverts acceptance order. | FIXED. Ordered by `e.event_row ASC, o.outbox_row ASC`. |
| B5 | `Self::receipt()` encodes the physical rowid into `event:{row}` / `receipt:{row}`, and `row_id()` parses it back; every test and `brain-cli` depend on that encoding. | OUT-OF-SCOPE. Owned by `crates/memory-event-store/src/lib.rs` (`AcceptedReceipt`) and the adapter's receipt identity contract. |
| B6 | `pub mod forget_fence;` publishes the local `fence_meta.next_seq` minting surface. | OUT-OF-SCOPE. `tests/forget_fence.rs` and `tests/forget_fence_real_schema.rs` import that path, so visibility cannot be narrowed here; a `#[deprecated]` marker would fail `clippy --all-targets -D warnings` on those external test crates. |

## Verification on base `d448fd6f6`

```
cargo test      -p memory-event-store-sqlite   → 0  (33 lib + 5 + 2 + 6 + 6 doctests)
cargo clippy    -p memory-event-store-sqlite --all-targets -- -D warnings → 0
cargo fmt       -p memory-event-store-sqlite -- --check                   → 0
cargo check     --workspace --all-targets                                 → 0
```

`cargo check --test -p memory-event-store-sqlite` is not a valid invocation —
`--test` takes a target name (`error: "--test" takes one argument`). The
equivalent gate was run as `cargo test -p memory-event-store-sqlite` (exit 0)
plus `cargo check --workspace --all-targets` (exit 0), which covers the four
test targets and every downstream crate.

The C toolchain needed `mingw64\bin` prepended to `PATH`: the default `gcc.exe`
on this host cannot locate `cc1`, so a cold `libsqlite3-sys` build fails. No
repository file was changed for this.

## Mutation checks

A test that cannot fail is not a test. Both claims were falsified on purpose:

1. Restoring `ORDER BY o.created_at ASC, o.outbox_row ASC` →
   `pending_compile_intents_preserve_acceptance_order_after_clock_rollback`
   fails at the ordering assertion.
2. Making `CompileOutboxRow.0` public →
   `CompileOutboxRow (line 63) - compile fail` fails with
   `Test compiled successfully, but it's marked compile_fail`.

Because `cargo test --lib` does not execute doctests, the seal claim would be
unverified without a positive control. `CompileOutboxRow` therefore also carries
a passing doctest (`reachable::<memory_event_store_sqlite::CompileOutboxRow>()`)
that proves the type path resolves from an external crate, so the `compile_fail`
cases fail on the private constructor rather than on an unresolved import.

## Known interaction with open PR #1972

PR #1972 (`fix/c4-event-store-append-only`) adds `compile_outbox_no_update` and
`event_payloads_no_update` triggers to `initialize()`. Its hunks do not overlap
this change textually, but its trigger would block the clock-rollback fixture's
`UPDATE compile_outbox`. The fixture therefore drops the trigger with
`DROP TRIGGER IF EXISTS compile_outbox_no_update;` before the update — a no-op
on the current base and correct once #1972 lands. The two PRs touch disjoint
regions of the same file (`initialize()` and the tail test module versus the
type declarations, the read query, and two mid-module tests).

## Non-claims

This work item does not claim D-issued Fence enforcement, I-issued
PermissionEpoch enforcement, a closed SC-11, or any change to
`forget_fence.rs` / `authoritative_fence.rs`. SC-11 remains PARTIAL: the
storage-local sequence in `forget_fence.rs` is untouched.
