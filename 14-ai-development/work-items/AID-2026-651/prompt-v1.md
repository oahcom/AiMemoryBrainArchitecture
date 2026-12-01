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
      last_verification_note: "Task snapshot records the authorized scope and the coordinator-reported local measurements. Original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-651 executing instruction

Repository: `oahcom/AiMemoryBrainArchitecture`. Crate: `crates/memory-authorization`.
Tracking Issue: #2036.

## Governing requirement

`09-security-governance/principal-actor-and-authorization-contract.md`:

- 4.1 step 7: check resource lifecycle, retention, legal hold and Forget fence.
- 4.1 step 10 / section 5: recheck epoch/fence at the operation's commit or
  disclosure linearization point; admission-only validation is insufficient.
- Section 6: each retry/replay revalidates current authorization and Forget fence.
- Section 7: logical errors `FORGET_FENCE_ACTIVE` and `RETENTION_BLOCKED`.

`09-security-governance/forget-retention-backup-and-erasure-policy.md` 3.1:
"Every read/write/derivation/dereference/delivery path checks the fence before
disclosure or commit."

## Task

Add `crates/memory-authorization/src/forget_fence.rs` turning that step into an
executable, fail-closed Rust contract with unit tests. `lib.rs` only gains a
module declaration and re-exports of the new public items.

## Constraints

- Only `crates/memory-authorization/` changes; no dependency added (std only).
- Fence state is injected through a trait; no I/O and no clock in the crate.
- Fail-closed: any source error, `Unknown` state, indeterminate window or
  unknown lifecycle denies; no `unwrap_or(false)`.
- `cargo test -p memory-authorization`, `cargo clippy -p memory-authorization
  --all-targets -- -D warnings` and `cargo fmt -p memory-authorization -- --check`
  must be clean.
- The pre-existing 22 unit tests must stay green.

## Required coverage

- `ForgetFenceState` (Inactive/Active/Completed/Unknown), `Unknown` treated as `Active`.
- Admission denies Read/Write/Export/Delivery under a blocking fence; only
  management metadata with a declared availability policy is exempt.
- Commit-point recheck returns `ForgetFenceError::FenceActivatedMidFlight` when
  the fence is armed between admission and commit.
- A legal hold blocks deletion with `RETENTION_BLOCKED` and does not block reads.
- Idempotent replay revalidates the fence.
- Fence/resource binding is strict; declared child propagation is one-way.
- Indeterminate time bounds are `Unknown`.

## Supplied context

`principal-actor-and-authorization-contract.md` lines 216-255,
`forget-retention-backup-and-erasure-policy.md` sections 3.1 and 5-6, and the
current `crates/memory-authorization/src/lib.rs` (1438 lines, 22 tests).
