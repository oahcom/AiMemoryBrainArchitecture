---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative architecture contract; implementation, crash-injection and production conformance have not been demonstrated."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Backend-neutral multi-domain Forget, five-phase RESTORE_FENCED coordination, and independent anti-rollback witness contract"
    canonical_scope_id: "consistency-recovery/unified-forget-restore-fenced-witness"
    canonical_scope_keywords:
      - unified-forget
      - restore-fenced
      - five-domain-coordination
      - anti-rollback-witness
      - crash-recovery
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/unified-forget-restore-fenced-witness-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md"
---

# Unified Forget, RESTORE_FENCED and Independent Anti-Rollback Witness Contract

- Version: 1.0.0-draft
- Status: **Draft / Normative architecture target**
- Source: [canonical source](../../../10-storage-consistency/unified-forget-restore-fenced-witness-contract.md)
- Source revision: ffca2c069a4b92773289d9665eb197c6b792bce6
- Canonical source: `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`
- Mirrors: English and Simplified Chinese counterparts under `docs/`
- Scope: pure architecture convergence; no runtime conformance is claimed.

## 1. Purpose, authority and non-claims

This contract defines one backend-neutral participant protocol for Forget and restore, one coordinator across five mandatory storage domains, a five-phase `RESTORE_FENCED` state machine, and an anti-rollback witness in a fault domain independent of the restored storage set.

The contract is normative for future implementations. It does not assert that the ports, coordinator, five-domain wiring, witness adapters, or conformance tests already exist. The current repository phase is architecture-only: every Rust change is registered in §12 as unfreeze-deferred work. No implementation may be inferred from this document's existence.

The logical Forget issuer remains the domain authority that issues `ForgetOperationId`, `ForgetFenceCursor`, target-set digest and monotonically increasing fence generation. Authorization policy remains owned by its authority and supplies the current permission decision/epoch. Storage persists and enforces these values; it MUST NOT mint, lower, reinterpret or independently advance them. A participant receipt is a physical fact, not logical Forget completion or global policy completion.

The physical consistency rules remain in force: independent resources are not one atomic transaction merely because they share an operation ID; prepared content remains hidden; unknown outcomes remain unknown; and activation requires a durable decision plus evidence from every required participant.

## 2. Vocabulary and identity

- **DomainId**: closed, stable identity of one storage participant domain.
- **ForgetOperationId**: issuer-created stable identity for one Forget request.
- **IdempotencyToken**: opaque stable token scoped to tenant, operation kind and DomainId. Its request digest is immutable.
- **FenceEpoch**: issuer-assigned monotonic fence generation scoped strictly to the exact D authority namespace `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)` (per #3178). Generations from unrelated partitions or target scopes are independent and MUST NOT be compared against each other. It is not a commit cursor or permission epoch.
- **RestoreId**: stable identity for one restore attempt lineage. Retries reuse it.
- **CoordinatorEpoch**: monotonically increasing coordinator fencing generation; a new leader must prove it is newer than the durable prior epoch.
- **ParticipantReceipt**: durable acknowledgement binding DomainId, operation identity, request digest, fence/coordinator epoch, participant-local durable position, disposition and evidence digest.
- **Witness tuple**: `(tenant_scope, witness_epoch, fence_scope_key, fence_generation, state_digest)`, where `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)`. `witness_epoch` is strictly monotonic within the Witness's `tenant_scope` ledger domain (independent of D's fence generation); `fence_generation` is monotonic strictly within its exact `fence_scope_key` and MUST NOT be compared across unrelated partitions or target scopes; the digest commits the complete canonical state at that tuple.
- **Hidden**: inaccessible to every ordinary read, search, export, cache, snapshot, delivery and derived-publication path.

`DomainId` is a closed enumeration with exactly these five required values: `primary_sqlite` (D1), `fts5` (D2), `vector_index` (D3), `event_store` (D4), and `external_carrier` (D5). Each of these five registrations has `required = 1`; a deployment MUST register exactly one authoritative participant for each before accepting Forget or restore work. `context_version_store` is **D1.b**, a logical sub-surface within the D1 `primary_sqlite` participant, not a sixth/top-level DomainId and not an independent required registration. Its records, heads and pinned-truth references are covered by D1's participant receipt, fencing, durability and restore gate. Zero registrations, duplicate authoritative registrations, or an unknown DomainId prevent admission. Optional observers may exist but cannot satisfy a required registration.

## 3. Backend-neutral participant ports in memory-storage

### 3.1 Placement and dependency direction

The abstract contracts `ForgetParticipant` and `RestoreParticipant` in this section are **normative target-contract abstractions**, not claims that Rust traits with these names already exist. Their intended placement is the backend-neutral `memory-storage` boundary, subject to verification against the repository's current crate-layering map before implementation. They MUST depend only on lower-layer domain types and standard/backend-neutral contract types. They MUST NOT import `memory-storage-sqlite`, `memory-event-store-sqlite`, rusqlite, SQLite schema details, or adapter-specific error types.

The intended implementation direction is from concrete adapters toward the backend-neutral storage boundary; the exact L1/L2/L3 labels and dependency-rule identifiers MUST be taken from the current repository layering specification at implementation time. The labels `DEP-UP-02`, `DEP-UP-03`, `DEP-PORT-01`, and `DEP-PORT-02` in earlier drafts are not asserted here as verified repository rule identifiers. The architectural constraint itself remains normative: abstraction-to-adapter dependency edges are forbidden; adapter-to-abstraction edges are permitted. In particular, `memory-storage` MUST NOT depend on `memory-storage-sqlite`; `memory-event-store` MUST NOT depend on `memory-event-store-sqlite`; and adapter crates MUST NOT acquire dependencies on application crates.

The names `ForgetStorageParticipant` and `RestoreReconciliationParticipant` are historical/illustrative labels referenced by this contract, not verified pre-existing Rust symbols in the inspected source tree. They are not the new public architecture authority. Their intended semantics are lifted into the two backend-neutral ports without preserving a downward dependency; no implementation existence is claimed.

### 3.2 ForgetParticipant contract

Conceptual interface:

```rust
trait ForgetParticipant: Send + Sync {
    fn domain_id(&self) -> DomainId;
    fn prepare_forget(&self, request: &ForgetRequest)
        -> Result<ForgetPreparedReceipt, ParticipantError>;
    fn commit_forget(&self, prepared: &ForgetPreparedReceipt)
        -> Result<ParticipantReceipt, ParticipantError>;
    fn resolve_forget(&self, identity: &ForgetIdentity)
        -> Result<ForgetResolution, ParticipantError>;
}
```

The exact Rust signatures are implementation debt; the following semantics are mandatory:

1. `prepare_forget` validates tenant/domain binding, issuer authenticity, request digest, target-set digest and monotonic fence epoch. It durably records an intent and applies an immediate read/write visibility fence for affected content. It returns a stable prepared receipt only after the local durability barrier.
2. `commit_forget` idempotently applies the issuer's exact suppression/purge projection and commits the participant's terminal Forget record. It MUST NOT invent a target, cursor, generation or authorization decision.
3. `resolve_forget` is read-only and resolves the same operation/token/digest after timeout, lost acknowledgement, process restart or coordinator failover. It MUST NOT create an operation or advance a fence.
4. Same tenant, DomainId, operation identity, token and digest returns the original semantic result. Same identity with a different digest returns `IDEMPOTENCY_CONFLICT`. A lower fence epoch returns `FENCE_REGRESSION`; an equal epoch with a different digest/target binding returns `FENCE_CONFLICT`.
5. A participant may report success only after durable read-back of the receipt and fence projection. A timeout or missing acknowledgement is `UNKNOWN`, never success or abort.

### 3.3 RestoreParticipant contract

Conceptual interface:

```rust
trait RestoreParticipant: Send + Sync {
    fn domain_id(&self) -> DomainId;
    fn close_restore_gate(&self, request: &RestoreRequest)
        -> Result<ParticipantReceipt, ParticipantError>;
    fn stage_restore(&self, request: &RestoreRequest)
        -> Result<RestoreStageReceipt, ParticipantError>;
    fn reconcile_restore(&self, request: &RestoreRequest)
        -> Result<RestoreReconcileReceipt, ParticipantError>;
    fn commit_prepared_restore(&self, request: &RestoreRequest)
        -> Result<RestoreCommitPreparedReceipt, ParticipantError>;
    fn activate_restore(&self, request: &RestoreRequest)
        -> Result<ParticipantReceipt, ParticipantError>;
    fn release_restore_gate(&self, request: &RestoreRequest)
        -> Result<ParticipantReceipt, ParticipantError>;
    fn resolve_restore(&self, identity: &RestoreIdentity)
        -> Result<RestoreResolution, ParticipantError>;
}
```

The gate MUST cover all read and write surfaces, including direct APIs, secondary indexes, cached readers, batch jobs, snapshots and background rebuilders. Staging and reconciliation are private. `commit_prepared_restore` idempotently persists and returns the Phase 4 commit-prepared receipt after durable read-back. Activation is permitted only for the exact committed `RestoreId`, coordinator epoch, witness tuple and state digest. `activate_restore` MUST NOT release a participant gate. `release_restore_gate` is a distinct idempotent operation and is permitted only after all five `activate_restore` receipts are durable, final witness verification succeeds, and the durable coordinator `READY` record is verified. A participant may alternatively implement release as a strictly defined durable `READY` observation protocol that verifies the same conditions at its final visibility boundary. A stale coordinator cannot activate or release a newer gate.

### 3.4 Shared request, token and receipt rules

Every command carries: tenant scope; DomainId; ForgetOperationId or RestoreId; idempotency token; canonical request digest; issuer identity and authenticated proof; fence generation; coordinator epoch; expected participant receipt/version where applicable; and a trace/correlation identity. The digest uses a canonical, versioned encoding with explicit field ordering, normalized identifiers and domain separation. The token is never reused across tenants or operation kinds.

A receipt binds all command identity fields plus participant-local durable position, result disposition, schema/profile version, state digest and authenticated receipt integrity. Replaying the same command returns the same receipt. Reusing a token with a changed request, participant identity or tenant is a deterministic conflict. Local wall-clock timestamps are diagnostic only and never establish ordering.

### 3.5 Deterministic error taxonomy

| Error | Meaning | Coordinator action |
|---|---|---|
| `INVALID_REQUEST` | malformed identity, scope, digest or unsupported schema | reject before side effects |
| `UNAUTHENTICATED_ISSUER` | issuer proof invalid or issuer not authorized | reject and retain gate |
| `UNKNOWN_DOMAIN` | DomainId outside the closed set | reject admission |
| `MISSING_REQUIRED_PARTICIPANT` | required registration absent | reject admission; no partial success |
| `DUPLICATE_REQUIRED_PARTICIPANT` | more than one authoritative registration for a DomainId | reject admission |
| `IDEMPOTENCY_CONFLICT` | same token/identity with different digest | quarantine and fail closed |
| `FENCE_REGRESSION` | incoming generation lower than durable generation | enter `ABORTED_ROLLBACK_DETECTED` |
| `FENCE_CONFLICT` | equal generation has inconsistent target/state digest | enter `ABORTED_ROLLBACK_DETECTED` |
| `STALE_COORDINATOR` | coordinator epoch is older than durable epoch | reject stale actor; retain gate |
| `PARTICIPANT_UNAVAILABLE` | required participant cannot be reached | retain gate; retry same identity |
| `WITNESS_UNAVAILABLE` | independent witness cannot be authenticated/reached | retain gate; no activation |
| `INTEGRITY_FAILURE` | digest, schema, MAC/signature or durable read-back fails | quarantine; rollback only to a proven safe state |
| `PARTICIPANT_STATE_UNKNOWN` | acknowledgement/outcome cannot be resolved | remain fenced and reconcile |
| `RESTORE_VALIDATION_FAILED` | staged image or authority projection fails validation | discard staging; retain live gate until safe decision |
| `SERIALIZATION_CONFLICT` | concurrent operation lost the defined compare-and-swap order | resolve same operation; never mint a replacement token |
| `DURABILITY_FAILURE` | required durable barrier/read-back failed | no receipt; remain fenced |

Errors are stable machine-readable codes with structured, non-secret context. Backend error strings are diagnostic detail and MUST NOT alter coordinator decisions.

## 4. Five-domain unified Forget

### 4.1 Mandatory participant inventory

| DomainId | Required responsibility | Forget enforcement and restore gate |
|---|---|---|
| `primary_sqlite` (D1, including D1.b) | canonical primary records, versions, pointers, durable operation ledger, and the Context Version Store logical sub-surface | install the authoritative fence before protected reads/writes; apply exact suppression/purge projection; cover D1.b context versions, heads and pinned-truth references under the same D1 participant and receipt |
| `fts5` (D2) | full-text derived index and its row/document mapping | remove or suppress affected rows; prevent rebuild/replay from reintroducing fenced sources |
| `vector_index` (D3) | embeddings, vector documents and watermark/projection state | suppress/remove affected vectors; `restore_gate_state` MUST gate both `begin_write` and `search` |
| `event_store` (D4) | accepted event payloads and authoritative Forget projections | unify existing `authoritative_forget_projections` and `authoritative_target_fences` with the coordinator's operation/fence identity |
| `external_carrier` (D5) | external artifact, backup and carrier references/objects | apply the same Forget visibility fence before any carrier read/export/restore; prevent orphaned or stale carrier content from becoming visible; reconcile and sweep physical artifacts idempotently without treating carrier presence as authority |

The five required participants are D1 `primary_sqlite`, D2 `fts5`, D3 `vector_index`, D4 `event_store`, and D5 `external_carrier`. D1.b `context_version_store` is a logical sub-surface inside D1 and is covered by D1's single participant registration/receipt; it MUST NOT be counted as a separate top-level domain. A shared physical SQLite file does not waive per-DomainId receipts, validation or coordinator membership. If one physical transaction can cover multiple domains, each required domain still emits a receipt bound to the same transaction identity and digest. All multi-domain operations MUST acquire locks in the frozen global order `D4 -> D1 -> D2 -> D3 -> D5`; no reverse acquisition or lock-order variation is permitted.

