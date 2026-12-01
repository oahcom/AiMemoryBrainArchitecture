# AID-2026-681 executed prompt snapshot (v1)

Task: turn §9 `RevocationState` (contract line 285) and §11 delegation/revocation
(lines 291-295) of `09-security-governance/principal-actor-and-authorization-contract.md`
into an executable Rust contract with unit tests, inside
`crates/memory-authorization/` only.

Binding constraints:

1. `RevocationState = Active | Revoked | Expired | Unknown`; `Unknown` is not active.
2. Revocation is a `PermissionEpoch`-changing event: it produces a new epoch and any
   `decision_epoch < new_epoch` is void. `epoch_registry` is not on `origin/main`, so
   reuse the crate's `PermissionEpoch` projection and note the future alignment point.
3. Epoch gap, offline or uncertain ordering must stop protected operations and demand
   resynchronization instead of continuing (fail closed).
4. An unexpired TTL is never sufficient: `is_still_valid(decision_epoch, now)` checks
   epoch and revocation state first; TTL is only an additional condition.
5. Cascade: revoking any upstream handle invalidates every dependent handle; the
   dependency relation is an explicit argument, never a global registry.
6. Revocation covers credential / delegation / principal / producer / adapter / grant.
7. Revocation and the Forget fence are different namespaces and are never compared or
   substituted (contract line 299).

Deliverable: `crates/memory-authorization/src/revocation.rs` with `mod revocation;` and
re-exports in `lib.rs`, `memory-domain` + `std` only, fail-closed everywhere, and at
least seven inline `revocation_*` tests.
