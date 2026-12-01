---
document_metadata:
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-110/restore-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-26"
      last_verification_note: "Restored from the recorded Owner source branch blob; original body preserved byte-for-byte. Owner normative acceptance is not claimed."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Canonical
    canonical_scope: "Compiler State Machine and D Producer Admission Interface"
    canonical_scope_id: "memory-compiler/compiler-state-producer-admission"
    canonical_scope_keywords:
      - "compiler-state"
      - "producer-admission"
      - "work-item"
      - "barrier"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "docs/en/04-memory-compiler/compiler-state-and-producer-admission.md"
    zh-CN: "docs/zh-CN/04-memory-compiler/compiler-state-and-producer-admission.md"
---
# Compiler State Machine and D Producer Admission Interface

**Status:** CANDIDATE E lifecycle/adapter contract; D semantic operation contracts and linearization are DECIDED; callable transport/API binding and Storage atomic realization remain OPEN.
**Owner:** Session E — Memory Compiler.
**Authority boundary:** E owns compiler-internal work/attempt/stage state. D owns Producer Registration ledger, Forget barrier and canonical gate semantics. I owns authorization/PermissionEpoch and global Forget policy. H owns authenticated transport binding. Storage owns physical transaction/visibility realization only when explicitly agreed.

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

IDs are opaque and allocated durably. Payload-supplied IDs are never trusted as authority. A recompile creates a new DerivationRunId and fresh authorization/fence checks; whether D requires a new ProducerWorkItemId or a child registration under the original item is an OPEN D interface decision. It may never bypass the original source lineage or barrier.

## 2. State transitions

```text
Received
  -> Validating
  -> Accepted
  -> D_Registration_Pending
  -> Registered
  -> Queued
  -> Leased
  -> Running
  -> Staged
  -> Dependency_Registration_Pending
  -> DependencyRegistered
  -> Publication_Gate_Pending
  -> Published
  -> Terminal
```

Alternative exits:
- Validating -> Rejected (no Accepted receipt; unless a durable policy-safe rejection receipt is separately defined).
- Accepted / Queued / Leased / Running / Staged -> Cancelled or Suppressed, then Terminal after durable no-publication evidence.
- Running / Staged / dependency pending -> Retry, then Queued with same ProducerWorkItemId and a new AttemptId after fresh authorization/fence checks.
- Retry budget exhausted -> DeadLettered; this is **not terminal** while replay remains possible.
- D canonical write -> CanonicalCommitted is a separate result/evidence axis, not an alias for Published.
- LeaseExpired is an operational condition; it invalidates that lease but does not terminate the work item or remove it from D's barrier.

## 3. Admission and barrier mapping

| E event/state | Required D ledger meaning |
|---|---|
| Accepted | No D admission implied |
| D_Registration_Pending | Request may have committed; E must resolve by stable ProducerWorkItemId/digest |
| Registered | D Registration Receipt exists; barrier high-water/registration identity is durable |
| Queued / Retry / DeadLettered | Same D registration remains open; retry/DLQ does not disappear from barrier |
| Leased / LeaseExpired | D can correlate active/expired LeaseId + AttemptId; expiration is not terminal |
| Running / Staged | D registration remains open; E progress is telemetry, not barrier completion |
| DependencyRegistered | D dependency inventory has every required direct/transitive edge receipt |
| Published / CanonicalCommitted | Durable gate and/or canonical commit evidence recorded independently |
| Cancelled / Rejected / Terminal | E sends durable terminal disposition; D closes barrier item only after validating evidence and no further publication is possible |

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

**OPEN:** D must define how EventRef-only ingress registers before any canonical MemoryRef exists, and whether one logical work item or each attempt/recompile is a separate ledger entry.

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
| Recompile | New DerivationRunId and immutable output identity; current policy/fence checks; link to original intent/run. Whether child attempt or separately registered child work is OPEN-D-RECOMPILE-01 | Never bypass source ancestry or prior fence |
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
- OPEN-D-RECOMPILE-01: whether recompile is a child work registration or a new ProducerWorkItemId linked to original lineage.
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
- E's explicit recompile child/re-admission identity rule;
- assignment and validation of the Storage/Consistency implementation owner and shared serialization/visibility boundary;
- executable crash/race/fault tests and retained evidence.

