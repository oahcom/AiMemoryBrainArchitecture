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
      last_verification_note: "Normative architecture target; SQLite crash, checkpoint and recovery conformance remain unverified."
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
    canonical_scope: "SQLite local connection gate, short-transaction durability, Intent/Lease persistence adapter, and WAL checkpoint success criteria"
    canonical_scope_id: "consistency-recovery/sqlite-local-gate-checkpoint"
    canonical_scope_keywords:
      - sqlite
      - gated-connection
      - wal-checkpoint
      - intent-lease
      - restore-fenced
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/sqlite-local-gate-and-checkpoint-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/sqlite-local-gate-and-checkpoint-contract.md"
---

# SQLite Local Gate and Checkpoint Contract

- Version: 1.0.0-draft
- Status: **Draft / Normative architecture target**
- Source: [Canonical specification](../../../10-storage-consistency/sqlite-local-gate-and-checkpoint-contract.md)
- Source revision: b80e5a6ef208e89cd5ee126ae6cfa84d0b3a973f
- Scope: SQLite physical persistence and connection-local gating; no runtime conformance is claimed.
- Issues: physical-adapter side of #3118 and local-gate/checkpoint closure for #3226.

## 1. Authority and scope

This contract defines the SQLite physical adapter boundary. Owner D remains the sole logical authority for `CanonicalCommitCursor`, `ForgetFence`, `ConflictSet`, and logical `Intent/Lease`. Owner E owns SQLite physical persistence, transaction mechanics, local connection gates, and durable read-back evidence only. Owner E MUST NOT become a second logical authority, mint logical epochs, decide Forget, or declare global restore activation.

The global five-domain `RestoreCoordinator` and activation Witness remain defined solely by `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`. The five-domain lock order remains exactly `D4 → D1 → D2 → D3 → D5`, as defined by `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`. This document references those contracts; it does not copy their global state machine, participant registry, or activation protocol.

`GatedConnection` is a single-connection local `RestoreFenced` guard only. An open local gate means only that this connection's local restore fence is not blocking; it NEVER means that the caller is authorized. It cannot establish global activation, verify all five participant receipts, substitute for the independent activation Witness, or replace Owner I's runtime `PermissionEpoch` revalidation. Even when locally open, the connection remains globally fenced until the coordinator presents a current, authenticated activation proof bound to the current restore identity and epoch.

## 2. SQLite atomicity and short-transaction boundary

One atomic unit of work is confined to one SQLite database file, one connection, and one explicit `BEGIN IMMEDIATE` write transaction. Cross-file or attached-database pseudo-atomic UOWs are forbidden: SQLite transaction behavior across multiple database files is not the architecture's global atomicity mechanism. Global multi-domain coordination uses the referenced five-domain protocol and durable participant receipts.

Transactions MUST contain only bounded local SQL and deterministic serialization. No network call, filesystem wait, remote authority request, user callback, sleep, unbounded retry, or other external wait is allowed while a write transaction is held. Acquire/validate D-issued authority before the local transaction when possible; then revalidate its bound generation/epoch in the transaction before applying the local projection. On any mismatch, roll back and remain fenced.

The UOW owns begin/commit/rollback and connection lifetime. It MUST NOT expose a raw connection after the transaction ends or allow nested helpers to commit independently. Commit success is not accepted until the required durability mode has completed and the relevant state has been read back from the same database file. A commit outcome that cannot be determined is `COMMIT_OUTCOME_UNKNOWN`, not success; resolve by durable idempotency identity and read-back, never by blindly replaying a non-idempotent operation.

## 3. Physical persistence for logical Intent/Lease

SQLite stores a durable projection keyed by `intent_id` and immutable `request_digest`. Owner D alone defines and decides the logical state machine; Owner E MUST only adapt D-authorized transitions to SQLite CAS and MUST NOT copy or decide a second logical state machine. The physical record includes current state, holder identity where applicable, `lease_epoch`, attempt identity, D-issued `lease_deadline_tick`, clock-domain/anchor generation, canonical commit reference, and integrity metadata. It MUST NOT create an independent source of truth.

