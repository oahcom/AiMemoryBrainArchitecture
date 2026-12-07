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

> **SUPERSEDED — NOT AUTHORITATIVE**
>
> This root-level copy is retained for historical compatibility only.
> The authoritative maintained contract is
> `docs/en/10-storage-consistency/storage-physical-consistency-contract.md`.
> Do not use this copy to determine checkpoint status, Owner decisions,
> evidence closure, or implementation admission.
# Storage Physical Consistency Contract — Candidate

- Work Item: AID-2026-098 (PROVISIONAL)
- Version: 0.1.0-draft
- Date: 2026-11-26
- Status: **Draft / Candidate / Informative**
- Attribution: user-authorized operator (delegated by account owner); proxy registration only — 代理登记，非自然人 Owner 签署
- Canonical source: `10-storage-consistency/storage-physical-consistency-contract.md`
- Mirrors: [EN](../docs/en/10-storage-consistency/storage-physical-consistency-contract.md) · [ZH-CN](../docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md)
- Related carriers: #1211 (Storage source restoration), #1212 (A–I + Storage composition), #1125 (single Forget Fence authority), #1180 (G delivery-state projection)
- Authority note: this document proposes a reviewable physical contract. It is not an Owner approval, a frozen backend design, a runtime specification already implemented, or production conformance evidence.

## 1. Purpose, status and vocabulary

This candidate closes the *documentation shape* of the F8 Storage Atomicity gap identified by AID-2026-095. It does not close F8. Its purpose is to make physical transaction, persistence, visibility, recovery and anti-rollback obligations falsifiable.

Terms:

- **Owner fact**: a domain fact issued by its accountable Owner (for example D CanonicalCommit/Fence, E Accepted/Compiler state, G ContextVersion/Applied, I authorization/Global Forget Completion).
- **Storage fact**: a physical fact about a transaction, participant, log position, durability level, receipt, replica application or restore activation.
- **GID**: stable global transaction identity for a coordinated multi-participant operation. A GID is not a D commit cursor, E receipt ID, F watermark, G Applied ID or I PermissionEpoch.
- **Visibility pointer**: the committed physical pointer/version through which a consumer can resolve a prepared write. It is a Storage mechanism, not a domain authority.
- **Unknown**: the caller cannot determine whether a physical commit reached its terminal point. Unknown is neither commit nor abort.

A backend profile MUST state its actual transaction scope, isolation level, log mode, synchronous durability setting, replica policy, backup model and recovery limitations. This candidate does not select SQLite, PostgreSQL, a distributed database, WAL, consensus or a COC topology.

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

- **D canonical commit:** D owns canonical identity, version/lifecycle semantics, canonical commit cursor and canonical change identity. The physical transaction MUST atomically persist the immutable canonical version, current pointer/CAS, D sequence/cursor reference, D idempotency result, D commit receipt and D canonical-change outbox. Storage supplies physical atomicity only; it cannot invent or reassign D identifiers.
- **E compiler/admission:** E owns Accepted receipt, compiler state, producer admission and compile-intent semantics. E's accepted envelope/digest/receipt/state and E compile-intent outbox MUST be atomic within E's chosen transaction boundary. This is not the D canonical-change outbox and does not make the event canonical. E and D commits are separate Owner transactions unless an explicitly accepted cross-owner protocol says otherwise.
- **G context/delivery:** G owns ContextVersion, delivery intent and its delivery-state projection; G alone owns the Applied decision under its contract. G's own version/intent/ledger records and G receipt must have a recoverable physical boundary. A Storage receipt is not Delivered, Accepted-by-Adapter or Applied.
- **I authorization:** I owns authorization decision, PermissionEpoch, retention/global Forget policy and Global Forget Completion. Storage persists or validates references; it does not issue I decisions.

### 2.3 Cross-resource operations and linearization

A local database transaction is atomic only inside that database. Two independent databases, a queue, object store, index or replica MUST NOT be described as one atomic transaction merely because the same request identifier appears in each.

