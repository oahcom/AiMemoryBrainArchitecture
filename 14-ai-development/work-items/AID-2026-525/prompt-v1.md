# AID-2026-525 — Close OPEN-RECOMPILE-01

## Objective

Resolve `OPEN-RECOMPILE-01` in `oahcom/AiMemoryBrainArchitecture` and implement the resulting recompile contract in the `memory-compiler` crate. The decision must be explicit, reflected in the architecture and receipt contracts, and backed by executable tests.

The selected decision is:

**`OPEN-RECOMPILE-01 = NO`: recompile does not require an independent child `ProducerWorkItemId`. The original root `ProducerWorkItemId` remains the sole barrier identity.**

A recompile is a new derivation run under the original logical work obligation. It is not a new accepted submission and must not create a replacement work identity to evade an existing forget fence or barrier.

## Scope

1. Define and implement `MemoryCompiler::recompile(RecompileRequest) -> Result<RecompileOutcome, CompilerError>`.
2. Preserve the original `AcceptedEvent`, including its original `receipt_id`, and the original root `ProducerWorkItemId`.
3. Use a new `DerivationRunId` for each distinct recompile run. Record immutable output artifact identity/version and lineage linked to the root work item, original compile intent, source references, scope references, and derivation run.
4. Make lineage recording idempotent on `(root_work_item, derivation_run_id)`.
5. Reject recompile when root admission is missing or not accepted; when receipt, source, or scope does not match the root admission; when dependency closure is incomplete, belongs to another work item, or carries a mismatched run identity; or when the local fence generation is stale relative to the request.
6. Keep the existing `compile()` signature and behavior unchanged.
7. Update the English and Chinese architecture, accepted-receipt, forget-fence, and decision-change documentation so no stale OPEN wording contradicts the decision.
8. Add focused integration tests covering the successful path, lineage/idempotency behavior, and each fail-closed validation rule.

## Required invariants

- The root `ProducerWorkItemId` is the sole barrier identity across retries, replays, and recompiles.
- Recompile creates no independent child `ProducerWorkItemId`, no new `producer_work` row, no new producer admission, and no new `AcceptedReceipt`.
- The original accepted receipt and source ancestry remain unchanged.
- Previous derivation artifacts and evidence remain immutable; a new run produces separately identified output artifacts.
- The local fence-generation comparison is an E-side reference gate only. It does not establish or replace D-issued forget-fence authority or I-issued authorization.
- A future D-required child-registration representation, if any, must retain the root work item as the barrier identity and must be explicitly confirmed by D before dispatch.

## Acceptance criteria

- `OPEN-RECOMPILE-01` is recorded as decided `NO`, not left in an OPEN register.
- The public recompile API and lineage representation implement the contract above.
- All specified rejection cases fail closed with the corresponding compiler error.
- Repeated use of the same root work item and derivation run is idempotent.
- `compile()` remains behaviorally compatible.
- Tests exercise the recompile contract, and the `memory-compiler` crate passes its local test and check commands.
- Documentation changes are consistent in English and Chinese, including the receipt/idempotency and forget-fence descriptions.
- The work-item manifest, session evidence, and index entry accurately distinguish local verification from review, CI, and Owner acceptance.

## Prohibited claims and changes

- Do not claim CI passed, independent review completed, or Owner acceptance obtained.
- Do not claim a local fence comparison is an external D/I authorization decision.
- Do not create a child `ProducerWorkItemId`, new admission, new `producer_work` row, or new `AcceptedReceipt`.
- Do not change the existing `compile()` contract.
- Do not describe unimplemented transport endpoints, external registration APIs, or global authority behavior as implemented.
- Do not silently weaken source, scope, receipt, dependency, or fence validation.
- Do not replace immutable historical artifacts or rewrite prior derivation evidence.

## Delivery

Deliver the implementation, focused tests, synchronized English/Chinese contract documentation, and the AID-2026-525 work-item records. Report exact local command results. Keep review and acceptance fields pending unless independently evidenced.
