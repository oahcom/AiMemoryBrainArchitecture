---
document_metadata:
  domain: consistency-recovery
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "a65bd813e87f54196cc3477bfdadc4cf3fb47415f95b0e1a339f8d57bc9a60c8"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-098/manifest.yaml"
        - "14-ai-development/work-items/AID-2026-098/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-26"
      last_verification_note: "Candidate contract text only; no backend conformance, crash-recovery, power-loss, restore or production durability evidence is claimed."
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
    canonical_status: Candidate
    canonical_scope: "Storage/Consistency physical transaction, durability, visibility and recovery contract candidate"
    canonical_scope_id: "consistency-recovery/storage-physical-consistency"
    canonical_scope_keywords:
      - storage-atomicity
      - durability
      - crash-recovery
      - visibility
      - forget-fence-projection
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/10-storage-consistency/storage-physical-consistency-contract.md"
    zh-CN: "docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md"
---
# Storage Physical Consistency Contract — Candidate

- Work Item: AID-2026-098 (PROVISIONAL)
- Version: 0.1.0-draft
- Date: 2026-11-26
- Status: **Candidate / Normative; Pending Re-approval**
- Attribution: user-authorized operator (delegated by account owner); proxy registration only — 代理登记，非自然人 Owner 签署
- Canonical source: `10-storage-consistency/storage-physical-consistency-contract.md` (this document)
- Mirrors: [EN](../docs/en/10-storage-consistency/storage-physical-consistency-contract.md) · [ZH-CN](../docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md)
- Authority note: this remains a Candidate contract pending re-approval. `SQLiteDurabilityProfile-V1` is a Phase 1 design freeze only; this document does not claim runtime implementation conformance, crash/power-loss evidence, or production durability.

## 1. Purpose, status and vocabulary

This candidate closes the *documentation shape* of the F8 Storage Atomicity gap identified by AID-2026-095. It does not close F8. Its purpose is to make physical transaction, persistence, visibility, recovery and anti-rollback obligations falsifiable. The D logical Fence/Cursor single-issuer decision is recorded in §6.4; implementation conformance and physical evidence remain separate.

Terms:

- **Owner fact**: a domain fact issued by its accountable Owner (for example D CanonicalCommit/Fence, E Accepted/Compiler state, G ContextVersion/Applied, I authorization/Global Forget Completion).
- **Storage fact**: a physical fact about a transaction, participant, log position, durability level, receipt, replica application or restore activation.
- **GID**: stable global transaction identity for a coordinated multi-participant operation. A GID is not a D commit cursor, E receipt ID, F watermark, G Applied ID or I PermissionEpoch.
- **Visibility pointer**: the committed physical pointer/version through which a consumer can resolve a prepared write. It is a Storage mechanism, not a domain authority.
- **Unknown**: the caller cannot determine whether a physical commit reached its terminal point. Unknown is neither commit nor abort.

A backend profile MUST state its actual transaction scope, isolation level, log mode, synchronous durability setting, replica policy, backup model and recovery limitations. For **Phase 1 Local-first single-node**, §2.3 freezes `SQLiteDurabilityProfile-V1` (short physical transactions + persistent Intent/Lease state machine on single `brain.sqlite`, aligned with the V3 freeze design target OD-01). General Phase 2 multi-backend selection (such as PostgreSQL, distributed databases, consensus, or COC topologies) remains open and is not selected by this candidate.

## 2. Authority and transaction boundary

### 2.1 Single-resource atomic commit

For every logical Owner operation persisted in one transactional resource, all physical records required to make that operation visible MUST commit or abort together. The required write set is determined by the Owner contract and includes, where applicable:

- immutable object/version payload and its provenance/lineage references;
- current-version pointer update guarded by the Owner's expected-version CAS;
- the Owner-issued commit sequence/cursor reference (Storage persists it but does not mint it);
- idempotency key, normalized request digest and durable result/receipt;
- the Owner's durable outbox/change-intent row;
- participant/visibility metadata needed to prevent prepared data becoming readable early;
- the current D Fence / I authorization observations used to authorize the operation, or a transactionally validated reference to their authoritative versions.

No subset may become externally visible. A failed CAS or validation MUST leave no partial object, pointer, idempotency result, outbox event or success receipt. A duplicate with the same idempotency identity and digest resolves to the original result; a changed digest conflicts.

### 2.2 Required Owner-specific write sets