### 4.2 Forget ordering and completion

1. Authenticate the issuer and validate the canonical Forget request. Resolve the five required registrations (D1 through D5; D1.b is included within D1) before admission.
2. The logical authority serializes Forget fence installation against producer/dependency admission and final publication. It issues the monotonic fence generation, target-set digest and applicable cursor values. Storage does not issue these facts.
3. The coordinator durably records the operation intent and idempotency identity, then dispatches `prepare_forget` to all five required domains D1–D5.
4. Every participant durably fences affected reads/writes and returns its prepared receipt. The coordinator does not commit the Forget projection until all five receipts match the same tenant, operation, target digest and fence generation.
5. The coordinator records the commit decision durably. It then calls `commit_forget` on every participant and resolves uncertain outcomes by the original token.
6. Forget is physically complete only when all five terminal receipts are durable and read back. Logical/global Forget completion remains the responsibility of the owning authority and its full policy/barrier contract.

The operation's linearization is the authoritative fence-installation decision, not the first local delete. Before that logical operation linearizes, the coordinator MUST establish a durable, authoritative global admission-deny state. Every protected read, write, search and publication path in `primary_sqlite` (including D1.b), `fts5`, `vector_index`, `event_store` and `external_carrier` MUST check that same authoritative barrier at its final visibility boundary immediately before returning results or committing/publishing effects; an admission-time-only check is insufficient. The global barrier remains active while all five participant-local visibility/restore gates are installed. It may be released, or recovery may reopen admission, only after all five durable participant receipts and the required independent witness evidence have been verified. If any participant fails to acknowledge gate closure, the coordinator enters `DEGRADED_FENCED`, performs bounded retries using the same operation identity, then requires operator intervention; it MUST never release the global barrier on timeout, partial acknowledgement or unknown outcome. Once the fence-installation decision wins, every affected domain denies protected reads and publication, including stale cache/index results. Physical purge may continue idempotently after visibility is fenced; a purge delay never reopens visibility.

A failure before the durable coordinator decision may abort only if the coordinator can prove that no authoritative fence decision committed and every prepared participant has durably rolled back or remains fenced pending resolution. A failure after commit decision is roll-forward only. No participant may independently choose commit or abort.

## 5. Five-phase RESTORE_FENCED protocol

### 5.1 States and phase meanings

The coordinator state is durable and monotonic:

`IDLE → RESTORE_FENCED → PHASE_1_FENCE_SNAPSHOT → PHASE_2_STAGE_VALIDATE → PHASE_3_RECONCILE → PHASE_4_COMMIT_PREPARED → PHASE_5_ACTIVATE → READY`

Any unrecoverable integrity, authority regression or witness rollback signal transitions to `ABORTED_ROLLBACK_DETECTED`. Any availability or participant uncertainty transitions to `DEGRADED_FENCED`. Both states deny all protected access. A single durable, authoritative global admission barrier governs both Forget and `RESTORE_FENCED`: the deny state MUST be durable before either logical operation linearizes; all protected read, write, search and publication paths across all five domains MUST check it at the final visibility/commit boundary; and it MUST remain active until all five participant-local gates are durably installed. The global barrier may be released only after all five durable participant receipts and required independent witness evidence are verified and the applicable durable completion decision is read back. If any participant does not acknowledge gate closure, the coordinator MUST enter `DEGRADED_FENCED`, retry with the same identity for a bounded interval, and then require operator intervention; timeout, partial acknowledgement or unknown outcome MUST NOT release or weaken the global barrier. `DEGRADED_FENCED` may resume only from durable evidence under the same RestoreId and a strictly newer coordinator epoch; it never resets participant or witness epochs. `ABORTED_ROLLBACK_DETECTED` is terminal for that RestoreId and requires a new operator-authorized recovery lineage after independent authority and witness review.

| Phase | Entry preconditions | Required actions | Exit predicate |
|---|---|---|---|
| 1. Fence and snapshot | authenticated RestoreRequest; all five registrations valid; witness reachable and verified; no conflicting active RestoreId | persist `RESTORE_FENCED`; close read/write gates on all five; capture exact source snapshot IDs, authority watermarks, participant high-waters and prior witness tuple; seal phase-1 digest | all five gates are durably closed; complete snapshot manifest and matching witness seal are read back |
| 2. Stage and validate | phase 1 receipt set complete; all gates remain closed; snapshot manifest digest matches witness | stage each domain's restore image privately; validate schema/integrity, participant identity, tenant scope, cross-domain references, event authority projections, context lineage, FTS/vector derivation provenance and watermark bounds | all five stage receipts bind same RestoreId/snapshot digest; no stage is visible; witness verifies phase-2 state digest |
| 3. Reconcile authority | phase 2 complete; current authority sources reachable; gates remain closed | replay authoritative Forget fences and target projections; reconcile producer/dependency barriers, current permission/revocation epoch and canonical watermarks; rebuild FTS/vector projections from eligible sources; verify context heads/pinned truths; reject any post-fence derivative | every domain proves applied high-waters are at least required authority values, no ledger gaps/unknown outcomes remain, and all five reconciliation receipts match the same digest |
| 4. Commit prepared | phase 3 complete; five receipt sets verified; witness tuple is monotonic; no stale coordinator | persist the single coordinator COMMIT decision; seal the commit-intent tuple in the independent witness; issue idempotent participant commit-prepared commands while all gates remain closed | durable coordinator decision, witness seal and five commit-prepared receipts all read back and bind identical RestoreId, coordinator epoch and state digest |
| 5. Activate and release | phase 4 complete; witness verifies committed tuple; no regression/fork; five domains report activation-ready | activate the exact staged image per participant; persist activation receipt; only after all five activations are durable, publish READY and release gates under one coordinator epoch | all five activation receipts and final READY record are durable and witness-verified; gates accept only the committed epoch and digest |

The phase numbering above is the normative five-phase protocol. `RESTORE_FENCED` is the umbrella closed-gate state and is not an additional phase. Every multi-domain lock acquisition in Forget, restore, reconciliation, activation and carrier cleanup MUST follow the single frozen order `D4 -> D1 -> D2 -> D3 -> D5`; D1.b is acquired only as part of D1. Implementations MUST NOT acquire these locks in reverse or introduce a separate D1.b rank.

### 5.2 Transition matrix

