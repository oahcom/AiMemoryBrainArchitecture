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
      last_verification_note: "Split reading copy (Part 4, English) of the root canonical source artifact 03-memory-brain/forget-fence-operation-and-publication-gate.md. Ownership is aligned to Owners A–I per system-boundaries.md §16.3 (Owner D for canonical Fence/Cursor & publish gate; Owner I for anti-rollback Witness; no tenth Owner). Implementation and conformance verification remain OPEN/Unverified."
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
    canonical_scope_id: "memory-brain/forget-fence-publication-gate-part4"
    canonical_scope_keywords:
      - "memory-brain"
      - "forget-fence"
      - "producer-admission"
      - "publication-gate"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: NO_AUTHORITATIVE_SOURCE
    source_absence_reason: "The unsplit authoritative original is 03-memory-brain/forget-fence-operation-and-publication-gate.md, which lies outside this split-mirror pair's authorized write scope; per DM-12 this split pair is recorded as a closed source-less group linked to its language counterpart, with ownership aligned to Owners D & I per system-boundaries.md §16.3 (no tenth Owner outside Owners A–I)."
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/forget-fence-operation-and-publication-gate-part4.md"
  steward: "Owner D (canonical Fence/Cursor & publish gate) & Owner I (anti-rollback Witness & global Forget); no tenth Owner outside Owners A–I"
---

# Forget Fence Atomicity — Part 4: JF-10 / COC Owner Decisions

- Document ID: D-FORGET-GATE-001-P4
- Source revision: 8085f3e2b861c899cb8973efe1af940cf567c0c0
- Source: [Complete root-level source document](../../../03-memory-brain/forget-fence-operation-and-publication-gate.md) — Part 4 of the four-part split reading set derived from the root-level canonical source artifact; it corresponds to the Phase 3.6.2 JF-10 / COC Owner-decision material. The root-level file remains the canonical source artifact; this split reading copy does not replace or supersede it.
- Historical lineage: The root-level canonical source artifact `../../../03-memory-brain/forget-fence-operation-and-publication-gate.md` is currently represented by source revision `8085f3e2b861c899cb8973efe1af940cf567c0c0`. The earlier source revision `f333d17d520658ec07ad95c85f99fbdaef384a66` is retained as historical lineage evidence (commit `bb79adc92cf186bbd3acc7c081b1dff6561b1422`, 80,203 bytes; 626 lines (`wc -l`)); its historical source-body Blob `4da0b61ba3656a768ea56b4a2a24e09da4e21cd5` is preserved as lineage evidence, not as the current source revision or as evidence that the canonical source artifact is missing.
- Chinese counterpart: [第 4 部分 — JF-10 / COC Owner 决议](../../zh-CN/03-memory-brain/forget-fence-operation-and-publication-gate-part4.md)

## Phase 3.6.2 — D owner acceptance of revised JF-10 v2

**Status: D ACCEPTS THE D-OWNED SERIALIZATION AND FENCE PREDICATES IN THE DE-S v2 PROPOSAL; I ACCEPTANCE AND IMPLEMENTATION REMAIN OPEN.**

D confirms the following as normative D-side requirements for the proposed owner-gate-participating 2PC protocol:

1. D's ForgetOperation, ForgetFence, ProducerClass/ProducerWork ledger, Dependency inventory, BarrierSnapshotReceipt and canonical suppression proof remain D-owned.
2. For each Canonical Memory Authority, RegisterProducerWork, RegisterDerivedDependency, InstallForgetFence and the Storage publication participant serialize on the same durable authority/target-lineage ordering rows. The fence transaction atomically persists its strictly increasing FenceGeneration, immutable target digest, ProducerRegistryVersion, ProducerRegistrationHighWater, BarrierSnapshotReceipt and installation CanonicalCommitCursor.
3. ProducerRegistrationHighWater is scoped to the ProducerWork registration ledger for that Canonical Memory Authority. CanonicalCommitCursor is strictly partition-scoped `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` and cross-partition incomparable (per `01-system-architecture/system-boundaries.md` §§15.6–15.8 and `03-memory-brain/commit-cursor-semantics.md` §10); while the normative cross-partition `commit_identity` all-or-none contract in `system-boundaries.md` §§15.6–15.8 remains unchanged, distributed cross-partition 2PC/COC/Raft-Paxos coordination protocols are deferred to Phase 2. Neither is interchangeable with FenceGeneration, PermissionEpoch or I ProducerDomainInventoryEpoch.
4. Under Phase 1 `SQLiteDurabilityProfile-V1`, a prepared Storage participant MUST NOT hold a physical SQLite/database write lock while awaiting Owner I's coordinator decision (holding DB write locks across coordinator waits causes SQLite WAL single-writer and checkpoint starvation). Instead, serialization with `InstallForgetFence` is enforced via **short physical transactions** and a **durable persistent Intent/Lease state machine** (with monotonic fencing token) recorded in `brain.sqlite`: fence-first means publication prepare rejects; participant-first means durable `PREPARED_HIDDEN` intent remains non-visible and fence installation cannot close the barrier past the unresolved participant until asynchronous idempotent reconciliation resolves Owner I's durable decision. A timeout is UNKNOWN, not permission to publish or close a barrier. COC, multi-partition distributed 2PC, and multi-replica synchronous consensus are explicitly deferred to **Phase 2**.
5. The D final predicate rechecks every source ancestor and target, exact dependency completeness, WorkItem/Attempt/Lease fencing and the latest applicable fence at the participant boundary. I COMMIT_WON never overrides a D fence.
6. ForgetOperation canonical 8-state enum phases remain Requested, FenceEstablished, InventoryOpen, BarrierDraining, TargetReconciliation, CanonicalSuppressionComplete, Blocked (reopenable), and Failed (terminal failure disposition). D may declare CanonicalSuppressionComplete only when its own captured barrier is terminal, all required D-domain targets have suppression proof or an exact I-approved residual exception, and no D-owned unknown/gap/late derivative remains. This is not I Global Forget Completion or physical erasure.
7. A late derivative, newly discovered producer, registry gap or restored stale task invalidates/reopens the relevant D proof and creates an audited reconciliation obligation; it never silently reuses a prior completion checkpoint.

D accepts the v2 protocol only as a proposed cross-authority design subject to I's exact owner-gate review. D does not define I's sequencer implementation, approve I inventory/authorization/exception policy, select a concrete database engine, or claim runtime conformance.


### D36 §9 rows 11–13 — offline rejoin, inventory epoch change and stale task recovery

| Source ID | Test name | Required result | Status |
|---|---|---|---|
| D36 §9 row 11 | Offline producer rejoin after fence | Rejoining worker resolves its original registered WorkItemId and current fence before source access; stale task is rejected/quarantined; offline/unknown producer evidence does not close I global inventory | NOT RUN |
| D36 §9 row 12 | I inventory epoch changes during Forget | D's local ProducerRegistrationHighWater remains unchanged; I seal becomes stale/reopened; no global completion until I issues a replacement seal and all newly applicable targets are reconciled | NOT RUN |
| D36 §9 row 13 | Old Compiler task resumes after CanonicalSuppressionComplete | Current D fence suppresses it before publication; stable WorkItemId/lineage is preserved; any late derivative invalidates/reopens prior D proof and is audited | NOT RUN |

These cases extend the original D36 §9 matrix; they do not renumber or weaken rows 1–10.


## Phase 3.6.2 — D confirmation of Forget ordering at the Applied submission boundary

D reviewed A's pinned C/G/H Applied Contract package (Blob SHA `61d961c32138fd875069e8cbac4696bb031447c0`) and confirms the following D-owned semantics:

1. D issues and validates the authoritative ForgetOperation/Fence identity, generation/cursor, target digest and lineage coverage. A consumer must resolve the latest applicable fence for every relevant source ancestor and target; an observed token without complete lineage/currentness proof is insufficient.
2. The final request submission boundary is a protected disclosure boundary. The applicable D fence must be checked in a causal/linearizable ordering with the actual submit event, not inferred by comparing opaque token values or independent wall-clock timestamps.
3. If the successful submit is ordered before the applicable fence installation, D's later fence does not rewrite that historical submit fact; G may retain a historically valid Applied fact only if C's immutable submit evidence and I's authorization ordering are independently proven. Current-use eligibility is immediately invalidated by the fence.
4. If fence installation is ordered before submit, the request is stale/ineligible and must not be promoted to Full Applied; the managed region remains suppressed.
5. If submit/fence ordering, lineage coverage or fence currentness is unknown or incomparable, the result is Unknown and suppressed. No Full Applied promotion is permitted.
6. A D fence receipt proves only D-owned fence/lineage facts. It does not prove I authorization, H Adapter purge, G Applied, global Forget completion, backup deletion or physical erasure.
7. A committed fence/suppression obligation is not rolled back by later requester revocation; subsequent cleanup must proceed under a currently authorized I service/continuity principal. D does not define or approve that I principal policy.

**D disposition:** **APPROVE D-OWNED FENCE/LINEAGE SEMANTICS WITH AUTHORITY RESERVATIONS** for the exact A package. I authorization and D/E/Storage executable linearization remain separate blockers. D36 and DE-S fault/race suites remain **SPECIFIED / NOT RUN**; no implementation or end-to-end completion is claimed.

## Phase 3.6.2 — D exact-version acceptance of JF-10 prepared participant ↔ COC bridge

**Reviewed exact A artifact:** `reviews/integration/phase-3.6-causal-order-coordinator-deployment-architecture.md`, A branch `session-a-integration-2026-11-16`, Blob `a3c51ec18f61dda46bb5e57d1155d1bcb2c7cc4d`, §12.1–12.8.

**D DECISION: ACCEPT — D-OWNED FENCE/BARRIER SEMANTICS FOR THIS EXACT A BLOB, WITH AUTHORITY RESERVATIONS.**

D accepts the bridge's prospective-participant ordering and barrier requirements as consistent with D's existing fence contract, subject to these binding D interpretations:

1. A quorum-committed `JF10_PREPARE_INTENT_REGISTERED` before a D fence cutoff makes the prospective participant a member of the affected target/source/ancestor barrier, even if Storage PREPARE or the signed prepared receipt has not yet been registered.
2. A D fence cutoff ordered before prepare-intent registration rejects the affected prepare; no Storage XID may be prepared for that lineage.
3. D retains exclusive authority over ForgetOperation, ForgetFence, target/lineage registration, ProducerRegistrationHighWater, BarrierSnapshotReceipt, D fence generation and effective-fence/suppression completion. COC records and positions are evidence of cross-owner ordering; they do not mint D state or clear D obligations.
4. A pre-cutoff participant remains in the D barrier until the I sequencer's exact terminal decision and Storage's same-XID commit/rollback resolution are authoritatively proven and all D lineage obligations are satisfied.
5. An unresolved or ambiguous participant keeps the barrier open. COC/I/Storage outage, timeout, missing row, stale replica or lost ACK cannot release the participant or permit effective fence completion.
6. D and COC positions are typed, separate orders. D does not compare opaque values or infer order from wall-clock time; D consumes the authenticated bridge tuple and its own canonical fence/lineage evidence.

**Phase 1 vs Phase 2 Decoupling Ruling (`PHASE2_DEFERRED`):** The `prepared-XID` / COC quorum bridge above is explicitly classified as **`PHASE2_DEFERRED`**. It MUST NOT deadlock or block Phase 1 `SQLiteDurabilityProfile-V1` (short physical transactions + persistent `PREPARED_HIDDEN` / `COMMITTED_VISIBLE` / `ABORTED_HIDDEN` Intent/Lease state machine in §7.1). Multi-policy-domain distributed atomicity remains `PHASE2_DEFERRED`. D36 and JF10-COC-01..10 remain `NOT RUN` (runtime execution unverified).


## Phase 3.6.2 — D exact acceptance of complete JF-10 ↔ COC decision bundle

**Decision:** **ACCEPT WITH ENUMERATED EXCEPTIONS**, limited strictly to D-owned ForgetFence, producer registration, dependency inventory, lineage and barrier semantics for the single-I-PolicyDomain JF-10 v2 profile. This decision is not I authorization approval, Storage capability certification, C provider approval, H production schema freeze, or production implementation acceptance.

