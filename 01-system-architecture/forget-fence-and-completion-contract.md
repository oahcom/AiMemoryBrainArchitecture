---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  steward: "Storage & Persistence Owner (USER-PRINCIPAL-DELEGATED)"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "0cc9cdfb3a2c30f51f123cad62290c13f921db7c2d9ad28e9150168f7dcf7a26"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Delegated direction decision, 2026-11-26"
        - "Work Item AID-2026-089"
        - "Issues #1125 and #1211"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Design-stage architecture contract and Storage & Persistence Owner assignment approved 2026-12-02; CR-P1-01 and implementation verification remain OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Canonical"
    canonical_scope: "D canonical ForgetFence authority and Storage projection boundary"
    canonical_scope_id: "memory-brain/forget-fence-authority"
    canonical_scope_keywords:
      - "forget-fence"
      - "canonical-suppression"
      - "storage-projection"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    en: "docs/en/01-system-architecture/forget-fence-and-completion-contract.md"
    zh-CN: "docs/zh-CN/01-system-architecture/forget-fence-and-completion-contract.md"
---
# Canonical Forget Fence and Completion Contract

- Document ID: D-FORGET-CONTRACT-001
- Version: 1.0
- Source branch: main
- Source revision: canonical root restored by AID-2026-089; exact Blob is recorded on the Draft PR Head.
- Historical source branch head: 6b654d5cffaeb71b01f2b0750daa0abc14eb64b3 (provenance only)
- Canonical source: this file (`01-system-architecture/forget-fence-and-completion-contract.md`); EN/ZH-CN counterparts are mirrors under `docs/`.
- Chinese counterpart: [Canonical Forget Fence 与完成契约](../docs/zh-CN/01-system-architecture/forget-fence-and-completion-contract.md)
- Owner: Session D — Memory Brain Principal Architect
- Status: D canonical-domain semantics DECIDED; cross-module execution and global completion policy OPEN / I-owned
- Related: D-REV-P1-001, D-REV-P1-003, INT-P0-02, INT-P0-03, INT-P1-03, INT-P1-06

## 1. Purpose and authority

This contract defines the canonical authority boundary for Forget: durable operation identity, monotonic suppression fence, dependency inventory, producer admission/registration, barrier semantics, target acknowledgements and canonical-domain proof. It is a domain contract, not a wire/API schema.

- **D owns:** canonical ForgetOperation ID/state; affected canonical target refs; durable ForgetFenceCursor/generation; dependency inventory authority; producer registration/barrier ledger; canonical target progress; canonical-domain suppression proof; lifecycle transition to Forgotten once I supplies the governing criterion.
- **I owns:** principal/authorization and revocation policy, permission epochs, retention, backup/external-copy rules, residual-exception approval, global completion policy and physical-erasure requirements. D cannot authorize itself or declare global/physical completion.
- **E owns:** compiler work queues/leases/retries/DLQ/replay and derivative publication enforcement.
- **F owns:** retrieval in-flight cancellation/finalization, candidate suppression, caches/Working Sets, index rebuild and per-index watermarks.
- **G owns:** Context snapshots/deltas/ChangeSets/delivery intents and Context reconciliation.
- **H owns:** BMCP wire, Adapter local state, offline reconnect and trustworthy application/clear acknowledgement.

D's references to module actions are mandatory boundary requirements, not an attempt to define their internal state machines, wire fields or implementation.

## 2. Vocabulary: three different outcomes

1. **Logical suppression:** covered canonical targets become unavailable to ordinary reads, candidate generation, reference resolution and new publication. It is enforced by the durable fence and is immediate at the canonical authority boundary. Suppression is not deletion.
2. **Asynchronous cleanup:** each derivative owner invalidates/removes/rebuilds/quarantines its own materializations and records a target-specific acknowledgement. Cleanup may be retried and may remain partial.
3. **Physical erasure:** irreversible removal from storage, backups, external recipients or provider-controlled systems under I's policy and evidence rules. D does not perform or prove it.

D's CanonicalSuppressionComplete means only that the D-defined closed-world producer barrier has drained and all required canonical-domain targets are suppressed or carry an explicit I-approved residual exception. It does not mean every module has physically deleted bytes, and it is not global Forget completion.

## 3. Durable identity and fence

Every accepted Forget request receives one opaque, durable ForgetOperationId. Client retries use a scoped idempotency key plus normalized request digest: same key/same digest returns the same operation; same key/different digest is an idempotency conflict. The operation records exact target TypedObjectRefs, target-set digest, ScopeRefs, requester ActorRef, I authorization-decision reference/policy version, reason, timestamps, dependency inventory ID, producer barrier metadata, per-target status and proof references. It stores no forgotten plaintext.

Fence installation is a canonical transaction. D allocates a strictly increasing fence_generation from the canonical Forget authority and persists:
- ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest), where `fence_scope_key` is the canonical scope partition key binding the cursor's monotonic `fence_generation` sequence and target range;
- exact covered target identities and version families, including canonical descendants discovered later;
- effective suppression timestamp and canonical commit cursor of fence installation;
- idempotency receipt and recoverable outbox intent.

Generation never decreases or reuses and survives restart/restore. Overlapping Forget operations create later generations; the effective fence for a target is the greatest applicable generation. A fence applies to target identity/version family and registered descendants, not merely the exact payload revision observed at request time. A new Memory ID is not a way to re-import the same forgotten source or derivative lineage.

Every read/write/publication boundary evaluates the latest applicable fence against target and source lineage. A stale cached fence is insufficient: if the latest fence cannot be established, fail closed for affected targets. A worker's admission generation is evidence of what it observed, not permanent authorization to publish.

## 4. Dependency inventory and producer registration

### 4.1 Closed-world producer registry

D maintains the canonical producer-class/registration ledger for all components permitted to create, transform, replay or publish derivatives of canonical targets. Each module owner registers producer classes and work-admission boundary before that class can process data. Each individual work item registers durably before execution with:
- stable producer/work ID and producer class;
- source canonical refs and exact revisions/lineage;
- target ScopeRefs and operation/correlation IDs;
- admission CanonicalCommitCursor and observed ForgetFenceCursor/generation;
- lease/attempt identity and registration status.

Producer classes required by current architecture include E compilation/replay, F retrieval/materialization/index rebuild, G Context reconciliation/snapshot/delta/delivery, and H Adapter delivery/reconnect. This inventories producer boundaries; it does not claim D implements their workers.