Where one logical operation spans resources, the protocol MUST specify participant identities, prepare records, durable votes, a single terminal decision authority, commit/abort recovery, idempotent participant replay and a visibility gate. Until every required participant is durably terminal and the accepted coordinator protocol says commit, prepared writes remain hidden. A future COC/GID protocol is a candidate mechanism only; its cryptographic, quorum, membership and anti-rollback freeze blockers remain open under #1211.

For a single resource, the physical linearization point is the durable database commit record/terminal commit accepted by that backend profile. For a coordinated operation, it is the accepted coordinator's durable terminal commit decision, after the required participant durability predicate. Prepare, enqueue, local write, acknowledgement send, or response construction is not a linearization point.

### 2.4 Prepare-Hidden cross-authority visibility contract (architecture target)

`Prepare-Hidden` means that every required participant may durably prepare its work while the associated bytes and visibility pointer remain unavailable to ordinary readers. It is a **cross-authority architecture target**, not a statement of deployed or verified capability. Phase 1 is limited to one I policy domain; atomicity across multiple I policy domains is a Phase 2 candidate, not a Phase 1 requirement. This scope does not override the accepted single-I-policy-domain JF-10 boundary; multi-I-policy-domain atomicity remains blocked pending an accepted global protocol.

The compiler's sole normative lifecycle and state transitions are defined in `04-memory-compiler/compiler-state-and-producer-admission.md` §2. Storage may realize only the physical participant and visibility predicates assigned to it, and only where that work is explicitly agreed. OPEN-STORAGE-01 remains open; this statement does not assign an unaccepted implementation obligation or create a separate storage authority. Owner D retains logical Fence/producer-barrier and Cursor authority, Owner E retains compiler/work-state authority, and Owner I retains independent policy-domain authorization and coordinator-decision authority under JF-10; the physical storage execution role supplies only the agreed physical execution and evidence. No participant receipt alone promotes another Owner's semantic state.

| Crash/recovery scenario | Required visibility | Deterministic action | Fail-closed rule |
|---|---|---|---|
| 1. Prepare exists; no commit decision | All participants remain hidden | On timeout, start deterministic reconciliation/cleanup while keeping data hidden. Roll back and release the prepared participant only on durable ABORT or authoritative proof of non-admission; otherwise retain UNKNOWN and continue reconciliation using the same operation ID/digest | Timeout, missing ACK or absent local row is not proof of abort |
| 2. Hidden data has not been published | No ordinary read can observe prepared data | Durable COMMIT: idempotently complete the exact participants and read back the PublicationReceipt; durable ABORT: roll back and quarantine | Unknown decision or incomplete participant outcome remains hidden |
| 3. One participant succeeds; another is unconfirmed | No participant is independently visible | Resolve the single durable decision, then uniformly roll forward all exact participants on COMMIT or roll back all on ABORT | Partial success or unresolved participant remains hidden |
| 4. Both sides/coordinator are unknown | Isolate the operation; reject affected reads and publication | Authenticated decision lookup and participant reconciliation with the original IDs/digests | Remain UNKNOWN and fail closed until one durable decision and all required participant outcomes are proven |

A `COMMIT_WON` coordinator decision is not publication. Visibility is permitted only after all required participant commits are durable and the matching Storage visibility pointer and PublicationReceipt are read back. Before that point, concurrent readers, indexes, caches, snapshots and delivery paths have zero visibility. Unknown outcomes are never resolved by guessing or by creating a replacement transaction identity.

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

A transaction is committed only if its complete commit record and required preceding log records satisfy the backend's durable ordering rule. A partial record, torn page, truncated log tail or absent commit marker is not a successful commit. If integrity cannot distinguish committed from uncommitted state, the result is Unknown and the affected records remain hidden pending reconciliation. Corruption MUST NOT be converted into an empty database, a successful rollback claim or an assumed commit.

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

## 6. Forget Fence projection and anti-rollback

### 6.1 Single authority

AID-2026-089 / merged PR #1232 is the governing direction for this boundary:

- D is the sole logical issuer of ForgetOperation identity/state, typed canonical targets and transitive lineage coverage, Scope coverage, monotonic ForgetFence generation/cursor, canonical suppression and D-domain proof.
- Storage-local Fence rows are derived, rebuildable projections. They MUST NOT allocate an independent sequence/generation/cursor, define target/lineage coverage, authorize reads/publication or declare Forget completion.
- I alone owns authorization, global policy and Global Forget Completion. Physical erasure remains distinct from logical suppression.

**Status: DECIDED — Logical Fence / Cursor authority.**

D 是逻辑 Fence / Cursor 的唯一签发者（唯一权威）。Storage projection 只能持久化并执行 D 签发的精确 generation / cursor，以及必要的 typed target / Scope / lineage 数据；Storage 不得创建、签发或推进逻辑 generation / cursor。

明确禁止本地 SQLite 自增序列分叉：`authoritative_fence` 只能作为既有存储侧实现承载 D 签发的权威值，不得形成独立 Fence / Cursor 序列、第二签发者或与 D 不一致的本地逻辑时钟。

当前 fail-closed 证据为 `crates/memory-storage-sqlite/src/forget.rs:344`：缺少 D 提供的 fence sequence 时返回 `StorageError::InvalidReference`；权威注入形状为 `crates/memory-storage-sqlite/src/authoritative_fence.rs:12` 的 `AuthoritativeCanonicalFence`，其中 `d_fence_generation`、`d_commit_cursor`、`i_permission_epoch` 均由调用方提供，schema 的正值 CHECK 约束提供额外防线。历史符号 `FenceAuthorityRequired` 已不属于当前实现，不应再作为实现门禁类型引用。

`.github/workflows/gates.yml` 中的 `Fence/Cursor single-issuer gate` 保持 advisory by design：`check_fence_issuer.py` 执行符号及 allowlist 静态扫描，不构成运行时签发行为或端到端 fail-closed 的证明，因此不作为 required status check。Owner D 在 Fence 拓扑或签发路径变更时复核；Owner D 保留逻辑 Fence/Cursor 签发权威，物理存储执行角色仅提供相关执行证据；扫描报错时必须复核并处理后才能接受相关变更。该复核要求不改变 gate 的 advisory 属性。

### 6.2 Projection freshness and serving gate

Before serving or publishing affected data, Storage MUST establish that its projection covers the latest applicable D Fence snapshot/cursor for the target and source lineage. A missing, stale, corrupt, rolled-back, incomplete or insufficiently scoped projection MUST fail closed. A projection may be rebuilt from D's authoritative source; it may not be rebuilt by guessing from local row order or namespace alone.

Namespace is a partition/scope attribute, not a substitute for typed target identity, source identity, ScopeRefs or transitive lineage. A namespace-wide row cannot silently stand in for a D target/lineage Fence.

### 6.3 Restore and anti-rollback order

A restore or failover MUST NOT expose a pre-Fence image merely because its local database backup is internally consistent. Before any affected read, index swap, Context materialization, queue replay, delivery or publication:

1. recover the physical database and validate its checkpoint/log chain;
2. obtain and validate the latest D-authoritative Fence snapshot/cursor and I-authoritative PermissionEpoch/policy state;
3. compare projection coverage against those authorities and rebuild or quarantine stale projections;
4. validate replica/backup/backend epoch and any independent anti-rollback anchor required by the accepted deployment profile;
5. expose only after every required gate is current; otherwise remain unavailable for affected data.

The exact independent anti-rollback anchor, trust root, key lifecycle and multi-node quorum mechanism are not frozen by this candidate. Their absence is a blocker, not permission to rely on a backup's own monotonic counter.

## 7. Owner boundaries and cross-domain joins

| Domain | Owns | Storage may do | Storage MUST NOT do |
|---|---|---|---|
| D — canonical commit and Forget | Canonical identity/version/lifecycle, D commit cursor/outbox identity, ForgetOperation/Fence generation and D-domain proof | Atomically persist D's supplied values; enforce validated D Fence projections; return physical receipts | Mint canonical identity/cursor/Fence generation; redefine lineage; issue canonical or Forget proof |
| E — compiler | Accepted receipt, compiler state, producer admission/work lifecycle and compile intent | Persist E's supplied state/receipt/outbox atomically in E's transaction | Treat E acceptance as D canonical commit; mint E receipt semantics; publish on E's behalf |
| F — retrieval/index | Index generation, scan watermark, coverage and retrieval result | Persist index/checkpoint data and enforce visibility gates | Advance F watermark or claim scanned coverage from a Storage commit receipt |
| G — context/delivery | ContextVersion, delivery intent/projection and Applied decision | Persist G records/receipts; hide prepared or stale versions; expose recoverable reads | Issue Delivered, Accepted-by-Adapter or Applied; infer Applied from durable storage |
| H — protocol | Wire/transport/ACK evidence | Persist supplied evidence references | Mint H ACK or protocol state |
| I — security/governance | Authorization, PermissionEpoch, retention/global Forget policy and Global Forget Completion | Persist/validate supplied decision and epoch references | Authorize, waive policy or issue global completion |
| Physical storage execution role | Physical transaction, durability, log/recovery, replica/backup/restore and physical visibility | Provide physical facts and enforcement mechanisms under Owner D's logical Fence/Cursor authority and Owner I's independent authorization | Become a competing domain authority |

Cross-domain receipts MUST join by stable references and digests, not by overloading one namespace. A physical COMMITTED receipt proves only the physical participant. The relevant Owner must separately resolve its semantic state after crash. An Unknown GID remains hidden until its participant receipts and coordinator decision are reconciled.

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
| SC-11 | PASS iff D remains the only logical Fence issuer and Storage projection carries D's exact cursor/generation without a local sequence; FAIL if Storage allocates or advances Fence authority. | EVIDENCE_PARTIAL | PARTIAL — `AuthoritativeCanonicalFence` supplies D-issued values and missing sequence fails closed; `python -X utf8 scripts/ci/check_fence_issuer.py` exits 0. The static scan is not runtime proof; a reproducible SC-11 projection/conformance test result and applicable Owner acceptance remain missing. |
| SC-12 | PASS iff missing/stale/corrupt/underscoped projection blocks affected read/publication and rebuild uses D authority; FAIL if local namespace/sequence is treated as sufficient. | EVIDENCE_REQUIRED | FAIL — no end-to-end fail-closed proof |
| SC-13 | PASS iff restore validates latest D Fence and I PermissionEpoch plus required independent anti-rollback anchors before exposure; FAIL if a pre-Fence backup can resurrect data. | EVIDENCE_REQUIRED | FAIL — no anti-rollback / restore proof |
| SC-14 | PASS iff D owns canonical identity/cursor/outbox semantics and Storage only persists supplied values; FAIL if Storage creates D facts. | DOCUMENTED_ONLY | Historical references TAB-001 and TEC-006 do not establish current implementation conformance or constitute Owner acceptance. |
| SC-15 | PASS iff E Accepted/compiler state/compile intent remain E-owned and physically atomic only within E's declared boundary; FAIL if E acceptance is conflated with D commit. | DOCUMENTED_ONLY | Historical references TAB-001 and TEC-006 do not establish current implementation conformance or constitute Owner acceptance. |
| SC-16 | PASS iff G ContextVersion/delivery/Applied remain G-owned and a Storage receipt is never treated as Delivered/Accepted/Applied; FAIL if physical commit promotes G state. | DOCUMENTED_ONLY | Historical references TAB-001 and TEC-006 do not establish current implementation conformance or constitute Owner acceptance. |
| SC-17 | PASS iff cross-resource GID participants have stable identity, durable prepare/terminal records, deterministic replay and a single accepted terminal-decision authority; FAIL if independent stores are assumed atomic. | EVIDENCE_REQUIRED | FAIL — COC/GID protocol not frozen or proven |
| SC-18 | PASS iff backup, replica rollback, failover and recovery meet a declared RPO/RTO profile with repeatable evidence; FAIL if production durability is inferred from unit tests or WAL configuration alone. | EVIDENCE_REQUIRED | FAIL — no workload/production recovery evidence |

**Count:** 18 checkpoints; 6 `DOCUMENTED_ONLY`; 3 `EVIDENCE_CLOSED`; 1 `EVIDENCE_PARTIAL`; 8 `EVIDENCE_REQUIRED`. SC-11 has source-level and static-scan evidence but lacks complete runtime conformance evidence. The eight evidence-required rows are deliberately FAIL at this candidate baseline. No row constitutes a Gate A PASS.

**Evidence attribution clarification:** TAB-001 and TEC-006 are historical references; they do not establish current implementation conformance for SC-14, SC-15, or SC-16, and do not constitute Owner acceptance.

## 9. Explicit non-claims and closure evidence

This document does not claim: a selected backend; frozen COC or JF-10; cryptographic issuer/signature/key lifecycle; consensus membership or quorum; cross-database atomicity; power-loss durability; multiprocess linearizability; production backup/restore; RPO/RTO; or Owner acceptance.

To change an evidence-required row to PASS, the evidence package must pin the exact code/configuration/backend and test environment; provide reproducible crash cuts before/during/after prepare, commit, flush, checkpoint, replica apply and restore activation; include duplicate/concurrent requests and digest mismatch; verify read paths and replica lag; restore a pre-Fence backup and prove no resurrection; retain raw logs/results; and record D/E/F/G/I plus Storage acceptance for each affected boundary.

### Current source-level discrepancy requiring explicit disposition

The current main snapshot contains Storage-local `canonical_forget_fences` and local sequence-generation code in `crates/memory-storage-sqlite/src/lib.rs`; the separate `crates/memory-event-store-sqlite/src/forget_fence.rs` also contains a namespace-keyed `forget_fence` table and `next_seq` authority. These are implementation observations, not accepted architecture. They do not satisfy the AID-2026-089 single-authority direction as written. The physical contract requires a D-derived projection and no Storage-owned Fence sequence. The exact migration, code path ownership and runtime remediation are outside this documentation-only Work Item and require D/Storage review and separately authorized implementation.

### Review disposition

- Candidate source completeness: submitted for review.
- D / Storage / A semantic acceptance: PENDING.
- E / G consumer acceptance: PENDING where their transaction and visibility boundaries are affected.
- Normative approval: NOT CLAIMED.
- Runtime/validator changes: NONE.
- Merge, Issue closure, implementation and production activation: NOT AUTHORIZED by this document.

## Atomic Producer-Admission, Fence & Publication Addendum — Candidate Contract (2026-11-30)

**Status: CANDIDATE ADDENDUM — PENDING D/E/I/STORAGE ACCEPTANCE.**

This addendum does not supersede or modify the document frontmatter status (`Draft/Unverified`). It defines the required consistency contract, not a claim of verified implementation.

### Core Atomicity Requirements

1. Producer admission, authority validation, and durable publication MUST form one recoverable transaction boundary.
2. Every accepted write MUST validate the current D-issued logical fence and I-issued PermissionEpoch before becoming durable.
3. Storage MUST NOT independently generate, increment, reconstruct, or substitute authority sequence numbers.
4. Fence validation and event publication MUST be serialized against concurrent authority changes.
5. A rejected, expired, or stale admission MUST NOT produce a partially visible committed event.
6. A successful publication MUST survive process restart and satisfy the configured durability guarantees.
7. Recovery MUST preserve monotonic authority state and MUST reject stale or conflicting snapshots.
8. Replicas MUST converge on the same authoritative ordering without independently inventing logical authority.

### D/I Authority Validation & Storage Atomic Coordination Protocol

D is the sole logical Fence and Cursor issuer. I is the sole PermissionEpoch issuer. Storage is exclusively responsible for physical atomic persistence and participation in linearization coordination; it is not an authority issuer.

The protocol MUST enforce the following sequence:

1. Obtain the authoritative D-issued Fence/Cursor and I-issued PermissionEpoch.
2. Validate both values against the current authoritative state before admission.
3. Enter the storage transaction and serialize validation against publication and concurrent authority updates.
4. Persist the accepted authority references and event data atomically.
5. Commit only if all validation conditions remain satisfied at the transaction's linearization point.
6. Return success only after the configured durable commit boundary is reached.
7. On failure or restart, recover from committed authoritative state; never synthesize replacement Fence, Cursor, or PermissionEpoch values.

Storage-generated database IDs, transaction counters, and physical sequence values MUST NOT be exposed or interpreted as logical authority.

### Known Implementation Discrepancy Remediation Plan

The following implementation discrepancies MUST be remediated before implementation acceptance:

**1. `crates/memory-storage-sqlite/src/lib.rs` — `canonical_forget_fences`**

- Remove any behavior that independently establishes or advances canonical logical Fence authority.
- Convert the storage path into validation and atomic persistence of D-issued Fence values.
- Reject conflicting, stale, or non-authoritative inputs without silently repairing them.
- Preserve transaction-level serialization and rollback guarantees.
- Add migration and recovery tests proving existing records cannot be reinterpreted as newly issued authority.

**2. `crates/memory-event-store-sqlite/src/forget_fence.rs` — `forget_fence` / `next_seq`**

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

**Acceptance Boundary:** This addendum becomes normative only after explicit D, E, I, and Storage acceptance. Until then, it is a candidate contract; implementation claims and all eight evidence gates retain their existing verification status.

## 10. Owner Ruling — Logical Fence/Cursor Authority and FTS5 Admission (2026-12-01)

This section records the OWNER DECIDED ruling effective 2026-12-01 and is authoritative for logical Fence/Cursor issuance and FTS5 admission.

| Decision area | Authoritative ruling | Status |
| --- | --- | --- |
| Logical Fence/Cursor authority | D is the sole logical Fence/Cursor issuer. Local SQLite auto-increment sequence divergence is prohibited. | `DECIDED` |
| FTS5 | FTS5 remains an external-content index candidate and may be merged with concurrent tests. | `TO_VALIDATE` |

FTS5 is admitted for merge only as an external-content index with concurrent tests. Its status is automatically upgraded from `TO_VALIDATE` to `DECIDED` once all of the following conditions pass:

1. `SC-04..18` pass.
2. `TAB-G1..G5` pass.
3. Forget-erasure consistency passes.

All three promotion conditions are mandatory. Until all three pass, FTS5 retains `TO_VALIDATE` status. Implementation claims or partial evidence do not independently authorize promotion.

The logical Fence/Cursor authority ruling is `DECIDED` immediately and does not depend on FTS5 validation or promotion.

## Implementation mapping

The mapping identifies verified storage, authority, commit, and admission entry points without asserting unverified backend conformance.

| Spec concern | Crate(s) | Entry point | Status |
|---|---|---|---|
| Physical commit and durable receipt | memory-storage | crates/memory-storage/src/lib.rs: MemoryStorage, CommitRequest, CommitReceipt | IMPLEMENTED |
| SQLite authoritative canonical Fence projection | memory-storage-sqlite | crates/memory-storage-sqlite/src/authoritative_fence.rs: AuthoritativeCanonicalFence, apply_authoritative_forget_fence | IMPLEMENTED |
| Event-store Fence and restore projection | memory-event-store-sqlite | crates/memory-event-store-sqlite/src/authoritative_fence.rs: AuthoritativeFenceProjection, AuthorityRestoreGate, restore_backup_with_gate | IMPLEMENTED |
| Forget Fence persistence | memory-event-store-sqlite | crates/memory-event-store-sqlite/src/forget_fence.rs: ForgetFence, record_forget | IMPLEMENTED |
| Canonical commit identity | memory-domain | crates/memory-domain/src/canonical_commit.rs: CanonicalCommitData, CanonicalCommitRef | IMPLEMENTED |
| Producer admission and publication gate | memory-compiler | crates/memory-compiler/src/admission.rs: install_fence, final_publication_gate, issue_canonical_commit | IMPLEMENTED |
| Memory publication and idempotency | memory-store | crates/memory-store/src/lib.rs: prepare_version, publish_prepared, resolve_idempotency | IMPLEMENTED |

## Deviations

D is the sole logical Fence/Cursor issuer (DECIDED). FTS5 is TO_VALIDATE, not DECIDED.

| Spec statement | Observed implementation | Deviation class (NONE / PARTIAL / DIVERGENT) | Basis |
|---|---|---|---|
| D is the sole logical Fence/Cursor issuer; Storage only projects D-issued authority | DECIDED; Storage holds only a projection of D-issued authority | NONE | Owner Ruling 2026-12-01; crates/memory-storage-sqlite/src/authoritative_fence.rs: AuthoritativeCanonicalFence |
| Physical commit and receipt require atomic persistence | Storage exposes commit and receipt abstractions; backend durability conformance is unverified | PARTIAL | crates/memory-storage/src/lib.rs: CommitRequest, CommitReceipt |
| Forget Fence projection must prevent rollback and unauthorized visibility | Event-store exposes projection, namespace fencing, and restore gate | PARTIAL | crates/memory-event-store-sqlite/src/authoritative_fence.rs: is_namespace_fenced, restore_backup_with_gate |
| FTS5 search backend remains TO_VALIDATE pending full checkpoint closure | TO_VALIDATE; no conformance evidence for SC-04..SC-18, TAB-G1..G5 or Forget erasure consistency | PARTIAL | NOT VERIFIED |
| Canonical commit and admission participate in publication control | Canonical commit validation and publication gates are exposed | PARTIAL | crates/memory-domain/src/canonical_commit.rs: CanonicalCommitData; crates/memory-compiler/src/admission.rs: final_publication_gate |

## Unimplemented items

FTS5 remains unaccepted until every specified checkpoint and Forget erasure consistency condition is validated.

| Item | Why not implemented | Owner of the gap | Blocking milestone |
|---|---|---|---|
| FTS5 conformance validation across SC-04..SC-18 | No verified test or acceptance evidence supplied | Architecture Owner | MO-4 |
| FTS5 conformance validation across TAB-G1..G5 | No verified test or acceptance evidence supplied | Architecture Owner | MO-4 |
| FTS5 Forget erasure consistency validation | No verified evidence of complete erasure across indexed and persisted representations | D | MO-4 |
| Backend crash-recovery, power-loss, restore, and production durability acceptance | Document explicitly remains Candidate; backend conformance is not established | CRATES/Pillar A | MO-4 |

## Responsible Owner

Ownership follows Owner Ruling 2026-12-01; implementation evidence identifies verified entry points, not independent authority transfers.

| Area | Responsible Owner | Evidence of ownership |
|---|---|---|
| Logical Fence and Cursor issuance | D | Owner Ruling 2026-12-01 |
| Storage physical transaction and SQLite projection | CRATES/Pillar A | Owner Ruling 2026-12-01 |
| Canonical commit identity and lifecycle | D | Owner Ruling 2026-12-01 |
| Producer admission and publication gate | CRATES/Pillar A | Owner Ruling 2026-12-01 |
| FTS5 validation and acceptance | Architecture Owner | Owner Ruling 2026-12-01 |
| Contract text and candidate status | ARCH_DOC | Owner Ruling 2026-12-01 |

## Architecture convergence addendum — Single-UoW and SC-13 Restore Forget Authority Alignment (2026-12-05)

**Status:** normative requirements proposed; Acceptance and implementation evidence from Owner D, Owner I, and the physical storage execution role remain OPEN. This document remains Candidate. No backend, crash/power-loss, restore or production durability conformance is asserted. No implementation or default is promoted.

### Single-UoW physical boundary

