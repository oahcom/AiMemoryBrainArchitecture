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
- Source revision: fb99208d88b8d71246bcb7f4f39f037df283de15
- Chinese counterpart: [Forget Barrier DLQ 收敛与 D/E 状态机统一附录](../../zh-CN/03-memory-brain/forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md)
- Status: Under-Review (Pure-Arch normative addendum for Issue `#3094`; runtime conformance remains `OPEN/Unverified`); Invariants: `I-01`, `I-11`, `I-13`, `I-16`, `I-20` (strictly within `I-01..I-24`; bilingual & metadata parity governed by `GOV-DOC-001` / `GOV-DOC-002`).
## 1. Scope and Zero-Collision Addendum Boundary
- This standalone normative addendum resolves three architectural defects recorded in Issue `#3094` without modifying in-flight hot files (`03-memory-brain/forget-fence-operation-and-publication-gate.md`, `04-memory-compiler/compiler-state-and-producer-admission.md`):; 1. Eliminates the permanent `BARRIER_OPEN` deadlock when a `DLQ_PARKED` item is covered by an active `ForgetFence`.; 2. Unifies the Layer-03/Layer-04 `ProducerWork` state vocabularies into one authoritative many-to-one projection table (fine-grained canonical Owner E states projecting deterministically onto Owner D's single canonical 10-state `ProducerWork` enum in `forget-fence-operation-and-publication-gate.md` §4 & Phase 3.6 §3, with `QUEUED`/`LEASED`/`RUNNING` strictly scoped as per-attempt `attempt_execution_status` sub-statuses).; 3. Explicitly records the `SUPERSEDED` status of stale D-semantic `OPEN` descriptions in `04-memory-compiler/forget-fence-and-derived-registration.md` §7 and §5, aligning them with `04-memory-compiler/compiler-state-and-producer-admission.md` Phase 3.5 Addendum.
## 2. `DLQ_PARKED` Auto-Convergence Under Active `ForgetFence`
### 2.1 Preserved Unfenced Fail-Closed Baseline
- Without a matching active `ForgetFence`, `DLQ_PARKED` remains **nonterminal and barrier-open**. Exhausting retry budgets (`accepted-receipt-and-idempotency-contract.md`) MUST NOT transition a work item to `TERMINAL`.
### 2.2 Active-Fence Automatic Suppression Path (No Manual Replay Required)
- When an installed `ForgetFence` at `ProducerRegistrationHighWater` covers a `DLQ_PARKED` work item's registered source lineage (`EventRef`, `MemoryRef`, `MemoryVersionRef`, or transitive dependency ancestry):; 1. **Trigger**: Owner E's `ForgetFenceDlqSweeper` detects the intersection between active `ForgetFence` lineage and `DLQ_PARKED` items captured in `BarrierSnapshot` without waiting for human DLQ replay.; 2. **Authorized Suppression Guard (All 4 Required)**:; Authoritative Owner D `ForgetFence` receipt and Owner I active suppression authorization (`PermissionEpoch`) match the item's `WorkItemId` and registered lineage (`I-13`, `I-20`).; All prior `AttemptId` / `LeaseId` handles are durably revoked or expired with zero in-flight publication attempts.; Before rolling back any prepared (`PREPARE_HIDDEN` / `DECISION_PENDING`) artifact, the sweeper MUST first resolve the owning coordinator's durable decision (or prove no prepare/admission occurred) under the JF-10 v2 serialization contract (`phase-3.6.2-jf10-cross-authority-recovery-protocol.md` §C3/§C5/§C6, `compiler-state-and-producer-admission.md` §2): (a) if `ForgetFence` committed before participant prepare (fence-first rejection), or the coordinator durably recorded `ABORT` (`ABORT_DECIDED` / `REVOCATION_WON` / `INDETERMINATE_ABORTED`), or no admission/prepare occurred, Storage MUST durably roll back/quarantine all private staged or prepared artifacts bound to `WorkItemId` with zero reader visibility (`I-16`) before Owner E closes the item via Owner D's `CompleteProducerWork` (`DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL`, `terminal_disposition = SUPPRESSED_BY_ACTIVE_FORGET_FENCE`); (b) if participant prepare won first and the coordinator durably recorded `COMMIT` (`COMMIT_DECIDED` / `OWNER_COMMIT_PENDING` / `COMMIT_WON`), `InstallForgetFence` is serialized behind the prepared participant's retained locks and MUST NOT roll back or reverse a durable `COMMIT` XID—Storage MUST forward-commit that exact prepared XID to `PUBLISHED` (confirmed by durable `PublicationReceipt` and visibility-pointer readback), after which Owner E transitions `PUBLISHED -> TERMINAL` only upon Owner D's `CompleteProducerWork` terminal acceptance, with the subsequent `ForgetFence` governing post-publication reader visibility as pre-fence work; and (c) if coordinator, participant, or lock state is unresolved or anomalous (`UNKNOWN_RECONCILIATION`), the item MUST remain hidden and `barrier-open` and MUST NOT be terminalized by Owner E alone until authoritative cross-authority recovery resolves it.; The DLQ/outbox entry is durably marked non-dispatchable so no later replay can revive the fenced lineage (`I-20`).
- 3. **Transition & Receipt**: For branch (a) (fence-first, durable `ABORT`, or proven no-admission/no-prepare), `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL` via Owner D's `CompleteProducerWork`, persisting a durable `ProducerWorkTerminalReceipt` carrying `terminal_disposition = SUPPRESSED_BY_ACTIVE_FORGET_FENCE`, `WorkItemId`, `ForgetFenceGeneration`, `PermissionEpoch`, and `request_digest` (whereas branch (b) completes via Storage forward-commit of the exact prepared XID to `PUBLISHED` with `PublicationReceipt` + visibility-pointer readback followed by Owner D's `CompleteProducerWork` acceptance `PUBLISHED -> TERMINAL`).; 4. **Fail-Closed Degradation**: If fence verification, lineage matching, authorization freshness, or staged-artifact rollback is unavailable or ambiguous, the item MUST remain in `UNKNOWN_RECONCILIATION` / `DLQ_PARKED` (barrier-open) and fail closed; `TERMINAL` MUST NOT be fabricated.
## 3. Unified Authoritative D/E State Projection Table (Many-to-One)
- The table below is the single authoritative many-to-one projection mapping unifying `forget-fence-operation-and-publication-gate.md` §4 & Phase 3.6 §3 with `compiler-state-and-producer-admission.md` §2. Canonical Owner E states are the fine-grained source of truth; Owner D's single canonical 10-state `ProducerWork` enum (`Registered`, `CapturedByBarrier`, `Staged`, `DependencyRegistered`, `PublishEligible`, `Published`, `Suppressed`, `Rejected`, `RetryPending`, `Terminal`, starting from logical `ABSENT` prior to durable `RegisterProducerWork`) is the sole authoritative Owner D projection. Per `forget-fence-operation-and-publication-gate.md` §4, `QUEUED`, `LEASED`, and `RUNNING` are strictly per-attempt `attempt_execution_status` sub-statuses owned by `AttemptId`/`LeaseId` within `Registered` or `RetryPending` and MUST NOT be modeled as top-level Owner D barrier states; `dlq_status ∈ {NONE, ENQUEUED_DLQ, REDRIVING, PURGED_WITH_PROOF}` is orthogonal to the 10-state enum.

