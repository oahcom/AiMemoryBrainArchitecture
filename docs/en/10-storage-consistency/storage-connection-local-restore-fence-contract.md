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
      last_verification_note: "Architecture contract only; implementation, runtime behavior, crash-injection and production conformance are not demonstrated."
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
    canonical_scope: "Storage connection-local RestoreFenced admission, lock-order adherence, and write-ahead-log checkpoint result semantics"
    canonical_scope_id: "consistency-recovery/storage-connection-local-restore-fence"
    canonical_scope_keywords:
      - connection-local-gate
      - restore-fenced
      - permission-epoch
      - global-lock-order
      - write-ahead-log-checkpoint
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/storage-connection-local-restore-fence-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/storage-connection-local-restore-fence-contract.md"
---
# Storage Connection-Local RestoreFenced, Lock-Order, and Write-Ahead-Log Checkpoint Contract

- Source: [Normative source specification](../../../10-storage-consistency/storage-connection-local-restore-fence-contract.md)
- Source revision: dc32023997cfc14a31217aa7daf7263eb0572c8a
- Chinese counterpart: [连接局部 RestoreFenced、锁序与预写日志检查点契约](../../zh-CN/10-storage-consistency/storage-connection-local-restore-fence-contract.md)
- Version: 1.0.0-draft
- Status: **Draft / Normative architecture target**
- Scope: pure-architecture contract for connection-local admission and checkpoint semantics; no implementation or runtime conformance is claimed.
- Related: Issue #3226; global recovery coordination #3221; schema admission #3225.
## 1. Authority and dependency boundary
This contract adds only the storage-connection-local admission and write-ahead-log checkpoint semantics. It does not create a second restore state machine or replace the global Restore/Witness authority in [the unified recovery contract](../../../10-storage-consistency/unified-forget-restore-fenced-witness-contract.md). It complements [the five-domain lock-order contract](../../../10-storage-consistency/five-domain-physical-consistency-and-lock-order.md) and [the storage physical-consistency contract](../../../10-storage-consistency/storage-physical-consistency-contract.md).
1. Owner D alone issues and advances ForgetOperation identity/state and ForgetFence generation/cursor. Owner I independently owns authorization, PermissionEpoch, and anti-rollback Witness governance. Storage persists and enforces supplied values; it MUST NOT mint, advance, lower, repair, or reinterpret either authority.
2. The global restore coordinator and independent Witness remain authoritative. A local connection gate can only further restrict access; it MUST NOT establish global READY, release a global fence, or substitute for a current D Fence / I PermissionEpoch decision.
3. Storage is an execution role, not an additional Owner. Owner E retains event-ingress facts; Owner F owns derived index/retrieval projections; Owner G owns Context, Delivery and Applied decisions. A local connection being admitted does not assert E acceptance, F freshness, G delivery or Applied status.
4. This contract is subordinate to the global authority and schema contracts. A conflict MUST fail closed and be resolved by the relevant Owner/governance process; this document does not silently supersede either dependency.
## 2. Connection-local RestoreFenced admission

A connection gate is a per-connection, per-operation restriction point. It MUST default to DENY for a newly created, recreated, reconnected, restored, or otherwise not-yet-revalidated connection.

A protected operation MAY proceed only when all applicable predicates are freshly established at its final visibility or commit boundary:
1. The global recovery coordinator reports authoritative READY for the exact recovery generation and target scope.
2. The complete required-domain gate-release proof is present, current, scope-bound, and internally consistent.
3. The applicable independent Owner I Witness proof is valid for the active deployment profile and is outside the database/backup rollback domain.
4. The current Owner D ForgetFence identity, scope and generation match the operation's tenant/partition/target binding.
5. The current Owner I PermissionEpoch and authorization decision match the operation's principal, scope and policy binding.
6. No predicate is unknown, stale, expired, conflicting, unavailable, or unverifiable.

The gate MUST re-check these predicates for every protected operation at its final visibility/commit boundary. Connection-establishment checks or cached authorization snapshots alone are insufficient. Reconnection, process restart, restore, authority epoch change, scope change, or loss of proof invalidates the prior local admission and returns the connection to DENY until revalidated.

The gate MUST DENY when global state is DENY/UNKNOWN, any required proof is missing or stale, either authority is unavailable, the Witness is invalid, or the requested scope cannot be proven. It MUST NOT fail open, silently degrade, self-heal authority, widen tenant/partition scope, or convert a local success into global restore completion.