- **D canonical commit:** D owns canonical identity, version/lifecycle semantics, canonical commit cursor and canonical change identity. D also owns the authoritative producer admission ledger semantics, admission barrier, and canonical publication eligibility (final D fence/registration decision and PublicationReceipt semantics; distinct from E's producer execution workflow). D does not unilaterally adjudicate the cross-authority visibility publication gate: per §2.4, visibility requires D's canonical publication eligibility, Owner I's independent authorization/PermissionEpoch and JF-10 coordinator-decision authority, the accepted Coordinator's durable terminal decision, and Storage's agreed physical visibility-pointer gating and receipt read-back. The physical transaction MUST atomically persist the immutable canonical version, current pointer/CAS, D sequence/cursor reference, D idempotency result, D commit receipt and D canonical-change outbox. Storage supplies physical atomicity only; it cannot invent or reassign D identifiers.
- **E compiler/work lifecycle:** E owns Accepted receipt, compiler state, and the producer execution lifecycle (attempts, leases, derivations, dependency registration, compiler-internal admitted-work workflow, publication enforcement and compile-intent semantics per `04-memory-compiler/phase-3.6-joint-producer-publication-decision.md` §Scope). E does not own D's authoritative producer admission ledger semantics, admission barrier, or canonical publication eligibility, nor does E unilaterally adjudicate the cross-authority visibility publication gate (partitioned across D, I, Coordinator, and Storage per §2.4). E's accepted envelope/digest/receipt/state and E compile-intent outbox MUST be atomic within E's chosen transaction boundary. This is not the D canonical-change outbox and does not make the event canonical. E and D commits are separate Owner transactions unless an explicitly accepted cross-owner protocol says otherwise.
- **G context/delivery:** G owns ContextVersion, delivery intent and its delivery-state projection; G alone owns the Applied decision under its contract. G's own version/intent/ledger records and G receipt must have a recoverable physical boundary. A Storage receipt is not Delivered, Accepted-by-Adapter or Applied.
- **I authorization:** I owns authorization decision, PermissionEpoch, retention/global Forget policy and Global Forget Completion. Storage persists or validates references; it does not issue I decisions.

### 2.3 Cross-resource operations and linearization

A local database transaction is atomic only inside that database. Two independent databases, a queue, object store, index or replica MUST NOT be described as one atomic transaction merely because the same request identifier appears in each.

Where one logical operation spans resources, the protocol MUST specify participant identities, prepare records, durable votes, a single terminal decision authority, commit/abort recovery, idempotent participant replay and a visibility gate. Until every required participant is durably terminal and the accepted coordinator protocol says commit, prepared writes remain hidden.

**Phase 1 single-node profile (`SQLiteDurabilityProfile-V1`) vs Phase 2 boundary:** Aligned with the V3 architecture freeze design target OD-01 (`13-engineering-decisions/architecture-freeze-v3-contract.md`, design-stage target; does not claim runtime conformance), Phase 1 Local-first operates on a single physical SQLite WAL file (`brain.sqlite`) coordinated by one `SqliteUnitOfWork`. Because SQLite WAL enforces a single physical writer, Phase 1 MUST use **short physical transactions** (`BEGIN IMMEDIATE` with bounded local execution and zero network/coordinator waits inside an open DB transaction) coupled with a **persistent Intent/Lease state machine** (durable `PREPARED_HIDDEN` / intent rows, monotonic fencing-token lease, atomic visibility flip in a subsequent short physical transaction, and asynchronous idempotent reconciliation on crash or timeout). Holding a physical SQLite write lock across coordinator waits or network round-trips is **PROHIBITED** in Phase 1 to prevent writer and WAL checkpoint starvation. While the normative cross-partition `commit_identity` all-or-none contract in `system-boundaries.md` §§15.6–15.8 remains unchanged, distributed coordination protocols (COC/GID, multi-partition distributed 2PC, and multi-replica synchronous consensus) are explicitly deferred to **Phase 2** (their freeze blockers remain open under #1211 and are non-goals for Phase 1).

**Phase 1 `PREPARED_HIDDEN` Intent/Lease bounded GC & `ForgetFence` / `UNKNOWN_RECONCILIATION` isolation (`SQLiteDurabilityProfile-V1`, Issue #3096):** Aligned with the unified `SQLiteDurabilityProfile-V1` Intent/Lease fencing contract (`10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md`), where `PREPARED_HIDDEN` is the visibility-projection label for physical non-terminal hidden states `{PENDING, LEASED, EXPIRED}`, lease expiration MUST be evaluated strictly against persisted monotonic deadlines (`lease_deadline_mono_ms + clock_skew_grace_ms` within the active `(boot_id, clock_epoch)` domain; cross-restart domain mismatch immediately transitions to `EXPIRED` and advances `storage_fencing_clock`). Physical Lease GC MUST run in bounded short `BEGIN IMMEDIATE` batches (bounded by finite positive `max_gc_batch_size` and `max_write_txn_ms`, default `50 ms`) and MAY reclaim private staged payload bytes **only after** the intent has reached terminal `ABORTED` under an applicable owning-authority terminal authorization per §2.4 (or unrecoverable orphan abort) and has cleared any active `ForgetFence` retention obligation. While an intent remains in `UNKNOWN` / `UNKNOWN_RECONCILIATION` or falls inside an active, unreconciled `ForgetFence` barrier window, Lease GC MUST NOT delete, silently abort, or expose the `PREPARED_HIDDEN` intent record: the row MUST stay isolated in hidden storage with zero visibility (`v_visible_*`, indexes, caches, snapshots, delivery), MUST NOT hold any open write lock or long read snapshot, MUST NOT consume or stall `commit_watermark`, and MUST be bounded by an explicit finite quarantine capacity (`max_unknown_intent_rows` alongside `max_recovery_convergence_duration` in §3.3); if unreconciled `PREPARED_HIDDEN` intents exceed the configured bound, Storage MUST fail closed (`QUARANTINED` / reject new non-recovery writes for the affected scope) and emit a diagnostic rather than silently purging unverified intents.

**Phase 1 WAL checkpoint bloat suppression (`SQLiteDurabilityProfile-V1`):** Aligned with `10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md` (`STR-DURABILITY-V1-001` §3), Phase 1 MUST suppress unbounded `.sqlite-wal` growth during write bursts, `UNKNOWN_RECONCILIATION` isolation, or `ForgetFence` blocking by enforcing finite bounds: `wal_autocheckpoint = 1000` (pages), `wal_soft_limit_mb = 64`, `wal_hard_limit_mb = 256`, and `max_read_snapshot_age_ms = 30_000` (30s batch/non-interactive read-snapshot eviction ceiling). Storage MUST distinguish non-destructive SQLite WAL checkpointing (`PRAGMA wal_checkpoint(TRUNCATE)`, which flushes committed pages back to `brain.sqlite` while preserving durable unresolved reconciliation and fence evidence) from destructive WAL deletion or reset (`rm`/`unlink` or forced discard of uncheckpointed WAL frames), which Storage MUST NOT execute under any condition. Under normal operation (with no active `UNKNOWN_RECONCILIATION` or `ForgetFence` wait), checkpoints MUST escalate along the four-step ladder: `PASSIVE` at `wal_autocheckpoint` -> `FULL` at `wal_soft_limit_mb` (64 MiB) -> evict batch read snapshots exceeding `max_read_snapshot_age_ms` and run `RESTART` -> `PRAGMA wal_checkpoint(TRUNCATE)` at `wal_hard_limit_mb` (256 MiB). **Deterministic precedence during `UNKNOWN_RECONCILIATION` or `ForgetFence` waits:** when `wal_hard_limit_mb` (256 MiB) is reached while an unresolved `UNKNOWN_RECONCILIATION` or `ForgetFence` wait is active, safety and evidence preservation take precedence over automatic truncation — Storage MUST NOT execute automatic WAL truncation or discard while such a wait is active, MUST NOT hold a long reader snapshot open across the wait, and MUST fail closed with `ERR_WAL_BOUND_EXCEEDED` by rejecting new ordinary writes (backpressure / admission denial) while preserving read-only forensic diagnostics and permitting only reconciliation, fence-completion, and authorized cleanup progress until the wait clears, after which `PRAGMA wal_checkpoint(TRUNCATE)` MUST run to reclaim WAL space. If WAL size still cannot be reclaimed below `wal_hard_limit_mb` after the wait clears (or during normal operation), Storage MUST remain fail-closed with `ERR_WAL_BOUND_EXCEEDED`, rejecting normal writes while preserving read-only forensic diagnostics.

**Phase 1 `BEGIN IMMEDIATE` write-lock contention & finite retry/backoff bounds (`SQLiteDurabilityProfile-V1`):** Every Phase 1 write transaction MUST open with `BEGIN IMMEDIATE`, enforce a finite positive `PRAGMA busy_timeout` (`busy_timeout_ms`, `5000 ms` baseline; missing, zero, negative, or unbounded values are invalid and fail closed), and obey `max_write_txn_ms` (default `50 ms`). Application-level retries on `SQLITE_BUSY` / lock contention MUST be strictly bounded by finite configuration: `max_retries` (finite integer `>= 0`; unbounded retry loops are **PROHIBITED**), bounded exponential backoff with jitter (`retry_base_backoff_ms`, `retry_max_backoff_ms`), and a finite total retry deadline (`max_retry_duration_ms`). Once `busy_timeout` and `max_retries` (or `max_retry_duration_ms`) are exhausted, Storage MUST fail closed and return `STORAGE_BUSY_RETRYABLE` with zero partial writes, zero visibility leakage, and zero durability downgrade (MUST NOT relax `synchronous=FULL` or bypass `BEGIN IMMEDIATE`). Any attempt to perform network I/O or external coordinator waits inside an open `BEGIN IMMEDIATE` transaction MUST fail fast with `ERR_LOCK_HOLD_VIOLATION`.

For a single resource, the physical linearization point is the durable database commit record/terminal commit accepted by that backend profile. For a coordinated operation, it is the accepted coordinator's durable terminal commit decision, after the required participant durability predicate. Prepare, enqueue, local write, acknowledgement send, or response construction is not a linearization point.


### 2.4 Prepare-Hidden cross-authority visibility contract (architecture target)

`Prepare-Hidden` means that every required participant may durably prepare its work while the associated bytes and visibility pointer remain unavailable to ordinary readers. It is a **cross-authority architecture target**, not a statement of deployed or verified capability. Phase 1 is limited to one I policy domain; atomicity across multiple I policy domains is a Phase 2 candidate, not a Phase 1 requirement. This scope does not override the accepted single-I-policy-domain JF-10 boundary; multi-I-policy-domain atomicity remains blocked pending an accepted global protocol.

The compiler's sole normative lifecycle and state transitions are defined in `04-memory-compiler/compiler-state-and-producer-admission.md` §2. Storage may realize only the physical participant and visibility predicates assigned to it, and only where that work is explicitly agreed. Under the proposed Phase 1 authority boundary for OPEN-STORAGE-01 (tracked under Issue #3118; companion `SQLiteDurabilityProfile-V1` intent/lease fencing draft pending acceptance and canonical promotion alongside the Phase 1 profile baseline in §2.3 above), Owner D retains sole logical authority for `CanonicalCommitCursor` and `ForgetFence`, while `10-storage-consistency` operates strictly as a physical durability/atomicity adapter under `SQLiteDurabilityProfile-V1`; formal normative closure of OPEN-STORAGE-01 remains pending acceptance and canonical promotion of that companion draft, and this statement does not assign an unaccepted implementation obligation or create a separate storage authority. Owner D retains logical Fence/producer-barrier and Cursor authority, Owner E retains compiler/work-state authority, and Owner I retains independent policy-domain authorization and coordinator-decision authority under JF-10; the physical storage execution role supplies only the agreed physical execution and evidence. No participant receipt alone promotes another Owner's semantic state.

**Phase 1 `SqliteUnitOfWork` vs. Phase 2 multi-coordinator `COMMIT_WON` separation (Issue #3096):** In **Phase 1 (`SQLiteDurabilityProfile-V1`)**, single-node persistence executes inside one physical `brain.sqlite` file via one `SqliteUnitOfWork` using two short `BEGIN IMMEDIATE` transactions (Txn 1: durable hidden intent `PENDING`/`LEASED`; lock-free Rank 0 D/I validation; Txn 2: atomic CAS(`lease_epoch`) visibility flip to `COMMITTED` and durable local receipt). Phase 1 does **NOT** run a distributed multi-resource 2PC/COC coordinator protocol and MUST NOT assume cross-resource coordinator `COMMIT_WON` semantics or cross-file atomic commits. The **multi-coordinator / cross-resource `COMMIT_WON` protocol** referenced in the publication gate below applies **strictly to Phase 2** (multi-resource / distributed COC/GID topologies deferred under #1211).

**Single publication gate (applies to all four fault classes below):** In **Phase 1 (`SqliteUnitOfWork`)**, publication requires Txn 2 to cross the `SQLiteDurabilityProfile-V1` durability barrier with validated D Fence/Cursor and I `PermissionEpoch` observations and matching Storage Visibility Pointer and `PublicationReceipt` read-back. In **Phase 2 (multi-coordinator / cross-resource protocol)**, a coordinator `COMMIT_WON` decision is not publication: no participant bytes or visibility pointer may be exposed to ordinary readers, indexes, caches, snapshots or delivery until every required participant commit is durable and the matching Storage Visibility Pointer and `PublicationReceipt` have been read back. In both phases, rollback/cleanup of an operation's private, unbound artifacts is authorized only by one of the following owning-authority terminal results: (a) Owner D's durable authoritative proof of non-admission; (b) Owner I's authoritative denial, revocation or authoritative absence, with a durable Owner I terminal-decision record; or (c) in Phase 2, the Coordinator's durable `ABORT` decision (or in Phase 1, an explicit local `ABORTED` terminal decision backed by (a) or (b) or unrecoverable orphan abort). These are alternative cleanup authorizations within their respective authority boundaries, not interchangeable domain decisions: Owner D's registration proof MUST NOT substitute for Owner I's authorization decision, and Owner I's authorization result MUST NOT substitute for Owner D's registration decision. Without an applicable durable owning-authority terminal result, the operation MUST remain `UNKNOWN`, isolated, hidden and fail-closed. Timeout, process exit, missing ACK, absent local row, lease expiry or partial success MUST NOT imply `ABORT` or authorize cleanup. Reconciliation MUST reuse the original GID/operation ID/digest and MUST NOT use an implicit fallback or replacement transaction identity.

#### 2.4.1 Runtime four-fault deterministic adjudication table

**Mapping to the four required Compiler §2 cases and adjudication precedence:** The following mapping connects runtime fault handling to the canonical scenarios in `04-memory-compiler/compiler-state-and-producer-admission.md` §2. It does not add states or transitions.

| Compiler §2 required case | Corresponding runtime fault class | Storage-side responsibility |
|---|---|---|
| 1. Prepare exists; no commit decision | Producer crash or lease expiry while admission/decision remains unresolved; Storage pre-commit crash before a durable terminal decision | Preserve hidden prepared data; resolve the original owning-authority decision. Cleanup only under the Single publication gate. |
| 2. Hidden prepared data has not been published | Storage pre-commit crash; Index lag is an additional downstream visibility-projection condition, not a substitute for the publication decision | Keep unpublished bytes hidden. For Index lag, reject affected freshness-sensitive queries and reconcile the physical index against authoritative committed state and current Fence. |
| 3. One participant reports success; another is unconfirmed | Storage pre-commit crash or Producer crash with a lost/ambiguous participant acknowledgement; lease expiry may overlap | Resolve the same operation's durable decision and reconcile every exact participant uniformly; partial success never authorizes visibility or cleanup. |
| 4. Both sides / owning-authority outcome are unknown | Producer crash or lease expiry with unavailable or ambiguous D, I or Coordinator lookup; any runtime fault may expose this condition | Retain `UNKNOWN` and private isolation until the authority owning the uncertain operation returns its durable result. |

**Authority and precedence:** Compiler §2 is the sole authority for cross-authority terminal outcomes and compiler/publication state-machine transitions. This §2.4.1 and §2.4.2 govern only physical visibility predicates and physical recovery execution. The runtime fault table specifies how Storage preserves visibility and executes recovery for the canonical Compiler §2 cases; it MUST NOT independently create, infer or replace a compiler or cross-authority terminal state. If a physical recovery interpretation conflicts with a terminal outcome or transition prescribed by Compiler §2, Compiler §2 governs. Storage MUST retain hidden, isolated and fail-closed behavior whenever the applicable owning-authority result is unavailable.

| Runtime fault class | Visibility invariant | Deterministic recovery & reconciliation | Fail-closed / prohibition rule |
|---|---|---|---|
| 1. Producer crash (incl. P2-01: E holds `ACCEPTED` receipt while Owner D confirms no Registration exists) | Prepared or staged bytes MUST remain hidden from ordinary reads, indexes, caches, snapshots, and delivery. | Query the owning authority using the original operation ID/digest and stable idempotency key; for P2-01, obtain Owner D's durable non-admission proof before rolling back and cleaning up unbound staged artifacts, and record canonical terminal evidence. | Recovery MUST NOT infer abort from process death, timeout, or missing ACK, and MUST NOT substitute a Coordinator decision for Owner D's Registration authority; without proven non-admission, retain UNKNOWN, isolate the operation, block every visibility/publication path and fail closed. |
| 2. Storage pre-commit crash (crash after prepared write/intent persistence before durable commit crosses barrier) | Incomplete, torn, or pre-barrier `PREPARED_HIDDEN` writes MUST remain invisible across restart and replay. | Validate WAL/checkpoint integrity, resolve the single durable terminal decision for the original GID/operation ID/digest, then idempotently roll forward all exact participants on durable COMMIT or roll back on durable ABORT. | Storage MUST NOT expose pre-barrier bytes as committed; an ambiguous crash cut MUST remain UNKNOWN, isolated and fail-closed, never silently committed or assumed aborted. |
| 3. Index lag (Owner F derived index behind canonical CommitCursor or ForgetFence) | Missing, stale or behind-fence derived indexes MUST fail closed for freshness-sensitive and authoritative queries; `Prepare-Hidden` data MUST remain invisible. | Owner F consumes one-way immutable monotonic `IndexWatermark`-advancement events and rebuilds or catches up strictly after current-fence filtering. | Derived indexes MUST NOT expose pre-Fence or `Prepare-Hidden` data; without a current watermark/Fence proof, affected queries MUST be rejected and fail closed, and Owner F MUST NOT callback into or gate upstream D/E publication. |
| 4. Lease expiry (`LEASE_EXPIRED` on worker `LeaseId` or fencing-token lease) | Expired-lease work MUST remain hidden until an authorized successor reconciles the original operation identity. | Fence the stale lease holder, preserve the original `WorkItemId`/operation ID/digest, allocate a new `AttemptId`/`LeaseId`, and revalidate current D Fence and I `PermissionEpoch` before retry or reconciliation. | Lease expiry MUST NOT be treated as a terminal work state or proof of abort; the unresolved outcome MUST remain UNKNOWN, the stale holder MUST be isolated, and affected visibility/publication MUST fail closed until an authorized successor reconciles. Recovery MUST NOT mint a replacement operation ID/digest. |

#### 2.4.2 Five-party authority boundary, DM-14 supersession precedence, and sole state-machine pointer

Under single-I-policy-domain Phase 1 scope, the five-party boundary for `Prepare-Hidden` visibility and recovery is partitioned as follows:

- **Owner D:** MUST retain sole logical ForgetFence, producer-barrier, Registration ledger, and canonical CommitCursor authority. Missing, stale or unverifiable D Fence/Registration/Cursor proof MUST keep the affected operation hidden and fail closed; no other authority may substitute.
- **Owner E:** MUST retain compiler/work-state, `ACCEPTED` receipt, and compile-intent authority. Missing or unverifiable compiler state, receipt or intent MUST block admission/publication and fail closed.
- **Owner F:** MUST remain a read-only downstream retrieval/index consumer with zero visibility of `Prepare-Hidden` bytes prior to durable publication. Missing/stale watermark or current-Fence proof MUST reject affected freshness-sensitive and authoritative queries and fail closed.
- **Owner I:** MUST retain independent policy-domain authorization, `PermissionEpoch`, anti-rollback Witness governance, and JF-10 coordinator-decision authority. Missing or unverifiable authorization, epoch, Witness or decision MUST block affected reads, writes, publication and restore, and fail closed.
- **Storage (physical storage execution role; not a tenth Owner outside Owners A–I):** supplies only agreed physical atomic persistence, visibility-pointer gating, durable receipts, and recovery evidence, with zero domain adjudication authority. Missing/ambiguous participant durability, Visibility Pointer or PublicationReceipt readback MUST keep the operation UNKNOWN, hidden and fail closed.

**DM-14 archive precedence and sole state-machine pointer:** `04-memory-compiler/compiler-state-and-producer-admission.md` §2 is designated as the sole authoritative compiler and publication state-machine pointer, and this §2.4 is the authoritative physical `Prepare-Hidden` visibility and crash-recovery adjudication contract. Together they supersede any historical or divergent state or visibility phrasing in DM-14 frozen historical archives (`04-memory-compiler/phase-*.md`); those frozen archives remain read-only compatibility references and MUST NOT define independent transition systems or override this active contract.

**Boundary scope and adjacent-Owner closure:** The five-party boundary above (`Owner D / E / F / I / Storage`) defines responsibilities only for storage physical consistency and the `Prepare-Hidden` core path. It MUST NOT be interpreted as a complete responsibility matrix for all upstream and downstream Owners. Owner G independently owns `ContextVersion`, `Delivery intent`, `Delivery-state projection`, and `Applied decision` under §2.2; a missing or ambiguous G delivery-state/Applied decision MUST keep G-controlled delivery hidden and fail closed. Owner F is limited to read-only downstream index and retrieval projections; F MUST NOT replace, absorb, or adjudicate Owner G's delivery-side hiding or visibility decisions. Owner C's participation in the visibility/recovery adjudication table remains pending and unclaimed under Issue #2914; any path requiring C adjudication MUST remain blocked and fail closed until that issue records an explicit disposition, and C MUST NOT be presumed accepted or silently excluded.

## 3. WAL, checkpoints and crash recovery

### 3.1 Log-before-data ordering

If the backend uses WAL or an equivalent redo log:

1. Every transaction record is framed with transaction identity, ordered log position, record type/length and integrity check.
2. All redo information needed for committed changes MUST reach the configured durable log before the commit record can be acknowledged.
3. The commit record and required log prefix MUST cross the backend's declared durability barrier (for example fsync or equivalent) before a durable success receipt is returned.
4. Data pages may be flushed later only if recovery can reconstruct the committed state from the retained durable log.
5. Log truncation/recycling MUST NOT pass the oldest required recovery, replica, backup or participant checkpoint.

A WAL label or a configured synchronous flag alone is not proof that the storage device, filesystem, virtualized volume or cloud provider honors the promised flush semantics.

### 3.2 Checkpoint and replay order

A checkpoint MUST identify the exact durable log position it represents and be crash-atomic or recoverably staged. The backend MUST:

1. validate database identity, format/version and checkpoint integrity;
2. locate the last valid checkpoint and the contiguous valid log prefix after it;
3. verify log framing, checksums, transaction boundaries and commit markers;
4. redo complete committed transactions in log order;
5. discard/undo incomplete or uncommitted transactions;
6. persist the recovered state and recovery high-water mark before exposing it;
7. retain/replay any log tail needed by replicas, backups or unresolved participants.

A checkpoint is not permission to skip a missing log segment. A gap, inconsistent sequence, invalid checksum or unknown transaction outcome MUST stop affected visibility and require repair/rebuild from an authoritative source.

### 3.3 Partial writes and crash cuts

A transaction is committed only if its complete commit record and required preceding log records satisfy the backend's durable ordering rule. A partial record, torn page, truncated log tail or absent commit marker is not a successful commit. If integrity cannot distinguish committed from uncommitted state, the result is Unknown and the affected records remain hidden pending reconciliation. Corruption MUST NOT be converted into an empty database, a successful rollback claim or an assumed commit. Cross-authority Prepare-Hidden fault adjudication and publication are governed exclusively by §2.4.1.

Restore MUST stage the backup, validate schema and integrity, apply all mandatory authority projections and recovery records, and activate the staged image atomically. Failure before activation leaves the prior live image intact; failure or uncertainty during activation blocks serving until a deterministic recovery path establishes one valid image.

**Bounded recovery readiness (issue #2914 acceptance item A9-4):** `max_recovery_convergence_duration` MUST be explicitly configured as a finite, positive, parseable duration in milliseconds, measured from the start of the node recovery procedure. Missing, zero, negative, non-finite, unparseable or unbounded values are invalid: the node MUST remain not-ready and fail closed; it MUST NOT substitute an infinite wait or skip validation. Before the deadline, readiness requires 100% completeness of all applicable recovery evidence, including partition-cursor reconciliation (its own contract authority), anti-rollback catch-up proof (Forget contract authority), and pending-commit tri-state evidence (`COMMITTED` / `ABORTED` / `UNKNOWN`) for every affected operation. Merely recording tri-state evidence, including `UNKNOWN`, MUST NOT count as recovery convergence or be sufficient for `READY`: `UNKNOWN` is incomplete evidence, not a resolved outcome. While any affected operation has an unreconciled `UNKNOWN` / `UNKNOWN_RECONCILIATION` record, the readiness gate for that affected scope MUST remain non-`READY` (fail-closed). An explicitly isolated scope may be excluded from admission only while its isolation/block is durable and every read, write, index, cache, snapshot, delivery and other visibility path remains blocked; this does not resolve the UNKNOWN record or make that affected scope `READY`. Otherwise, the affected scope remains non-`READY` until every affected operation converges to a determinate terminal outcome and all other required evidence is complete. If the budget expires before completeness reaches 100%, the node MUST remain not-ready, reject normal read/write traffic and emit a timeout diagnostic identifying the incomplete evidence classes. No normal read/write traffic is admitted until the configuration is valid and all required evidence is complete. This clause sets a readiness gate only; it does not redefine cursor order, Forget authority or coordinator decision semantics.


## 4. Durable receipt

### 4.1 Meaning

A **Storage Durable Commit Receipt** attests only that the named physical participant reached the terminal durability state declared by its backend profile. It does not attest semantic validity, authorization, canonical commit, compiler acceptance, index coverage, delivery, application, Forget completion or physical erasure.

The result vocabulary is:

- `COMMITTED`: terminal commit and declared durability barrier are proven;
- `ABORTED`: terminal abort is proven and no write in the transaction is visible;
- `UNKNOWN`: no terminal result can yet be proven. This is a query/reconciliation result, not a durable terminal receipt.

### 4.2 Minimum fields

A terminal receipt MUST contain, at minimum:

| Field | Meaning |
|---|---|
| `receipt_id` | Stable physical receipt identity |
| `gid` | Global transaction identity, or explicit single-resource transaction identity |
| `participant_id` | Stable participant/resource identity |
| `owner_operation_ref` | Opaque reference to the initiating Owner operation; not reissued by Storage |
| `request_digest` | Digest of the immutable participant request/write set |
| `terminal_state` | COMMITTED or ABORTED |
| `storage_commit_ref` | Backend commit identity |
| `durable_log_position` | WAL LSN or backend-equivalent durable position |
| `durability_profile` | Named, versioned flush/replication guarantee actually used |
| `visibility_pointer` | Committed physical version/pointer, if the operation publishes data |
| `authority_observations` | Exact D Fence cursor/generation and I PermissionEpoch references checked, where applicable |
| `backend_epoch` | Backend incarnation/term/configuration reference sufficient to detect stale receipts |
| `integrity_digest` | Integrity binding over the receipt fields |
| `committed_at` | Backend timestamp for audit; not an ordering authority |

The receipt MUST NOT fabricate D commit cursors, D ForgetFence generations, E AcceptedReceipt IDs, F IndexWatermarks, G ContextVersion/Applied IDs, H acknowledgements or I PermissionEpochs. Missing fields that are mandatory for a given operation make the receipt unusable for that operation.

Same GID + same participant + same request digest MUST return the same terminal receipt. Same GID/participant with a different digest MUST conflict. A retry after Unknown MUST query/reconcile the same GID; it MUST NOT invent a new GID to bypass an unresolved outcome.

## 5. Visibility, isolation and read-your-writes

1. Uncommitted and PreparedHidden data MUST NOT be visible to ordinary reads, indexes, caches, Context snapshots or delivery.
2. A write becomes eligible for visibility only after the physical linearization point, durable receipt and all required Owner predicates have been established.
3. The backend profile MUST name its isolation level. Conflicting writes to the same canonical pointer, GID participant or Fence projection MUST serialize or fail with a deterministic conflict. Snapshot isolation is insufficient where write skew or predicate races can violate the declared invariants; the profile must add explicit locking/serializable validation.
4. Read-your-writes is mandatory for the committing session after COMMITTED is returned. Any read routed to another connection, replica or cache MUST either observe at least the receipt's commit position or be explicitly marked stale/unknown and excluded from authoritative decisions.
5. A replica may serve an authoritative read only after its applied position is at or beyond the required commit position and its D Fence/I epoch observations are current. Lag, missing position or uncertain replay fails closed for affected data.
6. A read begun before commit may return the prior committed version according to its declared snapshot. A read begun after a successful commit on the authoritative path MUST NOT return an older version while claiming current/linearizable visibility.

The common Prepare-Hidden publication gate and fault recovery are governed exclusively by §2.4.1; this section does not define a second publication rule.

## 6. Forget Fence projection and anti-rollback

### 6.1 Single authority

AID-2026-089 / merged PR #1232 is the governing direction for this boundary:

- D is the sole logical issuer of ForgetOperation identity/state, typed canonical targets and transitive lineage coverage, Scope coverage, monotonic ForgetFence generation/cursor, canonical suppression and D-domain proof.
- Storage-local Fence rows are derived, rebuildable projections. They MUST NOT allocate an independent sequence/generation/cursor, define target/lineage coverage, authorize reads/publication or declare Forget completion.
- I alone owns authorization, global policy and Global Forget Completion. Physical erasure remains distinct from logical suppression.

**Status: DECIDED — Logical Fence / Cursor authority.**

D is the sole issuer and authority for logical Fence / Cursor values. A Storage projection may only persist and enforce the exact generation / cursor issued by D, together with the necessary typed target / Scope / lineage data. Storage MUST NOT create, issue, advance, or independently sequence logical generations / cursors.

In particular, a local SQLite auto-increment sequence MUST NOT become an independent Fence / Cursor sequence, a second issuer, or a local logical clock inconsistent with D. `authoritative_fence` may only serve as an existing storage-side implementation carrier for the authoritative value issued by D.

The logical fail-closed contract requires rejection when the D-supplied fence sequence is absent; the operation must not proceed by synthesizing or substituting a Storage-local fence value. The caller-supplied authority injection contract requires d_fence_generation, d_commit_cursor and i_permission_epoch to be supplied by the caller, not independently generated or authorized by Storage. AuthoritativeCanonicalFence is merely an observed implementation type name; it is not the normative authority or a required contract type. Positive-value schema CHECK constraints provide an additional safeguard but do not replace the caller-supplied authority contract. The historical symbol FenceAuthorityRequired is not part of this logical contract and must not be treated as a normative implementation-gate requirement.

The `Fence/Cursor single-issuer gate` in `.github/workflows/gates.yml` remains advisory by design. `check_fence_issuer.py` performs a symbol/allowlist static scan; it does not prove runtime issuance behavior or end-to-end fail-closed conformance and therefore is not a required status check. Owner D reviews changes to Fence topology or issuance paths and retains exclusive logical Fence/Cursor issuance authority; the physical storage execution role supplies execution evidence only and must review and resolve scanner failures before accepting affected changes. This review obligation does not change the gate's advisory status.

The single-issuer question is DECIDED per §6.4 Entry 1. Implementation conformance and migration remain separate verification obligations.

### 6.2 Projection freshness and serving gate

Before serving or publishing affected data, Storage MUST establish that its projection covers the latest applicable D Fence snapshot/cursor for the target and source lineage. A missing, stale, corrupt, rolled-back, incomplete or insufficiently scoped projection MUST fail closed. A projection may be rebuilt from D's authoritative source; it may not be rebuilt by guessing from local row order or namespace alone.

Namespace is a partition/scope attribute, not a substitute for typed target identity, source identity, ScopeRefs or transitive lineage. A namespace-wide row cannot silently stand in for a D target/lineage Fence.

### 6.3 Restore and anti-rollback order

A restore or failover MUST NOT expose a pre-Fence image merely because its local database backup is internally consistent. Before any affected read, index swap, Context materialization, queue replay, delivery or publication:

1. recover the physical database and validate its checkpoint/log chain;
2. obtain and validate the latest D-authoritative Fence snapshot/cursor and I-authoritative PermissionEpoch/policy state;
3. compare projection coverage against those authorities and rebuild or quarantine stale projections;
4. validate backup retention-catalog attestation and anti-resurrection bounds per `09-security-governance/forget-anti-rollback-recovery-addendum.md`: `max_backup_retention_ttl` is the Owner I–governed finite positive maximum retention ceiling across all backup/snapshot/archive/legal-hold classes attested by verifiable backup-catalog evidence — any unknown, unbounded, non-positive, or unattested retention class, or any backup whose corresponding non-reconstructive Tombstones have been purged, MUST fail closed (`QUARANTINED`) immediately; the proposed strict inequality `tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` and `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms` (SSOT-6 4-variable inequality; `01-system-architecture/system-boundaries.md` §14.1, Owner G `FGT_FAM_09` + Owner I governance) remains **Pending Joint D/I Ratification** per `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4 (activating as a normative rejection gate only upon explicit joint ratification by Owners D and I); and validate the Owner I–governed anti-rollback Witness required by the active deployment profile (`LocalHardwareWitness` for Phase 1 Local-first offline mode or `CloudExternalWitness` for online/multi-device mode);
5. expose only after every required gate is current; otherwise remain unavailable for affected data.

**Phase 1 Dual Anti-Rollback Witness Profiles (Owner I–governed):**
- **`LocalHardwareWitness` (Phase 1 Local-first offline profile):** Anchors the monotonic high-water mark in a device-local hardware root of trust (TPM 2.0 NV monotonic counter, Secure Enclave, or hardware-backed anti-rollback OS Keychain) strictly outside `brain.sqlite` and outside the DB backup/snapshot/restore domain. Enables offline local Forget progression and local restore verification without deadlocking on cloud connectivity. **Failure/degradation boundary & Offline Sync Lease contract:** when cross-device cloud sync is enabled, Owner I MUST issue an explicit finite positive integer configuration `max_offline_witness_sync_lease_ms` (`> 0`; missing, zero, negative, non-finite, or unbounded values MUST fail closed before entering cloud-synced offline mode). Lease elapsed time starts at the last authenticated `CloudExternalWitness` sync checkpoint and MUST be measured against a non-rollbackable monotonic clock or hardware tick counter bound to the hardware root of trust (wall-clock adjustments MUST NOT extend the lease; unverifiable monotonic time across reboot/power-loss expires the lease). Lease issuance, renewal, and revocation occur exclusively via authenticated `CloudExternalWitness` reconciliation governed by Owner I. If the OS Keychain cannot guarantee monotonic rollback resistance, if hardware trust root is reset/unavailable, or if the offline sync lease expires or is unverifiable without cloud reconciliation, restore activation, affected/protected reads, writes, publication, index rebuild, and delivery MUST all fail closed (`QUARANTINED`).
- **`CloudExternalWitness` (Online / multi-device profile):** External independent Witness service governed by Owner I outside the local host and backup/restore domain; required for cross-device rollback verification and global Forget completion. Hardware and Cloud Witness profiles MUST NOT impersonate each other; offline local Forget records a pending reconciliation obligation toward `CloudExternalWitness` upon reconnect. For Global Forget Completion across cloud-synced devices, Owner I MUST NOT declare Global Forget Completion while any governed device holds an unexpired, unreconciled offline sync lease (`max_offline_witness_sync_lease_ms`): completion MUST wait until every active lease holder either reconciles and attests the Forget fence or its bounded lease has expired/been revoked (device-local affected paths fail closed upon lease expiry).

A backup's own monotonic counter, same-disk DB row, or witness copy recovered from the same rollback domain MUST NEVER substitute for either Witness profile. Multi-node quorum key lifecycle remains Phase 2.

### 6.4 Decision register — Owner Ruling 2026-12-01

The entries below are decision-level statuses granted by the Owner ruling and do not change the document-level frontmatter status (`Draft` / `Unverified`) or any checkpoint evidence verdict.

**Entry 1 — Logical Fence / Cursor single issuer**

| Field | Value |
|---|---|
| Decision | D is the sole logical Fence/Cursor issuer. Storage persists D-issued Fence/Cursor values and enforces them; it never mints, increments, reconstructs, substitutes or renumbers them. No local SQLite `AUTOINCREMENT` sequence, implicit `rowid` or any other storage-local monotonic counter may serve as the source of an externally visible Fence or Cursor. Such local values may exist only as opaque, non-authoritative physical bookkeeping (row identity, page/record addressing); they MUST NOT be exposed in the wire/idempotency/receipt contract and MUST NOT be interpreted as logical authority by any consumer, replica, rebuild or restore path. |
| Status | DECIDED |
| Source | Owner Ruling 2026-12-01 §4 |
| Scope of the decision | Settles the logical Fence/Cursor single-issuer authority across §2.1, §2.2 (D canonical commit), §6.1, SC-11, SC-14 and the addendum's D/I Authority Validation & Storage Atomic Coordination Protocol. D alone issues logical Fence/Cursor values; Storage only persists and enforces supplied authoritative values. |
| What remains open | Physical migration of the existing Storage-local `canonical_forget_fences` table and the event-store `forget_fence` / `next_seq` path is an implementation item, not decided here. The ruling decides the authority, not the migration mechanics. |

**Entry 2 — FTS5 lexical index admission**

| Field | Value |
|---|---|
| Decision | FTS5 is permitted to be merged as an external-content index (SQLite FTS5 `content=` table over canonical storage, not a second source of truth) together with concurrency testing. It stays derived and rebuildable; it MUST NOT become a source of truth, MUST NOT supply Fence/Cursor/F watermark values and MUST fail closed on stale or behind-fence index state. |
| Status | TO_VALIDATE |
| Source | Owner Ruling 2026-12-01 §4 |
| Scope of the decision | Permits external-content FTS5 integration and concurrent testing only. Promotion condition: FTS5 automatically promotes to `DECIDED` only after all three condition groups have passed: (1) `SC-04..SC-18`; (2) `TAB-G1..G5`; and (3) Forget erasure consistency. These are three independent required condition groups; all must pass. `TAB-G1..G5` is the ruling's gate set and this document does not define or reinterpret it. This decision does not mark any checkpoint as passing or establish any evidence result. |
| What remains open | Everything else about retrieval/index is out of scope here, including engine choice beyond the bounded local lexical channel, ranking, Tantivy and PostgreSQL FTS. |

## 7. Owner boundaries and cross-domain joins

| Domain | Owns | Storage may do | Storage MUST NOT do |
|---|---|---|---|
| D — canonical commit and Forget | Canonical identity/version/lifecycle, D commit cursor/outbox identity, ForgetOperation/Fence generation and D-domain proof, authoritative producer admission ledger/barrier semantics, and canonical publication eligibility (final D fence/registration decision and PublicationReceipt semantics; cross-authority visibility publication gate remains partitioned across D, I, Coordinator, and Storage per §2.4) | Atomically persist D's supplied values; enforce validated D Fence projections; return physical receipts | Storage MUST NOT mint canonical identity/cursor/Fence generation; Owner D alone MUST issue them. Storage MUST NOT redefine lineage or issue canonical or Forget proof |
| E — compiler | Accepted receipt, compiler state, producer execution lifecycle (attempts, leases, derivations, dependency registration, compiler-internal admitted-work workflow, publication enforcement) and compile intent | Persist E's supplied state/receipt/outbox atomically in E's transaction | Treat E acceptance as D canonical commit; mint E receipt semantics; publish on E's behalf |
| F — retrieval/index | Index generation, scan watermark, coverage and retrieval result | Persist index/checkpoint data and enforce visibility gates | Advance F watermark or claim scanned coverage from a Storage commit receipt |
| G — context/delivery | ContextVersion, delivery intent/projection and Applied decision | Persist G records/receipts; hide prepared or stale versions; expose recoverable reads | Issue Delivered, Accepted-by-Adapter or Applied; infer Applied from durable storage |
| H — protocol | Wire/transport/ACK evidence | Persist supplied evidence references | Mint H ACK or protocol state |
| I — security/governance | Authorization, PermissionEpoch, retention/global Forget policy and Global Forget Completion | Persist/validate supplied decision and epoch references | Authorize, waive policy or issue global completion |
| Physical storage execution role | Physical transaction, durability, log/recovery, replica/backup/restore and physical visibility | Provide physical facts and enforcement mechanisms under Owner D's logical Fence/Cursor authority and Owner I's independent authorization | Become a competing domain authority |

Cross-domain receipts MUST join by stable references and digests, not by overloading one namespace. A physical COMMITTED receipt proves only the physical participant; the relevant Owner resolves its semantic state after crash. For Prepare-Hidden, §2.4.1 exclusively governs UNKNOWN reconciliation and publication.

## 8. Review checkpoints and evidence classification

**Interpretation:** PASS on a `DOCUMENTED_ONLY` row means only that this candidate states a falsifiable clause. It is not Owner acceptance or Gate A conformance. FAIL on an `EVIDENCE_REQUIRED` row means the repository currently lacks the required physical proof; a future PASS requires reproducible, exact-version evidence and affected Owner acceptance.

| ID | PASS / FAIL checkpoint | Class | Candidate result |
|---|---|---|---|
| SC-01 | PASS iff the single-resource write set includes immutable payload/version, CAS pointer, Owner cursor reference, idempotency result, Owner outbox and receipt in one transaction; FAIL if any required item can commit independently. | DOCUMENTED_ONLY | PASS — clause documented; backend not proven |
| SC-02 | PASS iff conflict/validation/abort leaves no partial visible write or success receipt; FAIL if any subset leaks. | DOCUMENTED_ONLY | PASS — clause documented; backend not proven |
| SC-03 | PASS iff the physical linearization point is the durable commit (or accepted coordinator terminal decision); FAIL if prepare, enqueue or response construction is treated as commit. | DOCUMENTED_ONLY | PASS — clause documented; backend not proven |
| SC-04 | PASS iff WAL/log framing, log-before-data ordering, commit marker and durable flush are demonstrated under the declared backend profile; FAIL if receipt precedes the required durability barrier. | EVIDENCE_REQUIRED | FAIL — no fault-injection / device-flush proof |
| SC-05 | PASS iff checkpoint position, checkpoint atomicity and replay of the contiguous valid committed log prefix are demonstrated; FAIL if truncation can discard required recovery data or skip a gap. | EVIDENCE_REQUIRED | FAIL — no checkpoint/replay proof |
| SC-06 | PASS iff torn/partial records and incomplete transactions are discarded or quarantined, corruption fails closed, and restore activation is crash-safe; FAIL if ambiguous state is exposed. | EVIDENCE_REQUIRED | FAIL — no crash-cut / torn-write / restore proof |
| SC-07 | PASS iff the receipt contains every applicable minimum field and distinguishes COMMITTED, ABORTED and UNKNOWN; FAIL if a receipt overclaims an Owner fact or omits required binding. | EVIDENCE_CLOSED | PASS — CLOSED — TAB-001; TEC-006; SC-07 |
| SC-08 | PASS iff same GID/participant/digest replays the same receipt and a changed digest conflicts; FAIL if retry creates duplicate or conflicting terminal state. | EVIDENCE_CLOSED | PASS — CLOSED — TAB-001; TEC-006; SC-08 |
| SC-09 | PASS iff the backend isolation profile is explicit and conflicting operations serialize or deterministically conflict; FAIL if a declared invariant admits write skew/race. | EVIDENCE_CLOSED | PASS — CLOSED — TAB-001; TEC-006; SC-09 |
| SC-10 | PASS iff read-your-writes and post-commit visibility hold on every authoritative read path, and replicas prove applied position/current Fence before serving; FAIL if stale/prepared data is reported current. | EVIDENCE_REQUIRED | FAIL — no replica/visibility proof |
| SC-11 | PASS iff D remains the only logical Fence issuer and Storage projection carries D's exact cursor/generation without a local sequence; FAIL if Storage allocates or advances Fence authority. | EVIDENCE_PARTIAL | PARTIAL — `AuthoritativeCanonicalFence` supplies D-issued values and a missing sequence fails closed; `python -X utf8 scripts/ci/check_fence_issuer.py` exits 0. The static scan is not runtime proof; a reproducible SC-11 projection/conformance test result and applicable Owner acceptance remain missing. |
| SC-12 | PASS iff missing/stale/corrupt/underscoped projection blocks affected read/publication and rebuild uses D authority; FAIL if local namespace/sequence is treated as sufficient. | EVIDENCE_REQUIRED | FAIL — no end-to-end fail-closed proof |
| SC-13 | PASS iff restore validates latest D Fence and I PermissionEpoch plus required independent anti-rollback anchors before exposure; FAIL if a pre-Fence backup can resurrect data. | EVIDENCE_REQUIRED | FAIL — no anti-rollback / restore proof |
| SC-14 | PASS iff D owns canonical identity, cursor and outbox semantics and Storage only persists the exact values supplied by D; FAIL if Storage independently creates, substitutes or advances canonical identity or cursor authority. | DOCUMENTED_ONLY | PASS — the authority boundary is documented and falsifiable only. This is not Owner acceptance, implementation conformance, or evidence closure. Owner D exact-version acceptance and physical storage conformance evidence remain unverified. Historical references TAB-001 and TEC-006 do not establish current conformance. |
| SC-15 | PASS iff E owns Accepted state, compiler state and compile intent, and physical atomicity is guaranteed only within the boundary declared by E; FAIL if Storage independently declares or advances E-owned acceptance or compiler state. | DOCUMENTED_ONLY | PASS — the ownership and atomicity boundary is documented and falsifiable only. This is not Owner acceptance, implementation conformance, or evidence closure. E acceptance remains unverified. Historical references do not establish current conformance. |
| SC-16 | PASS iff G owns ContextVersion, delivery and Applied semantics; FAIL if any Storage receipt is interpreted as Delivered, Accepted or Applied without G's authoritative decision. | DOCUMENTED_ONLY | PASS — the ownership boundary is documented and falsifiable only. This is not Owner acceptance, implementation conformance, or evidence closure. G acceptance remains unverified. Historical references do not establish current conformance. |
| SC-17 | PASS iff cross-resource GID participants have stable identity, durable prepare/terminal records, deterministic replay and a single accepted terminal-decision authority; FAIL if independent stores are assumed atomic. | EVIDENCE_REQUIRED | FAIL — COC/GID protocol not frozen or proven |
| SC-18 | PASS iff backup, replica rollback, failover and recovery meet a declared RPO/RTO profile with repeatable evidence; FAIL if production durability is inferred from unit tests or WAL configuration alone. | EVIDENCE_REQUIRED | FAIL — no workload/production recovery evidence |

**Count:** 18 checkpoints; 6 `DOCUMENTED_ONLY`; 3 `EVIDENCE_CLOSED`; 1 `EVIDENCE_PARTIAL`; 8 `EVIDENCE_REQUIRED`. `DOCUMENTED_ONLY` means only that a falsifiable clause is documented. `EVIDENCE_PARTIAL` records limited source/static-scan evidence and does not constitute runtime implementation conformance, complete evidence closure, or Gate A conformance. The 8 `EVIDENCE_REQUIRED` rows remain deliberately FAIL at this candidate baseline. No row constitutes a Gate A PASS.

**Evidence attribution clarification — SC-11/14/15/16**

The `DOCUMENTED_ONLY` status of SC-14, SC-15 and SC-16 means only that their respective authority and ownership clauses are documented and falsifiable. SC-11 is `EVIDENCE_PARTIAL` and has limited source/static-scan evidence, not complete runtime conformance evidence. TAB-001 and TEC-006 are historical references; they do not establish current implementation conformance for SC-14, SC-15, or SC-16, and do not constitute Owner acceptance.

The corresponding TAB-001 evidence blocks remain `EVIDENCE_REQUIRED` until their implementation evidence is independently attributed to the applicable checkpoint and verified. A file mapping, historical evidence reference, implementation declaration, or Owner authority ruling does not independently close a checkpoint.

No evidence block under review may be treated as closed by virtue of its presence in the manifest.

For FTS5 promotion, every checkpoint in `SC-04..SC-18`, every required `TAB-G1..G5` condition, and Forget-erasure consistency must independently satisfy its applicable evidence and acceptance criteria. `DOCUMENTED_ONLY` is not a passing substitute for evidence closure.

## 9. Explicit non-claims and closure evidence

This document does not claim: a selected Phase 2 / server-side backend; runtime SQLite conformance for `SQLiteDurabilityProfile-V1`; frozen COC or JF-10; cryptographic issuer/signature/key lifecycle; consensus membership or quorum; cross-database atomicity; power-loss durability; multiprocess linearizability; production backup/restore; RPO/RTO; or Owner acceptance.

To change an evidence-required row to PASS, the evidence package must pin the exact code/configuration/backend and test environment; provide reproducible crash cuts before/during/after prepare, commit, flush, checkpoint, replica apply and restore activation; include duplicate/concurrent requests and digest mismatch; verify read paths and replica lag; restore a pre-Fence backup and prove no resurrection; retain raw logs/results; and record applicable Owner (D/E/F/G/I) acceptance plus physical storage conformance evidence for each affected boundary (no tenth Owner outside Owners A–I).

### Current source-level discrepancy requiring explicit disposition

The logical consistency concern is that Storage-local canonical_forget_fences and locally generated sequence values must not become an independent logical Fence authority. Likewise, an event-store-local forget_fence projection or next_seq mechanism must not independently establish canonical Fence authority. These concerns are governed by the separation between logical authority and physical persistence: D remains the sole logical Fence/Cursor issuer, while Storage and event-store responsibilities remain limited to their respective persistence and projection contracts. The existence or behavior of a physical projection does not establish conformance with the logical authority contract.

### Existing architecture conflict and migration governance

The following architecture conflicts remain OPEN and MUST NOT be represented as resolved by this contract:

| Conflict | Architecture-level discrepancy | Current governance status |
|---|---|---|
| CF-007 | D logical atomicity and authority requirements versus physical Storage realization, including transaction atomicity and crash/failover/restore evidence | OPEN — exact responsibility boundaries, physical engine/profile and conformance evidence remain unresolved |
| CF-008 | Local Forget suppression versus globally established Forget completion, including inventory, barriers, evidence joins and restore proof | P0 OPEN — D/I/Storage coordination and closed-world completion evidence remain unresolved |
| CF-014 | SQLite local versus PostgreSQL server storage profile and deployment topology | OPEN — representative workload, atomicity, high availability, backup/restore and operational comparison remain unresolved |

The existing Storage-local Fence projection and event-store-local sequence generation migration remains an implementation item, not a decided migration mechanism. The authority ruling determines who may issue logical Fence/Cursor values; it does not establish that physical migration has completed or authorize its execution. Physical migration, engine/profile selection and remediation MUST retain their respective conflict and acceptance gates and require separate explicit authorization. Historical authority provenance MUST be preserved; unverifiable records MUST NOT be silently promoted into authoritative records. None of CF-007, CF-008 or CF-014 is closed by this document.

### Review disposition

- Candidate source completeness: submitted for review.
- Owner D logical authority acceptance: the D logical Fence/Cursor single-issuer decision is DECIDED per §6.4 Entry 1; remaining D-owned canonical commit, admission and publication contract acceptance remains PENDING.
- Storage physical execution conformance and Owner A evidence-package coordination/acceptance governance: PENDING.
- Owner I independent authorization acceptance and physical storage conformance evidence under D/I governance: PENDING.
- E / G consumer acceptance: PENDING where their transaction and visibility boundaries are affected.
- CF-007: OPEN; CF-008: P0 OPEN; CF-014: OPEN.
- Physical migration and remediation: NOT COMPLETED; separate authorization required.
- Normative approval: NOT CLAIMED.
- Runtime/validator changes: NONE.
- Merge, Issue closure, implementation and production activation: NOT AUTHORIZED by this document.


## Atomic Producer-Admission, Fence & Publication Addendum — Candidate Contract (2026-11-30)

**Status: CANDIDATE ADDENDUM — D-ISSUER SUBSET DECIDED per §6.4 Entry 1; REMAINING ACCEPTANCE PENDING.**

This addendum does not supersede or modify the document frontmatter status (`Draft/Unverified`). It defines the required consistency contract, not a claim of verified implementation. The D-issuer subset is now `DECIDED` per §6.4 Entry 1; the remaining addendum contract, Owners E/I acceptance (with physical storage conformance evidence), implementation remediation and evidence remain candidate.

### Core atomicity and authority-validation pointers

Core atomicity, authority validation, linearization and visibility requirements are defined once in §§2.1–2.4.2. This addendum does not create a parallel transaction or publication state machine; the remaining clauses are limited to implementation discrepancies, migration/remediation, evidence mapping and acceptance status.

### D/I Authority Validation & Storage Atomic Coordination Protocol

The D/I issuance and validation boundary is defined by §§2.2, 2.4.2 and §6.4 Entry 1: D alone issues Fence/Cursor, I independently issues PermissionEpoch, and Storage only persists/enforces supplied values. This subsection does not override the common publication gate in §2.4.1; protocol acceptance and implementation evidence remain separate verification obligations.

### Known Implementation Discrepancy Remediation Plan

The following implementation discrepancies MUST be remediated before implementation acceptance:

**1. Storage-local canonical Fence projection and sequence generation**

- Remove any behavior that independently establishes or advances canonical logical Fence authority.
- Convert the storage path into validation and atomic persistence of D-issued Fence values.
- Reject conflicting, stale, or non-authoritative inputs without silently repairing them.
- Preserve transaction-level serialization and rollback guarantees.
- Add migration and recovery tests proving existing records cannot be reinterpreted as newly issued authority.

**2. Event-store-local Fence projection and sequence generation**

- Remove locally generated logical sequence authority from `forget_fence` and `next_seq`.
- Obtain Fence/Cursor values exclusively from D.
- Validate I-issued PermissionEpoch independently before publication.
- Persist the supplied authoritative values atomically with their associated records.
- Define an explicit migration for existing locally generated sequence values; never silently promote them into D-issued authority.
- Verify crash recovery, concurrent admission, rollback, and stale-authority rejection.

Migration MUST preserve historical evidence, identify records whose authority provenance cannot be established, and prevent unverifiable records from being silently accepted as authoritative.

### SC-04/05/06/10/12/13/17/18 Evidence Closure Mapping

All eight checks remain `EVIDENCE_REQUIRED` and MUST continue to return `FAIL` until their corresponding evidence packages are durably recorded and independently reviewable.

| Check | Required evidence closure |
|---|---|
| SC-04 | Crash during admission and publication; atomic rollback evidence |
| SC-05 | Durable flush and restart recovery evidence |
| SC-06 | Concurrent Fence validation and publication linearization evidence |
| SC-10 | Multi-replica ordering and convergence evidence |
| SC-12 | Stale Fence and PermissionEpoch rejection evidence |
| SC-13 | Snapshot recovery and authority provenance preservation evidence |
| SC-17 | Rollback and replay resistance under crash/recovery testing |
| SC-18 | Anti-regression and anti-rollback evidence across replicas and restored backups |

Each evidence package MUST contain the test procedure, environment and version identifiers, reproducible execution results, relevant logs or durable snapshots, failure-case results, and reviewer-verifiable artifact references.

Passing unit tests, source inspection, simulated results, or an implementation assertion alone MUST NOT close these checks.

**Acceptance Boundary:** This addendum becomes normative only after explicit acceptance of its remaining scope by Owners D, E, and I (with physical storage conformance evidence under D/I governance; no tenth Owner outside Owners A–I). The D-issuer subset is already `DECIDED` per §6.4 Entry 1. All other addendum acceptance, implementation claims, remediation and eight evidence gates retain their existing candidate and verification status.

## 10. Owner Ruling References — Logical Fence/Cursor Authority and FTS5 Admission (2026-12-01)

The authoritative decision records for logical Fence/Cursor issuance and FTS5 admission are maintained exclusively in §6.4:

- Logical Fence/Cursor single-issuer authority: §6.4 Entry 1.
- FTS5 external-content index admission and promotion conditions: §6.4 Entry 2.

This section is a navigation reference only. It does not establish an independent ruling, modify any checkpoint evidence verdict, or authorize implementation claims beyond the decision records in §6.4.

Any implementation, migration, evidence-closure, or promotion claim MUST satisfy the applicable checkpoint and evidence requirements independently.

## Implementation mapping

The mapping identifies verified storage, authority, commit, and admission entry points without asserting unverified backend conformance.

| Spec concern | Contract surface | Authority boundary | Conformance status |
|---|---|---|---|
| Physical commit and durable receipt | Storage physical commit, request, and receipt contract | Physical storage execution role under Owner D logical Fence/Cursor authority and Owner I independent authorization; Owner A coordinates one exact-version evidence package and acceptance governance | Contract-defined; implementation conformance requires independent verification |
| SQLite authoritative canonical Fence projection | Authoritative canonical Fence injection and persistence contract | Caller-supplied D authority; Storage must not independently issue logical Fence values | Contract-defined; implementation conformance requires independent verification |
| Event-store Fence and restore projection | Event-store Fence projection and restore-gate contract | Projection and restore responsibilities must preserve D-issued logical authority | Contract-defined; implementation conformance requires independent verification |
| Forget Fence persistence | Forget Fence persistence and retrieval contract | Persistence must preserve the authoritative Fence supplied by the logical authority owner | Contract-defined; implementation conformance requires independent verification |
| Canonical commit identity | Canonical commit identity and reference contract | Owner D owns canonical identity, version/lifecycle semantics, commit cursor and canonical-change identity; Owner B retains ActorRef/ScopeRef stable-type and domain-reference semantics | Contract-defined; implementation conformance requires independent verification |
| Producer admission and publication gate | Producer admission, final publication gate, and canonical commit issuance contract | Owner D owns the producer admission ledger, admission barrier, and canonical publication eligibility (final D fence/registration decision and PublicationReceipt semantics); Owner E owns Accepted receipt, compiler state, compiler-internal admitted-work lifecycle and compile intent; Owner I owns independent policy-domain authorization, PermissionEpoch, and JF-10 coordinator-decision authority; Coordinator commits the durable terminal decision and Storage supplies agreed physical visibility-pointer gating and durable receipts per §2.4 | Contract-defined; implementation conformance requires independent verification |
| Memory publication and idempotency | Version preparation, publication, and idempotency resolution contract | Publication and idempotency responsibilities under the Owner A–I responsibility model | Contract-defined; implementation conformance requires independent verification |

## Deviations

D is the sole logical Fence/Cursor issuer (DECIDED). FTS5 is TO_VALIDATE, not DECIDED.

| Spec statement | Governance status (authoritative decision / implementation observation) | Deviation class (NONE / PARTIAL / DIVERGENT) | Basis |
|---|---|---|---|
| D is the sole logical Fence/Cursor issuer; Storage only projects D-issued authority | DECIDED target (not an implementation claim): D remains the sole logical Fence/Cursor issuer; Storage MUST only persist/project D-issued authority, subject to I's independent authorization. Missing or stale authority MUST fail closed. Physical migration/remediation: NOT COMPLETED; implementation conformance: TO_VALIDATE; separate authorization required. | NONE | Owner Ruling 2026-12-01; authoritative canonical Fence injection and persistence contract; D remains the sole logical Fence/Cursor authority. |
| Physical commit and receipt require atomic persistence | Implementation observation: Storage exposes commit and receipt abstractions; backend durability conformance is unverified | PARTIAL | Physical commit, commit request, and durable receipt contract; Storage persistence responsibility. |
| Forget Fence projection must prevent rollback and unauthorized visibility | Implementation observation: Event-store exposes projection, namespace fencing, and restore gate | PARTIAL | Event-store Fence projection, namespace fencing, and restore-gate contract; preservation of D-issued logical authority. |
| FTS5 search backend remains TO_VALIDATE pending full checkpoint closure | Implementation observation: TO_VALIDATE; no conformance evidence for SC-04..SC-18, TAB-G1..G5 or Forget erasure consistency | PARTIAL | NOT VERIFIED |
| Canonical commit and admission participate in publication control | Implementation observation: Canonical commit validation and publication gates are exposed | PARTIAL | Canonical commit identity contract; producer admission and final publication gate contract; D-issued logical authority remains authoritative. |

## Unimplemented items

FTS5 remains unaccepted until every specified checkpoint and Forget erasure consistency condition is validated.

| Item | Why not implemented | Owner of the gap | Blocking milestone |
|---|---|---|---|
| FTS5 conformance validation across SC-04..SC-18 | No verified test or acceptance evidence supplied | Architecture Owner | MO-4 |
| FTS5 conformance validation across TAB-G1..G5 | No verified test or acceptance evidence supplied | Architecture Owner | MO-4 |
| FTS5 Forget erasure consistency validation | No verified evidence of complete erasure across indexed and persisted representations | D | MO-4 |
| Backend crash-recovery, power-loss, restore, and production durability acceptance | Document explicitly remains Candidate; backend conformance is not established | Storage physical execution function; Owner A coordinates the exact-version evidence package and acceptance governance | MO-4 |

## Responsible Owner

Ownership follows Owner Ruling 2026-12-01; implementation evidence identifies verified entry points, not independent authority transfers.

| Area | Responsible Owner | Evidence of ownership |
|---|---|---|
| Logical Fence and Cursor issuance | D | Owner Ruling 2026-12-01; §6.4 Entry 1 |
| Storage physical transaction and SQLite projection | Storage physical execution function; Owner A coordinates exact-version evidence-package and acceptance governance | Physical storage execution responsibility operates under Owner D logical Fence/Cursor authority and Owner I independent authorization; Owner A coordinates one exact-version package per the storage acceptance governance record |
| Canonical commit identity and lifecycle | D | D owns canonical identity, version/lifecycle, commit cursor and canonical-change identity; responsibility matrix assigns canonical commit/lifecycle to D |
| Producer admission and publication gate | D / I / E (partitioned per §2.4; Storage supplies physical visibility-pointer gating only) | D owns producer admission ledger, admission barrier, and canonical publication eligibility (final D fence/registration decision and PublicationReceipt semantics); I owns independent policy-domain authorization, PermissionEpoch, and JF-10 coordinator-decision authority (with Coordinator durable terminal decision per §2.4); E owns Accepted receipt, compiler state, compiler-internal admitted-work lifecycle and compile intent; Storage supplies agreed physical visibility-pointer gating and durable receipts with zero domain adjudication authority |
| FTS5 validation and acceptance | Architecture Owner | Owner Ruling 2026-12-01 |
| Contract text and candidate status | ARCH_DOC | Owner Ruling 2026-12-01 |

## Architecture convergence addendum — Single-UoW and SC-13 Restore Forget Authority Alignment (2026-12-05)

**Status:** normative requirements proposed; Acceptance and implementation evidence from Owner D, Owner I, and the physical storage execution role remain OPEN. This document remains Candidate. No backend, crash/power-loss, restore or production durability conformance is asserted. No implementation or default is promoted.

### Single-UoW physical boundary

The Single-UoW canonical write set and authority boundary are defined in §§2.1–2.3. This addendum retains only the operation-specific read–check–write order and acceptance criteria below; it does not create a second Prepare-Hidden state machine, whose visibility and fault adjudication are governed exclusively by §2.4.1.

Required read–check–write order: (1) bind actor, operation, digest and Scope; (2) durably register ProducerWork and increment its barrier before any matching compile-outbox visibility; (3) independently read D and I authoritative anchors; (4) enter the serialization boundary and revalidate both authorities plus Scope, target set, digest, expected heads and domain invariants at the linearization point; (5) atomically commit canonical writes, head changes, required lifecycle records, producer/barrier accounting, commit receipt and outbox intent; (6) expose canonical state/outbox intent only after durable commit. Any D/I change racing with the write must serialize before it or reject the operation. If this cannot be proven, fail closed.

For cross-resource prepared operations, visibility and crash outcomes follow §2.4.1: no partial canonical version, commit cursor, accepted event or outbox item may be exposed before the durable commit decision. Independent writes without a proven recovery protocol are not Single-UoW.

Before commit, any failure MUST roll back canonical writes, head movement, cursor allocation, event acceptance and outbox visibility. ProducerWork/barrier accounting must roll back with the unit or be durably resolved as rejected/aborted; a rolled-back operation consumes no CanonicalCommitCursor. Post-commit idempotent retries follow §2.1. An event is canonically accepted only when immutable payload identity/digest is bound to the committed operation and durable outbox intent. Delivery/ACK is not canonical acceptance and does not prove downstream application or Forget completion.

### D/I admission and visibility criteria

| Requirement | PASS criterion | FAIL criterion | Required consequence |
|---|---|---|---|
| #1130 ProducerWork admission | Every visible compile-outbox event has durable ProducerWork registration and matching barrier increment established before visibility in the same UoW | Event visible without registration/count, or barrier passes while work is unaccounted | Reject publication; no canonical visibility |
| #1132 publish_prepared | Every successful publication is bound to current D/I proofs, exact operation digest and Single-UoW commit receipt | Direct/alternate call exposes prepared content without commit gate | Deny publication; prepared state grants no authority |
| #1133 write_revision | Every canonical revision is written only within authorized Single-UoW and atomically linked to current D/I proofs, head transition and receipt | Revision persists or becomes visible without commit authorization | Treat as non-canonical; do not expose as committed MemoryVersion |
| #1139 canonical identity vs Scope filtering | Canonical identity returns the complete immutable version only when authorized; filtered output has a distinct non-canonical view identity | Scope-filtered, redacted or partial content is returned under canonical MemoryVersion identity/digest | Reject response; do not cache/index/publish as canonical |

A prior proof, prepared state, local sequence, successful transport delivery or Storage-local fence row is not a substitute for commit-time D/I revalidation. Proof must bind the exact operation, payload digest, actor, Scope and target set. The Storage serialization point must prevent a stale proof racing with an authority update.

### SC-13 — Restore Forget Authority Alignment

**Authority split.** Restore MUST preserve authority ordering that existed outside the backup. D is the sole issuer of logical ForgetOperation identity/state and ForgetFence generation/cursor. I independently issues authorization/revocation policy and PermissionEpoch. Storage-local fence tables, restore manifests and backup metadata are read-only projections/evidence; none can issue, advance or prove D or I authority. A locally self-consistent fence database is insufficient to establish freshness.

**Independent monotonic anchors.** Before restore activation, obtain independently verifiable current monotonic anchors from D and I, each bound to the relevant Brain/tenant/namespace and authority lineage. D covers authoritative ForgetFence generation/target-set lineage; I covers PermissionEpoch/revocation lineage. They MUST remain independent and cannot be derived from each other, a Storage sequence or the backup being restored. The backup carries last-known D/I anchor references and the identity/digest of its projection solely as comparison evidence.

**Reject stale or conflicting backups.** Compare backup D and I references independently with current authoritative anchors before activation. If either reference is behind, missing, unverifiable, from another lineage/namespace, or inconsistent with the backup projection, reject activation. If either backup claims an anchor ahead of or conflicting with current authority, reject and require authoritative reconciliation; a larger number is not proof. If either authority is unavailable or cannot prove monotonicity/lineage, remain inactive and fail closed. A stale local projection MUST NOT be repaired by trusting its own maximum sequence or replaying only its own rows.

**Projection, activation and path integrity.** Before activation, Storage MUST validate that backup identity, manifest, content digest, D/I anchor references, fence projection, tenant/namespace, schema/format generation, restore target and resolved storage path all refer to the same exact artifact and generation. Any mismatch, substitution, ambiguous path resolution or metadata/content disagreement rejects activation. Activation is one gated state transition: validated artifact and path metadata become active together, or neither does. A path/metadata update cannot activate an unvalidated backup; an activation record cannot point to an artifact other than the one whose digest and anchors were checked.

**Pre- and post-activation suppression gate.** Before activation, the restore target is unavailable for canonical reads or publication. After activation, the restored local fence projection remains non-authoritative until reconciled against both current anchors and proven to cover D ForgetFence lineage and I PermissionEpoch/revocation lineage through their respective authoritative high-water marks. Until then, all affected operations MUST remain fenced: the first read, retrieval/search exposure, compile/publication, index or projection materialization, and Context assembly/delivery. Canonical mutations are likewise prohibited on the activated but unreconciled target: revision writes, aggregate-head changes, lifecycle transitions, deletion, ProducerWork/outbox emission and administrative writes. Only the isolated recovery and reconciliation operations required to establish dual-authority coverage may act on that target. This applies immediately after activation and **before any manual re-projection, rebuild, cache warm-up or operator-triggered reconciliation**. Later manual projection cannot retroactively make earlier exposure safe.

**Deterministic outcomes.** SC-13 PASS requires both independent current anchors; matching lineage/namespace; no stale or conflicting backup reference; matching artifact/path/metadata identity; atomic activation with validated path metadata; and blocked exposure until projection coverage is proven for both authorities. SC-13 FAIL includes a missing/unverifiable anchor, stale/conflicting reference, local-only self-validation, artifact/path mismatch, partial activation, or exposure before dual-authority alignment. FAIL means reject/quarantine restore, keep reads/publication disabled, and require Owner D and Owner I authoritative reconciliation, preserving Owner D's logical Fence/Cursor authority and Owner I's independent authorization authority, plus physical storage execution-role recovery evidence. No fallback to a locally generated sequence is permitted.

**Acceptance and evidence remain OPEN.**
- **Owner D:** confirm D anchor identity, scope/lineage semantics, ForgetFence high-water proof and reconciliation criteria.
- **Owner I:** confirm independent PermissionEpoch/revocation anchor, scope/lineage semantics and reconciliation criteria.
- **Physical storage execution role:** demonstrate atomic activation/path metadata binding, stale/conflict rejection, crash/power-loss recovery, backup/restore behavior and fail-closed gating with reproducible evidence.
- **Architecture Governance:** resolve cross-owner conflicts, record acceptance and authorize any status promotion. Until all required owners accept and evidence is independently reviewed, SC-13 remains OPEN; no production durability or restore-safety claim is authorized.

## Bug-07 closure — independent control plane, lock and catch-up proof

D alone issues/advances monotonic ForgetFence. Owner I governs and audits the independent anti-rollback control plane (`LocalHardwareWitness` in Phase 1 Local-first offline mode; `CloudExternalWitness` in online/multi-device mode per §6.3) that anchors every effective D fence outside the protected database and backup/restore set. I MUST NOT mint, advance or repair D's fence. Each I anchor binds authenticated D issuer/lineage, tenant, partition, exact target scope, target-set digest, D fence reference, profile identity, integrity and audit time; it is independent of every sequence in the restored database.

Forget progression, restore, and any rebuild/write that can expose the same target serialize on `(TenantId, PartitionId, ForgetTargetScopeDigest)`. The lease binds owner, scope and expiry; every protected commit/exposure validates it is current. Expiry/crash does not release the deny barrier. A successor fences the stale holder, rereads D and I anchors, reconciles in-flight work and validates projection coverage before the resource is released.

After restore/crash, Storage MUST apply every effective D Forget instruction through verified D high-water, independently compare I's anchor, reconcile restored fence and registered derived/replica views, and produce a catch-up proof before serving. The proof binds artifact/restore identity, tenant/partition/scope digest, D high-water, I anchor/high-water, applied operation range, target/projection coverage digest, zero unresolved targets, verifier and time. A proof for another artifact, scope or target-set digest is invalid.

If the active Owner I Witness profile (`LocalHardwareWitness` offline or `CloudExternalWitness` online/multi-device) is unavailable, corrupt, rolled back, incomplete or unverifiable — or if any governed backup class lacks a finite, strictly positive, catalog-attested retention ceiling (or, once jointly ratified by Owners D and I, violates the **Pending Joint D/I Ratification** candidate inequality `tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` and `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms` (SSOT-6 4-variable inequality; `01-system-architecture/system-boundaries.md` §14.1, Owner G `FGT_FAM_09` + Owner I governance)) — Storage MUST reject restore activation and fail closed for affected reads, writes, publication, index rebuild and delivery. Backup-local counters, local fence rows, cache and manual overrides cannot substitute. FTS5 and every index remain disposable one-way projections, rebuilt only after current-fence filtering. Physical erasure remains a separate media-level result and is not inferred from suppression, index purge or catch-up.

## Bug-02 Local-first consistency-budget overlay (architecture-level)

This overlay records the system-level budget contract. This document remains a physical-storage candidate contract; it does not claim backend implementation conformance or change the authority hierarchy. The normative system-level thresholds are in `01-system-architecture/system-boundaries.md` §16.

| Budget | Physical/storage concern | Sole final adjudicating Owner | Required evidence / gate |
|---|---|---|---|
| B1 normative-write durability | Durable commit and receipt for canonical writes | Owner D | 100% durable confirmation; zero unconfirmed writes; missing/incomplete receipt rejects success |
| B2 cross-partition snapshot | Physical availability of every participating partition and cut evidence | Owner D | Complete participant set and common-cut proof per §§15.6–15.8; `max_snapshot_assembly_wait` configuration and timing semantics exclusively follow §15.7 |
| B3 derived-index catch-up | Physical/index projection lag relative to canonical progress | Owner F | Explicit finite positive `max_watermark_lag`; lag above bound cannot be served as fresh/canonical |
| B4 Forget anti-rollback | Fence projection, restore ordering, and suppression visibility | Owner I | Zero exposure; I control-plane availability and validation; D/I authority separation and canonical ForgetFence authority follow the Bug-07 closure section above |
| B5 offline/restart recovery | Recovery evidence and readiness after replay/restore | Owner A (readiness coordination only) | 100% evidence completeness, including all participating partition cursors, Forget catch-up proof and pending-commit tri-state evidence, within explicit finite positive `max_recovery_convergence_duration` ms |

### Fail-closed checklist (FC-01–FC-07)

- **FC-01:** No complete durable receipt for a normative write => reject; never acknowledge success.
- **FC-02:** Any `max_snapshot_assembly_wait` configuration that fails the validation requirements of system-boundaries §15.7 => reject snapshot assembly before it starts.
- **FC-03:** Missing participant partition/cursor, missing common-cut proof, or failure to complete assembly within the §15.7 budget => reject; never return a partial view.
- **FC-04:** Missing/invalid/non-finite/non-positive/unbounded `max_watermark_lag`, or measured lag above the bound => mark stale and deny freshness-sensitive use.
- **FC-05:** I control-plane failure, incompleteness or unverifiability, or exposure greater than zero => deny affected reads, publication, and restore; apply the Bug-07 closure requirements.
- **FC-06:** Invalid/unbounded recovery duration or recovery evidence below 100% => remain not-ready. The evidence set must include all participating partition cursors, Forget catch-up proof and pending-commit tri-state evidence.
- **FC-07:** Recovery deadline exceeded => remain not-ready and reject readiness-dependent operations.

### Authority allocation and dependency direction

No Storage/Consistency Owner exists outside Owners A–I. A physical storage executor provides physical facts, durable receipts, replay/restore evidence, and suppression evidence under the applicable domain contract; it does not define domain truth or issue a competing canonical fence/cursor. The Forget authority split, independent I anti-rollback control plane, and D-issued fence catch-up proof are governed by the Bug-07 closure section above and are not redefined by this overlay.

Owner F is a read-only consumer of immutable IndexWatermark-advancement events. Upstream publishers (Owner D for canonical commit progression and Owner E for accepted-event/derivative-production progression) publish one-way immutable monotonic events. No producer may read F's internal watermark state, and F cannot callback into or gate upstream publication.

Bug-02 defines only architecture-level budgets and ownership. Bug-04 owns concrete cursor protocol details; Bug-07 owns concrete Forget control-plane details; Bug-08 owns concrete cross-authority transaction and crash-recovery details. This allocation does not amend Bug-08's own contracts or authorize changes to the §15.8 Prepare-Hidden/Bug-08 non-goal; the active Prepare-Hidden rules are exclusively §§2.4.1–2.4.2. No implementation algorithm, schema, backend parameter, or code is specified here.