No producer may start work, acquire a lease, enqueue retry/DLQ replay or publish a derivative before registration is durable. Queue insertion alone is not sufficient. Registration is idempotent. A ledger gap or unknown producer class prevents barrier closure.

### 4.2 Fence snapshot and barrier

Fence installation atomically captures current producer-registration high-water mark, producer_registration_barrier, together with target inventory snapshot/watermark. It includes every work item durably admitted before the fence transaction. Every such item must reach durable terminal disposition before canonical suppression proof:
- committed/published before fence, with all resulting derivatives already registered and included in dependency inventory;
- cancelled/expired without publication;
- suppressed/quarantined by the fence;
- failed and durably parked with publication disabled pending explicit recovery.

Lease timeout is not acknowledgement. Expired leases require owner recovery/reconciliation; work remains unresolved until terminal evidence is recorded. A producer cannot remove itself from the barrier by deleting a queue message or dropping a lease.

After fence installation, new work registration referencing a fenced target or lineage is rejected, quarantined, or admitted only as suppression/cleanup work. A new task cannot publish a derivative of forgotten source merely because it carries the current generation. Its lineage is re-evaluated against active and terminal fences. Producer classes must not have an unregistered side channel; if registry completeness cannot be established, the barrier remains open.

### 4.3 Register-before-visible rule

Every derivative must be registered with D's dependency inventory before becoming visible to any consumer. Derivative record and dependency edge commit atomically, or an equivalent durable prepare/commit protocol ensures failure leaves derivative invisible. The final publish/commit gate rechecks latest applicable fence after expensive processing and immediately before visibility. If a fence advanced or covers any ancestor, output is suppressed/quarantined and cannot enter canonical reads, indexes, caches, Context, delivery or inference input.

This closes the “scan completed, late output appears” race: pre-fence producer work is represented in the barrier; output cannot become visible without final fence check and prior dependency registration. Post-fence work cannot bypass active fence. A post-fence discovery of an unregistered derivative is a barrier-integrity violation: immediately suppress it, reopen/invalidate prior proof, record producer-class defect and notify I/A; never silently count it as covered.

## 5. Target acknowledgement and completion proof

Each target acknowledgement is keyed by (forget_operation_id, target_ref, target_owner, target_attempt) and records:
- state: discovered | suppression_requested | suppression_confirmed | cleanup_confirmed | failed | unknown | excepted;
- target owner's stable acknowledgement ID and contract/capability version;
- observed ForgetFenceCursor/generation and exact target/ref digest;
- timestamp, retry/attempt, correlation/causation IDs and structured error;
- whether it covers active reads, queued work, in-flight work, caches, indexes, snapshots/deltas, delivery or local Adapter managed region.

Acknowledgement semantics are not interchangeable. suppression_confirmed proves the owner will not expose or newly publish the target under its stated boundary. cleanup_confirmed proves that owner's declared cleanup action completed. Neither proves physical erasure outside that owner's controlled domain. Unknown and timeout are not success. Acknowledgements are monotonic for a given attempt; retries cannot downgrade confirmed suppression, but a later-discovered derivative creates a new target entry and invalidates prior closed-world proof until reconciled.

D's canonical-domain proof MUST bind:
1. ForgetOperationId, normalized request digest, target-set digest and final fence generation;
2. fence installation CanonicalCommitCursor and exact affected canonical refs;
3. producer registry version and producer-registration barrier high-water mark;
4. evidence every registered pre-fence work item is terminal and every derivative was registered before visibility;
5. dependency inventory snapshot and final reconciliation watermark/cursor;
6. per-target suppression acknowledgements or exact I-approved residual-exception references;
7. no unresolved producer registry gap, lease, retry, DLQ/replay item, publication gap or unknown required target;
8. canonical lifecycle event/ref if and when Memory transitions to Forgotten;
9. proof schema version, creation time and audit correlation.

Proof is immutable and non-reconstructive: identifiers, digests, statuses and references, not forgotten content. It proves only D's canonical-domain suppression boundary and enumerated registered target acknowledgements.

I's policy decides whether cleanup acknowledgements, offline Adapter acknowledgement, backups, external recipients or physical erasure are required for global completion. An exception is valid only with a durable I-approved reference containing target, scope, rationale, expiry/review condition and residual risk. D never invents or approves an exception.

### 5.1 Offline Adapter Liveness Escape and Reconnect Fence-Out

When an enrolled delivery adapter remains offline or unreachable beyond the policy timeout window during an active forget operation, D MUST NOT drop the target, fabricate `suppression_confirmed` or `cleanup_confirmed`, or self-approve an exception. Instead, liveness escape and reconnect closure follow a strict H/I/D responsibility split:

1. **D escalation**: D retains the adapter's current non-terminal status (`discovered`, `suppression_requested`, `suppression_confirmed`, `failed`, or `unknown`) and escalates the stalled target to I.
2. **Strict monotonic `PermissionEpoch` advance (I authority)**: I revokes the offline adapter's active credentials and leases and advances `PermissionEpoch` strictly monotonically such that `revocation_permission_epoch > prior_i_permission_epoch`, ensuring every prior credential and offline cache strictly satisfies `epoch < revocation_permission_epoch`. These numeric comparisons are valid only when both epochs are issued by the same `issuer`, belong to the same `policy domain`, and bind the same authorization scope; comparing epoch numbers across issuers, policy domains, or authorization scopes is forbidden. Revocation completion MUST be established by the authoritative revocation event sequence and its contiguous applied high-water mark for that exact issuer/domain/scope binding; numeric epoch comparison alone is never completion evidence. Any identity mismatch, missing/incomplete event, sequence gap, or insufficient/non-contiguous high-water mark MUST fail closed and MUST NOT permit delivery to resume. (`PermissionEpoch` and `ForgetFenceGeneration` remain distinct type namespaces per §10.)
3. **Residual exception record (I authority, schema-agnostic)**: I issues an approved residual exception record referencing the revoked credential/lease set. Concrete wire-protocol field names are defined by downstream interface contracts; this domain contract mandates the following semantic elements:
   - target adapter identifier,
   - revoked credential/lease set,
   - post-revocation `PermissionEpoch`,
   - forget operation identifier and `ForgetFenceGeneration`, and
   - residual risk statement together with review and reconnection conditions.
