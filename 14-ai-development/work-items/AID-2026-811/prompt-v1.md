# AID-2026-811 — Authoritative Forget Delivery Revocation

**Phase:** 2 — Pillar B.7  
**Work Item:** AID-2026-811  
**Tracking:** #1871, #1874

## Objective

Establish executable integration-test evidence that authoritative
forget operations cannot be undone by replaying previously delivered
context snapshots at the Agent Integration delivery boundary.

## Scope

Add two new artifacts without modifying existing files or adding
dependencies:

1. `crates/agent-integration/tests/authoritative_forget_delivery_revocation.rs`
2. `14-ai-development/work-items/AID-2026-811/prompt-v1.md`

## Required verification scenarios

1. **In-memory stale replay rejection**
   - Deliver version 1 containing a secret memory and a public memory.
   - Deliver version 2 containing only the surviving public memory.
   - Verify version 2 remains applied.
   - Verify replaying version 1 returns
     `AdapterError::VersionMismatch { expected: 3, received: 1 }`.

2. **File-backed persistence and restart**
   - Deliver versions 1 and 2 using `FileContextDeliveryAdapter`.
   - Drop the adapter and construct a fresh adapter using the same directory.
   - Verify version 2 remains observable.
   - Verify replaying version 1 returns
     `AdapterError::VersionMismatch { expected: 3, received: 1 }`.

3. **Skipped-version fail-closed behavior**
   - Deliver version 1.
   - Attempt to deliver version 3 without version 2.
   - Verify the adapter returns
     `AdapterError::VersionGap { current: 1, received: 3 }`.
   - Verify version 1 remains applied.

## Implementation constraints

- Rust 2021.
- Use existing `memory-context`, `memory-domain`, and
  `serde_json` dependencies only.
- Use the verified public APIs of `agent-integration`.
- Construct snapshots with `memory_context::build_context`.
- Use unique temporary directories under `std::env::temp_dir()`.
- Clean up temporary directories through RAII.
- Do not modify production implementation or existing tests.
- Do not introduce additional dependencies.

## Acceptance criteria

- All three integration tests are executable.
- Stale snapshots cannot resurrect forgotten context.
- File-backed delivery preserves the post-forget version across
  adapter reconstruction.
- Version gaps are rejected without mutating applied state.
- Both artifacts are rustfmt-formatted.
- The integration-test target compiles.
- Clippy passes with warnings denied.