| Current state | Event / predicate | Next state | Required behavior |
|---|---|---|---|
| IDLE | valid restore admitted | RESTORE_FENCED | durably record RestoreId and close admission to conflicting restore |
| RESTORE_FENCED | all five gates closed and snapshot captured | PHASE_1_FENCE_SNAPSHOT | seal phase-1 manifest |
| PHASE_1_FENCE_SNAPSHOT | all private stages validate | PHASE_2_STAGE_VALIDATE | retain gates; record phase-2 receipts |
| PHASE_2_STAGE_VALIDATE | authority reconciliation complete | PHASE_3_RECONCILE | record exact applied watermarks |
| PHASE_3_RECONCILE | all five reconciliation receipts verified; authority high-waters satisfied; coordinator and witness preconditions valid | PHASE_4_COMMIT_PREPARED | persist the durable COMMIT decision; no rollback decision allowed |
| PHASE_4_COMMIT_PREPARED | durable `COMMIT` decision persisted; witness commit-intent seal verified; all five `commit_prepared_restore` receipts read back | PHASE_5_ACTIVATE | roll forward only; retain all gates |
| PHASE_5_ACTIVATE | all five `activate_restore` receipts durable; final witness verification successful; durable `READY` transition record and its Witness seal persisted and read back; only then release all five restore gates via `release_restore_gate` or verified durable `READY` observation | READY | expose only the committed RestoreId, coordinator epoch and state digest after the prior durable ordering point |
| any nonterminal phase | transient participant/witness outage or unresolved acknowledgement | DEGRADED_FENCED | preserve all gates and resume same RestoreId |
| any phase | witness rollback, fork, invalid signature, digest mismatch or authority regression | ABORTED_ROLLBACK_DETECTED | isolate; deny reads/writes; preserve forensic evidence |
| DEGRADED_FENCED | same RestoreId reconciled under newer coordinator epoch and all predicates re-proven | exact interrupted phase | resume idempotently; no phase skipping |
| any phase before durable COMMIT | proven safe abort and all participants confirm hidden/rolled back | IDLE or retained fenced recovery | remove staging only after proof; preserve prior live image |
| phase 4 or 5 after durable COMMIT | restart or lost acknowledgement | same phase or PHASE_5_ACTIVATE | roll forward only; never abort committed restore |
| READY | later restore admitted | RESTORE_FENCED | close gates before replacing active image |

The durable `READY` transition record, together with the Witness seal binding that exact READY state, MUST be fully persisted and successfully read back strictly BEFORE the coordinator releases any admission gate, sends any gate-release command, or exposes terminal `READY` to readers or writers. The gate release is a later, separately acknowledged action; a `READY` record write attempt or an unacknowledged Witness seal is not sufficient. A crash between durable READY and gate release leaves gates closed and recovery repeats only the idempotent release after verifying the durable record and seal.

No transition may skip a phase, lower an epoch, infer a missing receipt, or infer success from elapsed time. A timeout changes knowledge to unknown; it does not change the durable decision.

### 5.3 Crash boundaries and idempotent recovery

At every phase entry, phase exit, participant command, witness command, coordinator decision write and gate release, a crash MUST be recoverable by reading the durable coordinator record, participant receipts and witness seal:

- Before a phase's first durable record: repeat the phase with the same RestoreId and token.
- After a participant side effect but before its receipt reaches the coordinator: call `resolve_restore` or `resolve_forget` with the original identity; never repeat with a new token.
- After the coordinator receives only a subset of receipts: retain all gates; reconcile missing domains and verify already received receipts.
- After a witness seal but before coordinator acknowledgement: verify the exact tuple and digest; identical retry returns the same seal.
- After durable COMMIT but before one or more participant activations: roll forward the remaining participants. Do not restore the old image or record ABORT.
- After all participant activations but before READY publication: verify all receipts and publish READY idempotently; gates remain closed until that record is durable.
- After READY but before a gate observes release: gate checks the committed coordinator epoch/digest and converges; stale release messages are rejected.

The coordinator MUST use short local transactions and durable intent/receipt records. It MUST NOT hold a SQLite write transaction or writer lock across remote participant or witness calls. A participant must atomically persist its local intent/projection/receipt within its own durability boundary or use an equivalent recoverable prepare/commit protocol.

### 5.4 Fail-closed semantics

`DEGRADED_FENCED` is an availability state, not a weakened consistency mode. The global admission barrier remains durably closed and denies protected reads, writes, searches, rebuilds, exports and publication for every affected tenant scope. Every protected path in all five domains checks the authoritative barrier at its final visibility boundary before returning, committing or publishing. Gate closure is acknowledged only by a durable participant receipt read back by the coordinator. On a missing acknowledgement, the coordinator performs bounded retries with the same operation identity and then requires operator intervention; it MUST never release the global barrier or infer closure from timeout. Release/recovery is permitted only after all five durable participant receipts and required witness evidence are verified, and for restore only after durable `READY` plus all five gate-release acknowledgements (or equivalent verified durable `READY` observations). An unaffected scope may continue only if isolation is explicit, durable, independently checked and prevents cross-scope leakage.

`ABORTED_ROLLBACK_DETECTED` means the candidate state is older, forked, unauthenticated or inconsistent with an independently sealed witness/authority high-water. No automatic retry, local backup selection, clock comparison or operator override may release it. Recovery requires a newly authorized RestoreId, a verified newer witness tuple and documented forensic disposition.

## 6. Five-domain restore gate requirements

The five restore participants are D1 `primary_sqlite`, D2 `fts5`, D3 `vector_index`, D4 `event_store` and D5 `external_carrier`. Every participant MUST enforce the same tenant-scoped `RESTORE_FENCED` barrier at the final visibility boundary. A closed, stale, unknown or mismatched gate denies protected reads, writes, searches, exports, snapshots, deliveries, rebuilds and publication; admission-time-only checks are insufficient. All staging remains private and inaccessible to ordinary APIs until phase-5 activation and the durable gate-release protocol complete. Every stage, reconciliation, activation and release receipt MUST bind the same `RestoreId`, coordinator epoch and canonical state digest.

### 6.1 D1 `primary_sqlite`, including D1.b `context_version_store`

D1 closes ordinary read/write, query, snapshot and export visibility before staging. It validates candidate schema/integrity, tenant identity, issuer-bound authority records, D fence generation and commit cursor, current permission/revocation epoch, and the exact source snapshot manifest. Primary records and D1.b context versions, heads, parent chains, canonical/forget cursors and pinned-truth references are privately staged and verified against the same tenant, authority high-waters and state digest. Candidates below any independently verified authority or Witness high-water are rejected. `context_version_store` belongs to D1.b: it is a logical sub-surface of the single D1 `primary_sqlite` participant, not a sixth DomainId, independent participant, receipt or lock rank. Its reads, writes, restore visibility, durability and receipt recovery are covered by D1. Activation MUST NOT expose a partial, stale or unvalidated primary/context image.

### 6.2 D2 `fts5`

FTS5 is a derived projection, never an authority. Search, read, export, snapshot and rebuild paths remain fenced during restore. The candidate index is privately staged and verified against the exact D1 source snapshot, projection digest and source-row identities, or rebuilt only from rows proven eligible after current Forget and permission reconciliation. Forgotten, expired, unauthorized or otherwise ineligible source rows MUST be excluded from imported and rebuilt indexes. Rebuild, replay and delayed jobs MUST NOT publish a row until the D2 activation receipt matches the committed `RestoreId`, coordinator epoch and digest and global READY/release predicates hold.