4. **D closed-world deadlock-escape transition**: Upon validating I's approved residual exception reference, D permits a monotonic transition from any non-terminal incomplete state (`discovered`, `suppression_requested`, `suppression_confirmed`, `failed`, or `unknown`) to `excepted`. Under the same `fence_generation`, subsequent failed retries MUST NOT regress `excepted` back to `discovered`, `suppression_requested`, `suppression_confirmed`, `failed`, or `unknown`, nor clear the residual exception reference.
5. **Reconnect fence-out and TOCTOU closure (H/I/D split)**:
   - **H ingress enforcement**: H's BMCP ingress boundary rejects stale credentials, stale `PermissionEpoch` requests (`epoch < revocation_permission_epoch`), and late `Applied` ACKs. Late `Applied` ACKs are archived strictly as historical evidence and MUST NOT restore target state or roll back the fence.
   - **Post-reauthentication isolation**: Even after the device re-authenticates with fresh I credentials, H maintains ingress isolation and blocks the adapter from reusing stale local managed-zone caches, Snapshots, or Deltas over normal sync or context channels.
   - **Reconciliation and authoritative verification**: The device MUST fetch the latest D `ForgetFenceCursor`, purge its stale local managed zone, and submit a Reconciliation Attestation bound to the complete authoritative `ForgetFenceCursor`, including the exact `fence_scope_key` and target-set digest. `fence_generation` comparison is valid only within the identical `fence_scope_key` and target range; comparing generations across scopes MUST NOT be used as reconciliation-completion evidence. **I and D authoritatively verify** the complete cursor identity and that the attested generation does not lag behind the current authoritative cursor within that same scope. Any scope/target mismatch, missing cursor field, or unverifiable binding MUST fail closed; if a newer in-scope fence generation advanced in the interim, H keeps the adapter isolated and requires re-reconciliation, closing the TOCTOU race.
   - **Isolation lift and audit**: Only after authoritative I/D verification succeeds does H lift ingress isolation and append a reconnect-closure audit record to both D and I.

### 5.2 Multi-Store Cleanup Barrier and RESTORE_FENCED Cross-Store Replay Boundary

#### Closed-World Multi-Store Cleanup Barrier

D's multi-store cleanup barrier uses exactly the five logical domains defined by `10-storage-consistency` §1.2: **D1** = `primary_canonical`, including internal sub-surface **D1.b** `context_version_store`; **D2** = `fts5` (full-text projection); **D3** = `vector_index` (vector projection); **D4** = `event_store` (event/audit store); and **D5** = `external_carrier`, including every delivery adapter enrolled for the operation. D1.b is an internal sub-surface of D1, NOT an independent `DomainId`; it creates no separate domain receipt and introduces no independent lock rank.

Each Forget/Restore operation MUST freeze its exact participant set at operation admission. That set MUST include the required D1–D5 participants and all enrolled delivery adapters assigned to D5 for that operation; it MUST NOT be reduced or silently changed during retries or recovery. Every required participant MUST provide valid, identity- and operation-bound completion evidence. If any required participant or evidence is missing, invalid, unresolved, or outside the frozen participant set, the overall operation MUST NOT be reported complete (fail-closed).

