---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "a7477e15314fda93a31c04c5a2e399cd112d596ca09503761ef6326f61e22921"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-110/restore-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Language mirror converged under Issue #2877: added explicit canonical root source pointer matching the PR base and aligned bilingual header/authority boundary with the ZH-CN mirror. Historical approval provenance is preserved as Not-Applicable-To-Current-Version / Pending-Reapproval; independent semantic review and CI remain pending."
    usage_status: Active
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
    canonical_status: Non-Canonical
    canonical_scope: "Compiler State Machine and D Producer Admission Interface"
    canonical_scope_id: "memory-compiler/compiler-state-producer-admission"
    canonical_scope_keywords:
      - "compiler-state-producer-admission"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/compiler-state-and-producer-admission.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/compiler-state-and-producer-admission.md"
---


# Compiler State Machine and D Producer Admission Interface

- Document ID: E-PRODUCER-ADMISSION-001
- Version: 1.0
- Canonical root source: [`04-memory-compiler/compiler-state-and-producer-admission.md`](../../../04-memory-compiler/compiler-state-and-producer-admission.md) (observed `release/2026-12-08` snapshot `d53fea4e74cbb71e5f9f8bbebf2ad49b4c3cf742` root Blob: `fd85dab5c5aa9a0d3ce6d55b2a60329d91d7643e`; this file is a Non-Canonical English mirror).
- Chinese counterpart: [Compiler 状态机与 D Producer Admission 接口](../../zh-CN/04-memory-compiler/compiler-state-and-producer-admission.md)
- **Status:** CANDIDATE E lifecycle/adapter contract; D semantic operation contracts and linearization are DECIDED; callable transport/API binding and Storage atomic realization remain OPEN.
- **Owner:** Session E — Memory Compiler.
- **Authority boundary:** E owns compiler-internal work/attempt/stage state. D owns Producer Registration ledger, Forget barrier and canonical gate semantics. I owns authorization/PermissionEpoch and global Forget policy. H owns authenticated transport binding. Storage owns physical transaction/visibility realization only when explicitly agreed. Owner C's participation in the visibility/recovery decision table is recorded as pending in Issue #2914; no C acceptance is asserted here.

## 1. Identity hierarchy

| Identity | Stability | Meaning |
|---|---|---|
| EventRef | Immutable | One accepted source event |
| AcceptedReceiptId | Immutable | E evidence of durable ingress |
| CompileIntentId | Stable across retries | Logical compilation intent |
| ProducerWorkItemId | Stable across retries of one logical work | D-visible producer registration/barrier identity |
| DerivationRunId | One run; new for recompile | Specific compiler/model/schema execution lineage |
| AttemptId | New for each attempt | Retry/worker execution attempt |
| LeaseId | New for each lease | Time-bounded worker ownership |
| DerivedArtifactRef/version | Immutable per output version | Private staged derivative identity |
| DependencyRegistrationId | Stable idempotency key | D dependency-registration reconciliation |
| PublicationOperationId | Stable idempotency key | Final gate/visibility reconciliation |

IDs are opaque and allocated durably. Payload-supplied IDs are never trusted as authority. A recompile from a terminal parent creates a new DerivationRunId and fresh authorization/fence checks and MUST mint a distinct child `ProducerWorkItemId != parent_work_item_id` carrying immutable `parent_work_item_id` lineage while keeping the terminal parent immutable (closing `OPEN-D-RECOMPILE-01` / `OPEN-RECOMPILE-01`, `#4459`; distinct from non-terminal retry/replay reusing the existing `ProducerWorkItemId`). It may never bypass the original source lineage or barrier.

## 2. Canonical compiler and publication state machine

This document maps the D-side labels listed in the table below onto §2. `03-memory-brain/forget-fence-operation-and-publication-gate.md` remains authoritative for D semantics. If this mapping diverges from that document, the D document governs until D's owner records otherwise. No D-owner acknowledgement is implied. The Phase 3.6 and Phase 3.6.2 labels mapped here are compatibility labels; they do not define independent transition systems. `Prepare-Hidden` is a cross-authority **architecture target**, not a claim that the repository or deployed system implements it.

```text
RECEIVED -> VALIDATING -> ACCEPTED -> D_REGISTRATION_PENDING -> REGISTERED
  -> QUEUED -> LEASED -> RUNNING -> STAGED_PRIVATE
  -> DEPENDENCY_REGISTRATION_PENDING -> DEPENDENCIES_COMPLETE
  -> PREPARE_HIDDEN -> DECISION_PENDING
  -> COMMIT_DECIDED -> OWNER_COMMIT_PENDING -> PUBLISHED -> TERMINAL
```

The only alternate/recovery transitions are:

- `VALIDATING -> REJECTED`; a rejected item has no Accepted receipt and cannot enter ordinary execution. `REJECTED` has no publication path and reaches `TERMINAL` only when D records the rejection disposition.
- `D_REGISTRATION_PENDING / DEPENDENCY_REGISTRATION_PENDING / DEPENDENCIES_COMPLETE / PREPARE_HIDDEN / DECISION_PENDING / OWNER_COMMIT_PENDING -> UNKNOWN_RECONCILIATION` when an acknowledgement, authoritative lookup, or participant result is unavailable. Keep the same operation ID/digest; remain private and do not infer commit or abort from timeout, row absence, process death, or a stale replica. Resolve lost admission and dependency acknowledgements through the same stable-identity owning-authority lookup; if that lookup is unavailable or times out, remain in `UNKNOWN_RECONCILIATION` and fail closed.
- Resolve `UNKNOWN_RECONCILIATION` against the authority that owns the uncertain operation; never route every UNKNOWN through a Coordinator decision. For Storage Participant / Coordinator-decision uncertainty, read back the durable Coordinator decision bound to the same operation ID, digest, participant set and owner boundary: COMMIT -> idempotently forward-commit the exact prepared participants and verify the visibility/PublicationReceipt evidence; ABORT -> roll back and clean up the Prepare-Hidden staged artifacts. For Owner D Registration / Dependency Registration uncertainty, query Owner D's authoritative registry by the stable idempotency key: registered -> bind the authoritative receipt and advance to `REGISTERED` / `DEPENDENCIES_COMPLETE`; authoritatively not registered -> safely terminate admission and roll back/clean up unbound staged artifacts, without substituting a Coordinator decision for Owner D authority. For Owner I Authorization uncertainty, query Owner I's authoritative policy/decision record using the request credential: approved and not revoked -> continue under the bound PermissionEpoch; denied, revoked or authoritatively absent -> fail closed, suppress/terminate and roll back/clean up private artifacts. If the required authority lookup is itself unavailable or times out, remain `UNKNOWN_RECONCILIATION`, private and fail-closed; do not advance visibility or fabricate a terminal outcome.
- `DECISION_PENDING -> COMMIT_DECIDED` or `DECISION_PENDING -> ABORT_DECIDED` on a durable coordinator decision; a durable abort never requires passing through `UNKNOWN_RECONCILIATION`.
- `COMMIT_DECIDED -> OWNER_COMMIT_PENDING -> PUBLISHED` only by idempotently completing every required participant and reading back the matching durable visibility pointer and PublicationReceipt. A coordinator `COMMIT_WON` alone is not publication.
- `ABORT_DECIDED -> SUPPRESSED_QUARANTINED -> TERMINAL` only after every prepared participant is durably rolled back and no publication/replay path remains. Absence of a commit decision or timeout alone is not proof of abort; a deterministic authoritative abort/no-admission result is required.
- `RUNNING / STAGED_PRIVATE / DEPENDENCY_REGISTRATION_PENDING -> RETRY_QUEUED`; preserve WorkItemId and lineage, allocate a new AttemptId/LeaseId, and revalidate current D fence and I authorization before source access or execution.
- `RETRY_QUEUED -> DLQ_PARKED` is nonterminal while replay or publication remains possible; retry-budget exhaustion or DLQ parking alone NEVER transitions to `TERMINAL`. `LEASE_EXPIRED` is an attempt/lease condition, not a terminal work state.
- `LEASED -> RETRY_QUEUED` on lease expiry; preserve the same WorkItemId and lineage, allocate a new AttemptId/LeaseId, and revalidate the current D fence and I authorization before source access or execution.
- `DLQ_PARKED -> RETRY_QUEUED` only on authorized replay; preserve the same WorkItemId and lineage, allocate a new AttemptId/LeaseId, and revalidate the current D fence and I authorization before dispatch.
- `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL` (**active-`ForgetFence` auto-convergence, Issue #3094**): whenever an active `ForgetFence` covers a `DLQ_PARKED` work item's source lineage, E MUST NOT wait for manual DLQ replay; after authorized fence-lineage suppression validation, E revokes all DLQ/outbox replay paths, isolates any staged data, transitions `DLQ_PARKED -> SUPPRESSED_QUARANTINED`, submits `CompleteProducerWork`, and enters `TERMINAL` upon D's immutable `ProducerWorkTerminalReceipt` (retaining fail-closed `UNKNOWN_RECONCILIATION` / `DLQ_PARKED` if fence, authorization, or rollback verification is unavailable), preventing permanent `BARRIER_OPEN` deadlock.
- Fence/permission denial or an accepted abort may move private work to `SUPPRESSED_QUARANTINED`; terminality still requires durable no-future-publication evidence and D acceptance.
- `QUEUED / LEASED / RUNNING / STAGED_PRIVATE / DEPENDENCIES_COMPLETE -> SUPPRESSED_QUARANTINED` covers cancellation, policy suppression and permanent-rejection dispositions such as `CANCELLED_NO_OUTPUT`. These reach `TERMINAL` only with durable no-future-publication proof and D acceptance; there is no separate cancelled state.

| Canonical state | Required evidence / visibility rule | Commit admission / next-state condition |
|---|---|---|
| `REJECTED` | No Accepted receipt and no publication path; the denial reason is durable | D records the rejection disposition, then `TERMINAL` |
| `STAGED_PRIVATE` | Immutable staged bytes are private and non-queryable | Complete direct/transitive dependencies and D receipts |
| `DEPENDENCIES_COMPLETE` | Complete lineage/dependency set is durably registered | Current D fence, I PermissionEpoch/authorization, WorkItem/Attempt/Lease and immutable digest validated |
| `PREPARE_HIDDEN` | Every prepared participant remains hidden; no reader, index, cache, snapshot or delivery may expose it | Phase 1 scope is one I policy domain, under the single-I-policy-domain architecture-level accepted JF-10 v2 boundary (JF-10 P0 implementation and conformance remain OPEN); persist the same operation ID/digest and participant identities before seeking a terminal decision |
| `DECISION_PENDING` | All affected data remains hidden; conflicting operations remain blocked where required | Only an authenticated, authoritative, durable Coordinator decision resolves the decision-pending state |
| `UNKNOWN_RECONCILIATION` | All affected data remains hidden; conflicting operations remain blocked where required | Resolve by the authority that owns the uncertain operation: read the durable Coordinator decision for Storage Participant / decision uncertainty; query Owner D's authoritative registry by stable idempotency key for lost Registration / Dependency Registration acknowledgements; query Owner I's authoritative policy/decision record by request credential for Authorization uncertainty. If the owning-authority lookup is unavailable or times out, retain `UNKNOWN_RECONCILIATION` and fail closed. |
| `COMMIT_DECIDED` | Durable commit decision is recorded, but data is still hidden | Forward-commit the exact prepared participant identities; do not mint replacement IDs |
| `ABORT_DECIDED` | Durable abort decision is recorded; data remains hidden | Roll back the exact prepared participants and prove no visibility |
| `OWNER_COMMIT_PENDING` | Some participant work may have completed, but the operation is not visible | Complete/read back all required participant commits and the exact PublicationReceipt |
| `PUBLISHED` | All required commits are durable; visibility pointer and matching PublicationReceipt are read back | D accepts terminal evidence only after all attempts and replay paths are reconciled |
| `SUPPRESSED_QUARANTINED` | No ordinary read/publication; staged data is isolated | Durable proof that no further publication is possible, then D terminal acceptance |
| `TERMINAL` | Durable final disposition accepted by D | No further transition or publication |

**Prepare-Hidden crash/recovery decision table (four required cases):**

| Scenario | Visibility before resolution | Deterministic recovery | Fail-closed condition |
|---|---|---|---|
| 1. Prepare exists; no commit decision | All participants remain hidden | On timeout, start deterministic reconciliation/cleanup while keeping data hidden. Roll back and release the prepared participant only after an authoritative ABORT or authoritative proof that the operation was never admitted; otherwise retain it in UNKNOWN and continue reconciliation using the original ID/digest | Timeout, missing response or missing local row is not proof of abort; never expose |
| 2. Hidden prepared data has not been published | No reader can observe prepared data | If the durable decision is COMMIT, idempotently finish the same participant commit and read back the PublicationReceipt; if ABORT, roll back and quarantine | Unknown/unavailable decision or incomplete participant result keeps data hidden |
| 3. One participant reports success; another is unconfirmed | No participant may expose data independently | Resolve the one coordinator decision, then uniformly roll forward every exact participant on COMMIT or roll back every participant on ABORT | Partial success, conflicting results or unresolved participant remains hidden; no half-visible state |
| 4. Both sides / owning-authority outcome are unknown | Isolate the operation; reject affected reads and publication | Query the authority that owns the pending operation using the original operation identity, digest, idempotency key or request credential: Coordinator for Storage Participant / decision; Owner D for Registration / Dependency Registration; Owner I for Authorization. Apply only that authority's durable result and the matching roll-forward or rollback/cleanup action | If the owning authority is unavailable, retain `UNKNOWN_RECONCILIATION`; no visibility, inferred outcome or fabricated terminal state |

Ordinary concurrent reads have **zero visibility** until `PUBLISHED`. A later successful read must not treat prepare, a local participant success, an outbox event, or `COMMIT_WON` as publication.

Phase 1 is limited to one I policy domain. Atomicity across multiple I policy domains is a Phase 2 candidate and is not implied by this contract. The single-I-policy-domain JF-10 v2 boundary has architecture-level Owner I acceptance with binding clarifications and remains applicable, while JF-10 P0 implementation and conformance remain OPEN; multi-I-policy-domain atomicity remains blocked under the Phase 3.6.2 Owner disposition (this active clarification also governs the frozen DM-14 historical-archive phase documents `phase-3.6.2-jf10-cross-authority-recovery-protocol.md` and `phase-3.8-e-publication-orchestration-retry-recovery-contract.md` and their `.zh-CN.md` peers, which remain unmodified under DM-14 freeze). Agent Applied evidence, partition-cursor ordering and Forget anti-rollback retain their own contract authority and are not redefined here.

## 3. Admission and barrier mapping

| E event/state | Canonical state (§2) | Required D ledger meaning |
|---|---|---|
| Accepted | `ACCEPTED` | No D admission implied |
| D_Registration_Pending | `D_REGISTRATION_PENDING` | Request may have committed; E must resolve by stable ProducerWorkItemId/digest |
| Registered | `REGISTERED` | D Registration Receipt exists; barrier high-water/registration identity is durable |
| Queued / Retry / DeadLettered | `QUEUED` / `RETRY_QUEUED` / `DLQ_PARKED` | Same D registration remains open; retry/DLQ alone does not disappear from barrier. When an active `ForgetFence` covers a `DLQ_PARKED` item's source lineage, E executes authorized auto-convergence `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL` and commits `ProducerWorkTerminalReceipt` without manual replay |
| Leased / LeaseExpired | `LEASED` | D can correlate active/expired LeaseId + AttemptId; expiration is not terminal |
| Running / Staged | `RUNNING` / `STAGED_PRIVATE` | D registration remains open; E progress is telemetry, not barrier completion |
| DependencyRegistered | `DEPENDENCIES_COMPLETE` | D dependency inventory has every required direct/transitive edge receipt |
| Published / CanonicalCommitted | `PUBLISHED` | Durable gate and/or canonical commit evidence recorded independently; `CanonicalCommitted` is separate D evidence, not a lifecycle state |
| Cancelled / Rejected / Terminal | `SUPPRESSED_QUARANTINED` / `TERMINAL` | E sends a durable terminal disposition; D closes barrier item only after validating evidence and no further publication is possible |

D's Forget contract requires every work item admitted before the fence's producer-registration high-water mark to reach a durable terminal disposition. E must never delete a registration, hide a DLQ item or treat a lost worker as completed.

## 4. Required D operation semantics (not API names)

### 4.1 Producer registration

E needs a D operation that durably registers the logical producer work before enqueue or execution. Minimum semantic request fields:

- ProducerWorkItemId, producer class and authenticated ProducerIdentity binding;
- source EventRef(s), and canonical source refs/exact versions when available;
- source/transitive lineage digest or approved opaque dependency token;
- ScopeRefs and security-domain binding;
- operation, correlation and causation IDs;
- admission CanonicalCommitCursor (D-issued current authority position, or an explicit D-defined genesis/empty value if no canonical commit has occurred);
- observed ForgetFenceCursor and I PermissionEpoch;
- request digest, initial AttemptId/LeaseId if applicable, and producer schema/version.

Minimum result: durable ProducerRegistrationReceipt, registration ledger sequence/high-water token and accepted/rejected disposition. Receipt lookup by ProducerWorkItemId + digest must be idempotent.

**OPEN:** D must define how EventRef-only ingress registers before any canonical MemoryRef exists. (Closed for retry vs. recompile identity under `OPEN-D-RECOMPILE-01` / `OPEN-RECOMPILE-01`, `#4459`: non-terminal retry/replay reuses the existing `ProducerWorkItemId` with a new `AttemptId`, whereas recompilation from a terminal parent MUST register a distinct child `ProducerWorkItemId != parent_work_item_id` carrying immutable `parent_work_item_id` lineage.)

### 4.2 Dependency registration

E needs a D operation to durably register each DerivedArtifactRef/version and complete source ancestry before visibility. Minimum request: artifact ref/version, ProducerWorkItemId, DerivationRunId, direct and transitive source refs or I-approved opaque tokens, exact source versions, ProvenanceRef, ScopeRefs, lineage digest, observed fence and idempotency identity. Result: durable DerivedRegistrationReceipt and inventory position.

Duplicate same-key/same-digest registration returns the original receipt. Same key/different digest conflicts. Partial registration remains non-visible. D must define source-reference classes and whether D or a D-designated inventory service is authoritative.

### 4.3 Final Publication Gate

E needs a final D-authoritative gate that checks the latest ForgetFenceCursor and registration inventory, and serializes the result against concurrent fence installation. Minimum request: PublicationOperationId, artifact/version, ProducerWorkItemId, DerivationRunId, AttemptId/LeaseId, all dependency receipt IDs, current PermissionEpoch/authorization decision ref, observed ForgetFenceCursor, ScopeRefs and request digest.

The result must be a durable PublicationReceipt bound to exact artifact/version, dependency receipts, fence generation, permission epoch and visibility outcome. Storage must not expose the artifact until the gate's committed success is proven.

**OPEN:** D must define whether the gate itself performs the visibility transition, or issues a single-use fencing token consumed by Storage under a shared transaction/CAS. A token followed by an uncoordinated write is not sufficient.

## 5. Failure semantics

- Admission ACK loss: query same work ID; never enqueue while unknown.
- Worker crash/lease expiry: D registration stays open; new attempt must refresh permission/fence.
- Dependency ACK loss: query stable dependency key; artifact stays private.
- Partial dependency writes: resume idempotently; no partial publication.
- Publication ACK loss: artifact stays private until lookup proves commit.
- Fence or PermissionEpoch advances: stale lease/attempt rejected; no generation refresh can legitimize the same stale result.
- DLQ: barrier-open until explicit terminal acknowledgement or authorized replay.
- Late result: discard/quarantine; cannot overwrite a newer or terminal state.
- Restore: apply current fence before any staging or derived object is made queryable.

## 6. Observability

Required telemetry: EventRef, AcceptedReceiptId, CompileIntentId, ProducerWorkItemId, DerivationRunId, AttemptId, LeaseId, D registration receipt/high-water, DependencyRegistrationIds, PublicationOperationId/Receipt, observed CanonicalCommitCursor, AggregateRevision refs, LifecycleEventCursor, ForgetFenceCursor, PermissionEpoch, state transition, retry count, terminal disposition, correlation/causation IDs and structured failure class. Never log forgotten content or sensitive locators.

## 7. Conformance cases (NOT RUN)

- D registration precedes queue/lease; admission timeout blocks execution.
- Fence install races registration and exactly one serialized outcome wins.
- D barrier includes queue pending, leased, expired, retry, DLQ and replay.
- Lease expiry cannot be counted terminal.
- Dependency registration must be complete before final gate.
- Fence/permission changes between staging and gate reject publication.
- ACK loss at each boundary resolves to the same receipt.
- Recompile creates new provenance/run identity and cannot bypass source fence.
- Late result cannot publish after terminal/cancel.
- D and E state transitions reconcile after crash/restore.

**No runtime interface or implementation is claimed by this document.**



---
## Phase 3.5 — Producer Work Lifecycle and Admission Refinement

**Status:** E-owned lifecycle semantics are CANDIDATE; D operation schemas and D/E/Storage linearization remain OPEN. No runtime implementation is claimed.

### A. Producer-class registration versus work-item registration

Producer-class registration and per-work-item admission are distinct:

- **ProducerClass** identifies a derivative-capable producer boundary: compiler ingress, extraction/consolidation, retry scheduler, DLQ replay worker, operator replay/recompile worker, and any E-owned outbox dispatcher that can cause derivative work.
- **ProducerClassRegistration** is a D-owned closed-world inventory declaration. It binds a stable class ID/version, owning module, authenticated ProducerIdentity class, source/derivative capabilities, Scope coverage, enabled/disabled state and registration schema. E must not execute a derivative-capable path until D confirms the class is registered and active.
- **ProducerWorkItem** is one logical, durable unit admitted under a registered class. Its stable ProducerWorkItemId is persisted before queue insertion, lease acquisition or execution.
- D's contract names RegisterProducerWork for per-work registration. Whether class registration has a separate D operation, and its exact request/response and version-transition semantics, is **OPEN-D-CLASS-01**. E does not invent that API.

### B. Required E lifecycle and identity rules

| Lifecycle concern | E rule | D barrier consequence |
|---|---|---|
| Initial admission | Persist CompileIntent + stable ProducerWorkItemId, then obtain durable D registration receipt before enqueue | D ledger contains work before execution |
| Lease acquisition | New LeaseId + AttemptId; bind worker identity, expiry, observed PermissionEpoch and ForgetFenceCursor | Existing work remains open; lease is evidence, not a new admission |
| Lease renewal | Same LeaseId/AttemptId; renew only after current authorization and fence revalidation; persist renewal result | Renewal cannot move admission beyond a fence or erase barrier membership |
| Lease expiry | Mark lease expired; preserve work item and attempt history; reconcile owner/heartbeat before takeover | Expiry is never terminal and cannot close barrier |
| Retry | Same ProducerWorkItemId and CompileIntentId; new AttemptId and LeaseId; fresh authorization/fence check | Same barrier member remains open |
| DLQ | Durable parked record with reason, source lineage and replay policy; D registration remains open | DLQ is not terminal while replay remains possible |
| DLQ replay | New AttemptId/LeaseId, same ProducerWorkItemId; resolve D registration by same ID/digest before dispatch | Replay cannot escape original barrier |
| Operator replay | Authenticated, authorized action; preserve source lineage and work ID; audit operator/reason | No unregistered side channel |
| Recompile | New DerivationRunId and immutable output identity; current policy/fence checks; link to original intent/run. Recompilation from a terminal parent MUST mint a distinct child `ProducerWorkItemId != parent_work_item_id` carrying immutable `parent_work_item_id` lineage (closing `OPEN-D-RECOMPILE-01`); non-terminal retry/replay reuses the existing `WorkItemId` | Never bypass source ancestry or prior fence |
| Terminal disposition | Durable no-further-publication assertion plus reconciliation of all outputs/dependencies/publication outcomes | D closes barrier item only after accepting terminal evidence |

Attempt identity is immutable and append-only. A retry/recovery never reuses AttemptId; a lease renewal never creates a new logical work item. WorkItem identity is not recomputed from payload text and is never deleted to hide a stuck item.

### C. Terminal disposition vocabulary

E may submit these explicit terminal dispositions to D, with evidence:

- PUBLISHED_ALL_OUTPUTS: every output has a durable dependency receipt and PublicationReceipt; no unaccounted staged output remains.
- CANONICAL_COMMITTED: D CanonicalCommitReceipt is durably resolved for the named canonical operation; this does not imply derived projection publication.
- CANCELLED_NO_OUTPUT: cancellation is durable and no output was produced or can still be produced.
- SUPPRESSED_NO_PUBLICATION: fence/authorization denial is durable; staged outputs are quarantined/invisible and all publication attempts are disabled.
- REJECTED_PERMANENT: policy/schema/source rejection is final, with no replay path left enabled.
- FAILED_PARKED: not terminal while replay or recovery remains possible; use only as a nonterminal DLQ status.

A terminal assertion must include ProducerWorkItemId, registration receipt, terminal disposition, all DerivationRunIds/AttemptIds, output inventory digest, dependency/publication/canonical receipt references, latest observed fence and permission decision refs, timestamp, reason and evidence digest. D owns acceptance of terminal evidence. E must not mark a D barrier item closed based only on its local state.

### D. Crash/recovery invariants

1. Recover Accepted/CompileIntent/outbox before dispatch; do not infer successful D registration from a local queue row.
2. On lost RegisterProducerWork ACK, query by ProducerWorkItemId + request digest; while outcome is unknown, do not lease or execute.
3. On lost dependency-registration ACK, query the same DependencyRegistrationId + digest; staged artifact remains private.
4. On lost publication ACK, query the same PublicationOperationId; do not expose until committed success is proven.
5. On process crash after D registration, reconstruct work from durable intent + D receipt; keep the same work identity.
6. On worker crash, expire/revoke the lease and create a new AttemptId only after current authorization/fence checks.
7. On restore, reconcile current D fence and I PermissionEpoch before any staged artifact or replay is queryable.
8. Outbox and DLQ replay are at-least-once; stable identities and idempotency, not queue exactly-once assumptions, prevent duplicate effects.

### E. OPEN items owned outside E

- OPEN-D-CLASS-01: D operation/schema and ordering for ProducerClass registration, class disable/revocation and class-registry version.
- OPEN-D-REG-02: exact RegisterProducerWork request/response, high-water token, duplicate/conflict errors, and serialization with InstallForgetFence.
- OPEN-D-RECOMPILE-01 (**CLOSED, `CM15-05` / `CM16-03` folded, `#4459`**): recompilation from a terminal parent MUST mint a distinct child `ProducerWorkItemId != parent_work_item_id` carrying immutable `parent_work_item_id` lineage; non-terminal retry/replay reuses the existing `WorkItemId`.
- OPEN-D-TERMINAL-01: D's accepted terminal-disposition schema and evidence validation rules.
- OPEN-I-AUTH-01: exact authenticated ProducerIdentity/ActorRef/ScopeRef binding remains subject to B/I/H agreement; B Fact/Claim remains ADR-BLOCKED.
- OPEN-STORAGE-01: durable lease, staging, outbox, dependency and visibility transaction implementation is not selected or tested.



---
## Phase 3.5 Addendum — D Registry and Barrier Snapshot Consumption

E's ProducerClass registration is not merely local configuration. Before derivative-capable work is admitted, E must hold a D ProducerClassRegistrationReceipt proving the class is ENABLED under a committed ProducerRegistryVersion. A local allow-list cannot substitute for D's closed-world registry. Disabling a class blocks new work but does not erase or terminalize existing work.

D's ProducerWork RegistrationReceipt includes ProducerRegistrationSequence and ProducerRegistryVersion. The sequence/high-water is a producer-ledger namespace, not CanonicalCommitCursor, AggregateRevision, LifecycleEventCursor or ForgetFenceGeneration. E stores it unchanged and uses it only as D directs.

D InstallForgetFence captures ProducerRegistryVersion and ProducerRegistrationHighWater in the same durable linearization point that makes the fence effective. CaptureProducerRegistrationHighWater returns an immutable BarrierSnapshotReceipt tied to that installation; it is a verification/read operation, not a second or movable cutoff.

E recovery uses D ResolveProducerWork with the original ProducerWorkItemId and registration digest. D ReconcileForgetBarrier is the authoritative D-local roll-up over immutable barrier/dependency/target checkpoints. E supplies its receipts and terminal evidence; it cannot independently assert DRAINED or global completion.

D's normative operation set also includes RegisterProducerClass, CaptureProducerRegistrationHighWater, ResolveProducerWork and ReconcileForgetBarrier in addition to RegisterProducerWork, InstallForgetFence, RegisterDerivedDependency, PublishDerivedIfFenceCurrent and CompleteProducerWork. Exact D semantic operation contracts are consumed from D's operation-level specification; API transport schemas remain OPEN.



---
## Phase 3.5 Addendum — Producer Admission OPEN Item Correction

D's current operation-level specification already defines ProducerClass and ProducerWork registration inputs, outputs, idempotency, semantic errors and linearization. It also defines InstallForgetFence's captured ProducerRegistryVersion + ProducerRegistrationHighWater, CaptureProducerRegistrationHighWater's immutable snapshot receipt, ResolveProducerWork and ReconcileForgetBarrier. Accordingly, any earlier OPEN wording suggesting these D semantic elements are absent is SUPERSEDED.

The remaining OPEN work is limited to:
- callable API/transport schema and authenticated B/I/H identity serialization;
- global completeness reconciliation between D's local ProducerClass registry and I/A producer/recipient inventories;
- assignment and validation of the Storage/Consistency implementation owner and shared serialization/visibility boundary;
- executable crash/race/fault tests and retained evidence.

E must consume D's semantic fields unchanged. In particular, ProducerRegistrationSequence is the ordering position used for barrier inclusion; ProducerRegistryVersion identifies the class registry snapshot. Neither is a CanonicalCommitCursor or ForgetFenceGeneration.


---

## Phase 3.5 Revalidation — Producer Lifecycle and D Semantic Consumption

This section supersedes earlier wording that could imply D has not defined semantic operation inputs, outputs, idempotency, errors or linearization. D's authoritative semantic source is `03-memory-brain/forget-fence-operation-and-publication-gate.md`; cursor authority is `03-memory-brain/commit-cursor-semantics.md`. E consumes those semantics without inventing callable API or wire schemas.

| Lifecycle element | Identity / state | Required E behavior and D barrier effect |
|---|---|---|
| ProducerClass registration | Stable ProducerClassId + contract version; D registry status | Separate from WorkItem registration. Only D-confirmed ENABLED class admits work. Unknown/disabled/incomplete registry fails closed. |
| WorkItem registration | Stable ProducerWorkItemId + request digest + D RegistrationReceipt | Durable registration before enqueue, lease, protected dereference or execution. Same ID/digest returns same receipt; changed digest conflicts. |
| Lease acquire/renew | LeaseId + monotonic lease epoch/expiry | Conditional current-owner lease; revalidate identity, PermissionEpoch and ForgetFence. A lease is not new admission authority. |
| Lease expiry | Attempt/lease expired; WorkItem remains open | Invalidates that attempt only. Never terminal or barrier closure. |
| Attempt identity | New AttemptId per execution attempt | Append-only audit identity; never replaces WorkItemId. |
| Retry | Same WorkItemId; new AttemptId | Reuse D registration; recheck current authorization/fence. Never create a second logical registration for retry. |
| DLQ | Same WorkItemId and lineage, durable failure reason | Remains barrier-open while replay/publication is possible; parking/deleting queue entry alone is not terminal. Under an active covering `ForgetFence`, authorized auto-convergence (`DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL` + `ProducerWorkTerminalReceipt`) drains the barrier without manual replay. |
| Replay | Same WorkItemId, new AttemptId, original source/receipt refs | Reauthenticate and reauthorize; recheck fence before dereference, staging, dependency registration and publication. |
| Recompile | New DerivationRunId and distinct child `ProducerWorkItemId != parent_work_item_id` linked via immutable `parent_work_item_id` | Recompilation from a terminal parent MUST register a distinct child `ProducerWorkItemId` carrying `parent_work_item_id` lineage (closing `OPEN-RECOMPILE-01`) while keeping the terminal parent immutable; non-terminal retry/replay reuses the existing `WorkItemId`. |
| Terminal disposition | D ProducerWorkTerminalReceipt + all output/attempt evidence | CompleteProducerWork only after every output is published with receipts or suppressed/quarantined and no attempt can later publish. |

The work lifecycle consumed here is the single canonical machine in §2 of this document; this Phase 3.5 revalidation adds no state and no transition. Retry re-enters `RETRY_QUEUED` under the same WorkItemId with a new AttemptId; `DLQ_PARKED` alone and lease expiry are non-terminal, while an active covering `ForgetFence` triggers authorized auto-convergence `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL` with `ProducerWorkTerminalReceipt`. A suppression/quarantine path requires durable no-future-publication proof and D terminal acceptance.

**DECIDED by D:** ProducerClass/WorkItem distinction; RegisterProducerWork/InstallForgetFence shared ordering; immutable ProducerRegistryVersion + ProducerRegistrationHighWater; dependency durability before visibility; final publish linearization; terminal/reconciliation receipts; terminal-parent recompile child `ProducerWorkItemId != parent_work_item_id` carrying immutable `parent_work_item_id` lineage (distinct from non-terminal retry/replay reusing `WorkItemId`). **OPEN:** callable transport/API and wire errors; H/B/I identity serialization; I PermissionEpoch current-decision binding; I global inventory reconciliation; named Storage owner and validated atomic realization; executable conformance. No endpoint or implementation is claimed to exist or pass.


---

## Phase 3.6 — Fence-Enforced Producer Work Protocol

**Status:** E producer execution contract defined; D semantic operations consumed; Storage serialization/visibility realization and D/Storage owner confirmation OPEN. **Implementation NOT VERIFIED.**

### 1. Stable work identity and attempt model

The logical producer work identity is immutable across the entire recovery/reprocessing lifetime:

- **ProducerClass**: D-registered, versioned, enabled producer capability class. E's compiler ingress, extraction/normalization, consolidation, retry scheduler, DLQ replay, worker recovery, outbox dispatcher, rebuild/recompile initiators are separately declared capabilities as required by D/I inventory policy. A local E allow-list is not admission authority.
- **WorkItemId / ProducerWorkItemId**: one stable identity for the logical source-to-derived work obligation. It is created and persisted before dispatch. It remains unchanged through non-terminal retry, DLQ, replay, outbox replay, lease expiry, worker recovery and process restart. A changed semantic request under the same ID conflicts; a new AttemptId never creates a new WorkItemId. By contrast, recompilation from a terminal parent work item MUST mint a distinct child `ProducerWorkItemId != parent_work_item_id` carrying immutable `parent_work_item_id` lineage while keeping the terminal parent immutable.
- **AttemptId**: immutable identity for one execution attempt; new for every retry/replay/recovery attempt.
- **DerivationRunId**: immutable identity for one extraction/normalization/consolidation run; non-terminal retry/replay reuses the existing `WorkItemId`, whereas a recompile from a terminal parent creates a new `DerivationRunId` under a distinct child `ProducerWorkItemId != parent_work_item_id` carrying immutable `parent_work_item_id` lineage, accepted source, and full ancestry. Any child recompile registration must preserve root source/parent lineage and barrier ancestry and be explicitly confirmed by D before dispatch.
- **RegistrationReceipt**: E stores the D-issued ProducerClassRegistrationReceipt and ProducerRegistrationReceipt separately. The latter binds WorkItemId, canonical request digest, ProducerClass/registry version, source lineage, ScopeRefs, admission disposition and ProducerRegistrationSequence. It is not an AcceptedReceipt, a lease, or a publish permit.
- **Lease**: a time-bounded worker claim bound to WorkItemId, AttemptId, worker identity, LeaseId, lease epoch/expiry, observed ForgetFenceCursor and PermissionEpoch. Lease acquire/renewal is conditional and durable. A lease is never admission authority; expiry invalidates that attempt only.
- **Source MemoryVersion**: exact immutable source MemoryRef + MemoryVersionRef/revision when canonical memory exists; EventRef + immutable payload digest is retained for Event-only ingress. Every recompile/derivative-of-derivative preserves complete source ancestry and lineage digest.
- **ScopeRef**: typed, validated scope binding and security-domain reference. ScopeRef is not permission and payload claims are not credentials.
- **FenceGeneration / ForgetFenceCursor**: D-issued typed fence generation and cursor tuple. E stores them unchanged; it never compares them numerically with PermissionEpoch or other cursors.
- **PermissionEpoch**: I-issued opaque authorization freshness value with an authorization-decision reference. E revalidates through I; it never treats the value as a grant.
- **Dependency Registration**: stable DependencyRegistrationId + canonical digest and D-issued DependencyRegistrationReceipt for the complete artifact/version and all direct/transitive source/parent edges. Same ID/digest resolves to the original receipt; changed digest conflicts.
- **Terminal Disposition**: durable, append-only final work outcome submitted through D CompleteProducerWork and accepted only when D returns ProducerWorkTerminalReceipt. E local completion is not D barrier closure.

### 2. Admission and execution ordering

The required ordering is:

1. Persist immutable ingress/CompileIntent and stable WorkItemId in E's durable acceptance/outbox boundary.
2. Resolve the enabled D ProducerClass registration and current authenticated producer/Scope binding.
3. Call D RegisterProducerWork using WorkItemId + canonical request digest and exact source lineage; resolve any timeout using the same key.
4. Dispatch/queue only after a durable ACCEPTED RegistrationReceipt is confirmed. REJECTED, QUARANTINED, CLEANUP_ONLY, UNKNOWN, missing receipt or registry gap cannot enter ordinary compile execution.
5. Acquire a fresh LeaseId/AttemptId under current I authorization and D fence state. Only then may protected source/evidence/provenance be dereferenced.
6. Execute extraction, normalization and consolidation into private staging. Record source MemoryVersion(s), ScopeRef(s), FenceGeneration observation, PermissionEpoch observation and provenance digest.
7. Register the complete derived dependency set with D. Partial/unknown dependency registration remains private.
8. Invoke the final PublishDerivedIfFenceCurrent operation; the final visibility commit, not a prior check, decides publication.
9. Resolve the authoritative PublicationReceipt, then submit terminal evidence to D. Work is terminal only after every output/attempt/replay path is reconciled.

No E queue insertion, lease, source dereference, execution, retry, DLQ replay, recompile, rebuild-triggered compiler work or publication may bypass D registration and current authorization/fence checks.

### 3. Lease, retry and terminal rules

- Lease renewal retains WorkItemId, AttemptId and LeaseId; it advances only the lease epoch/expiry under a current authorization/fence check.
- Lease expiry revokes the old lease/attempt's ability to publish. Recovery preserves WorkItemId and lineage, creates a new AttemptId/LeaseId, and re-resolves D work state plus current I PermissionEpoch and D ForgetFence before source access.
- Retry and DLQ parking alone do not close D barrier membership; DLQ is nonterminal while replay or publication remains possible. However, when an active `ForgetFence` covers a `DLQ_PARKED` item's source lineage, E MUST execute authorized fence-suppression auto-convergence (`DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL`), revoke all replay paths, and submit `CompleteProducerWork` for `ProducerWorkTerminalReceipt` without waiting for manual DLQ replay.
- DLQ replay/outbox replay uses the same WorkItemId, CompileIntentId, source EventRef/MemoryVersion and request digest; it creates a new AttemptId and lease, then rechecks all current controls.
- Recompile from a terminal parent MUST mint a distinct child `ProducerWorkItemId != parent_work_item_id` carrying immutable `parent_work_item_id` lineage, original source lineage, a new `DerivationRunId`, and immutable output artifact/version IDs while keeping the terminal parent immutable (whereas non-terminal retry/replay reuses the existing `WorkItemId`). It must not mint a new `AcceptedReceipt` or use a child `ProducerWorkItemId` to evade an old fence; D must explicitly confirm the child registration while preserving root source/parent lineage and barrier ancestry.
- Terminal disposition is allowed only after all attempts are revoked/expired, all outputs are either published with receipts or suppressed/quarantined, no dependency/publication outcome is UNKNOWN, no outbox/DLQ/replay path can dispatch, and D accepts CompleteProducerWork. FAILED_PARKED is nonterminal.
- A stale worker may not publish or terminalize after a newer attempt/lease takes ownership. D's final gate validates the active attempt/lease and Storage must serialize that validation with visibility.

### 4. Canonical state-machine mapping (not a separate machine)

The only normative E transitions are in `compiler-state-and-producer-admission.md` §2, and the single authoritative D 10-state `ProducerWork` enum (`Registered`, `CapturedByBarrier`, `Staged`, `DependencyRegistered`, `PublishEligible`, `Published`, `Suppressed`, `Rejected`, `RetryPending`, `Terminal`) with its deterministic many-to-one projection from §2 is frozen in `03-memory-brain/forget-fence-operation-and-publication-gate.md` Phase 3.6 §3.1 (aligned with `03-memory-brain/forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md` §3). This phase record maps its lifecycle vocabulary onto §2 and D's 10-state enum; it does not add transitions or an independent terminality rule.

| Phase 3.6 label | Canonical state | Clarification |
|---|---|---|
| `CANDIDATE_PRIVATE` / `STAGED_PRIVATE` | `STAGED_PRIVATE` | Private bytes only; never reader-visible |
| `DEPENDENCY_REGISTRATION_PENDING` | `DEPENDENCY_REGISTRATION_PENDING` | Unknown/partial registration stays private |
| `DEPENDENCY_REGISTERED` | `DEPENDENCIES_COMPLETE` | Requires the complete D dependency receipt set |
| `PUBLISH_PENDING` | `PREPARE_HIDDEN` or `DECISION_PENDING` | Use `PREPARE_HIDDEN` only when every required participant is durably prepared; otherwise remain pending/private |
| `UNKNOWN_RECONCILIATION` | `UNKNOWN_RECONCILIATION` | Fail-closed reconciliation hold preserving the pre-ambiguity D state (`PublishEligible` / `RetryPending` / `CapturedByBarrier` / Phase 3.6.2 `OUTCOME_UNKNOWN`) with attempts frozen (no new `AttemptId`/`LeaseEpoch`); resolve the same operation ID/digest against the owning authority; no timeout inference |
| `PUBLISHED` | `PUBLISHED` | Requires participant commit and matching durable PublicationReceipt readback |
| `SUPPRESSED_QUARANTINED` | `SUPPRESSED_QUARANTINED` | Remains nonterminal until no-future-publication proof and D acceptance |
| `RETRY_QUEUED` / `DLQ_PARKED` | Same canonical state (D `RetryPending`) | DLQ alone remains nonterminal while replay is possible; under an active covering `ForgetFence`, auto-converges `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL` with `ProducerWorkTerminalReceipt` |
| D `ProducerWork.ABSENT` | `RECEIVED` / `VALIDATING` / `ACCEPTED` / `D_REGISTRATION_PENDING` | D-side pre-registration status. If a registration request may have been sent and its acknowledgement was lost, remain in `D_REGISTRATION_PENDING` and resolve by stable ProducerWorkItemId + digest; an observed absence alone is not proof of non-admission |
| D `ProducerWork.Registered` | `REGISTERED` (`QUEUED` / `LEASED` / `RUNNING` attempt sub-phases) | Authoritative D registration exists; execution sub-phases are owned by `AttemptId`/`LeaseId` |
| D `ProducerWork.CapturedByBarrier` | Pre-fence `REGISTERED` / in-flight `RUNNING` captured in `BarrierSnapshot` | Canonical top-level state (`Registered -> CapturedByBarrier`, `ProducerRegistrationSequence <= ProducerRegistrationHighWater`, existing pre-fence `AttemptId`/`LeaseId` only; grants no publication permission); later pre-terminal states (`Staged`, `DependencyRegistered`, `PublishEligible`, `RetryPending`) remain tracked as `barrier-open` snapshot members so every canonical E state projects unambiguously to a single D enum value |
| D `ProducerWork.Staged` | `STAGED_PRIVATE` / `DEPENDENCY_REGISTRATION_PENDING` | Private staging; incomplete dependency set remains non-visible |
| D `ProducerWork.DependencyRegistered` | `DEPENDENCIES_COMPLETE` | Complete direct/transitive dependency receipt set durable |
| D `ProducerWork.PublishEligible` | `PREPARE_HIDDEN` / `DECISION_PENDING` / `COMMIT_DECIDED` / `OWNER_COMMIT_PENDING` | Revocable pre-commit evaluation only; hidden until atomic visibility commit and `PublicationReceipt` readback |
| D `ProducerWork.Published` | `PUBLISHED` | Committed `PUBLISHED` receipt and visibility marker read back |
| D `ProducerWork.Suppressed` | `ABORT_DECIDED` / `SUPPRESSED_QUARANTINED` | Suppressed/quarantined; enters `Terminal` only after no-future-publication proof and D acceptance |
| D `ProducerWork.Rejected` | `REJECTED` | Durably denied; enters `Terminal` after D records rejection disposition |
| D `ProducerWork.Terminal` | `TERMINAL` | Immutable D `ProducerWorkTerminalReceipt` committed |
| D Phase 3.6.2 `OUTCOME_UNKNOWN` | `UNKNOWN_RECONCILIATION` | Fail-closed reconciliation hold preserving the pre-ambiguity D state (`PublishEligible` / `RetryPending` / `CapturedByBarrier`) with attempts frozen (no new `AttemptId`/`LeaseEpoch`); reconcile the same operation ID/digest and do not infer commit or abort from timeout or missing local state |
| D `Publish.PRIVATE_STAGED` | `STAGED_PRIVATE` | D-side projection label for the same private staging state |
| D `Publish.DEPENDENCIES_DURABLE` | `DEPENDENCIES_COMPLETE` | D-side projection label; the complete set is durable |
| D `Publish.FINAL_GATE_PENDING` | `PREPARE_HIDDEN` / `DECISION_PENDING` | D-side projection label for the open prepare/decision window |
| D `Publish.VISIBLE` | `PUBLISHED` | D-side projection label; same readback predicate, never inferred from a local row |

`COMMIT_WON` is a coordinator decision, not `PUBLISHED`. `OWNER_COMMITTED` is not a compiler terminal state until the canonical `PUBLISHED` evidence predicate is met. Phase 1 Prepare-Hidden remains a single-I-policy-domain architecture target; no implementation or multi-domain atomicity claim is made.

### 5. E/D evidence separation

E's local states (queued, leased, running, candidate, staged, retry, DLQ) are execution telemetry. D's RegistrationReceipt, DependencyRegistrationReceipt, PublicationReceipt and ProducerWorkTerminalReceipt are authoritative ledger evidence. A local row, queue ACK, object-store presence, lease heartbeat or worker success log cannot substitute for a D receipt.

The D producer-registration sequence/high-water, D ForgetFenceGeneration, D CanonicalCommitCursor and I PermissionEpoch are distinct typed namespaces. E stores each in its own typed field and delegates currentness/coverage evaluation to the issuing authority.

## Convergence Addendum — Recompile Child Identity & 3-Way Stage FSM Alignment (`#4459`)

- **Terminal-Parent Recompile Identity (`CM15-05` / `CM16-03` folded):** Recompilation from any terminal parent work item MUST mint a distinct child `ProducerWorkItemId != parent_work_item_id` carrying immutable `parent_work_item_id` lineage (closing `OPEN-RECOMPILE-01` and `OPEN-D-RECOMPILE-01`). Terminal parent receipts and work records remain strictly immutable.
- **Unified 5-Stage Compiler FSM (`CM14-03` / `CM15-03` / `CM18-04`):** Canonical compiler stages map 1:1 as `S1=INGESTION -> S2=EXTRACTION -> S3=NORMALIZATION -> S4=STAGING -> S5=PUBLICATION_GATE`, with bounded retry cap `[1, 5] [TO_VALIDATE]`. `SUPPRESSED_QUARANTINED` is explicitly **non-terminal** until Owner D issues a terminal `CompleteProducerWork` receipt (preserving Forget barrier completeness).
- **`PublicationReceipt` Ownership (`CM19-03`):** Owner D is the sole authoritative schema owner and issuer of `PublicationReceipt`.