E must consume D's semantic fields unchanged. In particular, ProducerRegistrationSequence is the ordering position used for barrier inclusion; ProducerRegistryVersion identifies the class registry snapshot. Neither is a CanonicalCommitCursor or ForgetFenceGeneration.


---

## Phase 3.5 Revalidation — Producer Lifecycle and D Semantic Consumption

This section supersedes earlier wording that could imply D has not defined semantic operation inputs, outputs, idempotency, errors or linearization. D's authoritative semantic source is `03-memory-brain/forget-fence-operation-and-publication-gate.md`; cursor authority is `commit-cursor-semantics.md`. E consumes those semantics without inventing callable API or wire schemas.

| Lifecycle element | Identity / state | Required E behavior and D barrier effect |
|---|---|---|
| ProducerClass registration | Stable ProducerClassId + contract version; D registry status | Separate from WorkItem registration. Only D-confirmed ENABLED class admits work. Unknown/disabled/incomplete registry fails closed. |
| WorkItem registration | Stable ProducerWorkItemId + request digest + D RegistrationReceipt | Durable registration before enqueue, lease, protected dereference or execution. Same ID/digest returns same receipt; changed digest conflicts. |
| Lease acquire/renew | LeaseId + monotonic lease epoch/expiry | Conditional current-owner lease; revalidate identity, PermissionEpoch and ForgetFence. A lease is not new admission authority. |
| Lease expiry | Attempt/lease expired; WorkItem remains open | Invalidates that attempt only. Never terminal or barrier closure. |
| Attempt identity | New AttemptId per execution attempt | Append-only audit identity; never replaces WorkItemId. |
| Retry | Same WorkItemId; new AttemptId | Reuse D registration; recheck current authorization/fence. Never create a second logical registration for retry. |
| DLQ | Same WorkItemId and lineage, durable failure reason | Remains barrier-open while replay/publication is possible. Parking/deleting queue entry is not terminal. |
| Replay | Same WorkItemId, new AttemptId, original source/receipt refs | Reauthenticate and reauthorize; recheck fence before dereference, staging, dependency registration and publication. |
| Recompile | Same root ProducerWorkItemId; new DerivationRunId; linked original source/intent; immutable output artifact/version | Reuse the root admission and barrier identity. Do not create a child ProducerWorkItemId, a new producer_work row, or a new acceptance record. Record idempotent recompile lineage. OPEN-RECOMPILE-01 is DECIDED: no independent child identity is required. |
| Terminal disposition | D ProducerWorkTerminalReceipt + all output/attempt evidence | CompleteProducerWork only after every output is published with receipts or suppressed/quarantined and no attempt can later publish. |

Normal path: `REGISTERED → QUEUED → LEASED → RUNNING → STAGED → DEPENDENCY_REGISTERED → PUBLISH_PENDING → PUBLISHED`. Retry returns to QUEUED under the same WorkItemId and a new AttemptId. DLQ/lease expiry are non-terminal. A suppression/quarantine terminal path requires durable proof that no future publication is possible.

**DECIDED by D:** ProducerClass/WorkItem distinction; RegisterProducerWork/InstallForgetFence shared ordering; immutable ProducerRegistryVersion + ProducerRegistrationHighWater; dependency durability before visibility; final publish linearization; terminal/reconciliation receipts; exact recompile child identity and barrier accounting: OPEN-RECOMPILE-01 = NO, a distinct child ProducerWorkItemId is not required. The root ProducerWorkItemId is the sole barrier identity across recompile runs. Any future D-explicit child representation must retain the root ProducerWorkItemId as its barrier identity. **OPEN:** callable transport/API and wire errors; H/B/I identity serialization; I PermissionEpoch current-decision binding; I global inventory reconciliation; named Storage owner and validated atomic realization; executable conformance. No endpoint or implementation is claimed to exist or pass.


---

