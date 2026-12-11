---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror of canonical addendum resolving Issue #3094; runtime conformance remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "DLQ_PARKED auto-convergence under active ForgetFence, unified D/E ProducerWork state table, and Layer-04 stale OPEN supersession"
    canonical_scope_id: "memory-brain/forget-barrier-dlq-state-unification"
    canonical_scope_keywords:
      - "memory-brain"
      - "forget-fence"
      - "dlq-convergence"
      - "state-machine-unification"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md"
  steward: "Owner D (canonical ForgetFence & barrier ledger) & Owner E (compiler work/DLQ lifecycle); no tenth Owner outside Owners A–I"
---
# Forget Barrier DLQ Convergence and D/E State Machine Unification Addendum
- Source: [Canonical root-level source document](../../../03-memory-brain/forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md)
- Source revision: 83631c690f95d56feaaa691700a8fb04d87629a5
- Chinese counterpart: [Forget Barrier DLQ 收敛与 D/E 状态机统一附录](../../zh-CN/03-memory-brain/forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md)
- Status: Under-Review (Pure-Arch normative addendum for Issue `#3094`; runtime conformance remains `OPEN/Unverified`); Invariants: `I-01`, `I-11`, `I-13`, `I-16`, `I-20` (no `I-25`; bilingual & metadata parity governed by `GOV-DOC-001` / `GOV-DOC-002`).
## 1. Scope and Zero-Collision Addendum Boundary
- This standalone normative addendum resolves three architectural defects recorded in Issue `#3094` without modifying in-flight hot files (`03-memory-brain/forget-fence-operation-and-publication-gate.md`, `04-memory-compiler/compiler-state-and-producer-admission.md`):; 1. Eliminates the permanent `BARRIER_OPEN` deadlock when a `DLQ_PARKED` item is covered by an active `ForgetFence`.; 2. Unifies the three divergent Layer-03/Layer-04 `ProducerWork` state vocabularies into one authoritative 1-to-1 bijection.; 3. Explicitly records the `SUPERSEDED` status of stale D-semantic `OPEN` descriptions in `04-memory-compiler/forget-fence-and-derived-registration.md` §7 and §5, aligning them with `04-memory-compiler/compiler-state-and-producer-admission.md` Phase 3.5 Addendum.
## 2. `DLQ_PARKED` Auto-Convergence Under Active `ForgetFence`
### 2.1 Preserved Unfenced Fail-Closed Baseline
- Without a matching active `ForgetFence`, `DLQ_PARKED` remains **nonterminal and barrier-open**. Exhausting retry budgets (`accepted-receipt-and-idempotency-contract.md`) MUST NOT transition a work item to `TERMINAL`.
### 2.2 Active-Fence Automatic Suppression Path (No Manual Replay Required)
- When an installed `ForgetFence` at `ProducerRegistrationHighWater` covers a `DLQ_PARKED` work item's registered source lineage (`EventRef`, `MemoryRef`, `MemoryVersionRef`, or transitive dependency ancestry):; 1. **Trigger**: Owner E's `ForgetFenceDlqSweeper` detects the intersection between active `ForgetFence` lineage and `DLQ_PARKED` items captured in `BarrierSnapshot` without waiting for human DLQ replay.; 2. **Authorized Suppression Guard (All 4 Required)**:; Authoritative Owner D `ForgetFence` receipt and Owner I active suppression authorization (`PermissionEpoch`) match the item's `WorkItemId` and registered lineage (`I-13`, `I-20`).; All prior `AttemptId` / `LeaseId` handles are durably revoked or expired with zero in-flight publication attempts.; Any private staged or `PREPARE_HIDDEN` artifacts bound to `WorkItemId` are durably rolled back/quarantined with zero reader visibility (`I-16`).; The DLQ/outbox entry is durably marked non-dispatchable so no later replay can revive the fenced lineage (`I-20`).
- 3. **Transition & Receipt**: `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL` via Owner D's `CompleteProducerWork`, persisting a durable `ProducerWorkTerminalReceipt` carrying `terminal_disposition = SUPPRESSED_BY_ACTIVE_FORGET_FENCE`, `WorkItemId`, `ForgetFenceGeneration`, `PermissionEpoch`, and `request_digest`.; 4. **Fail-Closed Degradation**: If fence verification, lineage matching, authorization freshness, or staged-artifact rollback is unavailable or ambiguous, the item MUST remain in `UNKNOWN_RECONCILIATION` / `DLQ_PARKED` (barrier-open) and fail closed; `TERMINAL` MUST NOT be fabricated.
## 3. Unified Authoritative D/E State Table (1-to-1 Bijection)
- The table below is the single authoritative mapping unifying `forget-fence-operation-and-publication-gate.md` §4 & §3.1 with `compiler-state-and-producer-admission.md` §2. No independent third state machine exists.
- `RECEIVED` / `VALIDATING` / `ACCEPTED` | D §4 Projection (`forget-fence...md` §4)=`ABSENT` | D §3.1 Projection (`forget-fence...md` §3.1)=(pre-registration) | Barrier & Visibility Rule=Pre-admission; not yet in D barrier ledger; `D_REGISTRATION_PENDING` | D §4 Projection (`forget-fence...md` §4)=`ABSENT` (in-flight) | D §3.1 Projection (`forget-fence...md` §3.1)=(in-flight) | Barrier & Visibility Rule=Resolve lost ACK via stable `WorkItemId` + digest; `REGISTERED` / `QUEUED` / `LEASED` / `RUNNING` | D §4 Projection (`forget-fence...md` §4)=`REGISTERED` / `QUEUED` / `LEASED` / `RUNNING` | D §3.1 Projection (`forget-fence...md` §3.1)=`Registered` | Barrier & Visibility Rule=Barrier-open; execution permitted only under current fence + I auth; `STAGED_PRIVATE` | D §4 Projection (`forget-fence...md` §4)=`STAGED` (`PRIVATE_STAGED`) | D §3.1 Projection (`forget-fence...md` §3.1)=`Staged` | Barrier & Visibility Rule=Private immutable bytes only; zero reader visibility; `DEPENDENCY_REGISTRATION_PENDING` | D §4 Projection (`forget-fence...md` §4)=`STAGED` (pending deps) | D §3.1 Projection (`forget-fence...md` §3.1)=`Staged` | Barrier & Visibility Rule=Partial/unknown deps stay private; fail closed; `DEPENDENCIES_COMPLETE` | D §4 Projection (`forget-fence...md` §4)=`DEPENDENCY_REGISTERED` | D §3.1 Projection (`forget-fence...md` §3.1)=`DependencyRegistered` | Barrier & Visibility Rule=Complete lineage durable; awaits final gate; `PREPARE_HIDDEN` / `DECISION_PENDING` | D §4 Projection (`forget-fence...md` §4)=`PUBLISH_PENDING` (`FINAL_GATE_PENDING`) | D §3.1 Projection (`forget-fence...md` §3.1)=`PublishEligible` (revocable eval) | Barrier & Visibility Rule=Hidden; `PublishEligible` is never a durable bearer permit
- `COMMIT_DECIDED` / `OWNER_COMMIT_PENDING` | D §4 Projection (`forget-fence...md` §4)=`PUBLISH_PENDING` | D §3.1 Projection (`forget-fence...md` §3.1)=`PublishEligible` (committing) | Barrier & Visibility Rule=Coordinator decision alone is not publication; awaits readback; `ABORT_DECIDED` | D §4 Projection (`forget-fence...md` §4)=`PUBLISH_PENDING` (aborting) | D §3.1 Projection (`forget-fence...md` §3.1)=`Suppressed` (rolling back) | Barrier & Visibility Rule=Roll back all prepared participants before `SUPPRESSED_QUARANTINED`; `UNKNOWN_RECONCILIATION` | D §4 Projection (`forget-fence...md` §4)=`OUTCOME_UNKNOWN` | D §3.1 Projection (`forget-fence...md` §3.1)=(fail-closed hold) | Barrier & Visibility Rule=Reconcile against owning authority (D / I / Coordinator); hidden; `PUBLISHED` | D §4 Projection (`forget-fence...md` §4)=`PUBLISHED` (`VISIBLE`) | D §3.1 Projection (`forget-fence...md` §3.1)=`Published` | Barrier & Visibility Rule=Durable `PublicationReceipt` + visibility pointer readback; `SUPPRESSED_QUARANTINED` | D §4 Projection (`forget-fence...md` §4)=Suppression/quarantine | D §3.1 Projection (`forget-fence...md` §3.1)=`Suppressed` | Barrier & Visibility Rule=Nonterminal until durable no-publication proof + D acceptance; `REJECTED` | D §4 Projection (`forget-fence...md` §4)=Admission/gate denial | D §3.1 Projection (`forget-fence...md` §3.1)=`Rejected` | Barrier & Visibility Rule=No publication path; `TERMINAL` after D records disposition; `RETRY_QUEUED` | D §4 Projection (`forget-fence...md` §4)=Retry -> `QUEUED` | D §3.1 Projection (`forget-fence...md` §3.1)=`RetryPending` | Barrier & Visibility Rule=Same `WorkItemId`, fresh `AttemptId`/`LeaseId` + revalidation
- `DLQ_PARKED` | D §4 Projection (`forget-fence...md` §4)=`DLQ` (barrier-open) | D §3.1 Projection (`forget-fence...md` §3.1)=`RetryPending` (parked) | Barrier & Visibility Rule=Barrier-open unless auto-converged by active `ForgetFence` (§2.2); `TERMINAL` | D §4 Projection (`forget-fence...md` §4)=`TERMINAL` | D §3.1 Projection (`forget-fence...md` §3.1)=`Terminal` | Barrier & Visibility Rule=Immutable final disposition accepted by D; barrier-closed
- **Orthogonal Predicate Clarification**: `CapturedByBarrier` (§3.1) is a **barrier-membership predicate** attached to any pre-fence nonterminal state captured in `BarrierSnapshot`, not a mutually exclusive lifecycle state.
## 4. Supersession Register for `forget-fence-and-derived-registration.md` §7 & §5
- Aligned with `compiler-state-and-producer-admission.md` Phase 3.5 Addendum, the earlier wording in `04-memory-compiler/forget-fence-and-derived-registration.md` implying that D operation-level semantics are absent is **`SUPERSEDED`**:
- §7 Table Rows 1–5 & §7.1 Q1–Q10 | Superseded D Semantic Wording=Claim that D lacks operation semantics for registration, dependency inventory, fence install, final gate, and terminal ACK -> **`SUPERSEDED` (D semantics `DECIDED`)** | Remaining Valid `OPEN` Scope (Preserved)=Callable API/transport schema, authenticated B/I/H identity serialization, Storage visibility transaction/CAS realization, executable conformance tests; §5 `OPEN-E/D-01` .. `OPEN-E/D-05` | Superseded D Semantic Wording=Semantic definition gaps for `RegisterProducerWork`, `InstallForgetFence`, `RegisterDerivedDependency`, `PublishDerivedIfFenceCurrent`, `CompleteProducerWork` -> **`SUPERSEDED`** | Remaining Valid `OPEN` Scope (Preserved)=Global D/I/A registry completeness reconciliation, E recompile child/re-admission identity rule, wire/transport error codes; §5 `OPEN-E/ST-06`, `OPEN-E/I/B/H-07`, `OPEN-E/I-08` | Superseded D Semantic Wording=Not superseded (unchanged) | Remaining Valid `OPEN` Scope (Preserved)=Storage atomicity (`OPEN-E/ST-06`), Actor/Scope/Producer identity binding (`OPEN-E/I/B/H-07`), I-owned retention horizon (`OPEN-E/I-08`)
## 5. Falsifiable Verification Gates (`GATE-FB-DLQ-01..04`)
- **`GATE-FB-DLQ-01` (Active-Fence DLQ Auto-Convergence)**: Install `ForgetFence` over lineage with a `DLQ_PARKED` item and zero human replay; verify automated transition `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL` with `SUPPRESSED_BY_ACTIVE_FORGET_FENCE` receipt and barrier convergence to `BARRIER_DRAINED`.; **`GATE-FB-DLQ-02` (Unfenced DLQ & Ambiguity Fail-Closed)**: Exhaust retries without an active `ForgetFence`, or inject unavailable fence/rollback checks; verify item remains `DLQ_PARKED` / `UNKNOWN_RECONCILIATION` (barrier-open) and never fabricates `TERMINAL`.; **`GATE-FB-DLQ-03` (D/E State Bijection & Predicate Parity)**: Verify every D §4 / §3.1 label maps deterministically to §3 canonical states, `CapturedByBarrier` is modeled as a membership predicate, and `PublishEligible` cannot authorize publication without commit-time revalidation.; **`GATE-FB-DLQ-04` (Supersession & Bilingual Parity)**: Verify no remaining normative conflict between `compiler-state-and-producer-admission.md` Phase 3.5 Addendum and `forget-fence-and-derived-registration.md` §7/§5, and 100% EN/zh-CN mirror parity (`GOV-DOC-001`/`GOV-DOC-002`).
