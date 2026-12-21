---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "d0312a2b0c37a84238e2a7bd4665b06467d7d67026324977ef4fb491fb98e047"
      approval_scope:
        type: "Full-document"
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-150/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "The root-level source document exists as a complete, unsplit source artifact. The four bilingual part documents are derived reading copies. Ownership is aligned to Owners A–I per system-boundaries.md §16.3 (Owner D for canonical Fence/Cursor & publish gate; Owner I for anti-rollback Witness; no tenth Owner). SEC12-01 + SEC13-01 Pure-Arch specification converged (unified state machines, PublicationGateCommitProof, Phase 1 SQLiteDurabilityProfile-V1 decoupled from PHASE2_DEFERRED XA/COC); runtime implementation verification remains NOT RUN/Unverified."
    usage_status: "Active"
    modification_status: Pending-Reapproval
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "D ForgetFence, producer admission, barrier and publication eligibility semantics"
    canonical_scope_id: "memory-brain/forget-fence-publication-gate"
    canonical_scope_keywords:
      - "memory-brain"
      - "forget-fence"
      - "producer-admission"
      - "publication-gate"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/forget-fence-operation-and-publication-gate.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/forget-fence-operation-and-publication-gate.md"
  steward: "Owner D (canonical Fence/Cursor & publish gate) & Owner I (anti-rollback Witness & global Forget); no tenth Owner outside Owners A–I"
---

# Forget Fence Operation and Publication Gate

- Document ID: D-FORGET-GATE-001
- Version: 1.0 (split bilingual companion)
- Source branch: session-d-memory-brain-2026-11-16
- Source revision: fad6fd70915f35656ad8ac8c14fa6e2410eed470
- Source: [Complete root-level source document](../../../03-memory-brain/forget-fence-operation-and-publication-gate.md).
- Chinese counterpart: [Forget Fence Operation and Publication Gate](../../zh-CN/03-memory-brain/forget-fence-operation-and-publication-gate.md)
- Status: Pure-Arch specification contract CONVERGED for Phase 1 (`SQLiteDurabilityProfile-V1`, unified state machines, and `PublicationGateCommitProof`); multi-domain XA/COC explicitly `PHASE2_DEFERRED`; runtime implementation and fault-injection execution remain `NOT RUN / RUNTIME_UNVERIFIED`.

## Document authority and reading structure

The complete original source document exists at:

`03-memory-brain/forget-fence-operation-and-publication-gate.md`

At historical source revision `f333d17d520658ec07ad95c85f99fbdaef384a66` (commit `bb79adc92cf186bbd3acc7c081b1dff6561b1422`), this root-level canonical source artifact was 80,203 bytes and 626 lines (`wc -l`). This is a historical snapshot, not the current source revision; the current source revision is `fad6fd70915f35656ad8ac8c14fa6e2410eed470` (see Source revision above). At the initial review baseline commit `40afc35eb83761aa0f64dac893198bb064542a49`, Blob `807b9f4c9e5656ce767c5c55f0e5945e48ff159f` was 77,668 bytes and 626 lines. Its metadata declares `canonical_status: Canonical` and `normative_status: Informative`. It contains the complete, unsplit source body, including the original operation contracts, Phase 3.6 linearization and proof material, and Phase 3.6.2 JF-10 / COC Owner decisions.

The four documents linked below are bilingual split reading derivatives of that complete canonical source artifact. They reorganize the source material into parallel reading parts. They do not replace the root-level canonical source artifact or independently establish a new canonical authority.

This page is a non-canonical navigation index. It provides access to the four split reading documents and their actual section anchors. It does not claim that the root-level source is absent, deleted, or superseded.

## Split reading documents

### Part 1 — Normative invariants, typed evidence and operation contracts