## Phase 3.6 — Fence-Enforced Producer Work Protocol

**Status:** E producer execution contract defined; D semantic operations consumed; Storage serialization/visibility realization and D/Storage owner confirmation OPEN. **Implementation NOT VERIFIED.**

### 1. Stable work identity and attempt model

The logical producer work identity is immutable across the entire recovery/reprocessing lifetime:

- **ProducerClass**: D-registered, versioned, enabled producer capability class. E's compiler ingress, extraction/normalization, consolidation, retry scheduler, DLQ replay, worker recovery, outbox dispatcher, rebuild/recompile initiators are separately declared capabilities as required by D/I inventory policy. A local E allow-list is not admission authority.
- **WorkItemId / ProducerWorkItemId**: one stable identity for the logical source-to-derived work obligation. It is created and persisted before dispatch. It remains unchanged through retry, DLQ, replay, recompile, outbox replay, lease expiry, worker recovery and process restart. A changed semantic request under the same ID conflicts; a new AttemptId or DerivationRunId never creates a new WorkItemId.
- **AttemptId**: immutable identity for one execution attempt; new for every retry/replay/recovery attempt.
- **DerivationRunId**: immutable identity for one extraction/normalization/consolidation run; a recompile creates a new run linked to the original root WorkItemId, accepted source and lineage. It reuses the root ProducerWorkItemId and does not mint or register a child ProducerWorkItemId. The root WorkItemId remains the sole barrier identity. Any future D-explicit child representation must preserve the root WorkItemId as its barrier identity and must be explicitly confirmed by D before dispatch.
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
- Retry and DLQ parking do not close D barrier membership. DLQ is nonterminal while replay or publication remains possible.
- DLQ replay/outbox replay uses the same WorkItemId, CompileIntentId, source EventRef/MemoryVersion and request digest; it creates a new AttemptId and lease, then rechecks all current controls.
- Recompile uses the same root WorkItemId and original source lineage, a new DerivationRunId and immutable output artifact/version IDs. It reuses the original AcceptedEvent and receipt identity, creates no new AcceptedReceipt, creates no new producer_work row, and records idempotent lineage keyed by (root_work_item, derivation_run_id). It must not mint a new WorkItemId to evade an old fence. The root WorkItemId is the sole barrier identity. Any future D-explicit child representation must preserve that root barrier identity. E's local fence generation is a reference gate and does not assert external D/I authority.
- Terminal disposition is allowed only after all attempts are revoked/expired, all outputs are either published with receipts or suppressed/quarantined, no dependency/publication outcome is UNKNOWN, no outbox/DLQ/replay path can dispatch, and D accepts CompleteProducerWork. FAILED_PARKED is nonterminal.
- A stale worker may not publish or terminalize after a newer attempt/lease takes ownership. D's final gate validates the active attempt/lease and Storage must serialize that validation with visibility.

### 4. Typed state transitions

`RECEIVED -> DURABLE_INGESTION -> ACCEPTED -> D_REGISTRATION_PENDING -> REGISTERED -> QUEUED -> LEASED -> RUNNING -> CANDIDATE_PRIVATE -> STAGED_PRIVATE -> DEPENDENCY_REGISTRATION_PENDING -> DEPENDENCY_REGISTERED -> PUBLISH_PENDING -> PUBLISHED -> TERMINAL`

Alternative transitions:

- Any ambiguous D operation result: `*_PENDING -> UNKNOWN_RECONCILIATION`; do not advance, dispatch or expose until same operation identity resolves.
- Retry/worker recovery: `RUNNING/STAGED/UNKNOWN -> RETRY_QUEUED`; same WorkItemId, new AttemptId/LeaseId, fresh authorization/fence.
- DLQ: `RETRY_QUEUED -> DLQ_PARKED`; still registered and barrier-open.
- Recompile: new DerivationRunId under same WorkItemId; old run/output evidence remains immutable and linked.
- Fence/permission denial: `*_PRIVATE -> SUPPRESSED_QUARANTINED`; publication disabled; terminal only after durable no-future-publication proof and D acceptance.
- Any partial dependency registration or ambiguous publication: remain private and unresolved.