The gate MUST NOT issue, increment, reconstruct, substitute, or reinterpret a D Fence; MUST NOT issue or cache-forward an I PermissionEpoch; and MUST NOT waive Owner I authorization or Witness requirements. It enforces supplied, current authority only.
## 3. Global lock order and transaction boundaries

The only global multi-domain acquisition order is:

`D4 → D1 → D2 → D3 → D5`
1. This is one total order, not permission to jump from D4 directly to D5 while omitting required intermediate domains. An operation acquires only the domains it needs, but acquires them in their relative order in the total sequence.
2. Acquisitions in reverse order are forbidden. Release follows the reverse of the acquired order. Re-entrancy, callbacks, nested helpers, or a connection-local gate MUST NOT create an implicit reverse acquisition or a new lock rank.
3. Phase 1 co-locates D4, D1 and D2 in one transactional storage boundary. The unit-of-work boundary is strictly one transactional store, one connection context and one atomic write transaction; nested physical file locks and multi-file pseudo-atomic UOW wrappers are forbidden.
4. In Phase 2+, separated stores use the global recovery/coordinator contract and the same logical lock order. Cross-domain coordination MUST NOT be disguised as a local connection transaction.
5. A holder MUST NOT wait for a remote coordinator, network response, or other unbounded external work while holding a physical write transaction or domain critical section. Contention beyond the applicable bounded budget aborts without partial visibility and is classified as retryable storage contention (including `STORAGE_BUSY_RETRYABLE` where applicable).

The D4→D5 relation is only the endpoints of the total order. It does not supersede the intermediate D1, D2 and D3 ordering rules.
## 4. Bounded contention-wait classes

Every connection profile MUST explicitly define finite, positive, reviewable wait budgets for these distinct classes; a missing, zero, negative, non-finite or unbounded budget MUST be rejected rather than replaced by an implicit default:
| Class | Intended work | Relative budget |
|---|---|---|
| Interactive read | User-facing reads and final visibility checks | Shortest bounded wait |
| Business write | Short physical write transaction and commit | Bounded; no coordinator/network wait inside the transaction |
| Background maintenance/recovery | Checkpoint, cleanup, replay and reconciliation | Per-attempt contention-wait budget remains finite; checkpoint/maintenance retries use a separately configured finite positive `max_checkpoint_maintenance_retry_duration`. Offline/restart recovery readiness is governed by B5, not by this checkpoint budget. |

The per-attempt contention-wait budget controls each attempt; it is distinct from the outer checkpoint/maintenance retry budget. `max_checkpoint_maintenance_retry_duration` MUST be explicitly configured as a finite, positive, parseable duration in milliseconds. Its clock starts when the background checkpoint/maintenance retry operation begins and covers every attempt plus all backoff; missing, zero, negative, non-finite, unparseable or unbounded values MUST be rejected. This is a local checkpoint/maintenance bound, not a global B-number budget. B3 is exclusively derived-index catch-up, owned and adjudicated by Owner F; B3 MUST NOT be used as a storage contention-wait budget, write-ahead-log checkpoint, or recovery/retry-duration authority.

Where offline/restart recovery readiness applies, convergence is separately governed by B5: `max_recovery_convergence_duration`, measured from the start of the node recovery procedure, with system-level readiness coordination by Owner A as specified in [system authority boundaries](../../../01-system-architecture/system-boundaries.md) and [storage physical consistency §3.3](../../../10-storage-consistency/storage-physical-consistency-contract.md). B5 is not the per-checkpoint retry budget, and the checkpoint retry budget does not replace or extend B5. The three contention-wait classes remain independent; each outer retry preserves the original operation identity and security bindings. A timeout MUST NOT be reclassified as success. Retry is permitted only for a transient contention outcome that is safe to retry idempotently; permanent, malformed, unknown or authority-related failures are not contention retries.

The existing five-second contention baseline in the global lock-order contract remains the referenced baseline, not an authorization to exceed a stricter per-attempt profile or the finite checkpoint/maintenance retry duration. This contract does not invent numeric per-class overrides.
## 5. Write-ahead-log checkpoint success and retry semantics