The complete D-owned transition table is:

| From | To | Required D decision / SQLite adapter behavior |
|---|---|---|
| `PENDING` | `LEASED(epoch)` | First lease is D-authorized; persist epoch 1 and D-issued deadline/anchor. |
| `PENDING` | `ABORTED` | Persist D-authorized explicit orphan/recovery abort. |
| `PENDING` | `EXPIRED` | Persist D recovery expiry only after pending-claim deadline plus grace. |
| `LEASED(epoch)` | `COMMITTED` | Atomic CAS matches intent, state, exact epoch and digest; D logical time is strictly before deadline. |
| `LEASED(epoch)` | `ABORTED` | Persist D-authorized explicit abort. |
| `LEASED(epoch)` | `EXPIRED` | Persist D recovery expiry only after lease deadline plus grace. |
| `EXPIRED` | `LEASED(epoch+1)` | Persist a new D-authorized lease only when `now_D > old_deadline + G`; epoch strictly increases. |
| `EXPIRED` | `ABORTED` | Persist D-authorized terminal abort. |
| `COMMITTED` / `ABORTED` | — | Terminal; reject every state transition. |

The adapter performs a single-row CAS over `(intent_id, expected_state, lease_epoch, request_digest)` and checks that the stored epoch never decreases. A zero-row CAS is a conflict, not permission to retry with stale state. Duplicate commit returns `ALREADY_COMMITTED` only after exact read-back of intent, digest, commit identity, and epoch. Deterministic failures are `LEASE_FENCED` for a stale epoch, `LEASE_EXPIRED` for the current epoch at/after its deadline, and `INVALID_INTENT_TRANSITION` for every other illegal transition. Owner E does not allocate epochs, decide expiry, or reinterpret these outcomes.

### Persisted logical lease clock and skew grace

D issues a durable monotonic logical clock tick and deadline; SQLite persists `lease_deadline_tick` plus D clock-domain/anchor generation without substituting its own clock. The durable D logical-clock floor cannot move backward across restart. Wall-clock time, local process monotonic time without a durable D anchor, SQLite rowid, and caller timestamps are not expiry authorities. Owner D alone evaluates deadlines and authorizes expiry/reacquisition.

The bounded `clock-skew grace window` is `G = 5 seconds` in the D logical clock domain. The grace value is also the maximum admitted inter-node clock-skew bound; observed or unprovable skew greater than `G` MUST fail closed and MUST NOT trigger expiry or lease takeover. No attempt may be marked `EXPIRED` and no replacement lease may be acquired at or before `deadline + G`; `EXPIRED → LEASED(epoch+1)` requires `now_D > deadline + G`. The existing holder cannot commit at or after `deadline`; grace delays takeover only and never extends commit authority. If D cannot prove continuity of its durable monotonic clock anchor, expiry and re-leasing remain fail-closed. SQLite's role is limited to persisting the D-issued deadline/anchor and applying D's CAS decision.

Commit acceptance and the local committed projection are written in one `BEGIN IMMEDIATE` transaction, guarded by the current D-issued epoch, deadline decision, and canonical request digest. The result `ALREADY_COMMITTED` is returned only after reading back the same intent, request digest, commit identity, and epoch. Reusing an idempotency key with a different digest returns `IDEMPOTENCY_CONFLICT`.

## 4. Connection-local gate versus global RESTORE_FENCED

The local gate is a durable deny/allow projection on each SQLite connection or its owning database handle. It MUST be checked before opening a write transaction and at the final execution/return boundary. For sensitive reads, recheck it immediately before returning any data; for writes, recheck it at the final execution/commit boundary. This gate enforces only the local `RestoreFenced` condition and is not an authorization decision.

Global `RESTORE_FENCED` remains closed until the global coordinator has completed the required five-domain reconciliation, verified current D/I high-waters, validated every required durable participant receipt, and obtained the independent Witness proof. A connection-local `open` flag cannot override any global pending, unknown, expired, mismatched, or failed state. Any uncertainty closes the local gate and preserves the global fence.