| Canonical Owner E State | Canonical Owner D 10-State Projection (`forget-fence...md` §4 / Phase 3.6 §3) | Per-Attempt / DLQ Sub-Status | Barrier Membership | Visibility & Terminality Rule |
|---|---|---|---|---|
| `RECEIVED` / `VALIDATING` / `ACCEPTED` | Logical `ABSENT` (pre-registration) | `NONE` | Pre-admission | Not yet in D barrier ledger; nonterminal |
| `D_REGISTRATION_PENDING` | Logical `ABSENT` (registration in-flight) | `NONE` | Registration in-flight | Resolve lost ACK via stable `WorkItemId` + digest; nonterminal |
| `REGISTERED` / `QUEUED` / `LEASED` / `RUNNING` (un-captured) | `Registered` | `attempt_execution_status ∈ {QUEUED, LEASED, RUNNING}` | `barrier-open` | Execution permitted only under current fence + I auth; nonterminal |
| Pre-fence `REGISTERED` / in-flight `RUNNING` captured in `BarrierSnapshot` | `CapturedByBarrier` | Existing pre-fence `AttemptId`/`LeaseId` only (no new lease/attempt) | `barrier-open` (captured) | Canonical top-level state (`Registered -> CapturedByBarrier`); `CapturedByBarrier -> Staged` allowed solely for already-running pre-fence work without conferring publish permission; otherwise `-> RetryPending | Suppressed | Rejected`; nonterminal |
| `STAGED_PRIVATE` | `Staged` | Bound `AttemptId`/`LeaseId` | `barrier-open` | Private immutable bytes only; zero reader visibility; nonterminal |
| `DEPENDENCY_REGISTRATION_PENDING` | `Staged` (pending deps) | Bound `AttemptId`/`LeaseId` | `barrier-open` | Partial/unknown deps stay private; fail closed; nonterminal |
| `DEPENDENCIES_COMPLETE` | `DependencyRegistered` | Bound `AttemptId`/`LeaseId` | `barrier-open` | Complete lineage durable; awaits final gate; nonterminal |
| `PREPARE_HIDDEN` / `DECISION_PENDING` | `PublishEligible` (revocable eval) | Bound `AttemptId`/`LeaseId` | `barrier-open` | Hidden; `PublishEligible` is never a durable bearer permit and revokes to `Suppressed | Rejected | RetryPending` on fence/epoch advance; nonterminal |
| `COMMIT_DECIDED` / `OWNER_COMMIT_PENDING` | `PublishEligible` (committing) | Bound `AttemptId`/`LeaseId` | `barrier-open` | Coordinator decision alone is not publication; awaits readback; nonterminal |
| `ABORT_DECIDED` | `Suppressed` (rolling back) | Invalidated | `barrier-open` | Roll back all prepared participants before `SUPPRESSED_QUARANTINED`; nonterminal |
| `UNKNOWN_RECONCILIATION` | Fail-closed reconciliation hold (`PublishEligible` / `RetryPending` / `CapturedByBarrier` preserved) | Frozen (no new attempt) | `barrier-open` | Reconcile against owning authority (D / I / Coordinator); hidden; nonterminal |
| `PUBLISHED` | `Published` | Completed | Pre-terminal until D ACK | Durable `PublicationReceipt` + visibility pointer readback |
| `SUPPRESSED_QUARANTINED` | `Suppressed` | Invalidated | `barrier-open` until D ACK | Nonterminal until durable no-publication proof + D acceptance |
| `REJECTED` | `Rejected` | Invalidated | Pre-terminal until D ACK | No publication path; `Terminal` after D records disposition |
| `RETRY_QUEUED` | `RetryPending` | `attempt_execution_status = QUEUED`, `dlq_status = NONE` | `barrier-open` | Same `WorkItemId`, fresh `AttemptId`/`LeaseId` via `RetryPending -> Registered` + revalidation; nonterminal |
| `DLQ_PARKED` | `RetryPending` (parked) | `attempt_execution_status = QUEUED`, `dlq_status = ENQUEUED_DLQ` | `barrier-open` | Barrier-open unless auto-converged by active `ForgetFence` (§2.2); nonterminal |
| `TERMINAL` | `Terminal` | Terminalized | `barrier-closed` | Immutable final disposition accepted by D |