The Single-UoW is the sole permitted write unit for a canonical operation. Its commit boundary MUST cover, as applicable: exact operation/request identity and digest; actor and authorized Scope binding; durable ProducerWork registration and barrier increment before compile-outbox visibility; current D-issued ForgetFence/Cursor proof; current independent I-issued PermissionEpoch proof; all canonical revisions and aggregate-head changes; lifecycle records; commit receipt/cursor; and durable outbox intent. Logical participants are Producer Admission, D, I, Canonical Memory Store and the Storage transaction/recovery coordinator. D alone issues logical ForgetFence/Cursor; I alone issues PermissionEpoch; Storage persists and coordinates but issues neither. Outbox delivery and projections are downstream effects.

Required read–check–write order: (1) bind actor, operation, digest and Scope; (2) durably register ProducerWork and increment its barrier before any matching compile-outbox visibility; (3) independently read D and I authoritative anchors; (4) enter the serialization boundary and revalidate both authorities plus Scope, target set, digest, expected heads and domain invariants at the linearization point; (5) atomically commit canonical writes, head changes, required lifecycle records, producer/barrier accounting, commit receipt and outbox intent; (6) expose canonical state/outbox intent only after durable commit. Any D/I change racing with the write must serialize before it or reject the operation. If this cannot be proven, fail closed.

A recoverable prepare/commit design is equivalent only if no partial canonical version, commit cursor, accepted event or outbox item can become visible before the durable commit decision, and restart recovery deterministically resolves every prepared operation to committed or aborted. Independent writes without a proven recovery protocol are not Single-UoW.

Before commit, any failure MUST roll back canonical writes, head movement, cursor allocation, event acceptance and outbox visibility. ProducerWork/barrier accounting must roll back with the unit or be durably resolved as rejected/aborted. A rolled-back operation consumes no CanonicalCommitCursor. After commit, retries with the same idempotency identity and request digest return the same receipt; a digest mismatch is rejected. An event is canonically accepted only when immutable payload identity/digest is bound to the committed operation and durable outbox intent. Delivery/ACK is not canonical acceptance and does not prove downstream application or Forget completion.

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

D alone issues/advances monotonic ForgetFence. I governs and audits a separate anti-rollback control plane that anchors every effective D fence outside the protected database and backup/restore set. I MUST NOT mint, advance or repair D's fence. Each I anchor binds authenticated D issuer/lineage, tenant, partition, exact target scope, target-set digest, D fence reference, integrity and audit time; it is independent of every sequence in the restored database.

Forget progression, restore, and any rebuild/write that can expose the same target serialize on `(TenantId, PartitionId, ForgetTargetScopeDigest)`. The lease binds owner, scope and expiry; every protected commit/exposure validates it is current. Expiry/crash does not release the deny barrier. A successor fences the stale holder, rereads D and I anchors, reconciles in-flight work and validates projection coverage before the resource is released.

After restore/crash, Storage MUST apply every effective D Forget instruction through verified D high-water, independently compare I's anchor, reconcile restored fence and registered derived/replica views, and produce a catch-up proof before serving. The proof binds artifact/restore identity, tenant/partition/scope digest, D high-water, I anchor/high-water, applied operation range, target/projection coverage digest, zero unresolved targets, verifier and time. A proof for another artifact, scope or target-set digest is invalid.

If I control plane is unavailable, corrupt, rolled back, incomplete or unverifiable, Storage MUST reject restore activation and fail closed for affected reads, writes, publication, index rebuild and delivery. Backup-local counters, local fence rows, cache and manual overrides cannot substitute. FTS5 and every index remain disposable one-way projections, rebuilt only after current-fence filtering. Physical erasure remains a separate media-level result and is not inferred from suppression, index purge or catch-up.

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

Bug-02 defines only architecture-level budgets and ownership. Bug-04 owns concrete cursor protocol details; Bug-07 owns concrete Forget control-plane details; Bug-08 owns concrete cross-authority transaction and crash-recovery details. This allocation does not amend Bug-08's own contracts or authorize changes to the §15.8 Prepare-Hidden/Bug-08 non-goal. No implementation algorithm, schema, backend parameter, or code is specified here.