**Independent runtime authorization is mandatory on both sensitive reads and writes.** Owner I's current runtime `PermissionEpoch` MUST be independently revalidated at the final execution/return boundary: immediately before sensitive read data is returned, and immediately before a write is executed/committed. `GatedConnection`, its open flag, a cached gate result, a restore epoch, or a Witness proof MUST NOT stand in for this authorization check or be treated as evidence that `PermissionEpoch` is current. If the current epoch cannot be obtained or validated, is stale/expired, or does not match the operation's authorization context, the read or write MUST be denied fail-closed. The local restore-gate check and the runtime permission check are separate conjunctive requirements; both must pass.

## 5. `busy_timeout` profiles and retry discipline

Use distinct bounded connection profiles; the values below are normative initial ceilings, not invitations to wait indefinitely:

| Work class | `busy_timeout` ceiling | Retry rule |
|---|---:|---|
| Foreground read | 250 ms | At most one bounded retry when the operation is safe to repeat; otherwise return `BUSY_READ`. |
| Foreground write UOW | 1,000 ms | No retry while holding a transaction; roll back, then at most one caller-level retry with the same idempotency identity. |
| Background recovery/checkpoint | 5,000 ms | Bounded exponential backoff with a fixed attempt/deadline budget; preserve `RestoreFenced` on exhaustion. |

Profiles MUST be applied to dedicated connection classes rather than changing a shared connection's timeout while another operation is active. The effective timeout is always finite. `SQLITE_BUSY`, `SQLITE_LOCKED`, timeout, or retry-budget exhaustion is observable and MUST NOT be translated into success or partial activation.

## 6. WAL checkpoint and physical reclaim success

`PRAGMA wal_checkpoint(TRUNCATE)` is successful only when all of the following are proven for the target database:

1. SQLite reports `busy == 0`.
2. SQLite reports `log_frames == checkpointed_frames`.
3. The returned checkpoint tuple is exactly `busy == 0`, `log == 0`, and `checkpointed == 0`.
4. After the checkpoint operation and required connection coordination, the physical WAL is a valid zero-frame state if ANY one of these conditions holds: (a) the WAL file is absent; (b) the WAL file exists and is exactly 0 bytes, the standard `SQLITE_CHECKPOINT_TRUNCATE` outcome; or (c) the WAL file exists with only its 32-byte header and zero complete WAL frames. No frame payload may remain.

The implementation MUST read and validate all three returned checkpoint tuple values; a successful SQL call or zero process exit code alone is insufficient. It MUST independently read back the post-TRUNCATE WAL file state and verify one of the three zero-frame conditions above. Retry is bounded by both attempt count and elapsed deadline. A busy reader, non-zero tuple value, mismatched frame count, inaccessible WAL, uncertain file state, I/O error, or failed independent read-back means checkpoint failure.

Checkpoint failure MUST leave `RestoreFenced` closed, retain the cleanup debt, and return a deterministic failure such as `CHECKPOINT_BUSY`, `CHECKPOINT_INCOMPLETE`, or `CHECKPOINT_OUTCOME_UNKNOWN`. It MUST NOT mark T2 complete, release the local gate, or claim that forgotten bytes have been physically reclaimed. A later retry must revalidate the same fence generation and cleanup task identity.

## 7. F8 physical-boundary closure for #3118

The physical contract closes the SQLite side of F8 without promoting storage to logical authority:

- **Intent persistence:** durable intent row and request digest are committed before the caller receives durable acceptance.
- **Lease persistence:** D-issued `lease_epoch` is persisted monotonically and checked by CAS on every state-changing operation.
- **Commit persistence:** local commit projection and idempotency result are atomic; ambiguous outcomes are resolved by read-back.
- **Watermark persistence:** only contiguous D-confirmed commits advance the gap-free watermark.
- **Recovery:** every crash point maps to a deterministic state and error; no timestamp or rowid inference.
- **Short transactions:** no remote wait occurs while holding SQLite write locks.

This resolves the physical-adapter responsibility left Under-Review in the earlier storage physical-consistency discussion. It does not claim to close any global D/I logical decision or global five-domain activation requirement.

## 8. Crash-recovery matrix

| Crash / fault point | Durable observation on restart | Required recovery |
|---|---|---|
| Before `BEGIN IMMEDIATE` | No local mutation | Retry only under D-authorized current state. |
| After begin, before row update | Transaction rolls back | Re-read D state; no lease or commit is inferred. |
| After update, before COMMIT | Transaction rolls back | Same as pre-commit; preserve idempotency identity. |
| COMMIT response lost | Outcome unknown | Read back intent, digest, epoch and commit identity; return `ALREADY_COMMITTED` only on exact match. |
| After commit, before caller response | Durable committed row | Idempotent retry returns the same committed result after read-back. |
| During lease expiry | Epoch/expiry may have advanced in D | Reject stale holder; a new lease requires a higher epoch. |
| During checkpoint | Busy or partial frame counts | Keep `RestoreFenced`; retry within bounded budget. |
| After checkpoint, before gate release | WAL verified but activation not proven | Keep gate closed until global coordinator/Witness authorizes activation. |
| Missing or regressed watermark | Gap or monotonicity violation | Fail closed; do not synthesize missing commits. |

## 9. Negative test vectors

| Vector | Condition | Required result |
|---|---|---|
| S-01 | UOW attaches a second database and claims atomic commit | Reject architecture path; no cross-file atomicity claim. |
| S-02 | Remote authority call attempted inside write transaction | Reject/defer before acquiring or while releasing local transaction; never wait under lock. |
| S-03 | Stale `lease_epoch` attempts commit | CAS fails with `LEASE_FENCED`; watermark unchanged. |
| S-04 | Repeated commit has same key but different digest | `IDEMPOTENCY_CONFLICT`; no mutation. |
| S-05 | Sequence N+1 committed while N is missing | Watermark remains before N; gap is visible. |
| S-06 | `wal_checkpoint(TRUNCATE)` returns busy or unequal frame counts | `RestoreFenced` remains closed; T2 remains pending. |
| S-07 | Checkpoint tuple matches but WAL still has a complete frame | Reject checkpoint success. |
| S-08 | Local gate is open but global Witness is absent/stale | Reject read/write activation; remain globally fenced. |
| S-09 | Commit result is ambiguous after connection loss | Resolve by exact durable read-back; never blind non-idempotent replay. |

## 10. Seven-question engineering gate (Q1-Q7)

| Gate | Required answer / evidence |
|---|---|
| Q1 Authority | D owns logical decisions; E owns SQLite durability only; global RestoreCoordinator remains singular. |
| Q2 State space | Local rows project D's Intent/Lease states; no local second state machine or activation state. |
| Q3 Atomic boundary | One file, one connection, one short `BEGIN IMMEDIATE`; no cross-file pseudo-atomic UOW. |
| Q4 Failure closure | Busy, unknown commit, WAL mismatch, stale epoch, or missing Witness keeps `RestoreFenced`. |
| Q5 Idempotency | CAS, request digest, `ALREADY_COMMITTED`, and exact read-back make retries deterministic. |
| Q6 Proof | Crash matrix, checkpoint tuple plus WAL frame read-back, and S-01…S-09 tests. |
| Q7 Complexity | Reuse the global five-domain protocol; no duplicated coordinator, authority, retry loop, or connection policy. |

## 11. Deferred implementation and acceptance

This is a normative target, not evidence of deployed behavior. Implementation acceptance requires crash injection at every matrix boundary, deterministic error-code tests, proof of lease monotonicity and gap-free watermark behavior, bounded checkpoint retries, and evidence that local gate release is subordinate to global activation proof. No Rust source, CI script, global coordinator, or existing specification is modified by this document-only change.