For truncating write-ahead-log checkpoint, success is established only when all of the following are verified for the intended database and checkpoint operation:
1. The reported contention indicator is exactly zero.
2. The reported total log-frame count and completed-checkpoint frame count are both known and equal.
3. A post-check confirms that no residual write-ahead-log frames remain to be truncated for the requested checkpoint boundary.

A non-zero contention result, unequal frame counts, residual frames, missing/invalid result fields, unknown database mode, or inability to verify the postcondition MUST NOT be reported as success. Contention or partial completion is a transient `CheckpointBusy` outcome; an unknown or unverifiable result remains UNKNOWN and fail-closed. No new error-code registration is implied by these descriptive outcome names.

Checkpoint contention MUST NOT roll back or alter the terminal outcome of an already committed business transaction. Checkpoint execution is a separate maintenance/recovery lifecycle from business transaction commit and rollback. A failed checkpoint MUST NOT open a connection gate, release RestoreFenced, or make an unverified snapshot visible.

Retries MUST be bounded, idempotent, and tied to the same checkpoint/database identity and recovery operation. Each retry revalidates the active gate and authority proofs; it MUST NOT bypass a changed Fence, PermissionEpoch, Witness, or global recovery state. On retry-budget exhaustion, the target remains RestoreFenced or activation is rejected, and a pending recovery result is retained. False durability, false truncation success, or silent recovery activation is forbidden.
## 6. Negative and concurrency conformance matrix

The following are architecture acceptance vectors, not executed tests. Every vector is **NOT RUN** until an external implementation environment supplies reproducible evidence.
| ID | Input / fault | Required result | Evidence status |
|---|---|---|---|
| CONN-01 | New, recreated, reconnected or post-restore connection | DENY until all global, D, I and Witness predicates are freshly revalidated | NOT RUN |
| CONN-02 | Global DENY/UNKNOWN, missing release proof, stale/expired Witness | DENY; no protected read, write, publication, index rebuild or delivery | NOT RUN |
| CONN-03 | D Fence scope/generation or I PermissionEpoch mismatch | DENY at final visibility/commit boundary; no authority substitution | NOT RUN |
| LOCK-01 | Acquire a required lower-ranked domain after a higher-ranked domain | Reject/abort before partial visibility; no reverse lock acquisition | NOT RUN |
| LOCK-02 | Attempt multi-file UOW or wait for coordinator while holding physical write lock | Reject the pseudo-atomic boundary; no remote wait under physical write lock | NOT RUN |
| LOG-01 | the contention indicator is non-zero, frame counts differ, or residual write-ahead-log frames remain | Transient `CheckpointBusy`; do not claim checkpoint success | NOT RUN |
| LOG-02 | Checkpoint result missing, malformed or unverifiable | UNKNOWN / fail closed; no gate release or activation | NOT RUN |
| LOG-03 | Bounded retry budget exhausted | Keep RestoreFenced or reject activation; preserve pending recovery state | NOT RUN |
| LOG-04 | Crash/restart between checkpoint attempts followed by stale local admission | Revalidate global READY, D Fence, I PermissionEpoch and Witness; otherwise DENY | NOT RUN |
## 7. Ownership and acceptance boundary
- **Owner D:** sole ForgetOperation/Fence authority and generation issuer.
- **Owner E:** event acceptance and event-side facts; preserve event identity and idempotency.
- **Owner F:** derived index/retrieval projection freshness; cannot override D authority or bypass the gate.
- **Owner G:** Context/Delivery/Applied decisions; connection admission is not delivery or Applied acceptance.
- **Owner I:** authorization, PermissionEpoch, independent Witness and anti-rollback policy.
- **Storage execution role:** local admission, persistence and checkpoint outcomes only; no additional Owner and no domain authority.

The normative clauses above specify architecture only. They do not claim implementation, crash-injection, concurrency, runtime conformance, CI acceptance, or Owner approval. All matrix rows remain **NOT RUN** until independently evidenced and accepted through the applicable Owner process.
## 8. References
- [Global five-phase RestoreFenced and Witness contract](../../../10-storage-consistency/unified-forget-restore-fenced-witness-contract.md)
- [Five-domain physical consistency and lock order](../../../10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)
- [Storage physical consistency contract](../../../10-storage-consistency/storage-physical-consistency-contract.md)
- [System authority boundaries](../../../01-system-architecture/system-boundaries.md)