### 5. E/D evidence separation

E's local states (queued, leased, running, candidate, staged, retry, DLQ) are execution telemetry. D's RegistrationReceipt, DependencyRegistrationReceipt, PublicationReceipt and ProducerWorkTerminalReceipt are authoritative ledger evidence. A local row, queue ACK, object-store presence, lease heartbeat or worker success log cannot substitute for a D receipt.

The D producer-registration sequence/high-water, D ForgetFenceGeneration, D CanonicalCommitCursor and I PermissionEpoch are distinct typed namespaces. E stores each in its own typed field and delegates currentness/coverage evaluation to the issuing authority.

---

## Phase 3.6 Addendum — OPEN-RECOMPILE-01 Closure: Recompile Identity and Child Work Registration

### Decision

OPEN-RECOMPILE-01 is CLOSED as **NO**: recompile does not require an independent child ProducerWorkItemId.

The original root ProducerWorkItemId remains the sole logical work and barrier identity throughout recompile. Each recompile creates a new DerivationRunId linked to the original accepted source, receipt and compile intent. It does not create a new producer_work row, a new producer admission, or a new acceptance record.

The implemented public API is:

`MemoryCompiler::recompile(RecompileRequest) -> Result<RecompileOutcome, CompilerError>`

`RecompileRequest` carries the original `AcceptedEvent`, staging data, lease, current fence generation, root work item and derivation run ID. The original AcceptedEvent and its receipt_id are reused. The root ProducerWorkItemId is reused.

`RecompileOutcome` contains `published`, `lineage` and `child_work_item: Option<ProducerWorkItemId>`. The `child_work_item` field is always `None`.

The recorded `admission::RecompileLineage` contains:

- `root_work_item`
- `original_compile_intent_id`, equal to the root `ProducerRegistrationRequest.operation_id`
- `original_source_refs`
- `original_scope_refs`
- `derivation_run_id`
- `artifact_ref`
- `artifact_version`
- `recorded_at`
- `linkage_digest`

The `recompile_lineage` table uses `(root_work_item, derivation_run_id)` as its primary key. Repeating the same key is idempotent.

### Rationale

1. **Barrier identity is unique and stable.** The root ProducerWorkItemId identifies the complete logical source-to-derived obligation. Retry, replay, recovery and recompile do not create another barrier identity. A new DerivationRunId distinguishes execution lineage without splitting the obligation being tracked by the barrier.

2. **Recompile does not create new admission.** The original producer admission and its AcceptedEvent remain authoritative for the logical work. Creating a child producer_work row or another acceptance record would introduce an unnecessary second admission path for an operation that is a continuation of the original obligation.

3. **A new WorkItemId cannot bypass a Forget Fence.** Fence applicability follows the root work identity and original source lineage. Allowing recompile to obtain an independent WorkItemId could incorrectly make previously admitted work appear to be unrelated new work. Recompile therefore retains the root identity and revalidates the local fence generation.

4. **Derivation identity and barrier identity serve different purposes.** DerivationRunId distinguishes immutable execution outputs. ProducerWorkItemId identifies the logical obligation whose completion and suppression are accounted for by the barrier. They must not be substituted for one another.

5. **Lineage is durable and independently idempotent.** The composite key `(root_work_item, derivation_run_id)` records the relationship between the original admission and each derived artifact without mutating previous run evidence or registering another producer work item.

6. **A future D-required child representation does not change the barrier identity.** If D explicitly requires a child representation in a later contract, that representation must retain the root ProducerWorkItemId as its barrier identity. A distinct child identifier must not replace or bypass the root barrier membership.

### Invariants

