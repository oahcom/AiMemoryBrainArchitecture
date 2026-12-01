# AID-2026-569 — Session Evidence

## Work item identity

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit SHA: `d448fd6f657c70e6748870745848e81989e65983`
- Work item: `AID-2026-569`
- ID status: `PROVISIONAL` (A claim not yet created)
- Branch: `feat/aid-g-con-14-late-derivative`
- PR: `2004`
- PR title: `feat(context): enforce fail-closed late derivative admission after closed fences`
- Date: `2026-12-01`
- Sponsor / accountable owner: `USER-PRINCIPAL-DELEGATED`
- Acceptance authority: `NOT_ASSIGNED`
- Attribution: `user-authorized operator (delegated by account owner)`

## Executing session and prompt snapshot

- Implementing AI session: `6b0eaf7d-dae8-83ec-9242-108b9e27412b`
- Executed prompt snapshot: `14-ai-development/work-items/AID-2026-569/prompt-v1.md`
- Prompt bytes: `15985`
- Prompt SHA-256: `bf4799fe1f2a53a26ff75207bb844b93205f9365beb2c282b1f25f10b67f5d19`
- Prompt provenance: `NOT_VERIFIED`
- Prompt file blob SHA: `65c2963567ac2fd39368022b9ecf55ab75515293` (to be filled after materialization)

The prompt snapshot is fixed. Its byte count and SHA-256 above identify the supplied snapshot; they do not independently establish its provenance or initial-registration commit trace.

## Delivery rounds

1. **Specification delivery:** G-CON-14 was converted into an executable matrix rule; section 9.3.1, `Late derivative admission rule (G-CON-14)`, was added; section 9.6 was updated to state `G-SIDE EXECUTABLE REJECTION RULE IMPLEMENTED AND UNIT-TESTED; D/STORAGE ATOMICITY STILL OPEN`. G35-O-01 and G35-O-02 remain OPEN.
2. **Implementation delivery:** Added `crates/memory-context/src/publication_gate.rs`, exposed the publication-gate API through `crates/memory-context/src/lib.rs`, and added the four specified `ContextError` variants.
3. **Compilation correction delivery:** Corrected the `OpaqueId` string conversion in `publication_gate.rs` to use its available `as_str()` accessor. The operator reported that the library and implementation module then compiled (`Compiled 4 packages`).
4. **Integration-test correction delivery:** Corrected the local variable shadowing in `normal_ordering_is_unaffected_and_composes_with_forget_semantics()` by renaming the local binding to `in_barrier_publication`. The fixture calls, including `publication(8)`, remain callable. The operator reported all local validation gates passing.

## Changed files

- `06-memory-context/context-reconciliation.md`
- `crates/memory-context/src/lib.rs`
- `crates/memory-context/src/publication_gate.rs` (new)
- `crates/memory-context/tests/late_derivative_after_fence.rs` (new)

## Implementation boundary

The implementation adds:

- `RegistrationBarrier`
- `DependencyLedger`
- `RegistrationRecord`
- `RegistrationLookup`
- `RegistrationRecordError`
- `FenceScope`
- `DerivativePublication`
- `TerminalDisposition`
- `evaluate_derivative_publication`
- `admit_derived_snapshot`

It adds these `ContextError` variants:

- `LateDerivativeAfterClosedBarrier`
- `UnknownDerivativeRegistration`
- `UnknownDerivativeAtomicity`
- `AmbiguousDerivativeBarrierScope`

No new dependencies were introduced. The implementation does not read the clock, write storage, or advance a head.

The `registered_after_close` case remains explicitly covered: registration sequence `3` is less than barrier sequence `7`, but `registered_after_close == true`; the expected disposition is `RejectedLateDerivative`.

## Local validation results

The following are the local results reported by the authorized operator:

