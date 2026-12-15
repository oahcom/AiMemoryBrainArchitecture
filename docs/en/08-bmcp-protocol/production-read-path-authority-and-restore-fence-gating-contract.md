---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "Architecture Governance (draft; no Owner approval asserted)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3223: pure-architecture correction for the BMCP production read path"
        - "Issue #3129: historical origin and freeze-boundary record"
        - "Issue #3101: PermissionEpoch revocation stream"
        - "Issue #3114: concurrent Forget/Read/Replay admission"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Architecture contract only. No implementation, runtime conformance, or production behavior is claimed."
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
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md"
---

- Source: [Normative source specification](../../../08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md)
- Source revision: 74fee76201f1309342815a8733022241b45ff406

# Production Read-Path Authority and Restore-Fence Gating Contract

- Contract version: **1.0.1 (Draft)**
- Status: **DRAFT / UNVERIFIED / PURE-ARCHITECTURE CONTRACT**
- Scope: Issue #3223; protected BMCP canonical-memory reads through H → I → D, followed by storage admission and F runtime execution.
- Authority: normative architecture and acceptance criteria only; no implementation or runtime-conformance claim.

## 1. Purpose and boundaries

In this contract, H, I, D, and F are shorthand for Owner H, Owner I, Owner D, and Owner F, respectively; every accountability attribution in this contract is therefore made to those Owners.

A protected read MUST satisfy the admission sequence defined in Section 2 before storage admission. Only after those authorities pass and storage admission succeeds may F execute the read in its runtime/retrieval role; F is not an authority gate. This contract consumes H (BMCP transport identity binding), I (PermissionEpoch and authorization/global completion policy), and D (canonical ForgetFence and commit state), together with the restore-state authority held under their respective contracts. F supplies runtime/retrieval execution only and MUST NOT issue, own, or decide fence, commit, or restore state. This contract MUST NOT redefine the authorities' state machines or issuance rules. Restore phases and global lock-order rules are defined in `10-storage-consistency/storage-physical-consistency-contract.md` and `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` (§3); those documents are subsystem contracts, not Owners. D owns canonical ForgetFence and commit state and its derived storage projection; I owns authorization and global Forget Completion policy.

This is a documentation-only freeze stage. Implementation debt remains open until separately authorized, implemented, and verified. Context delivery and application decisions remain owned by G and are outside this canonical-memory read contract.

## 2. H → I → D admission

- **H — identity binding:** trusted transport authentication binds principal, tenant, principal class, canonical scopes, capabilities, PermissionEpoch, and the original typed authorization evidence to one request. H provides BMCP transport identity authentication and binding, not ForgetFence or PermissionEpoch ownership. Client-supplied or reconstructed evidence, missing fields, and identity/evidence mismatches MUST fail before storage access.
- **I — PermissionEpoch currentness:** consume I's authoritative durable high-water and continuity proof for the authenticated policy-domain/issuer partition. I alone owns PermissionEpoch issuance, revocation, partitioning, issuer semantics, authorization, and global Forget Completion policy. The PermissionEpoch check MUST precede any ForgetFence evaluation.
- **D — canonical state authority:** after H and I succeed, obtain current D-owned ForgetFence evidence and verify canonical ForgetOperation identity/state, affected canonical target references, fence generation/cursor, canonical suppression proof, canonical commit, operation, principal, tenant, scopes, and epoch as one bound evidence set. D alone owns canonical ForgetFence authority and canonical commit state. The authoritative restore projection MUST also be consumed under the respective D and I contracts. Only the actual operation (`MemoryListChanges`, `MemoryReadVersion`, or `MemoryReadAggregate`) may be asserted; all protected read operations map to the D-owned read fence.
- **Storage admission and F execution:** storage admission follows successful completion of the H, I, and D authority checks described above. No direct or replay path may bypass any of these checks. F is the Memory Runtime Architect boundary for runtime/retrieval/index/cache execution. F consumes the passed authority and executes the admitted read; F MUST NOT act as an admission authority, own or mint ForgetFence state, or decide commit or restore state.

A protected read performs short shared-admission checks in the order H identity binding → I PermissionEpoch currentness → D ForgetFence → D canonical commit → authoritative restore projection under D and I → storage admission. Each check binds the authenticated partition and current generation, then releases its read-admission primitive before lengthy private staging. Final first-byte and per-chunk publication MUST then pass the Section 3 cross-process atomic disclosure-commit gate with a verified `fencing_token`; if the token or expected tuple changed, abort with zero-byte emission. F executes the read only after these authority checks and storage admission succeed. This is a read-side order only; each authority retains exclusive ownership of its own state transitions. A read MUST NOT reverse the order, reacquire an earlier authority while holding a later one, or introduce nested/callback/retry lock inversion. Shared admission is not an exclusive storage write lock.

## 3. Snapshot, staging, and publication — corrected two-step contract

**Step 1 — consistent read snapshot and private staging.** Each protected read uses a read-only consistent snapshot bound to an immutable `SnapshotId`, restore projection, PermissionEpoch, FenceGeneration, and canonical commit. All reads needed for one result use that same snapshot. Assemble candidate pages or payloads in private memory, then close the snapshot and release shared admission before lengthy transfer, chunk validation, or other staging work. Staging remains private and invisible; no bytes, cursor, provenance, trust data, or partial metadata are externally visible before final admission succeeds. Ordinary readers remain concurrently readable. Read paths MUST NOT be promoted to exclusive/write transactions merely to prevent a concurrent writer.

**Step 2 — cross-process atomic disclosure-commit protocol (TOCTOU closure, no lock across I/O).** Long-running transfer, chunk receipt, decoding, hashing, validation, and response construction MUST occur in private staging, outside admission locks and outside any commit transaction. Staged chunks are immutable and invisible. To eliminate read-check-to-emission TOCTOU races without holding locks across network I/O, authoritative revocations/transitions (D `FenceGeneration`, I `PermissionEpoch`, restore phase) and every protected-read disclosure commit (first-byte sink emission commit and each chunk boundary commit) MUST join one cross-process atomic serialization domain defining a single linearization order; process-local mutexes alone are non-compliant. That serialization authority MUST issue a durable, strictly monotonic `fencing_token` that resumes from `persisted_max + 1` across coordinator or process restarts and MUST NEVER reset, reuse, or regress. At first-byte commit and before each chunk commit, the disclosure-commit boundary MUST atomically verify inside that serialization domain that the caller's `fencing_token` equals the authoritative current generation and that `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration, canonical commit)` still matches; any paused/resumed process presenting a stale `fencing_token` MUST be atomically rejected with zero-byte emission and tamper-evident audit. If a revocation linearizes before a unit's disclosure commit, zero bytes may be emitted for that unit; if a unit's disclosure commit linearizes before revocation, only that already-committed unit may complete and all subsequent chunks MUST be blocked. Coordinator unavailability, timeout, or uncertain state MUST fail closed with zero-byte emission. For state-changing operations, a separate short bounded atomic version/metadata switch records the durable commit decision after staging. In all cases, no admission lock, exclusive lock, or storage transaction may span network I/O or streaming transfer.

**Authoritative `brain.sqlite` `fencing_token` serialization boundary and global `D4 -> D1 -> D2 -> D3 -> D5` lock-order integration.**
- **Phase 1 Mode A (`brain.sqlite` Single-DB Atomic) vs. Phase 2+ Mode B (Cross-Store Split Protocol) Isolation & Streaming Chunk Revalidation Lock Granularity (Issue `#4245`):**
  - **Mode A (Phase 1 Local-First Single-DB `brain.sqlite`, V3 OD-01):** `D4`, `D1`, and `D2` share one co-located `brain.sqlite` WAL database (`SQLiteDurabilityProfile-V1`, unified Phase 1 Intent/Lease SSOT `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md`). Only authoritative state-changing revocations, `ForgetFence` advances, restore-phase transitions, and `storage_fencing_clock` increments acquire short single-writer `BEGIN IMMEDIATE` write transactions (`max_write_txn_ms = 50 ms`, zero locks held across I/O). **Zero Per-Chunk Write-Lock Contention:** Protected-read admission, first-byte disclosure-commit validation, and streaming chunk/batch revalidations MUST execute via **read-only WAL snapshots (`BEGIN DEFERRED` / read-only snapshot query)** reading committed `(storage_fencing_clock.highest_fencing_token, RestoreGatePhase, local durable PermissionEpoch high-water, FenceGeneration, canonical_commit)` — **readers MUST NOT open `BEGIN IMMEDIATE` exclusive write transactions on chunk boundaries** (eliminating WAL write-lock starvation while preserving full linearizability against committed writers). First-byte emission MUST always revalidate; multi-chunk streams MUST revalidate at **bounded chunk/batch boundaries** (default: per chunk for security-sensitive streams, or Owner I policy-bounded batch `<= max_unvalidated_chunk_batch` / `<= max_unvalidated_bytes` / `<= max_unvalidated_ms`, strictly outside any write lock / Rank 0).
  - **Mode B (Phase 2+ Separated D1/D4 Cross-Store Protocol):** When `D1` and `D4` reside in separate stores, disclosure-commit linearization binds strictly to the replicated $2F+1$ consensus lease authority (`fencing_epoch` / `CoordinatorEpoch` in `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` §2.5 and `split-commit-fencing-epoch-and-compensation-recovery-contract.md`); Mode A single-DB WAL snapshot assumptions MUST NOT be carried into Mode B.
- **Global five-domain lock-order integration (`10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` §3):** Every read-path admission, disclosure-commit check, and interacting fence/revocation transition MUST obey **Rank 0 (Lock-Free I/O Iron Law)** — zero network I/O, chunk streaming, Witness RPC, or remote authority calls while holding any `D1`–`D5` storage lock or active storage transaction — and the global ascending storage lock order `Rank 1: D4 (Event Store) -> Rank 2: D1 (Primary Canonical: D1.a -> D1.b) -> Rank 3: D2 (Lexical Index) -> Rank 4: D3 (Vector Shard) -> Rank 5: D5 (External Carrier)`. Protected reads spanning `D1.a` (canonical tables, `commit_watermark`, ForgetFence/barrier metadata) and `D1.b` (`context_version_store`) MUST execute within one single consistent snapshot (split-snapshot reads and reverse `D1.b -> D1.a` or `D2/D3 -> D1` acquisition are forbidden); exceeding lock-acquisition timeout (5s baseline) MUST abort fail-closed with `STORAGE_BUSY_RETRYABLE` and zero partial visibility.

**Conflict and retry semantics.** For state-changing operations, a stable transaction/idempotency key plus payload digest identifies a staged operation. Repeating the same key and digest returns the original committed outcome; reusing the key with a different digest is a conflict. These committed-outcome idempotency rules do not apply to reads. A read replay MUST be treated as a new protected read: it MUST repeat the complete Section 2 admission sequence against current authority, bind a fresh expected tuple, and revalidate that tuple before publication and before each subsequent stream chunk. If the expected version, epoch, fence generation, restore projection, or participant set changed, reject the stale attempt, discard its unpublished staging, and require a fresh authority snapshot before retry. Unknown authority, timeout, lease loss, or uncertain state fails closed. A retry MUST NOT reuse stale evidence or silently overwrite a concurrent commit.

## 4. Restore projection and read atomicity

The `10-storage-consistency` module defines restore phases and transition rules; it is a subsystem path, not an Owner. The Storage/Consistency subsystem retains physical storage durability, backup/restore, recovery, replication, and physical execution authority. D owns canonical commit/ForgetFence state and its derived, rebuildable storage projection; I owns authorization and global Forget Completion policy. BMCP consumes only a read-only projection: admit protected reads only when the authoritative state is fully activated with its required witness and participant receipts; otherwise project to `RESTORE_FENCED` or `UNKNOWN` and deny. A locally restored resource or cached state cannot clear a cross-authority fence.

Atomicity applies only to unpublished staging and each admitted response unit, not to the externally observed stream as a whole. Any stale or mismatched evidence, active/unknown ForgetFence, non-active or unprovable restore state, unavailable authority, scope failure, or snapshot inconsistency MUST discard all unpublished staging and deny the affected response unit. If a later revocation or fence transition linearizes after earlier chunks have been committed and delivered, it MUST atomically reject subsequent chunk commits; bytes already delivered cannot be recalled. No unpublished content, candidate identifier, cursor, provenance, trust/taint, or partial page may escape on denial. Concurrent readers remain permitted under read-only snapshots and shared admission; writers and fence transitions are serialized by their owning authorities, not by converting readers into writers.