- Completing cleanup in the primary canonical store alone MUST NOT declare the multi-store cleanup barrier complete.
- D's multi-store cleanup barrier is satisfied for a given `fence_generation` only when every enrolled required storage domain has persistently recorded either:
  - `cleanup_confirmed`—attested by the owning storage domain under `10-storage-consistency` that all required domain cleanup obligations for the forgotten target are satisfied and no forgotten data remains visible or retained across its canonical state or derived projections; or
  - a valid I-approved `excepted` reference (including §5.1 offline adapter liveness escape, without restricting I's policy authority to approve exceptions for other scenarios).
- Global Forget Completion and exception applicability remain finally adjudicated by I's policy.
- Reports submitted by unenrolled storage domains MUST be rejected.
- Under the same `fence_generation`, `cleanup_confirmed` and `excepted` MUST NOT regress on retry.

`fence_generation` comparisons and cleanup evidence are scoped to the exact `fence_scope_key` and target-set digest bound to the operation; a generation from another scope MUST NOT satisfy this barrier.

#### `RESTORE_FENCED` Five-Phase Cross-Store Recovery Boundary

Cross-store backup restoration and disaster recovery follow a four-party architectural boundary: **Storage and the recovery runtime** execute storage-layer recovery, reconciliation, and domain cleanup under `10-storage-consistency` and submit domain-level attestations; **H** enforces fail-closed ingress isolation; **D** supplies authoritative forget-fence and cursor assertions; and **I** supplies authoritative `PermissionEpoch` and anti-rollback anchor verification. Uncoordinated single-store replacement or partial-domain activation without full cross-domain reconciliation is forbidden.

Recovery progresses strictly through five ordered phases:

1. **`RestoreFenced`**: Before any target domain is mutated or activated, recovery enters a durable fenced isolation state under `10-storage-consistency`, and H fails closed all normal business reads, writes, and publications so no premature or split-brain activation can occur across crashes.
2. **`ParticipantsReconciled`**: Require all enrolled required storage-domain participants to be present and fail closed if any required participant has an unresolved cross-domain recovery outcome under `10-storage-consistency`.
3. **`ForgetReplayed`**: Before activation, idempotently replay all authoritative `Memory` and `Version` forget fences across the primary canonical store, derived full-text and vector search projections, and all enrolled required storage participants, satisfying domain-level cleanup obligations defined in `10-storage-consistency`.
4. **`AuthorityVerified`**: Re-verify the authenticated anti-rollback anchor binding (anchor identifier, authoritative D fence generation and canonical commit cursor, and authoritative I `PermissionEpoch`) and verify that no forgotten residual entries remain across any enrolled domain. **Failure transition**: If authoritative verification fails (for example, D or I advanced a newer fence generation or `PermissionEpoch` during recovery, or residual forgotten entries are detected), recovery MUST fail closed, remain fenced, and loop back to `ForgetReplayed` (blocking activation until re-reconciliation succeeds).
5. **`Active`**: Lift ingress isolation and resume normal service only after Phases 1–4 have all succeeded and persisted under `10-storage-consistency`.

**Crash-resume invariant**: Crash recovery from any non-`Active` phase MUST be idempotent and MUST re-verify that all enrolled required storage-domain participants are present before advancing, preventing an empty or partial participant set from bypassing reconciliation and forget replay.

**Explicit storage recovery mapping**: The five domain phases above are the architectural lifecycle; their storage-level completion gates map to `10-storage-consistency` as follows: Phase 4 records the durable `COMMIT` decision and its Witness seal; Phase 5 persists and reads back durable `READY` only after all activation receipts and final Witness verification; participant gate releases occur while the global admission barrier remains `DENY`; and visibility is enabled only by the final barrier CAS after all five release receipts are durably read back. A missing receipt, seal, `READY` record, or failed/stale CAS keeps the operation fenced.

**Layering boundary**: Storage-engine and recovery execution mechanisms—including backup/restore procedures, durable recovery/boot state persistence, cross-store transaction reconciliation mechanics, physical cleanup and space reclamation, physical verification attestations, and cross-store witness schemas—belong exclusively to the storage consistency specification (`10-storage-consistency`). This contract defines only D's implementation-independent domain and recovery invariants.

## 6. Required race matrix and boundary requirements

| Race / subsystem | D canonical requirement | Owning module execution obligation | Failure outcome |
|---|---|---|---|
| E queued compiler work | Queue admission/work registration precede execution; fence inventory includes queued work | E checks fence before dequeue/lease and before canonical proposal/commit | Cancel/quarantine; barrier remains open until terminal |
| E leased/in-flight work | Lease/work ID is in pre-fence barrier; final publish gate rechecks fence | E checks after extraction/consolidation and immediately before derived registration/commit | Suppress output; register discovered target as blocked; no canonical visibility |
| E retry, scheduler, DLQ and replay | Every retry/replay is a registered work item linked to original source lineage | E carries original source refs/fence context; reauthorizes and checks fence on every retry/replay | Reject/quarantine stale replay; retry cannot renew publication rights |
| F in-flight retrieval | Request/source refs and active execution are covered by producer registration | F rechecks fence before final candidate/result emission, not only at query start | Drop affected candidates; response marked incomplete/blocked |
| F cache / Working Set | Cache/materialization target is in dependency inventory | F checks fence on cache read/write; key/invalidation includes fence generation and scope/policy context | Cache miss/deny; stale entries cannot be returned |
| F index rebuild | Rebuild job/output generation registered; IndexWatermark is not Forget proof | F checks fence before segment publish/swap and candidate generation; rebuilds from canonical snapshot plus replay | Do not publish stale segment; quarantine/rebuild; watermark cannot cross unresolved commit gap |
| G Context snapshot/delta/ChangeSet | Context refs and pending changes are discoverable targets | G tombstones affected refs, invalidates snapshots/deltas and commits a new safe ContextVersion | Old immutable snapshot is audit-only; never served as current |
| G Prepared/Delivered work | Pending deliveries registered and bound to exact ContextVersion | G cancels/supersedes when possible and checks tombstone/fence immediately before delivery | Delivery remains pending/unknown/superseded; no late Applied promotion |
| H Adapter online delivery | Adapter/session is registered derivative target; D does not define wire fields | H consumes fence/revocation and returns its owned acknowledgement | Suppress managed region; missing ACK remains unknown |
| H Adapter offline reconnect | Offline Adapter remains outstanding target; offline is not implicit success | H authenticates/reconciles latest fence, discards stale snapshots/deltas, applies safe state and attests before reuse | No cached Context reuse; unknown/blocked until H criterion met |
| Offline adapter retry / late `Applied` ACK vs. I-approved `excepted` transition and epoch-scope / revocation-watermark binding (BMCP / I / D) | Validate I's approved residual exception reference before monotonically transitioning `discovered`, `suppression_requested`, `suppression_confirmed`, `failed`, or `unknown` to `excepted`; never regress `excepted` or clear the exception reference on retries under the same `fence_generation`. | I revokes the active credential/lease set with `revocation_permission_epoch > prior_i_permission_epoch` strictly within the identical `(issuer, policy domain, authorization scope)` binding, establishes completion via the authoritative revocation event sequence and its contiguous applied high-water mark (never numeric comparison alone), and issues the schema-agnostic exception record; H rejects `epoch < revocation_permission_epoch` requests and archives late `Applied` ACKs strictly as historical evidence without restoring state or rolling back the fence. | Missing or invalid I exception blocks `excepted`; cross-issuer/domain/scope epoch comparisons, missing/incomplete revocation events, sequence gaps, or non-contiguous/insufficient high-water marks fail closed and block delivery resumption; stale-epoch requests fail closed at H; late `Applied` ACKs are archived without mutating target state or rolling back the fence. |
| Reconnect Reconciliation Attestation vs. concurrent `ForgetFenceCursor` advance or cursor scope/digest mismatch (H / I / D) | Expose the complete authoritative `ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)` and co-verify with I that the attested cursor matches the exact `fence_scope_key` and `target_set_digest` and that its `fence_generation` does not lag behind the current in-scope authoritative cursor; forbid cross-scope generation comparison; record reconnect-closure audit upon verified completion. | H maintains ingress isolation after fresh-credential re-authentication (blocking stale local managed-zone caches, Snapshots, and Deltas), requires local purge plus a Reconciliation Attestation bound to the complete authoritative `ForgetFenceCursor`, and lifts isolation and appends D/I audit records only after I/D authoritative verification passes. | Lagging in-scope generation, `fence_scope_key` or `target_set_digest` mismatch, cross-scope generation comparison, missing cursor field, or unverifiable binding fails closed, keeps H ingress isolation active, and forces re-reconciliation against the current authoritative `ForgetFenceCursor`. |
| Primary store `cleanup_confirmed` vs. lagging projections, unenrolled domain report, or cross-scope cleanup barrier (Storage / D / I) | Freeze the exact D1–D5 and enrolled D5 adapter participant set at admission without reduction on retry/recovery; never declare the multi-store cleanup barrier complete from primary-store `cleanup_confirmed` alone; require every enrolled required storage domain to persist `cleanup_confirmed` or a valid I-approved `excepted` reference bound to the exact `fence_scope_key`, `target_set_digest`, and `fence_generation`; reject unenrolled domains and cross-scope generations; forbid regression on retry. | Each enrolled storage domain fulfills its domain cleanup and attestation obligations under `10-storage-consistency` before reporting identity- and operation-bound `cleanup_confirmed`; I adjudicates Global Forget Completion and exception applicability. | Multi-store cleanup barrier remains unsatisfied until all frozen enrolled required domains persist valid in-scope `cleanup_confirmed` or `excepted`; unenrolled domain reports, reduced participant sets, and cross-scope or mismatched-digest `fence_generation` attestations are rejected (fail-closed); Global Forget Completion remains blocked under I policy. |
| `RESTORE_FENCED` activation vs. mid-recovery crash, missing participants, D/I authority advance, or storage commit/seal/READY/release-receipt/CAS failure (Storage / H / D / I) | Supply authoritative `Memory`/`Version` forget fences and canonical commit cursor assertions for `ForgetReplayed` and `AuthorityVerified`; require full enrolled required storage-domain participant presence on every non-`Active` crash-resume and forbid uncoordinated single-store or partial-domain activation. | Storage/recovery runtime enforces durable `RestoreFenced` isolation, participant reconciliation in `ParticipantsReconciled`, idempotent fence replay in `ForgetReplayed`, Phase 4 durable `COMMIT` decision and Witness seal, Phase 5 durable `READY` read-back only after all activation receipts and final Witness verification, participant gate releases while the global admission barrier remains `DENY`, and visibility activation only by final barrier CAS after all five release receipts are durably read back under `10-storage-consistency`; H enforces fail-closed ingress isolation across Phases 1–4. | Unresolved participant outcomes or missing enrolled participants fail closed in `ParticipantsReconciled`; failed `AuthorityVerified` (newer D fence, newer I `PermissionEpoch`, or residual forgotten entries) fails closed, remains fenced, and loops back to `ForgetReplayed`; any missing/corrupt `COMMIT` decision, Witness seal, `READY` record, missing/mismatched release receipt among the five domains, or failed/stale final barrier CAS keeps the global admission barrier in `DENY` and blocks `Active`. |
| Late Applied acknowledgement | Late ACK cannot override newer fence or restore stale target | G/H reject stale target-version application for current state; preserve as historical evidence only | Record late evidence; no resurrection/head rollback |
| Backup / external copy | Inventory/ack requirement is I-defined; D records discovered targets/references | I/designated owners enforce retention, backup and external-recipient policy | D cannot claim physical deletion; global completion remains I-owned |
| Concurrent canonical write | Fence and write gate serialize against same target lineage | D checks latest fence in canonical transaction at commit | Reject/quarantine write; no post-fence visible derivative |

## 7. Operation state and lifecycle separation

ForgetOperation state is not Memory lifecycle. D operation phases are Requested, FenceEstablished, InventoryOpen, BarrierDraining, TargetReconciliation, CanonicalSuppressionComplete, Blocked and Failed. Memory lifecycle remains Candidate, Consolidated, Active, Superseded, Archived or Forgotten. “Forgetting” is not a Memory state. Transition to Forgotten is appended only as a separate canonical lifecycle event when I's applicable policy criterion is met; the event itself is not physical-erasure evidence.

### 7.1 Authoritative Two-Layer D/I ForgetOperation Mapping and Illegal Transition Rejection

D-domain operational phases (`Requested → FenceEstablished → InventoryOpen → BarrierDraining → TargetReconciliation → CanonicalSuppressionComplete`, plus operational `Blocked` and `Failed`) and I-domain global states (`09-security-governance/forget-retention-backup-and-erasure-policy.md` §3 and §21) follow the authoritative two-layer mapping below, with explicit many-to-one projections from finer-grained I-domain states onto D-domain phases and a strict separation between D-domain local canonical suppression completion and I-domain global completion. D's sequence (`Requested → FenceEstablished → InventoryOpen`) MUST NOT be reversed, and D-domain `Blocked` MUST NOT be treated as an I-domain global terminal state.

| Order | D-Domain Operational Phase (`01` §7) | I-Domain High-Level Summary (`09` §3) | I-Domain §21 Global State Enum (`09` §21) | Cross-Layer Ordering and Disambiguation |
|---|---|---|---|---|
| 1 | `Requested` | `Requested` → `Authorized` | `Requested` | `Authorized` is an admission milestone inside §21 `Requested` exit conditions (before D fence installation), not a separate §21 enum state. |
| 2 | `FenceEstablished` | `SuppressionCommitted` (with I-plane `InventorySealed` concurrent) | `InventorySealed` → `SuppressionEstablished` (non-enum `09` §3.1 wait sub-status: `SuppressionPending`) | Follows D-domain fence-first order (`Requested → FenceEstablished → InventoryOpen` MUST NOT be reversed). On the I-plane (`09` §21), I signs its global target-domain seal (`InventorySealed`) first (never entering `SuppressionPending` before `InventorySealed` is signed), then holds intermediate state `SuppressionPending` (`09` §3.1) until D's `FenceEstablished` is committed and all mandatory read/derive/delivery boundaries confirm fence visibility, at which point I enters `SuppressionEstablished`. |
| 3 | `InventoryOpen` | `InventorySealed` (I global domain seal; distinct from D post-fence dependency inventory) | `InventorySealed` → `SuppressionEstablished` (non-enum `09` §3.1 wait sub-status `SuppressionPending` while fence confirmations remain pending) | D opens its post-fence canonical dependency inventory (`InventoryOpen`) strictly after `FenceEstablished` to enumerate canonical descendants and pre-fence producer work under the fence. `InventoryOpen` is distinct from I's global target-domain seal (`InventorySealed`, which precedes `SuppressionEstablished` in `09` §21); neither plane's local order is reversed, and `BarrierDraining` / `BarrierPending` cannot begin until both D `InventoryOpen` and I `SuppressionEstablished` hold. |
| 4 | `BarrierDraining` | `CleanupInProgress` | `BarrierPending` | Drains in-flight reads/writes and pre-fence derived work (leases, retries, DLQ). |
| 5 | `TargetReconciliation` | `CleanupInProgress` | `TargetCleanupPending`, `ExternalCopyPending`, `BackupPending` | Many-to-one I-to-D mapping: D's `TargetReconciliation` spans I-domain `TargetCleanupPending` (local derived targets), `ExternalCopyPending` (external recipient copies), and `BackupPending` (backup carriers). |
| 6 | `CanonicalSuppressionComplete` | `CompletionEvaluated` → `Completed` / `CompletedWithPolicyException` | `CompletionEvaluated`, `Completed`, `CompletedWithPolicyException` | Many-to-one I-to-D mapping: `CanonicalSuppressionComplete` marks only D-domain local canonical suppression completion, not I-domain global completion. I-domain independently aggregates cross-domain, external-copy, and backup evidence at `CompletionEvaluated` and converges to global `Completed` or `CompletedWithPolicyException` only after passing `09` §22 hard stops. |
| 7 | `Blocked` (D operational phase) | Non-terminal D-domain blocked signal (associated with `CleanupInProgress` / `Reopened`) | Associated non-terminal suspension: `ExternalCopyPending`, `BackupPending`, `Reopened` | `Blocked` is a D-domain operational phase, not an I-domain global terminal state; exit requires resolving the blocker under `01` or explicitly escalating to `Failed`. `Reinstatement — DECIDED` continues to prohibit silent Phase 1 restoration. |
| 8 | `Failed` | `Failed` / `Cancelled` | `Failed` (including pre-admission `Rejected`) | `Cancelled` is an administrative abort/withdrawal alias in `09` §3 that converges to §21 `Failed` or pre-admission `Rejected` with non-erasable audit. |

**Intermediate State `SuppressionPending` and Cross-Layer Partial-Order Synchronization Invariant:**
- **`SuppressionPending` (`09` §3.1 non-enum intermediate sub-status; not a standalone `09` §21 enum state):** Non-terminal I-domain wait window between §21 `InventorySealed` and `SuppressionEstablished`, entered strictly after I signs and durably establishes a valid `InventorySealed`, while D's `FenceEstablished` commit or one or more mandatory read/derive/delivery boundary fence-visibility confirmations remain outstanding. Missing, invalid, unverifiable, or unsigned inventory seal evidence MUST prevent entry into `SuppressionPending` (fail-closed), and while `SuppressionPending` holds, I MUST NOT enter `SuppressionEstablished`.
- **Distinct inventory semantics:** I-domain `InventorySealed` (`09` §21) seals the global target-domain catalog before global suppression confirmation; D-domain `InventoryOpen` (`01` §7) opens canonical post-fence dependency inventory after `FenceEstablished`. They are distinct cross-layer milestones and MUST NOT be equated 1-to-1.
- **Cross-layer partial-order synchronization invariant:** D-plane strictly enforces `Requested → FenceEstablished → InventoryOpen → BarrierDraining` (`FG-MAP-NEG-01`), while I-plane strictly enforces the §21 enum sequence `Requested → InventorySealed → SuppressionEstablished → BarrierPending` (`09` §21; holding the non-enum §3.1 wait sub-status `SuppressionPending` between `InventorySealed` and `SuppressionEstablished` while fence/boundary confirmations remain pending). After authorization (`Requested` exit), D's `FenceEstablished` and I's `InventorySealed` proceed as a cross-layer partial order without reversing either plane's local sequence, joined by two mandatory synchronization barriers: (1) I enters `SuppressionPending` only after a valid `InventorySealed` is signed and durably established (rejecting missing, invalid, unverifiable, or unsigned seal evidence fail-closed) and enters `SuppressionEstablished` only after both valid `InventorySealed` and D's committed `FenceEstablished` with all mandatory boundary confirmations are accepted, and (2) `BarrierDraining` / `BarrierPending` may start only after both D `InventoryOpen` and I `SuppressionEstablished` are satisfied.

**Machine-Checkable Illegal Transition Rejection Matrix:**

| Case ID | Input State / Precondition | Prohibited Transition / Violation | Required Fail-Closed Outcome |
|---|---|---|---|
| `FG-MAP-NEG-01` | D phase `Requested` (no committed fence) | Advance directly to `InventoryOpen` or reverse `FenceEstablished` / `InventoryOpen` | Reject transition; retain `Requested` and audit fence-order violation. |
| `FG-MAP-NEG-02` | D phase `Blocked` | Map `Blocked` directly to I-domain terminal `Completed` or `CompletedWithPolicyException` | Reject completion; keep operation non-terminal (`ExternalCopyPending` / `BackupPending` / `Reopened`) until blocker resolves or escalates to `Failed`. |
| `FG-MAP-NEG-03` | `MemoryLifecycle = Active` with in-progress `ForgetOperation` | Introduce `"Forgetting"` as a `MemoryLifecycle` state or conflate D operational phase with `MemoryLifecycle` | Reject mutation; preserve strict orthogonality between `MemoryLifecycle` and `ForgetOperation`. |
| `FG-MAP-NEG-04` | `MemoryLifecycle = Forgotten` or I-domain `Completed` | Silent reinstatement by mutating status back to `Active` without append-only new revision and new provenance | Reject restoration fail-closed; enforce append-only reinstatement policy (`09` §21 `Reinstatement — DECIDED`). |

## 8. Interfaces, failure, idempotency and observability

- **Producer registration contract:** D owns domain contract; producers E/F/G/H; D dependency/barrier ledger and I completion evaluator consume it. Stable work ID, source refs/revisions, ScopeRefs and observed fence are required. Retry preserves work identity/lineage or creates a linked attempt; no untracked replay.
- **Target acknowledgement contract:** D defines domain meaning; E/F/G/H produce owner-specific evidence; I determines required target classes and exception policy. Same acknowledgement ID/digest is idempotent; conflicting evidence is rejected and audited.
- **Failure behavior:** fail closed for affected target if latest fence unavailable; unknown target/producer/lease/gap blocks barrier closure. Partial work is resumable. Timeout never becomes success.
- **Observability:** operation ID, fence generation, target-set digest, producer registration high-water, open work count, dependency inventory cursor, target state counts, late derivative count, barrier age, blocked reason and correlation/causation. Do not log forgotten payloads.

## 9. Conformance tests (design acceptance; not yet executed)

1. Forget races with canonical write: one serialization order wins; if fence wins, write is rejected; if write wins, derivative is registered and included in barrier.
2. Queued, leased, retry, DLQ and replayed compiler work cannot publish after fence; all appear in registration ledger.
3. Delayed compiler output completing extraction after fence is quarantined before registration/visibility and cannot create readable canonical asset.
4. Runtime in-flight result/cache hit is suppressed by a fence installed after query start but before response finalization.
5. Index rebuild cannot swap stale segment after fence; watermark does not imply suppression or cleanup.
6. G snapshot/delta and Prepared/Delivered Context cannot be re-applied after fence; late Applied evidence cannot reactivate it.
7. Offline Adapter reconnect reconciles latest fence before cached Context use; no acknowledgement means unknown.
8. Producer registration gap, expired unrecovered lease, unknown target or missing acknowledgement prevents barrier closure.
9. Post-fence derivative registration from forgotten ancestor is rejected/quarantined even if latest generation is presented.
10. Duplicate Forget request returns same operation; same idempotency key with different target digest conflicts.
11. Late unregistered derivative invalidates prior proof and reopens reconciliation; no silent success.
12. Proof contains no forgotten plaintext and does not claim backup/provider physical erasure.
13. **Offline adapter liveness escape, strict `PermissionEpoch` advance, and monotonic `excepted` retention**:
    - Given an enrolled adapter that remains unreachable past policy timeout, verify I revokes its active credential/lease set with `revocation_permission_epoch > prior_i_permission_epoch` and issues an exception record containing all required semantic elements (target adapter identifier, revoked credential/lease set, post-revocation `PermissionEpoch`, forget operation identifier and `ForgetFenceGeneration`, residual risk and review/reconnection conditions).
    - Verify D transitions monotonically from `discovered`, `suppression_requested`, `suppression_confirmed`, `failed`, or `unknown` to `excepted`, that subsequent failed retries under the same `fence_generation` neither regress `excepted` nor clear the exception reference, and that H rejects `epoch < revocation_permission_epoch` requests while archiving late `Applied` ACKs strictly as historical evidence.
14. **Reconnect fence-out and TOCTOU closure under advancing `ForgetFenceCursor`**:
    - Given a previously `excepted` adapter that re-authenticates with fresh I credentials, verify H maintains ingress isolation and blocks reuse of stale local managed-zone caches, Snapshots, or Deltas.
    - Advance D's `ForgetFenceCursor` before the adapter's Reconciliation Attestation is verified; verify authoritative I/D verification rejects the lagging generation, keeps the adapter isolated, and requires re-reconciliation. Verify H lifts isolation and appends reconnect-closure audit records to D and I only after an attestation not lagging behind the current authoritative `ForgetFenceCursor` passes I/D verification.
15. **Closed-world multi-store cleanup barrier and unenrolled domain rejection**:
    - Verify that `cleanup_confirmed` from the primary canonical store alone does not satisfy D's multi-store cleanup barrier while any other enrolled required storage domain (derived full-text/vector search projections, event/audit history store, context version and delivery-state store, or enrolled delivery adapters) lacks `cleanup_confirmed` or a valid I-approved `excepted` reference.
    - Verify that reports from unenrolled domains are rejected, that `cleanup_confirmed` and `excepted` never regress on retry under the same `fence_generation`, and that Global Forget Completion remains adjudicated by I's policy.
16. **`RESTORE_FENCED` five-phase recovery, `AuthorityVerified` loopback, and crash-resume participant re-verification**:
    - Verify recovery enters durable `RestoreFenced` isolation under `10-storage-consistency` before mutating or activating any target domain (with H failing closed all normal reads, writes, and publications), rejects uncoordinated single-store or partial-domain activation, fails closed on unresolved participant recovery outcomes or missing enrolled participants in `ParticipantsReconciled`, and idempotently replays all authoritative `Memory` and `Version` fences in `ForgetReplayed`.
    - Inject a concurrent D fence generation or I `PermissionEpoch` advance (or residual forgotten entry) at `AuthorityVerified`; verify recovery fails closed and loops back to `ForgetReplayed` without entering `Active`. Inject crashes in each non-`Active` phase and verify idempotent resume re-verifies full enrolled required participant presence before advancing to `Active`.
17. **Negative `PermissionEpoch` binding and revocation high-water contiguity checks**:
    - Inject `PermissionEpoch` comparisons across differing `issuer`, `policy domain`, or `authorization scope` values; verify the comparison is rejected (fail-closed) and cannot establish revocation completion or authorize delivery resumption.
    - Inject numeric-only epoch advancement without authoritative revocation event sequence evidence, as well as missing/incomplete revocation events, a sequence gap, or a non-contiguous/insufficient applied high-water mark for the bound `(issuer, policy domain, authorization scope)`; verify each case fails closed and blocks delivery resumption.
18. **Negative `ForgetFenceCursor` identity mismatch and cross-scope comparison rejection**:
    - Submit a reconnect Reconciliation Attestation with a mismatched `fence_scope_key`, a mismatched `target_set_digest`, a missing cursor field, an unverifiable binding, or an equal/higher `fence_generation` taken from a different `fence_scope_key`; verify authoritative I/D verification fails closed, H retains ingress isolation, and no reconnect-closure audit record is emitted.
19. **Negative cross-scope multi-store cleanup barrier and participant-set mutation rejection**:
    - Submit a `cleanup_confirmed` attestation carrying an equal or higher `fence_generation` from another `fence_scope_key` or bound to a different `target_set_digest`; verify D rejects it and the target scope's multi-store cleanup barrier remains unsatisfied.
    - Attempt to drop or mutate an enrolled D1–D5 participant or enrolled D5 delivery adapter from the admission-frozen participant set during retry or recovery, or submit evidence missing valid identity/operation binding; verify the barrier fails closed and does not report completion.
20. **Negative `RESTORE_FENCED` storage-gate failure retention in `DENY`**:
    - Independently inject each storage-layer gate fault during Restore: (a) missing or unpersisted Phase 4 `COMMIT` decision, (b) missing or invalid Witness seal, (c) missing or unverified durable `READY` read-back in Phase 5, (d) absence or operation-binding mismatch of any of the five domain gate release receipts, and (e) failed or stale final global admission barrier CAS. Verify that in every fault case the global admission barrier remains `DENY`, visibility is not enabled, and recovery stays fenced (fail-closed).

**Acceptance status:** semantics specified; implementation conformance, I policy approval and E/F/G/H enforcement evidence remain OPEN. This document does not close INT-P0-03 globally.

## 10. Phase 3.5 operation-level atomicity contract

[forget-fence-operation-and-publication-gate.md](../03-memory-brain/forget-fence-operation-and-publication-gate.md) is normative for D semantics of CR-P1-01 / D-REV-P1-003. It refines, and does not weaken, §§3–9 above.

Normative operations: RegisterProducerClass, RegisterProducerWork, InstallForgetFence, CaptureProducerRegistrationHighWater, RegisterDerivedDependency, PublishDerivedIfFenceCurrent, CompleteProducerWork, ResolveProducerWork and ReconcileForgetBarrier. Inputs, outputs, idempotency keys, errors and linearization points are in the operation contract.

### 10.1 Mandatory serialization rule

RegisterProducerWork and InstallForgetFence share one linearizable ordering domain. If registration commits first, its ProducerRegistrationSequence is at or below the immutable high-water captured by the fence and is included in the barrier. If fence installation commits first, ordinary derivative admission for covered source is rejected/quarantined or cleanup-only. Accepted-but-uncaptured work that can publish is forbidden.

### 10.2 Mandatory visibility rule

Dependency registration is durable before visibility. PublishDerivedIfFenceCurrent validates the complete dependency set, work/attempt identity, latest applicable ForgetFence, and I's current PermissionEpoch at the same externally observable atomic/linearizable boundary that changes artifact from private to visible. Independent check-then-write or uncoordinated gate token is insufficient. Ambiguous outcomes remain private until ResolveProducerWork establishes committed result.

### 10.3 Evidence and type separation

Publication evidence binds WorkItemId/AttemptId, ProducerClass, source MemoryVersion/Revision, ScopeRefs, RegistrationReceipt, observed and authoritative ForgetFenceCursor, PermissionEpoch and I decision reference, DerivedArtifact identity, and every DependencyRegistrationReceipt. ForgetFenceGeneration and PermissionEpoch are distinct typed namespaces and must never be numerically compared or mixed.

### 10.4 Status

D operation semantics and required race outcomes are DECIDED as a domain contract. E mapping, I authorization decision semantics, global producer inventory completeness and Storage/Consistency realization remain OPEN. The accountable role is designated as Storage & Persistence Owner (USER-PRINCIPAL-DELEGATED) in this document's `document_metadata.steward`; the assignment approval is recorded in `last_verification_note` (2026-12-02). Design conformance cases are specified but NOT RUN; no conformance-test execution result is claimed here. This section does not close INT-P0-03 or assert end-to-end Forget completion.

## Phase 3.6 normative addendum — atomicity boundary

D-owned operation-level Phase 3.6 linearization, Producer Work state machine, Fence/Permission dual-validation rules, implementation-neutral Storage semantic requirements, 12-case Fault/Race Proof Matrix and D/E/Storage OPEN Decision Register are specified in [forget-fence-operation-and-publication-gate.md](../03-memory-brain/forget-fence-operation-and-publication-gate.md), Phase 3.6 — Forget Fence Linearization & Atomicity Semantics.

The unique safety invariant is: no derivative may become retrievable, deliverable, indexable, inferable or otherwise visible unless its logical Producer Work is durably registered and accounted for by every applicable Forget barrier, its complete dependency lineage is durable, and the final visibility commit validates the latest applicable D ForgetFence and current I authorization/PermissionEpoch for the authenticated Principal and exact Scope. Unknown or stale evidence is non-visible.

Work Registration, Barrier Capture, Dependency Registration, Staging, Publish Authorization, Durable Commit, Artifact Visibility and Terminal Disposition are separate evidence-bearing stages. Barrier capture accounts for pre-fence work; it is not publication permission. Lease expiry, queue deletion, retry delay and DLQ parking do not terminalize work.

D defines domain semantics and observable ordering only. Storage may choose any realization that proves the same linearization and crash-recovery behavior; this addendum does not approve a database or claim implementation. **CR-P1-01 remains OPEN pending E + Storage joint confirmation and executable evidence.**

## 10. Single-authority resolution — delegated direction, 2026-11-26

Authority: user-authorized operator (delegated by account owner)  
Decision date: 2026-11-26  
Status: direction recorded; D, Storage/Consistency and A exact-version acceptance pending. No implementation authorization.

D — Memory Brain — is the sole logical authority for ForgetOperation identity/state, canonical target and transitive lineage coverage, the monotonic ForgetFence generation/cursor, canonical suppression and the D-domain proof. There is one Forget decision space even if Storage physically persists the bytes.

Namespace is a resolved Scope/partition attribute. It may constrain matching but is not an independent fence identity and cannot replace typed canonical target identity, exact Memory/Version refs, source identity or derived lineage. The target set must state exact Scope coverage and source-to-derived lineage.

Any Storage-local Memory/Version fence row is a derived, rebuildable projection of the D-owned authoritative snapshot. It MUST NOT issue its own generation/cursor, decide coverage or authorize reads/publication without current D authority. Storage retains physical transaction durability, atomic visibility, backup/restore, recovery, replication and anti-rollback authority for the physical store; physical custody does not transfer logical authority. Projection mismatch fails closed and is reconciled from D.

Every read/write/publication, Compiler, Retrieval/Index, Context, Delivery/reconnect and final-request gate must establish a current D snapshot/cursor for the exact target/lineage. Missing, stale, corrupt, rolled-back or insufficiently scoped D state fails closed. Local target suppression is not Global Forget Completion; I retains global policy, retention, legal-hold, external-copy and physical-erasure authority.

Reviewer criteria:
- FF-A1 PASS iff D is the only logical issuer/authority of ForgetFence generation/cursor; otherwise FAIL.
- FF-A2 PASS iff Storage-local fences are rebuildable D-derived projections with no independent sequence/cursor; otherwise FAIL.
- FF-A3 PASS iff namespace does not replace typed target, Scope and transitive lineage coverage; otherwise FAIL.
- FF-A4 PASS iff missing/stale/corrupt D state blocks affected reads/publication; otherwise FAIL.
- FF-A5 PASS iff local suppression is distinct from I-governed Global Forget Completion; otherwise FAIL.

Open: D public snapshot/read API, exact target/lineage schema acceptance, cross-owner execution order, Storage physical anti-rollback proof and implementation/conformance.

> **Design-Stage Approval Boundary (2026-12-02):** This approval establishes the architecture contract and ownership boundaries only. It does not assert implementation conformance, runtime verification, storage transaction/CAS proof, authorization freshness, or global erasure completion. CR-P1-01 and JF-10 remain implementation-level OPEN until independently evidenced and accepted by the responsible owners.
