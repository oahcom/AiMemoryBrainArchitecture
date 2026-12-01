# AID-2026-611 — Executed prompt snapshot (v1)

Task: implement section 2 of
`09-security-governance/principal-actor-and-authorization-contract.md`
as an executable Rust contract inside `crates/memory-authorization`.

## Required behaviour

1. Eight typed scope dimensions — tenant, user, project, agent, agent_instance,
   task, session, environment — each carried as a `memory_domain::OpaqueId`.
   No free-text slot may exist.
2. `RequiredDimensions` declares, per action or resource class, which
   dimensions must be present. A declared-but-absent dimension fails closed
   with `RequiredDimensionMissing`; it never degrades into a wildcard.
3. An environment-dependent operation must bind `environment`; a label supplied
   only in free text is not a binding.
4. Wildcard (`*` anywhere), empty, blank, padded, whitespace-bearing and
   over-long values are rejected.
5. `fingerprint()` is deterministic, independent of insertion order, and
   distinguishes the same value bound to different dimensions.
6. Binding the same dimension twice with different values is
   `ConflictingDimension`.

## Constraints

- Only `memory-authorization` may change, plus its work-item record.
- Only the existing `memory-domain` dependency; no new crate.
- Fingerprint must not use `DefaultHasher`; FNV-1a 64 is written by hand and
  documented as a decision-cache key only.
- No `unwrap_or_default()` on a failure path.
- Tests live in an in-module `#[cfg(test)] mod tests` and are prefixed
  `scope_binding_`.
- `lib.rs` gains only `mod` and `pub use` lines.
- Local verification: `cargo test`, `cargo clippy -- -D warnings`,
  `cargo fmt --check`, all scoped to `-p memory-authorization`.