[Read Part 1](forget-fence-operation-and-publication-gate-part1.md#forget-fence-atomicity-producer-admission-and-publication-gate--part-1)

Part 1 covers:

1. [Normative invariants](forget-fence-operation-and-publication-gate-part1.md#1-normative-invariants)
2. [Typed identity and evidence vocabulary](forget-fence-operation-and-publication-gate-part1.md#2-typed-identity-and-evidence-vocabulary)
3. [Operation contracts](forget-fence-operation-and-publication-gate-part1.md#3-operation-contracts)
   - [3.1 RegisterProducerClass](forget-fence-operation-and-publication-gate-part1.md#31-registerproducerclass)
   - [3.2 RegisterProducerWork](forget-fence-operation-and-publication-gate-part1.md#32-registerproducerwork)
   - [3.3 InstallForgetFence](forget-fence-operation-and-publication-gate-part1.md#33-installforgetfence)
   - [3.4 CaptureProducerRegistrationHighWater](forget-fence-operation-and-publication-gate-part1.md#34-captureproducerregistrationhighwater)
   - [3.5 RegisterDerivedDependency](forget-fence-operation-and-publication-gate-part1.md#35-registerderiveddependency)
   - [3.6 PublishDerivedIfFenceCurrent](forget-fence-operation-and-publication-gate-part1.md#36-publishderivediffencecurrent)
   - [3.7 CompleteProducerWork](forget-fence-operation-and-publication-gate-part1.md#37-completeproducerwork)
   - [3.8 ResolveProducerWork](forget-fence-operation-and-publication-gate-part1.md#38-resolveproducerwork)
   - [3.9 ReconcileForgetBarrier](forget-fence-operation-and-publication-gate-part1.md#39-reconcileforgetbarrier)
4. [Registration/Fence/Publish state transitions](forget-fence-operation-and-publication-gate-part1.md#4-registrationfencepublish-state-transitions)
5. [Registration/Fence race: only two legal outcomes](forget-fence-operation-and-publication-gate-part1.md#5-registrationfence-race-only-two-legal-outcomes)

### Part 2 — Visibility boundary, evidence, fault matrix and owner decisions

[Read Part 2](forget-fence-operation-and-publication-gate-part2.md#forget-fence-atomicity-producer-admission-and-publication-gate--part-2)

Part 2 covers:

6. [Derivative visibility atomic boundary](forget-fence-operation-and-publication-gate-part2.md#6-derivative-visibility-atomic-boundary)
7. [Publish Gate Evidence — minimum immutable binding](forget-fence-operation-and-publication-gate-part2.md#7-publish-gate-evidence--minimum-immutable-binding)
8. [E / Storage / I interface mapping](forget-fence-operation-and-publication-gate-part2.md#8-e--storage--i-interface-mapping)
   - [8.1 Physical storage execution acceptance requirements — Owners D/I governed; implementation OPEN](forget-fence-operation-and-publication-gate-part2.md#81-physical-storage-execution-acceptance-requirements--owners-di-governed-implementation-open)
9. [Fault/Race Conformance Matrix — design expectations, NOT RUN](forget-fence-operation-and-publication-gate-part2.md#9-faultrace-conformance-matrix--design-expectations-not-run)
10. [Decision status and unresolved owners](forget-fence-operation-and-publication-gate-part2.md#10-decision-status-and-unresolved-owners)
11. [D-local acceptance and non-claims](forget-fence-operation-and-publication-gate-part2.md#11-d-local-acceptance-and-non-claims)

**§8.1 requirement-strength note — Part 2:**

Per `01-system-architecture/system-boundaries.md` §16.3 and Issue #3009, no tenth Owner (`Storage/Consistency Owner` / `Storage & Persistence Owner`) exists outside Owners A–I. Both the English and Chinese Part 2 §8.1 contracts now align ownership to **Owner D** (canonical transaction/Fence/Cursor serialization and publish gate) and **Owner I** (anti-rollback Witness governance and restore anti-rollback adjudication), while retaining `implementation OPEN`.

This index does not claim implementation or conformance has been verified.

### Part 3 — Phase 3.6 linearization, state machine and proof matrix

[Read Part 3](forget-fence-operation-and-publication-gate-part3.md#forget-fence-atomicity--part-3-phase-36-linearization-and-proof-matrix)

Part 3 covers:

[Phase 3.6 — Forget Fence Linearization & Atomicity Semantics](forget-fence-operation-and-publication-gate-part3.md#phase-36--forget-fence-linearization--atomicity-semantics)

1. [Forget Atomicity Invariants](forget-fence-operation-and-publication-gate-part3.md#1-forget-atomicity-invariants)
   - [1.1 Unique safety invariant](forget-fence-operation-and-publication-gate-part3.md#11-unique-safety-invariant)
   - [1.2 Distinct durable stages](forget-fence-operation-and-publication-gate-part3.md#12-distinct-durable-stages)
   - [1.3 Barrier and visibility rules](forget-fence-operation-and-publication-gate-part3.md#13-barrier-and-visibility-rules)
2. [Operation Linearization Table](forget-fence-operation-and-publication-gate-part3.md#2-operation-linearization-table)
3. [Producer Work State Machine](forget-fence-operation-and-publication-gate-part3.md#3-producer-work-state-machine)
   - [3.1 States](forget-fence-operation-and-publication-gate-part3.md#31-states)
   - [3.2 Allowed transitions and guards](forget-fence-operation-and-publication-gate-part3.md#32-allowed-transitions-and-guards)
   - [3.3 Retry, lease and replay identity](forget-fence-operation-and-publication-gate-part3.md#33-retry-lease-and-replay-identity)
4. [Fence / Permission Dual Validation Contract](forget-fence-operation-and-publication-gate-part3.md#4-fence--permission-dual-validation-contract)
5. [Storage Semantic Requirements (implementation-neutral)](forget-fence-operation-and-publication-gate-part3.md#5-storage-semantic-requirements-implementation-neutral)
   - [5.1 Explicit rejection criteria](forget-fence-operation-and-publication-gate-part3.md#51-explicit-rejection-criteria)
6. [Fault / Race Proof Matrix](forget-fence-operation-and-publication-gate-part3.md#6-fault--race-proof-matrix)
7. [D / E / Storage OPEN Decision Register](forget-fence-operation-and-publication-gate-part3.md#7-d--e--storage-open-decision-register)
8. [Baseline and evidence boundary](forget-fence-operation-and-publication-gate-part3.md#8-baseline-and-evidence-boundary)
9. [Exact source baseline manifest (pre-edit discovery snapshot)](forget-fence-operation-and-publication-gate-part3.md#9-exact-source-baseline-manifest-pre-edit-discovery-snapshot)

### Part 4 — Phase 3.6.2 JF-10 / COC exact-version Owner decisions

[Read Part 4](forget-fence-operation-and-publication-gate-part4.md#forget-fence-atomicity--part-4-jf-10--coc-owner-decisions)

Part 4 covers:

- [Phase 3.6.2 — D owner acceptance of revised JF-10 v2](forget-fence-operation-and-publication-gate-part4.md#phase-362--d-owner-acceptance-of-revised-jf-10-v2)
  - [D36 §9 rows 11–13 — offline rejoin, inventory epoch change and stale task recovery](forget-fence-operation-and-publication-gate-part4.md#d36-9-rows-1113--offline-rejoin-inventory-epoch-change-and-stale-task-recovery)
- [Phase 3.6.2 — D confirmation of Forget ordering at the Applied submission boundary](forget-fence-operation-and-publication-gate-part4.md#phase-362--d-confirmation-of-forget-ordering-at-the-applied-submission-boundary)
- [Phase 3.6.2 — D exact-version acceptance of JF-10 prepared participant ↔ COC bridge](forget-fence-operation-and-publication-gate-part4.md#phase-362--d-exact-version-acceptance-of-jf-10-prepared-participant--coc-bridge)
- [Phase 3.6.2 — D exact acceptance of complete JF-10 ↔ COC decision bundle](forget-fence-operation-and-publication-gate-part4.md#phase-362--d-exact-acceptance-of-complete-jf-10--coc-decision-bundle)
  - [Exact bundle reviewed](forget-fence-operation-and-publication-gate-part4.md#exact-bundle-reviewed)
  - [D-owned accepted semantics](forget-fence-operation-and-publication-gate-part4.md#d-owned-accepted-semantics)
  - [Enumerated exceptions / closure conditions](forget-fence-operation-and-publication-gate-part4.md#enumerated-exceptions--closure-conditions)

## Status and approval boundary

**Important:** DECIDED describes D-owned domain semantics only. It does not assert that Storage atomicity is implemented, that E/F/G/H/I enforcement is complete, that JF-10 is production-ready, or that Forget is globally or physically complete.

> **Design-Stage Approval Boundary (2026-12-10 Pure-Arch Convergence):** This specification establishes the converged Phase 1 architecture contract and Owners A–I ownership boundaries only (strictly preserving canonical invariants `I-01`–`I-24`; zero invariants beyond `I-01`–`I-24`). It does not assert implementation conformance, runtime verification, storage transaction/CAS proof, authorization freshness, or global erasure completion. `CR-P1-01` and `JF-10` remain runtime-implementation unverified until independently evidenced and accepted by the responsible owners.

## SEC12-01 / SEC13-01 Pure-Arch Convergence Delta (Refs #3329, #3380)

The complete root-level canonical source (`03-memory-brain/forget-fence-operation-and-publication-gate.md`, Source revision `fad6fd70915f35656ad8ac8c14fa6e2410eed470`) incorporates the following Phase 1 Pure-Arch convergence updates (strictly preserving canonical invariants `I-01`–`I-24`, zero invariants beyond `I-01`–`I-24`, and `no tenth Owner outside Owners A–I`):

1. **Unified State Machines (§4 & Phase 3.6 §3.1, Refs #3094):** Freezes one canonical 8-state `ForgetOperation` enum (6 progression states `Requested -> FenceEstablished -> InventoryOpen -> BarrierDraining -> TargetReconciliation -> CanonicalSuppressionComplete`, plus reopenable `Blocked` and terminal `Failed`) and one canonical 10-state `ProducerWork` enum (`Registered`..`Terminal`) in the single authoritative Phase 3.6 §3.1 table with a deterministic many-to-one projection from E's canonical state machine (`04-memory-compiler/compiler-state-and-producer-admission.md` §2), mandatory `PublishEligible -> Suppressed | Rejected | RetryPending` revocation edges, and active-`ForgetFence` auto-convergence for `DLQ_PARKED` (`DLQ_PARKED -> SUPPRESSED_QUARANTINED`, submit `CompleteProducerWork`, then `TERMINAL` upon `ProducerWorkTerminalReceipt`) to prevent permanent `BARRIER_OPEN` deadlock.
2. **`PublicationGateCommitProof` (§7.1):** Explicitly separates `fence_cursor: ForgetFenceCursor` from `permission_attestation` and binds Phase 1 short-transaction persistent intent fields (`intent_id`, `fencing_lease_epoch`, `intent_state: PREPARED_HIDDEN | COMMITTED_VISIBLE | ABORTED_HIDDEN`) under `AIMBA-TRUST-CHAIN`.
3. **Phase 1 vs `PHASE2_DEFERRED` Decoupling (Phase 3.6.2):** Decouples Phase 1 `SQLiteDurabilityProfile-V1` from distributed XA `prepared-XID` / COC quorum / multi-PolicyDomain atomicity (`PHASE2_DEFERRED`), unblocking Phase 1 `JF-10` specification convergence while keeping runtime execution suites honestly `NOT RUN / RUNTIME_UNVERIFIED`.
## Stage 2 — JF-10 multi-PolicyDomain reverse pointer (Refs #3410)

The Stage 1 specification, [Multi-PolicyDomain JF-10 Non-Blocking Atomicity and Storage Prepared-XID Crash Recovery Contract](../../../03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md), defines the deferred five-phase protocol, recovery ledger, fail-closed assertions and `GATE-SR-MPD-01`..`06`.

This pointer preserves the existing boundary: multi-PolicyDomain atomicity remains **`PHASE2_DEFERRED` / `BLOCKED / NOT ACCEPTED`**; the single-PolicyDomain D decision is not multi-domain acceptance. Future transition requires joint Owner D and Owner I acceptance plus independently evidenced Storage execution/conformance. Runtime gates remain **`SPECIFIED / NOT RUN`**; this index does not authorize implementation or production activation.

<!-- Aimba-Supersedes-Reconciliation: #3918 (077af476a51a7694ba823cc90ae14c69aeaf7672) -->