- **Canonical `CapturedByBarrier` State Alignment**: Aligned with `forget-fence-operation-and-publication-gate.md` §4 & Phase 3.6 §3, `CapturedByBarrier` is a **canonical top-level `ProducerWork` state** entered via `Registered -> CapturedByBarrier` when an installed fence's immutable `BarrierSnapshot` captures the registration sequence (with `CapturedByBarrier -> Staged` permitted solely for already-running pre-fence work without issuing a new lease or conferring publish permission, and `CapturedByBarrier -> RetryPending | Suppressed | Rejected` for re-validation, suppression, or rejection). Later pre-terminal states (`Staged`, `DependencyRegistered`, `PublishEligible`, `RetryPending`) captured in `BarrierSnapshot` remain tracked as `barrier-open` members of that snapshot without inventing a competing enum.
## 4. Supersession Register for `forget-fence-and-derived-registration.md` §7 & §5
- Aligned with `compiler-state-and-producer-admission.md` Phase 3.5 Addendum, the earlier wording in `04-memory-compiler/forget-fence-and-derived-registration.md` implying that D operation-level semantics are absent is **`SUPERSEDED`**:

| Target Section / Item | Superseded D Semantic Wording | Remaining Valid `OPEN` Scope (Preserved) |
|---|---|---|
| §7 Table Rows 1–5 & §7.1 Q1–Q10 | Claim that D lacks operation semantics for registration, dependency inventory, fence install, final gate, and terminal ACK -> **`SUPERSEDED` (D semantics `DECIDED`)** | Callable API/transport schema, authenticated B/I/H identity serialization, Storage visibility transaction/CAS realization, executable conformance tests |
| §5 `OPEN-E/D-01` .. `OPEN-E/D-05` | Semantic definition gaps for `RegisterProducerWork`, `InstallForgetFence`, `RegisterDerivedDependency`, `PublishDerivedIfFenceCurrent`, `CompleteProducerWork` -> **`SUPERSEDED`** | Global D/I/A registry completeness reconciliation, E recompile child/re-admission identity rule, wire/transport error codes |
| §5 `OPEN-E/ST-06`, `OPEN-E/I/B/H-07`, `OPEN-E/I-08` | Not superseded (unchanged) | Storage atomicity (`OPEN-E/ST-06`), Actor/Scope/Producer identity binding (`OPEN-E/I/B/H-07`), I-owned retention horizon (`OPEN-E/I-08`) |