- **I1 — Root identity preservation:** Every recompile retains the original root ProducerWorkItemId. It is the sole barrier identity for the logical work obligation.
- **I2 — Acceptance preservation:** Recompile reuses the original AcceptedEvent and receipt_id. It does not create another AcceptedReceipt or acceptance record.
- **I3 — Admission preservation:** Recompile does not insert another producer_work row or perform independent child producer admission. `child_work_item` is always `None`.
- **I4 — Immutable run evidence:** Every recompile uses a new DerivationRunId and immutable artifact/version identity. Artifacts and evidence from earlier runs remain unchanged.
- **I5 — Complete lineage:** Each successful recompile records the root work item, original compile intent, original source and scope references, run identity and output artifact/version in RecompileLineage.
- **I6 — Idempotent lineage:** The primary key `(root_work_item, derivation_run_id)` makes repeated recording of the same run idempotent. The linkage digest binds the recorded lineage.
- **I7 — Fence and authority boundary:** Recompile checks the local fence generation against `current_generation`. This local fence gate is an E-side reference gate only. It does not claim to implement or replace external D ForgetFence authority or I authorization authority.

### Failure modes

- **F1 — MissingProducerAdmission:** The root producer admission receipt is missing or its disposition is not Accepted.
- **F2 — RecompileReceiptMismatch:** The receipt_id on the supplied AcceptedEvent does not match the root producer admission receipt.
- **F3 — RecompileSourceMismatch:** The supplied event is not included in the root admission's source_refs.
- **F4 — RecompileScopeMismatch:** The dependency scope set does not equal the root admission's scope set.
- **F5 — IncompleteDependencyClosure:** A dependency for the new artifact is missing, belongs to another work item, or has a DerivationRunId inconsistent with the recompile run.
- **F6 — StaleAuthorizationOrFence:** The local fence generation does not equal `current_generation`. The error reports `expected` and `actual`.
- **F7 — Idempotency and immutability:** Repeated lineage recording for the same `(root_work_item, derivation_run_id)` resolves to the same logical lineage record. Existing artifacts and evidence from previous runs are not overwritten or mutated.

### Consequences for E

E uses `MemoryCompiler::recompile` as a continuation of the root work obligation. The implementation reuses the original AcceptedEvent, receipt identity, root ProducerWorkItemId and producer admission.

E creates a new DerivationRunId and immutable output artifact/version identities for each new run. It records RecompileLineage using the composite root-work/run key. It does not create another producer_work row, a child admission, or a new acceptance record.

E validates source membership, scope equality, dependency closure and the local fence generation before accepting the recompile operation. A failed validation returns the corresponding CompilerError and does not authorize bypassing the root barrier.

The local fence generation is not an external authority token. External D barrier state, ForgetFence installation and I authorization decisions remain subject to their respective authoritative contracts.

The existing `compile()` signature and behavior remain unchanged. The recompile implementation is covered by the `memory-compiler` crate test suite; the recorded verification result is 159 passed and 0 failed.

### Consequences for D

D's barrier accounting continues to use the root ProducerWorkItemId as the unique identity of the logical work obligation. A new DerivationRunId does not create a second producer admission or remove the root obligation from barrier accounting.

D must account for all outputs and attempts associated with the root work item before accepting terminal completion. Recompile does not independently close, replace or reset the root barrier membership.

No new D registration operation, child ProducerWorkItemId, ProducerRegistrationReceipt or AcceptedReceipt is implied by this E implementation.

If a future D contract explicitly requires a child representation, the child must remain linked to the root ProducerWorkItemId, and the root identity must remain the barrier identity. Such a future requirement must be explicitly specified by D; it must not be inferred from the existence of a new DerivationRunId.

### Superseded wording

The following earlier statements are superseded:

- "Whether a distinct child ProducerWorkItemId is required remains OPEN-RECOMPILE-01."
- "Exact recompile child identity" as an unresolved item in the OPEN register.
- "Explicit linked child/re-admission identity for recompile and barrier accounting" as an unresolved D/E decision.
- "Exact linked child/re-admission identity rule for recompile and whether a distinct ProducerWorkItemId is required" as an unresolved issue.
- "OPEN-RECOMPILE-01 governs child WorkItem re-admission."

The replacement rule is definitive: recompile reuses the root ProducerWorkItemId and original admission; it creates a new DerivationRunId and immutable output lineage; it creates no independent child ProducerWorkItemId, producer_work row or acceptance record. OPEN-RECOMPILE-01 is CLOSED as NO.