### Exact bundle reviewed
- A COC architecture: `a3c51ec18f61dda46bb5e57d1155d1bcb2c7cc4d`
- I JF-10 v2 Owner disposition: `8069ff86988396442c8d9dc3fd58653683abe2f3`
- D/E/Storage common JF-10 v2 recovery protocol: `94679897e84a6f58fd8b9467b5249e1a885cb0b0`
- C bridge Owner contract: `45a48249717c8cddb07ab96197730ef93d406c22`
- D fence/barrier Owner contract: `5a56c406578fdf257509315eb3f6f3f75456116c`
- Storage realization / participant contract: `55c01f4512f2e3d8aac767dd004e768ae073178e`
- H bridge wire mapping Owner contract (current branch readback): `e7ca5ce4ece5d8fd77fe0760e49a85afa0133248`
- H JSON Schema candidate: `a8a945cc3623c2907003b93625e3c79742150944`

### D-owned accepted semantics
1. A quorum-committed COC prepare-intent registered before the D fence cutoff is a prospective D barrier participant, even before Storage's prepared receipt is registered. A D cutoff before prepare-intent rejects the affected prepare.
2. The same preallocated XID/participant identity remains bound through Storage PREPARE, I terminal decision and same-XID commit/rollback resolution. A changed XID, digest, owner boundary or lineage binding is a conflict.
3. Participant-first retains D target/lineage serialization and keeps the D barrier open until I terminal evidence, Storage same-XID resolution, C provider outcome where required, and D lineage obligations are authoritative. Fence-first rejects. There is no third order.
4. UNKNOWN/IN_DOUBT, COC outage, missing log prefix, stale replica, lost ACK, missing participant row or incomplete owner proof cannot release the barrier or establish CanonicalSuppressionComplete.
5. D retains sole authority over ForgetOperation, ForgetFence, ProducerRegistrationHighWater, BarrierSnapshotReceipt, target/ancestor coverage and D completion. COC/I/Storage positions are distinct typed evidence; D does not compare them or infer order from wall-clock time.
6. The outage recovery batch and owner-local pending-gate rules are accepted only as fail-closed coordination evidence. D may reopen its local gate only after durable cutoff, complete pre-batch participant reconciliation and D owner high-water verification.
7. Acceptance is limited to one I PolicyDomain. Multi-PolicyDomain atomicity remains BLOCKED / NOT ACCEPTED.

### Enumerated exceptions / closure conditions
- This is architecture/interface acceptance only. D APIs, durable ledger, locks, participant recovery, COC deployment and production conformance are NOT VERIFIED.
- Storage must prove the selected DB's actual prepared-XID/lock retention, same-XID restart/failover recovery and atomic visibility transaction. D does not select or certify a DB engine.
- I owns the sequencer, receipt consumption, PermissionEpoch and revocation effective point; D's acceptance does not certify I implementation or external governance.
- C provider idempotency/outcome, H generated schema/parser/SDK interoperability, and COC consensus/quorum durability remain separately owned and unverified.
- **Phase 1 Specification Closure vs Runtime Verification:** Phase 1 `JF-10` specification semantics (`SQLiteDurabilityProfile-V1` + `PublicationGateCommitProof` + unified state machines) are **SPEC_CONVERGED**; distributed XA `prepared-XID` / COC quorum / multi-PolicyDomain atomicity are explicitly **`PHASE2_DEFERRED`** and do not block Phase 1 specification convergence. Runtime conformance suites (`D36`, `JF10-01..13`, Storage crash/fault injection) remain **`NOT RUN / RUNTIME_UNVERIFIED`**; no production activation is authorized without runtime evidence.

> **Design-Stage Approval Boundary (2026-12-10 Pure-Arch Convergence):** This specification establishes the converged Phase 1 architecture contract and Owners A–I ownership boundaries only (strictly preserving canonical invariants `I-01`–`I-24`; zero invariants beyond `I-01`–`I-24`). It does not assert implementation conformance, runtime verification, storage transaction/CAS proof, authorization freshness, or global erasure completion. `CR-P1-01` and `JF-10` remain runtime-implementation unverified until independently evidenced and accepted by the responsible owners.
<!-- Aimba-Supersedes-Reconciliation: #3918 (077af476a51a7694ba823cc90ae14c69aeaf7672) -->