## 5. Falsifiable Verification Gates (`GATE-FB-DLQ-01..04`)
- **`GATE-FB-DLQ-01` (Active-Fence DLQ Auto-Convergence & JF-10 Branch Preservation)**: (a) For a fence-first, coordinator durable `ABORT`, or proven no-admission/no-prepare fixture, install `ForgetFence` over lineage with a `DLQ_PARKED` item and zero human replay; verify automated transition `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL` with `SUPPRESSED_BY_ACTIVE_FORGET_FENCE` receipt and barrier convergence to `BARRIER_DRAINED`; (b) For a participant-first durable `COMMIT` fixture where prepare won before `InstallForgetFence`, verify the committed XID is never rolled back and instead forward-commits to `PUBLISHED` (confirmed by durable `PublicationReceipt` and visibility-pointer readback) before Owner D's `CompleteProducerWork` accepts `PUBLISHED -> TERMINAL`, with post-publication visibility governed by the subsequent `ForgetFence`.
- **`GATE-FB-DLQ-02` (Unfenced DLQ, JF-10 v2 Coordinator Serialization & Ambiguity Fail-Closed)**: Exhaust retries without an active `ForgetFence`, inject unavailable fence/rollback/coordinator checks, or test `PREPARE_HIDDEN` / `COMMIT_DECIDED` / `ABORT_DECIDED` serialization against `InstallForgetFence` (JF-10 v2 §C3/§C5/§C6); verify unfenced/ambiguous items stay `DLQ_PARKED`/`UNKNOWN_RECONCILIATION` (barrier-open, never fabricating `TERMINAL`), fence-first or durable `ABORT` rolls back with zero reader visibility (`SUPPRESSED_BY_ACTIVE_FORGET_FENCE`), and participant-first durable `COMMIT` forward-commits the exact XID to `PUBLISHED` (confirmed by durable `PublicationReceipt` and visibility-pointer readback) before Owner D's `CompleteProducerWork` accepts `PUBLISHED -> TERMINAL`, with post-publication visibility governed by the subsequent `ForgetFence`.
- **`GATE-FB-DLQ-03` (D/E State Projection & Canonical 10-State Parity)**: Verify every §3 canonical Owner E state projects deterministically onto Owner D's single canonical 10-state `ProducerWork` enum (`forget-fence-operation-and-publication-gate.md` §4 / Phase 3.6 §3, many-to-one, non-invertible without E-owned evidence), `CapturedByBarrier` is preserved as a canonical top-level Owner D state, `QUEUED`/`LEASED`/`RUNNING` are strictly scoped to per-attempt `attempt_execution_status`, and `PublishEligible` cannot authorize publication without commit-time revalidation.
- **`GATE-FB-DLQ-04` (Supersession & Bilingual Parity)**: Verify no remaining normative conflict between `compiler-state-and-producer-admission.md` Phase 3.5 Addendum and `forget-fence-and-derived-registration.md` §7/§5, and 100% EN/zh-CN mirror parity (`GOV-DOC-001`/`GOV-DOC-002`).