### 6.3 D3 `vector_index`

The durable `restore_gate_state` gates `begin_write`, `search`, direct vector reads, export, snapshot, bulk import, watermark advancement, compaction, rebuild, delete and maintenance writes. `begin_write` MUST reject before opening a write transaction, and `search` MUST reject before reading vectors or returning hits, whenever the gate is closed, stale, unknown or bound to another `RestoreId`, coordinator epoch or digest. The candidate image is privately staged and checked against the exact D1 snapshot, embedding/document identities, Forget and permission high-waters, and projection/watermark bounds. Rebuild/import include only eligible source identities and cannot resurrect forgotten or expired content. D3 activation records readiness but does not release the gate; visibility requires the separately verified global READY/release protocol.

### 6.4 D4 `event_store`

Event payload reads, event acceptance, export, snapshots, outbox replay, delivery and projection rebuild remain behind the closed gate. Candidate events/projections are privately staged and validated for tenant/issuer binding, event identity/order, authoritative Forget projections and target fences, D fence generation/cursor, permission epoch, reason digest and cross-domain references. `authoritative_forget_projections` and `authoritative_target_fences` remain validated inputs to the unified participant lifecycle; legacy rows cannot override or lower the issuer-bound projection. Reconciliation replays the exact current authority projection and rejects gaps, unknown outcomes and post-fence derivatives. D4 activation and its durable receipt bind the common `RestoreId`, coordinator epoch and digest; event visibility/replay remain denied until global READY and gate release are verified.

### 6.5 D5 `external_carrier`

D5 is required for external artifacts, backups, snapshots, manifests, carrier references and stored objects. Before phase 1 proceeds, it durably fences every carrier read/fetch/download, export, restore/import, delivery and publication path for the tenant scope. The fence is checked at the final object/reference visibility boundary, not only at job admission. Existing carrier objects/references are not authority and cannot bypass the global barrier. Candidate manifests, references and objects are staged in private, non-addressable quarantine and verified against tenant scope, exact source snapshot/manifest digest, object/reference identities, current authority/permission high-waters, Forget state, expiry/retention state and common restore digest. No staged or existing carrier artifact may be returned, exported, delivered or used as a restore source while the gate is closed.

During phase 3, D5 MUST reconcile the complete carrier inventory and reference graph against current issuer-bound Forget fences, tombstones, authority state and expiry/retention rules. Forgotten, expired, revoked, orphaned, stale or inconsistent artifacts/references remain invisible and are idempotently suppressed and physically cleaned up, including the external object and every discoverable reference/manifest that could make it reachable. Cleanup is crash-retryable and MUST NOT treat object presence as proof of restore validity or recreate forgotten/expired artifacts from backup, retry, replay or delayed delivery. A cleanup timeout/uncertain result remains unknown and fenced until durable read-back resolves it.

D5 persists stage, reconciliation and activation receipts bound to the exact `RestoreId`, coordinator epoch, request identity and canonical digest. After timeout, lost acknowledgement or restart, `resolve_restore`/receipt read-back MUST recover the original receipt for that identity; it MUST NOT infer success from object existence, mint a new identity or expose the artifact. D5 activation only records readiness for the exact committed image. Carrier read/export/restore visibility may be released only through the distinct idempotent `release_restore_gate` (or equivalent verified durable READY observation) after durable COMMIT, all five activation receipts, final Witness verification, and the durable READY record plus Witness seal have been persisted and read back for the same `RestoreId`, coordinator epoch and digest. Any mismatch, missing receipt, expired artifact or unknown result keeps D5 fenced; no local activation or carrier-side acknowledgement can independently release it.
## 7. Independent AntiRollbackWitness

### 7.1 Fault-domain separation and tuple rules

`AntiRollbackWitness` is an independent authority for monotonic restore/fence evidence. It MUST NOT be stored solely in any database, backup, filesystem snapshot, volume, account or cloud control plane that can be rolled back together with the five participant domains. The witness trust root, credentials and durable monotonic state are separately administered and separately recoverable.

For each tenant scope and D authority fence namespace, the witness stores an authenticated monotonic tuple:

`(tenant_scope, witness_epoch, fence_scope_key, fence_generation, state_digest)`, where `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)`.

The two numeric counters have distinct, non-conflated monotonicity scopes: `witness_epoch` is an unsigned strictly monotonic counter within the Witness's `tenant_scope` ledger domain (independent of D's fence generation), whereas `fence_generation` is an unsigned monotonic counter scoped strictly to its exact `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)` (aligning with `five-domain-physical-consistency-and-lock-order.md` / #3178). A new accepted tuple MUST have a strictly greater `witness_epoch` in `tenant_scope`, and its `fence_generation` MUST be greater than or equal to the Witness's last accepted `fence_generation` for that exact same `fence_scope_key`. A higher `fence_generation` recorded for another partition or unrelated `ForgetTargetScopeDigest` within the same tenant MUST NOT cause a legitimate lower `fence_generation` on this `fence_scope_key` to be rejected as rollback. Equal `(witness_epoch, fence_scope_key, fence_generation)` is accepted only as an exact idempotent replay with the same digest and operation identity. A lower `witness_epoch` in `tenant_scope`, a lower `fence_generation` for the same `fence_scope_key`, an equal tuple with changed digest, a divergent branch, a duplicate nonce with changed payload or invalid authentication is rollback/replay/fork evidence and MUST fail closed. `seal`, `verify` and crash-recovery read-back MUST all use the exact same `(tenant_scope, fence_scope_key)` namespace separation.

The digest is a domain-separated hash over the canonical tenant scope, operation kind and ID, RestoreId, coordinator epoch, all five required DomainIds D1–D5 and their receipt digests, source snapshot manifest, authority high-waters, fence generation, permission epoch, phase, prior witness tuple and canonical state root. Every Witness `seal` and `verify` proof MUST cryptographically bind the exact tuple `(d_authority_ledger_id, namespace_or_partition_id, forget_target_scope_digest, d_checkpoint_id, d_checkpoint_digest, witness_profile_id)` in addition to the operation identity, coordinator epoch, witness epoch, `fence_scope_key`, fence generation and state digest. `d_authority_ledger_id` identifies the authoritative D ledger; `namespace_or_partition_id` identifies its exact namespace/partition; `forget_target_scope_digest` identifies the canonical target scope bound into `fence_scope_key`; `d_checkpoint_id` and `d_checkpoint_digest` identify the exact authenticated D checkpoint; and `witness_profile_id` identifies the LocalHardwareWitness or CloudExternalWitness trust profile. The tuple and its canonical encoding MUST be covered by the proof signature/MAC and verified against the independently obtained current Witness high-waters for `tenant_scope` (`witness_epoch`) and exact `fence_scope_key` (`fence_generation`). Cross-ledger, cross-partition, cross-target-scope, cross-checkpoint, changed-digest or cross-profile substitution MUST be rejected even when the substituted proof has an otherwise valid signature/MAC. The tuple cannot be copied from a participant database and treated as a witness response.

### 7.2 Abstract port

Conceptual interface:

```rust
trait AntiRollbackWitness: Send + Sync {
    fn seal(&self, request: &WitnessSealRequest)
        -> Result<WitnessSeal, WitnessError>;
    fn verify(&self, proof: &WitnessProof)
        -> Result<VerifiedWitnessTuple, WitnessError>;
}
```

`seal` authenticates caller identity, enforces strict `witness_epoch` monotonicity in `tenant_scope` and `fence_generation` monotonicity strictly within the exact `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)` (never comparing `fence_generation` across unrelated partitions or target scopes), durably advances `witness_epoch` and the per-`fence_scope_key` high-water, and returns an authenticated proof binding the exact tuple `(d_authority_ledger_id, namespace_or_partition_id, forget_target_scope_digest, d_checkpoint_id, d_checkpoint_digest, witness_profile_id)` and digest. `verify` and crash-recovery read-back validate signature/MAC, trust-root identity, `tenant_scope`, `fence_scope_key`, nonce, `witness_epoch`, `fence_generation`, digest and every tuple member against the Witness's independently obtained current high-waters using the exact same namespace keys. Both operations are idempotent only for the same complete request identity and tuple/digest. Any mismatch is a hard verification failure; no witness API may support decrement, reset, restore-from-backup or caller-selected lower epoch.

Witness proofs are signed or MACed over canonical bytes with algorithm/key identifiers and key version. Key rotation is monotonic and retains verification capability for every unexpired proof. Secret key material is never included in participant receipts, logs or diagnostics.

### 7.3 LocalHardwareWitness profile

The local profile uses a TPM 2.0 NV index with monotonic counter semantics and an authenticated policy, or an equivalent isolated hardware-protected monotonic medium. The NV counter increment is the durable linearization point. The TPM endorsement/attestation identity and policy bind the witness to the intended machine/tenant scope; sealing keys are non-exportable where supported.

An OS Keychain or Secure Enclave may hold witness signing keys only when paired with a hardware-protected monotonic counter or equivalent rollback-resistant primitive. A normal file, software keychain database, encrypted disk image or counter stored beside the restored database is not an independent witness. If hardware monotonic state is unavailable, reset, cleared, replaced or cannot be attested, the profile is unavailable and all affected scopes remain fenced. Migration to a replacement device requires a separately authenticated handover proving a strictly newer tuple; copying a key file is not migration.

For any period without a live CloudExternalWitness connection, the profile MUST issue an explicit, authenticated offline synchronization lease bounded by the configured positive finite `max_offline_witness_sync_lease_ms`. The lease is bound to the exact ledger/namespace/checkpoint/profile tuple, device attestation identity and last durably acknowledged Witness high-water; it MUST NOT be renewed or extended using coordinator wall-clock time. The local monotonic clock used to measure lease age MUST be non-rollback and continuous across suspend/resume and reboot, with continuity verifiable from a hardware-protected monotonic source. If the lease expires, its bound is missing/invalid, or post-reboot monotonic-clock continuity cannot be verified, offline reconciliation MUST fail closed: keep the affected scope `DEGRADED_FENCED`/`QUARANTINED`, deny protected reads, writes, publication, restore activation and carrier delivery, and require online Witness reconciliation before release. No wall-clock fallback or lease reset is permitted.

### 7.4 CloudExternalWitness profile

The cloud profile uses an external KMS/HSM-backed signing authority plus a crash-fault-tolerant consensus quorum ledger or equivalent consensus-backed append-only monotonic record. Its control plane, credentials, key material and quorum durability MUST be independent of the five restored storage participants and their backups. A single eventually consistent object store is not sufficient.

The quorum contract is normative:

- The consensus membership contains `N = 2f + 1` voting members, with a minimum `N >= 3`; the permitted unavailable-member budget is `f = floor((N - 1) / 2)`. The ledger MUST fail closed when more than `f` members are unavailable or a quorum cannot be established.
- Every configuration has an explicit monotonically increasing `membership_epoch` and an explicit quorum membership set. Every seal, verification read, lease and configuration-change record is bound to that epoch and set; a response from another or stale membership epoch is invalid.
- Read and write quorums MUST satisfy strict intersection, `Q_r + Q_w > N`, and the write quorum MUST be a strict majority, `Q_w > N/2`. A successful read MUST intersect every completed write quorum, and a seal MUST be acknowledged only after its write quorum is durably committed.
- Leader replacement MUST advance a monotonic term/epoch fencing token. Every proposal, seal and commit MUST carry that token, and members MUST reject stale-leader tokens; a replaced leader cannot commit or acknowledge a seal after a higher token is accepted.
- Membership changes MUST preserve the complete monotonic history and prevent split-brain configurations. Reconfiguration MUST use joint consensus across old and new membership/quorums, or a single-server-at-a-time reconfiguration protocol that preserves quorum intersection and transfers/verifies the full committed history before the new configuration becomes authoritative. `membership_epoch` advances monotonically; no reconfiguration may reset, truncate or fork witness history.
- Loss of a required read/write quorum, uncertain membership, stale term/epoch token or unverified history MUST deny seal/activation and keep every affected scope `DEGRADED_FENCED`; no local cache or single-member fallback may authorize activation.

Normative timing bounds:

- `max_offline_witness_sync_lease_ms` MUST be an explicitly configured positive finite integer bound for offline Witness synchronization; an absent, zero, negative, malformed or unbounded value disables offline operation and fails closed. Each issued lease MUST expire no later than this configured maximum after its authenticated monotonic start point.
- The monotonic clock used for lease age MUST be non-rollback and continuous across reboot; if continuity cannot be attested after reboot, the lease is unverifiable and online Witness reconciliation is mandatory before any protected operation or activation.
- A witness RPC deadline is at most 5 seconds; timeout is `WITNESS_UNAVAILABLE`, not a negative or successful seal.
- A lease is at most 30 seconds and is renewed before its remaining validity falls to 2 times the maximum clock-skew bound plus one RPC deadline.
- Maximum admitted clock skew between coordinator and witness is 2 seconds. If measured or attested skew exceeds that bound, the lease is invalid and the scope remains fenced.
- Lease expiry is determined by the witness's authoritative monotonic/consensus time, not the coordinator wall clock. Coordinator time is advisory only.
- A network partition, quorum loss, stale lease, ambiguous seal response or failed read-after-write verification denies activation. The coordinator retries the same seal identity and digest after connectivity returns.

A lease grants only temporary authority to submit operations at the current witness epoch. It cannot authorize a lower epoch, bypass a newer seal or extend a committed decision beyond its witness proof.

### 7.5 Witness attack handling

- **Backup rollback attack:** restore an older primary snapshot whose local anchor and database agree with each other. The independent witness reports a higher `witness_epoch` for `tenant_scope` or a higher `fence_generation` for the same `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)`; phase 1/2 rejects the candidate and enters `ABORTED_ROLLBACK_DETECTED`.
- **Witness replay/fork attack:** replay an old signed tuple or present two different digests for the same `tenant_scope`/`witness_epoch`/`fence_scope_key`/`fence_generation`. Signature validity alone is insufficient; current high-waters and exact digest comparison reject the stale/forked proof.
- **Witness outage attack/failure:** disconnect the witness during phase 4 or 5. The coordinator enters `DEGRADED_FENCED`, keeps all five gates closed and resumes with the same RestoreId after witness verification.
- **Local witness reset:** TPM NV clear or loss of hardware identity invalidates the profile; the coordinator cannot bootstrap a replacement counter from the restored database.

## 8. Cross-domain concurrency and authority invariants

1. Fence installation serializes with producer registration and final publication. Exactly one order wins: work is included in the captured pre-fence barrier or rejected/quarantined after the fence.
2. All five participants consume the same issuer-created fence generation and target digest. A participant's local cursor, commit sequence, watermark or permission epoch is never substituted for another namespace.
3. Reads, writes, search, rebuild, snapshots and publication check the gate at the final protected boundary, not only at admission.
4. A restored snapshot is data, not authority. Current issuer projections and witness high-waters dominate snapshot contents.
5. Every retry, replay, DLQ requeue and rebuild retains the original operation/lineage identity and rechecks current fence and permission.
6. No cross-domain operation is reported successful while a required participant is missing, unknown, stale or unverified.
7. Physical purge, FTS/vector rebuild and context compaction are idempotent projections of the logical fence and cannot reverse it.
8. A coordinator failover requires a strictly newer CoordinatorEpoch and must resolve the existing durable decision before issuing commands.
9. Unknown commit outcome remains hidden. No timeout, missing row, absent acknowledgement or clock inference converts unknown into abort or commit.
10. All participant and witness records are tenant-scoped; a tenant identity mismatch is an integrity failure.

## 9. E2E conformance and five-phase crash-injection matrix

These are required future tests, not executed evidence. Every test records request digest, RestoreId/ForgetOperationId, tenant scope, coordinator epoch, five participant receipts, witness proof, gate observations and durable read-back.

### 9.1 Forget E2E vectors

| ID | Injection / action | Required result |
|---|---|---|
| F-01 | Forget target spans all five top-level domains: Primary SQLite (D1, including D1.b Context Version Store), FTS5 (D2), VectorIndex (D3), Event Store (D4), and External Carrier (D5) | all five top-level domains prepare and commit one issuer fence; D1.b is covered by the D1 participant; neither D5 nor any other domain is omitted |
| F-02 | crash after each participant prepare, before coordinator commit | all five remain fenced or resolve to proven abort; same token resumes |
| F-03 | lose each participant commit acknowledgement after durable commit | resolve same identity and return original receipt; no duplicate logical effect |
| F-04 | submit same token and digest twice | identical receipts and terminal result |
| F-05 | submit same token with changed target digest | `IDEMPOTENCY_CONFLICT`; no visibility change |
| F-06 | race producer registration/final publication with fence install | one serialized order; no post-fence visible derivative |
| F-07 | participant missing, duplicated or reports stale generation | admission rejected or operation remains fenced; never partial success |
| F-08 | retry, DLQ replay or late result references forgotten ancestry | reject/quarantine; no derivative publication |

### 9.2 Five-phase crash-injection vectors

| ID | Crash cut | Recovery assertion |
|---|---|---|
| R-01 | before phase 1 intent write | repeat phase 1 using same RestoreId |
| R-02 | after phase 1 intent, before all five gates close | close remaining gates; no protected access |
| R-03 | after phase 1 receipts, before phase 1 witness acknowledgement | verify exact seal or retry same seal; gates stay closed |
| R-04 | during phase 2 staging, one domain incomplete | discard/reuse private staging idempotently; no staged visibility |
| R-05 | after phase 2 stage receipt, before coordinator records it | resolve same participant identity and digest |
| R-06 | during phase 3 authority replay, after partial projection application | replay exact issuer projections idempotently; reject regression |
| R-07 | after phase 3 reconciliation receipts, before phase 4 | verify all high-waters and resume phase 4 only |
| R-08 | after witness phase-4 seal, before coordinator commit-prepared record | verify exact witness tuple; no lower/new conflicting seal |
| R-09 | after durable COMMIT, before any activation | roll forward; abort is forbidden |
| R-10 | after activation of each subset of one to four domains | all gates remain closed until fifth activation and READY record |
| R-11 | after five activations, before READY write | read back receipts, witness and publish READY idempotently |
| R-12 | after READY write, before all gate processes observe release | stale release rejected; gates converge only to committed digest |

### 9.3 Domain-specific negative vectors

| ID | Domain / operation | Required rejection |
|---|---|---|
| D-01 | VectorIndex `begin_write` while `restore_gate_state` is closed | reject before opening a write transaction |
| D-02 | VectorIndex `search` while `restore_gate_state` is closed | reject before vector reads or hit emission |
| D-03 | VectorIndex rebuild/import/compaction while fenced | reject or remain private; no watermark advancement |
| D-04 | Context Version Store `commit_version` during restore | reject before commit |
| D-05 | Context Version Store `load_version` and `load_latest_head` during restore | reject protected reads |
| D-06 | Context Version Store legacy `context_forget_fences` conflicts with unified projection | unified issuer projection wins; legacy state cannot lower fence |
| D-07 | Event Store restore with empty required projections or unbound issuer | fail validation; do not infer an empty safe state |
| D-08 | FTS5 rebuild from a snapshot containing forgotten source rows | exclude forgotten rows and keep search fenced until READY |
| D-09 | primary SQLite candidate below witness fence/permission high-water | reject candidate and record rollback detection |
| D-10 | External Carrier (D5) read, export, delivery, or staged-artifact activation while `restore_gate_state` is closed, stale, or below Witness/Forget high-water | reject before carrier read, export, delivery, or activation; never expose old or forgotten external carrier artifacts |

### 9.4 Witness negative vectors

| ID | Attack | Required result |
|---|---|---|
| W-01 | replace current backup with older validly authenticated database and older local anchor | external/local hardware witness high-water detects regression; `ABORTED_ROLLBACK_DETECTED` |
| W-02 | replay old signed witness proof after a newer tuple was sealed | verify compares current high-water; reject replay |
| W-03 | fork: same tenant/epoch/generation, different state digest | reject with rollback/fork detection; retain gates |
| W-04 | interrupt cloud witness network during seal | `DEGRADED_FENCED`; retry same seal identity |
| W-05 | exceed 2-second clock-skew bound or expire lease | reject lease; no activation |
| W-06 | clear/reset TPM NV index or lose attested hardware identity | witness unavailable; do not initialize from backup |
| W-07 | rotate witness key while old proof remains in use | verify using retained key version; reject unknown or revoked trust roots |
| W-08 | submit a stale `CoordinatorEpoch` during Forget or any `RESTORE_FENCED` phase after a newer epoch is durably accepted | reject with `STALE_COORDINATOR`; no participant mutation, READY publication or gate release; all affected gates remain closed |
| W-09 | substitute a validly signed Witness proof from another `d_authority_ledger_id`, `namespace_or_partition_id`, `forget_target_scope_digest`, `d_checkpoint_id`/digest or `witness_profile_id` | reject proof as a tuple-binding mismatch; no cross-ledger, cross-partition, cross-target-scope, cross-checkpoint or cross-profile substitution is accepted |
| W-10 | `LocalHardwareWitness` crashes after the NV monotonic counter increment but before durable acknowledgement is returned | treat outcome as unknown; read back the hardware counter and exact sealed tuple, resolve the same idempotency identity, and never decrement/reinitialize the counter or infer acknowledgement from the attempted write; remain fenced until verified |
| W-11 | offline synchronization lease reaches `max_offline_witness_sync_lease_ms`, or post-reboot monotonic-clock continuity cannot be verified | reject offline reconciliation and all affected protected operations/activation; remain `DEGRADED_FENCED`/`QUARANTINED` until online Witness reconciliation succeeds |
| W-12 | cross-partition / cross-target-scope out-of-order `fence_generation` within one tenant: Partition A / Scope X seals `fence_generation = 20`, then Partition B / Scope Y legitimately seals `fence_generation = 4` with a strictly greater `witness_epoch`; followed by an attempt to seal `19` on Partition A / Scope X or `3` on Partition B / Scope Y | Partition B / Scope Y (`fence_generation = 4`) is accepted with zero false rollback rejection because `fence_generation` monotonicity is keyed strictly by exact `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)`; subsequent regressions (`19` on A/X or `3` on B/Y) fail closed as rollback |

A conformance run passes only when every required domain and phase has durable evidence and every negative vector demonstrates rejection before protected visibility. A test plan or mocked in-memory receipt is not production conformance evidence.

## 10. Observability and evidence

The coordinator emits structured, tenant-redacted records containing operation/restore identity, DomainId, phase, coordinator epoch, fence generation, participant disposition, receipt digest, witness epoch, state digest, transition result and bounded error code. Logs MUST NOT contain raw payloads, secret keys, witness credentials, private signing material or sensitive target contents.

Evidence is append-only for each operation lineage. A receipt may be superseded only by a later receipt that references the prior receipt digest and preserves its history. Metrics distinguish participant unavailable, witness unavailable, integrity failure, stale authority, unknown outcome, degraded-fenced duration and rollback detection. Operational dashboards MUST NOT interpret a low error rate or elapsed timeout as permission to open a gate.

## 11. Relationship to adjacent architecture work

This contract is complementary and non-substitutive:

- **#3064** supplies the independent witness gap mapping and restore acceptance-matrix context; this contract defines the witness port, profiles and integrated five-domain protocol.
- **#3094** owns the broader Forget barrier/state-machine convergence; this contract specifies the storage participant and restore-coordination boundary consumed by that work.
- **#3096** owns the SQLiteDurabilityProfile-V1 and cross-partition snapshot constraints; this contract applies those physical durability constraints to five-domain staging and activation.
- **#3114** owns cross-layer concurrent Forget/Read/Replay race rules; this contract makes their storage-side gate and participant receipts explicit.
- **#3118** owns SQLiteDurabilityProfile-V1 normative details; this contract does not redefine its transaction or WAL guarantees.
- **#3132** is a related coordination/conformance dependency; this contract provides the storage-side participant and crash-injection vectors without claiming ownership of its domain semantics.

If an adjacent Owner contract defines a stricter authority or lifecycle rule, that rule remains authoritative for its domain. This document does not transfer logical Forget, permission, producer-barrier, event acceptance or context semantic ownership to Storage.

## 12. Unfreeze-Deferred Rust Implementation Debt Register

All entries below are explicitly deferred until architecture convergence is approved and the repository is formally unfrozen. They are design targets, not authorization to edit source in this phase.

| Debt ID | Post-unfreeze target | Required implementation work |
|---|---|---|
| UFD-01 | `crates/memory-storage/` | define backend-neutral `DomainId`, Forget/Restore request, receipt, resolution and error types; expose `ForgetParticipant` and `RestoreParticipant` ports |
| UFD-02 | `crates/memory-storage-sqlite/src/restore_gate.rs` | adapt existing restore candidate validation, authenticated anchor and staged activation behavior to the backend-neutral RestoreParticipant protocol and five phases |
| UFD-03 | `crates/memory-event-store-sqlite/src/authoritative_fence.rs` | adapt `AuthoritativeForgetFence`, `AuthorityRestoreGate`, `authoritative_forget_projections` and `authoritative_target_fences` to coordinator receipts and unified phase gates |
| UFD-04 | `crates/memory-storage-sqlite/src/context_version_store.rs` | replace standalone `context_forget_fences` authority with unified issuer-bound fence projection; gate commit, load and head resolution |
| UFD-05 | `crates/memory-storage-sqlite/src/vector_index.rs` | persist and enforce `restore_gate_state` before `begin_write`, `search`, rebuild, import and watermark mutation |
| UFD-06 | primary SQLite and FTS5 adapter modules under `crates/memory-storage-sqlite/src/` | implement required primary/FTS5 participant registrations, prepare/commit receipts, visibility suppression and restore gates |
| UFD-07 | Event Store and Context Version Store adapter composition | register one authoritative participant for each DomainId and wire one coordinator without upward dependencies |
| UFD-08 | witness adapter module under the storage architecture | implement LocalHardwareWitness and CloudExternalWitness with monotonic seal/verify, key rotation, lease and attestation handling |
| UFD-09 | coordinator module under the backend-neutral storage orchestration boundary | implement durable coordinator journal, five-phase transition validation, coordinator epochs, recovery and fail-closed states |
| UFD-10 | Rust integration and fault-test modules for the five storage domains | implement all vectors in §9, deterministic crash hooks, restart/replay tests and durable receipt assertions |

The dependency graph MUST continue to satisfy the repository's crate-layering rules: foundational `memory-storage` defines ports; concrete adapters implement them; no foundational crate imports an adapter; application crates depend only on the backend-neutral capabilities they consume. Any required crate-layering exception must be separately reviewed and accepted before implementation.

## 13. Acceptance criteria and evidence boundary

Architecture acceptance requires:

1. all five required DomainIds D1–D5 registered with exactly one `required = 1` participant each;
2. both participant ports specified at the `memory-storage` abstraction boundary;
3. all five restore gates and the five-phase transition/exit predicates specified;
4. deterministic idempotency, error, crash-recovery and fail-closed rules;
5. independent LocalHardwareWitness and CloudExternalWitness profiles with bounded failure policy;
6. complete Forget, five-phase crash-injection, domain-negative and witness-attack vectors;
7. bilingual mirrors with source blob pointers matching the canonical root document;
8. all implementation work recorded in §12 and deferred until formal unfreeze.

Passing documentation checks proves only document structure, bilingual pairing, source-pointer integrity and Markdown link integrity. It does not prove Rust implementation, physical deletion, hardware attestation, cloud quorum behavior, crash safety or production conformance.