## 5. Failure, audit, and deadlines

Internal decisions MUST distinguish stale/expired epoch, epoch-authority unavailable, ForgetFence blocked/unknown, restore fenced/unknown, evidence missing/mismatched, stale canonical commit, snapshot conflict, admission-lease failure, and audit failure. The externally visible response MUST be generic and MUST NOT reveal resource existence, protected metadata, cursor position, credentials, tokens, cookies, or raw evidence.

### 5.1 Registered Wire-Error and Client-Response Crosswalk

Every protected-read failure MUST map deterministically to the registered RFC 9457 `bmcp_error` object and JSON-RPC 2.0 application error range (`-32030`..`-32036`) defined in `08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md` (§4.1–§4.3). Code `-32020` (reserved for `#3184` schema retirement governance) MUST NOT be overloaded. Clients and adapters MUST branch solely on `bmcp_error.retry_disposition` and `bmcp_error.outcome_certainty` (never heuristic free-text parsing; `bmcp_error.bmcp_category` is diagnostic/telemetry classification only per registry §4.3), and `sanitized_detail` MUST remain generic and non-disclosing across all rows:

| Internal Protected-Read Failure Class | JSON-RPC Code | `bmcp_category` | `error_type` (RFC 9457 URN) | MCP Error Channel | `retry_disposition` | `outcome_certainty` | Client-Response & Disclosure Rule |
|---|---|---|---|---|---|---|---|
| Evidence missing / malformed / mismatched identity binding (H) | `-32030` | `BMCP_IDENTITY_INVALID` | `urn:aimba:bmcp:error:identity-invalid` | Protocol Error (JSON-RPC `error`) | `DO_NOT_RETRY` | `PROVEN_NONE` | Reject pre-storage with zero-byte emission; generic `sanitized_detail` without raw evidence or credentials |
| Unregistered operation name, unsupported major version, or unnegotiated protocol capability (H) | `-32032` | `BMCP_CAPABILITY_UNSUPPORTED` | `urn:aimba:bmcp:error:capability-unsupported` | Protocol Error (JSON-RPC `error`) | `DO_NOT_RETRY` | `PROVEN_NONE` | Reject at protocol/dispatch boundary with zero-byte emission per registry §4.2–§4.3; generic `sanitized_detail` without revealing internal capability tables or protected metadata; never fall back to cache |
| Protocol/dispatch-boundary denial: stale/expired `PermissionEpoch` (I), active `ForgetFence` suppression (D), authorization-scope denial, or pre-disclosure protocol-layer authority/restore unavailability (epoch-authority unavailable, `ForgetFence` unknown/unavailable, `RESTORE_FENCED` / `UNKNOWN`) | `-32033` | `BMCP_AUTHORITY_OR_SCOPE_DENIED` | `urn:aimba:bmcp:error:authority-denied` | Protocol Error (JSON-RPC `error`) | `DO_NOT_RETRY` *(per §3: reads have no committed-outcome idempotency; any subsequent attempt MUST execute as a fresh protected read repeating full §2 admission)* | `PROVEN_NONE` *(pre-disclosure zero-byte abort)* | Collapse externally into one non-disclosing denial (`sanitized_detail` MUST NOT distinguish ForgetFence, scope/epoch denial, restore/authority unavailability, or resource non-existence); zero-byte emission; never fall back to cache |
| In-tool pre-disclosure execution denial (`STALE_FENCE_ABORT`): stale canonical commit, snapshot conflict, stale `fencing_token` at pre-disclosure commit, serialization-coordinator unavailable/timeout, or mandatory audit-sink failure before first-byte emission | `-32033` | `BMCP_AUTHORITY_OR_SCOPE_DENIED` | `urn:aimba:bmcp:error:authority-denied` | Tool Execution Error (`result.isError: true`, `structuredContent.bmcp_error`) | `DO_NOT_RETRY` *(per §3: reads have no committed-outcome idempotency; any subsequent attempt MUST execute as a fresh protected read repeating full §2 admission with a new snapshot and `fencing_token`)* | `PROVEN_NONE` *(pre-disclosure zero-byte abort)* | Per registry §4.3 channel separation for in-tool execution failures; collapse externally into generic non-disclosing `sanitized_detail`; discard unpublished staging with zero-byte emission; never fall back to cache |
| Admission-layer rate limit, queue saturation, transient admission-lease overload, or §3 D1–D5 storage lock-acquisition timeout (`STORAGE_BUSY_RETRYABLE`, 5s baseline) before disclosure | `-32035` | `BMCP_TRANSIENT_BACKPRESSURE` | `urn:aimba:bmcp:error:transient-backpressure` | Tool Execution Error (`result.isError: true`, `structuredContent.bmcp_error`) | `RETRY_SAME_KEY` *(registry §4.2 wire enum; per §3 protected reads MUST NOT reuse committed-outcome idempotency or stale evidence and MUST execute any retry as a fresh protected read repeating full §2 admission)* | `PROVEN_NONE` *(pre-disclosure zero-byte abort)* | Scoped strictly to transient admission/storage-lock overload per `bmcp-operation-registry-and-error-crosswalk-contract.md` §4.2; discard unpublished staging with zero-byte emission; never reveal cursor position, commit version, or fence generation |
| Downstream timeout, broken Streamable HTTP stream, or post-first-byte / mid-stream ambiguous handoff where partial disclosure or side-effect state cannot be ruled out | `-32036` | `BMCP_OUTCOME_INDETERMINATE` | `urn:aimba:bmcp:error:outcome-indeterminate` | Tool Execution Error (`result.isError: true`, `structuredContent.bmcp_error`) | `RECONCILE_FIRST` *(caller reconciles indeterminate stream state per `PG2-04` and executes a fresh full §2 protected read for any subsequent request)* | `SIDE_EFFECT_UNKNOWN` | Strictly reserved for indeterminate downstream/stream outcomes per `bmcp-operation-registry-and-error-crosswalk-contract.md` §4.2 (distinct from pre-disclosure `PROVEN_NONE` rejections above); abort all unpublished subsequent chunks fail-closed; never fall back to cache or disclose restore/fence internals |

Every denial and lease lifecycle transition MUST produce ordered, tamper-evident audit evidence without secrets or content. Failure to acquire or maintain shared admission, validate the final publication fence, or record required audit evidence MUST abort publication and discard staged output. Consumer-side `PermissionEpoch` resynchronization MUST follow Owner I's authoritative bounds in `09-security-governance/scope-and-revocation-policy.md` (§4.1, §6.2): one monotonic **5-second** resynchronization deadline per `(policy_domain, issuer)` pair, at most **3** authoritative resynchronization attempts within that deadline with exponential backoff capped at **1 second**, deterministic fail-closed denial (`PERMISSION_EPOCH_RESYNC_FAILED`) scoped strictly to the degraded `(policy_domain, issuer)` without opening a 30-second or global circuit breaker, and domain-scoped recovery permitted only after that domain's own authenticated fresh authoritative epoch, `(policy_domain, issuer)` binding, contiguous high-water mark, current policy, and affected fence state are verified and reconciled, and local decisions, caches, and leases bound to the prior epoch are invalidated. Admission/transition waits are bounded and MUST fail closed rather than fall back to cache or unbounded retry.

### 5.2 Zero-Byte Fail-Closed Deterministic Error Code 1-to-1 Mapping (SSOT)

Every internal blocking condition on the H -> I -> D -> Storage protected read path MUST map 1-to-1 to one registered `#3116` wire code, one `09-security-governance/principal-actor-and-authorization-contract.md` logical error, one fixed `structured_reason`, and one §5.1 JSON-RPC code (zero multi-choice ambiguity):

| Triggering Blocking Condition | `#3116` Wire Code | `09` Logical Error | Fixed `structured_reason` | §5.1 JSON-RPC Code |
|---|---|---|---|---|
| Stale fence generation or `FenceGeneration` advanced before emission | `STALE_FENCE_ABORT` | `FORGET_FENCE_ACTIVE` | `FENCE_GENERATION_ADVANCED` | `-32033` |
| `PermissionEpoch` revoked or stale (deprecated unregistered `PERMISSION_EPOCH_REVOKED` forbidden) | `GRANT_INVALID` | `PERMISSION_EPOCH_STALE` | `PERMISSION_EPOCH_STALE` | `-32033` |
| Revocation authority unavailable or in `09-security-governance/scope-and-revocation-policy.md` `uncertain` state | `GRANT_REVOCATION_UNAVAILABLE` | `AUTHORIZATION_INDETERMINATE` | `REVOCATION_AUTHORITY_UNCERTAIN` | `-32033` |
| System in `RESTORE_FENCED` recovery-isolation state (state tag, not a top-level wire code) | `WATERMARK_UNAVAILABLE` | `AUTHORIZATION_INDETERMINATE` | `RESTORE_FENCED` | `-32033` |
| Snapshot consistency mismatch (`SnapshotId` bound-tuple verification failure) | `STALE_FENCE_ABORT` | `AUTHORIZATION_INDETERMINATE` | `SNAPSHOT_INCONSISTENT` | `-32033` |
| Cross-process serialization coordinator unavailable or lock timeout | `WATERMARK_UNAVAILABLE` | `AUTHORIZATION_INDETERMINATE` | `COORDINATOR_UNAVAILABLE` | `-32033` |
| Stale `fencing_token` rejected at disclosure-commit (`fencing_token < persisted_max`) | `STALE_FENCE_ABORT` | `AUTHORIZATION_INDETERMINATE` | `STALE_FENCING_TOKEN` | `-32033` |

## 6. Frozen implementation debt and acceptance

No implementation status is implied. A separately authorized implementation must demonstrate: (1) authenticated evidence binding and epoch-first ordering; (2) no read-path bypass; (3) concurrent read-only snapshots; (4) private chunk staging with no lock across I/O (Rank 0); (5) cross-process atomic disclosure-commit linearization backed by the authoritative `brain.sqlite` `fencing_token` boundary in Phase 1 (and consensus lease authority in Phase 2+) with persistent monotonic `fencing_token` (`persisted_max + 1` across restarts), stale-holder zero-byte rejection, and zero-byte fail-closed on coordinator unavailability; (6) global `D4 -> D1 (D1.a -> D1.b) -> D2 -> D3 -> D5` lock-order compliance with single-snapshot `D1.a`/`D1.b` reads and `STORAGE_BUSY_RETRYABLE` contention timeout; (7) correct retry/conflict behavior and restore/ForgetFence races; (8) atomicity of unpublished staging and admitted response units mapped deterministically to registered `-32030`/`-32032`/`-32033`/`-32035`/`-32036` `bmcp_error` responses with non-disclosing `sanitized_detail`; and (9) lease cleanup, deadlock freedom, and tamper-evident audit.

This contract changes no executable implementation and does not prescribe physical storage-engine details or source-code line locations. The bilingual mirrors MUST preserve the same normative requirements and metadata.

### 6.1 Machine-Checkable State Transition Table & Negative Boundary Matrix

#### State Transitions (`T-RP-01`..`T-RP-06`)

| Transition ID | Initial State | Trigger / Input | Guard & Linearization Rule | Target State | Observable Outcome |
|---|---|---|---|---|---|
| `T-RP-01` | `UNADMITTED` | Protected read (`MemoryListChanges` / `MemoryReadVersion` / `MemoryReadAggregate`) | Execute §2 `H -> I -> D` in strict order; bind `(SnapshotId, RestoreGatePhase == RestoreActivated, PermissionEpoch, FenceGeneration)` | `ADMITTED_STAGING` | Open single read-only SQLite snapshot; zero plaintext bytes emitted |
| `T-RP-02` | `ADMITTED_STAGING` | Private staging complete | Close snapshot & release shared admission before I/O (Rank 0); acquire `brain.sqlite` `fencing_token` | `READY_FOR_DISCLOSURE` | Candidate payload staged in private memory; zero external visibility |
| `T-RP-03` | `READY_FOR_DISCLOSURE` | First-byte sink emission commit | Atomically verify `fencing_token == persisted_max` and bound 4-tuple inside cross-process serialization domain | `STREAMING_COMMITTED` | Emit first unit only after atomic commit succeeds |
| `T-RP-04` | `STREAMING_COMMITTED` | Next chunk / bounded batch boundary commit | Re-verify current `fencing_token`, `PermissionEpoch`, `FenceGeneration`, and `RestoreGatePhase` via read-only WAL snapshot in Mode A (zero `BEGIN IMMEDIATE` write lock on read path) or Mode B consensus fence before emission | `STREAMING_COMMITTED` | Emit chunk/batch if and only if recheck passes |
| `T-RP-05` | `ADMITTED_STAGING` / `READY_FOR_DISCLOSURE` | Revocation or `FenceGeneration` advance linearizes before first-byte commit | `abort-before-first-byte` inside serialization domain | `ABORTED_ZERO_BYTE` | Zero plaintext bytes emitted; tamper-evident audit recorded |
| `T-RP-06` | `STREAMING_COMMITTED` | Revocation, `FenceGeneration` advance, or `RESTORE_FENCED` linearizes after chunk `k` | `terminate-stream` before chunk `k+1`; no claim to recall already-disclosed chunk `<= k` | `TERMINATED_FAIL_CLOSED` | Zero bytes for chunk `k+1..`; tamper-evident audit recorded |

#### Negative Boundary Matrix (`N-RP-01`..`N-RP-08`)

| Case ID | Input Precondition | Violation / Interleaving Condition | Expected Fail-Closed Disposition | Wire Code / JSON-RPC | `structured_reason` |
|---|---|---|---|---|---|
| `N-RP-01` | Protected read enters `H -> I -> D` | Missing, malformed, or mismatched H identity/evidence envelope | Reject pre-storage; zero-byte emission | `BMCP_IDENTITY_INVALID` / `-32030` | `IDENTITY_EVIDENCE_INVALID` |
| `N-RP-02` | Concurrent `FenceGeneration` advance | `FenceGeneration` advances after snapshot read and before first-byte commit | `abort-before-first-byte` with zero bytes emitted + audit | `STALE_FENCE_ABORT` / `-32033` | `FENCE_GENERATION_ADVANCED` |
| `N-RP-03` | Concurrent `PermissionEpoch` revocation | Revocation linearizes before first-byte commit | `abort-before-first-byte` with zero bytes emitted + audit | `GRANT_INVALID` / `-32033` | `PERMISSION_EPOCH_STALE` |
| `N-RP-04` | Dual-process race: emission commit linearizes before revocation | Chunk `k` commits before revocation; chunk `k+1` enters serialization domain after revocation | Chunk `k` completes; chunk `k+1` triggers `terminate-stream` + audit | `BMCP_OUTCOME_INDETERMINATE` / `-32036` | `PERMISSION_EPOCH_STALE` |
| `N-RP-05` | Coordinator restart + paused old process resumes | Stale process attempts stream chunk emission with old `fencing_token` (`< persisted_max`) | Atomic pre-emission rejection; zero bytes emitted + audit | `STALE_FENCE_ABORT` / `-32033` | `STALE_FENCING_TOKEN` |
| `N-RP-06` | Cross-process serialization coordinator unavailable or lock timeout | Lock acquisition fails or `uncertain` state (Rank 0 / 5s bound) | Fail-closed zero-byte abort; no local cache fallback | `WATERMARK_UNAVAILABLE` / `-32033` | `COORDINATOR_UNAVAILABLE` |
| `N-RP-07` | Concurrent restore transition | Storage projection enters `RESTORE_FENCED` or `UNKNOWN` before emission | Fail-closed zero-byte abort (`RESTORE_FENCED`) | `WATERMARK_UNAVAILABLE` / `-32033` | `RESTORE_FENCED` |
| `N-RP-08` | Snapshot or lock-order violation | `SnapshotId` 4-tuple mismatch or split `D1.a`/`D1.b` / reverse lock acquisition | Discard private staging; zero-byte abort | `STALE_FENCE_ABORT` / `-32033` | `SNAPSHOT_INCONSISTENT` |
