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
        - "Issue #3129: production BMCP read-path authority and restore-fence gating"
        - "Issue #3101: PermissionEpoch revocation stream"
        - "Issue #3114: concurrent Forget/Read/Replay master issue"
        - "Issue #3129 comment IC_kwDOVwHcdc8AAAABwLWAxA: pure-architecture freeze boundary"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Architecture contract only. No Rust implementation, runtime conformance, or production behavior is claimed. Rust changes remain frozen implementation debt under Issue #3129 comment IC_kwDOVwHcdc8AAAABwLWAxA."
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
- Source revision: 42cd0edf4a39afb424f6366c228913024d7f8d60

# Production Read-Path Authority and Restore-Fence Gating Contract

- Contract version: **1.0.0 (Draft)**
- Status: **DRAFT / UNVERIFIED / PURE-ARCHITECTURE CONTRACT**
- Scope: Issue #3129; production BMCP read path H → F → D.
- Authority boundary: This document defines required architecture and acceptance criteria. It does not approve, implement, or attest to Rust changes.

## 1. Purpose, scope, and non-claims

This contract closes the production read-path boundary from BMCP transport authentication (H), through memory-runtime authority verification (F), to canonical storage (D). A production BMCP read MUST NOT reach SQLite change enumeration unless the request has passed the runtime's verified-authority gate and the storage transaction has independently passed the restore-fence gate.

The contract covers:
- transport identity and authorization-evidence binding;
- immutable PermissionEpoch propagation and revocation currentness;
- cross-evidence verification by VerifiedReadAuthority;
- storage-side RESTORE_FENCED admission within the same transaction boundary as list_changes;
- deterministic fail-closed decisions, error classification, audit evidence, and no-side-channel response behavior;
- implementation-debt registration and post-unfreeze verification.

This is a pure architecture/documentation stage. The freeze boundary recorded in Issue #3129 comment IC_kwDOVwHcdc8AAAABwLWAxA remains controlling. No crates/**, scripts/ci/**, generated code, or existing contract is changed by this work. Every Rust change listed below remains **OPEN IMPLEMENTATION DEBT** until separately authorized and implemented. No statement in this contract means that the Rust code already satisfies it.

## 2. Verified source baseline and current gaps

The following are observations from the target branch source, not proposed behavior:

| Source | Verified current structure | Gap this contract closes |
|---|---|---|
| crates/bmcp-server/src/transport_auth.rs:13-19, 21-57 | AuthenticatedTransportIdentity carries principal_id, tenant_id, principal_class, scopes, capabilities. from_verified_claims validates non-empty values. | It has no permission_epoch or AuthorizationEvidence field. |
| crates/bmcp-server/src/composition.rs:12-24, 27-39 | ProductionMemoryReadComposition::open opens SqliteMemoryStorage and constructs SqliteMemoryReadPort directly. | The production composition bypasses memory-runtime authority orchestration. |
| crates/bmcp-server/src/sqlite_memory_read.rs:156-176, 232-272 | SqliteMemoryReadPort::search_candidates validates only a non-empty principal, derives a tenant scope, then calls store.list_changes directly; read_verified directly calls read_memory, read_revision, and read_content_trust. | Both production read-port methods reach storage without VerifiedReadAuthority::verify. |
| crates/memory-runtime/src/evidence_verify.rs:14-30, 59-83, 99-171 | VerifiedReadAuthority::verify accepts AuthorizationEvidence, ForgetFenceEvidence, CommitEvidence and validates principal, tenant, scope, operation, epoch, fence, and commit. | The production BMCP composition does not route its read through this verifier. |
| crates/memory-authorization/src/evidence.rs:81-87, 89-146, 148-171 | AuthorizationEvidence has private principal, tenant, scopes, operation, and PermissionEpoch fields; trusted minting validates them. | Transport identity does not currently carry this evidence end-to-end. |
| crates/memory-runtime/src/evidence.rs:39-45, 68-117 | ForgetFenceEvidence is privately minted and only issued when the effective fence is Inactive; Unknown and blocking states fail. | The production read path does not use this evidence gate. |
| crates/memory-storage-sqlite/src/lib.rs:1412-1488 | SqliteMemoryStorage::list_changes validates scopes, returns early for limit zero, and queries commit_log while filtering canonical and authoritative Forget fences. | It has no RESTORE_FENCED check or enclosing restore-admission transaction. |
| crates/memory-storage-sqlite/src/lib.rs:4662-4666; crates/memory-storage-sqlite/src/restore_gate.rs:279-475, 492-670, 684-855 | The adapter re-exports authenticated anti-rollback anchor types and RestoreOutcome. write_authenticated_anti_rollback_anchor, bind_restore_anchor, candidate validation, live-authority validation, and authenticated restore implement anchor/currentness checks; bind_restore_anchor and restore activation use BEGIN IMMEDIATE. | No ensure_restore_activated() method or list_changes restore gate exists in the inspected source. |
| crates/memory-storage/src/lib.rs:10-38 | StorageError includes PermissionDenied, InvalidSchema, TransactionUnavailable, StaleVersion and related errors. | There is no dedicated RESTORE_FENCED error variant in this baseline. |
| crates/bmcp-server/src/memory_read.rs:179-207 | MemoryReadPortError exposes stable Unknown, Unavailable, InvalidRequest, Unauthorized, NotFound, IntegrityFailure categories. | No public restore-state detail may be added if it would reveal resource existence or internal restore progress. |

The inspected source also establishes useful invariants to preserve:
- AuthorizationEvidence has no public unchecked constructor and is not deserializable from untrusted transport input.
- ForgetFenceState::is_blocking treats every state other than Inactive as blocking; ForgetFenceEvidence::issue rejects Unknown and every blocking state.
- VerifiedReadAuthority::verify checks epoch equality before evaluating the Forget fence state; a mismatch is classified as EpochExpired when the authorization epoch is lower than both other epochs, otherwise PermissionEpochMismatch.
- Existing authenticated restore logic checks non-regressing fence generation, permission epoch, and commit cursor. This anti-rollback behavior is not a substitute for a live read-admission fence.

## 3. H → F → D production topology

The only permitted production read topology is:

    H: bmcp-server transport authentication and request binding
       ↓ authenticated identity + immutable authorization evidence
    F: memory-runtime verified-read orchestration
       ↓ VerifiedReadAuthority::verify(auth, forget_fence, commit)
       ↓ immutable verified read snapshot / storage-port invocation
    D: memory-storage port → memory-storage-sqlite
       ↓ same-transaction RESTORE_FENCED admission
       ↓ complete ChangePage or fail-closed error
    H: protocol result mapping (no partial page, cursor, or metadata on denial)

### H — transport and dispatch

1. Credential bytes MUST originate outside JSON-RPC parameters and tool arguments. AuthenticatedTransportIdentity MUST only be produced by the trusted TransportAuthenticator after successful credential validation.
2. H MUST bind principal, tenant, principal class, scopes, capabilities, permission_epoch, and AuthorizationEvidence to the same authenticated request and the same authorization decision.
3. H MUST NOT infer permission_epoch from a client argument, cached DTO default, database row, or transport claim that has not been checked against the authoritative PermissionEpoch source.
4. H MUST NOT mint AuthorizationEvidence from strings supplied by the request. It MUST receive the already-issued typed evidence from the trusted authorization resolver.
5. Missing identity, missing evidence, missing epoch, an empty principal/tenant/scope, or a failed authentication result MUST terminate dispatch before any memory-storage call.

### F — runtime authority verification

1. memory-runtime is the sole production orchestration boundary between BMCP and the storage port for protected reads.
2. F MUST call VerifiedReadAuthority::verify with the AuthorizationEvidence, ForgetFenceEvidence, and CommitEvidence for the same principal, tenant, operation, scopes, and PermissionEpoch.
3. The operation MUST be MemoryListChanges for change enumeration and MUST map to FenceOperation::Read.
4. The runtime MUST verify the canonical scope set, tenant, principal, permission epoch, observed Forget fence, and canonical commit as one bound evidence set. It MUST NOT combine individually valid evidence minted for different request contexts.
5. F MUST NOT treat an Unknown or unavailable authority, absent evidence field, stale epoch, non-Inactive Forget fence, or commit cursor behind the observed fence as a successful read.
6. The storage invocation MUST be reachable only after successful F verification. BMCP production code MUST NOT construct or call SqliteMemoryStorage::list_changes directly.
7. The storage adapter MUST remain behind the backend-neutral storage port. memory-storage-sqlite MUST NOT create a dependency cycle by importing memory-runtime; the verified orchestration owns the downward call and supplies the verified snapshot dimensions required for storage-side race checks.

### Content/version reads — same F → D gate

`SqliteMemoryReadPort::read_verified` is a protected production content-read path, not a post-gate convenience operation. The inspected `crates/bmcp-server/src/sqlite_memory_read.rs:232-272` directly calls `read_memory`, `read_revision`, and `read_content_trust`; therefore each of these calls MUST be reachable only after the same runtime-owned `VerifiedReadAuthority` admission as change enumeration. The request MUST carry the operation actually authorized for its semantics: `AuthorizationOperation::MemoryReadVersion` and `AuthorizationOperation::MemoryReadAggregate` are real enum variants, and `crates/memory-runtime/src/evidence_verify.rs:33-49` maps both, as well as `MemoryListChanges`, to `FenceOperation::Read`. Do not relabel a content read as `MemoryListChanges` merely to reuse its evidence.

For `read_verified`, D MUST execute `ensure_restore_activated()` / authoritative `RESTORE_FENCED` admission before `read_memory`, `read_revision`, or `read_content_trust`, and MUST keep the gate observation, all three content/trust reads, ownership/scope checks, and response construction within one SQLite transaction or equivalent serialized read snapshot. Any fenced, unknown, corrupt, unavailable, or concurrently activated restore state MUST abort the whole response: no content, provenance, trust/taint, candidate metadata, or partial result may escape. The same snapshot rule applies to `search_candidates` when it follows `list_changes` with per-record memory/revision/trust reads.

### D — canonical storage and restore gate

1. D MUST accept protected production change enumeration only from the runtime-owned verified-read path. Direct unverified BMCP-to-SQLite access is prohibited.
2. SqliteMemoryStorage::list_changes MUST invoke ensure_restore_activated() before any result-bearing work, including the limit-zero fast path, cursor processing, statement preparation, row iteration, or page metadata construction.
3. ensure_restore_activated() MUST execute within the same SQLite transaction or equivalent serialized admission boundary as the list_changes query. A check performed before the transaction, on a different connection, or from a stale cache is insufficient.
4. The gate MUST read authoritative restore state. RESTORE_FENCED, unknown state, missing/corrupt state, unreadable state, stale activation evidence, or a transaction/lock failure MUST reject the read.
5. The storage transaction MUST bind the restore-state observation to the query snapshot. A restore-fence activation MUST NOT race between a successful gate check and the commit-log read. The implementation MUST serialize fence activation and read admission using a transaction/lock protocol that provides this property; a SQLite transaction mode such as BEGIN IMMEDIATE is one possible mechanism, not an assertion about the current list_changes implementation.
6. If the verified snapshot carries permission-epoch, Forget-fence, and canonical-commit observations, D MUST compare them with the authoritative storage high-water marks under the same transaction. A newer revocation or Forget fence observed after F verification MUST invalidate the read rather than allow a time-of-check/time-of-use gap.
7. D MUST buffer the complete page and derive next_cursor only after every row, scope check, and gate succeeds. Any failure MUST discard the whole page and roll back/close the transaction.

## 4. AuthenticatedTransportIdentity extension and evidence binding

The future AuthenticatedTransportIdentity contract MUST include these required, non-optional fields:

| Field | Required semantics |
|---|---|
| permission_epoch | Typed PermissionEpoch from the authoritative authorization/revocation resolver; not a caller-selected integer or optional default. |
| authorization_evidence | Typed AuthorizationEvidence minted by the trusted authorization issuer; not raw JSON, a serialized assertion, or a reconstructed copy of its private fields. |
| principal_id / tenant_id | Exact identity pair bound by AuthorizationEvidence; no cross-tenant substitution. |
| scopes / capabilities | Canonical request authorization dimensions; no broadening, fallback, or default grant during projection. |

Binding invariants:

- identity.permission_epoch MUST equal identity.authorization_evidence.permission_epoch().
- The evidence principal and tenant MUST equal the authenticated identity principal_id and tenant_id.
- The evidence scopes MUST exactly bind the canonical scopes carried by the authenticated identity for this operation; subset widening, scope union, implicit wildcard, or lossy normalization is forbidden.
- For change enumeration, the evidence operation MUST be `MemoryListChanges`; for content reads, it MUST be the actual `MemoryReadVersion` or `MemoryReadAggregate` operation selected by the request semantics. The verifier maps each of these read operations to `FenceOperation::Read`.
- The evidence is immutable for the lifetime of a request. No middleware, retry, replay handler, adapter, or storage layer may replace its epoch or authorization evidence after F verification.
- The original AuthorizationEvidence object MUST be passed through the trusted call chain. Reconstructing it from principal/tenant/scope/epoch strings is prohibited.
- Missing or mismatched fields fail closed at the boundary. A compatibility constructor that silently fills epoch/evidence, treats missing values as zero, or accepts legacy unauthenticated reads MUST NOT be introduced.
- Credentials, tokens, cookies, raw authorization payloads, and secret material MUST NOT be included in audit records or protocol errors.

### Persisted PermissionEpoch high-water — mandatory first phase

The authoritative source MUST be durable and external to the process-local `PermissionEpochRegistry`. Its lookup and continuity interface MUST be keyed by the authenticated policy partition and issuer (the in-tree `PolicyDomain` itself contains tenant, grant_domain, and issuer; issuer remains an explicit authenticated partition dimension), and MUST return the persisted high-water `PermissionEpoch` together with the durable invalidation sequence/watermark needed to prove continuity. The interface MUST atomically establish: (a) exact policy-domain/issuer binding; (b) no sequence gap, replay gap, partition gap, or unavailable authority; (c) non-regressing epoch and sequence progression; and (d) the evidence epoch is current at the admission cut. A process-local cache or `PermissionEpochRegistry` result may assist sequencing but MUST NOT substitute for this persisted authority.

The end-to-end stage order is normative and applies before any fence evaluation: **resolve and validate the persisted PermissionEpoch high-water first; only after it succeeds may the orchestrator call `ForgetFenceEvidence::issue`; only after issuance may it call `VerifiedReadAuthority::verify`; only after F succeeds may D evaluate restore admission and read data**. An expired, ahead-of-authority, mismatched, gapped, or unprovable epoch MUST stop the pipeline before `ForgetFenceEvidence::issue` can inspect/short-circuit on Active or Unknown fence state. The current `ForgetFenceEvidence::issue` API itself evaluates the effective fence before minting evidence, so callers MUST NOT invoke it before this first phase; the post-unfreeze API/orchestration MUST make that ordering structurally enforceable rather than relying on call-site convention.

### Relationship to Issue #3101 — PermissionEpoch revocation stream

Self-contained bounded revocation synchronization contract

This contract does not depend on the merged, approved, or completed state of Issue #3101. Issue #3101 is an issue-tracking reference only. The following values are the normative defaults for this contract and MUST NOT be treated as pending upstream parameters.

Each authenticated (policy_domain, issuer) partition MUST maintain an independent durable PermissionEpoch high-water and contiguous invalidation sequence.

One synchronization attempt MUST have a maximum duration of 100 ms.

A synchronization operation MUST perform at most three attempts, with retry delays of 25 ms and 50 ms. Total synchronization time MUST NOT exceed 250 ms, including connection establishment and response processing.

No retry, backoff, or queue wait may extend the 250 ms total deadline.

Each policy-domain/issuer partition MUST have an independent circuit breaker. Five consecutive synchronization failures MUST open that partition's breaker for 30 seconds. Other partitions MUST remain unaffected.

An open breaker, missing high-water, invalid signature, sequence gap, replay gap, epoch regression, partition mismatch, issuer mismatch, or synchronization deadline expiration MUST produce PERMISSION_EPOCH_UNAVAILABLE.

PERMISSION_EPOCH_UNAVAILABLE MUST terminate the request before ForgetFenceEvidence::issue, VerifiedReadAuthority::verify, or any storage access. The request MUST NOT fall back to PermissionEpochRegistry, a stale cache, another issuer, or another policy domain.

An epoch mismatch MUST produce EPOCH_EXPIRED or PERMISSION_EPOCH_MISMATCH according to the existing deterministic classification in section 6.

Every failure MUST discard buffered results. The public response MUST contain no records, content, cursor, page count, provenance, trust metadata, resource-existence information, or partial response.

Internal audit MUST record the partition-scoped failure classification and synchronization outcome without recording credentials, raw authorization evidence, memory content, or unredacted resource identifiers.

The 250 ms synchronization deadline, 30-second partition-local breaker interval, and three-attempt retry limit are fixed contract parameters. Implementations MUST NOT silently increase them or substitute unbounded retries.

Issue #3101 (`PermissionEpoch` revocation/invalidation stream) is retained as the upstream tracking reference for sequencing, replay, high-water, and policy-domain isolation concerns. This contract independently fixes the admission and resynchronization parameters required by this read path: at most 3 synchronization attempts, each attempt bounded by 100 ms, with 25 ms and 50 ms delays before attempts two and three respectively, for a maximum synchronization window of 250 ms; a policy-domain-local circuit breaker opens after 5 consecutive synchronization failures and remains open for 30 seconds. These values and the fail-closed result classes are normative in this contract and do not await #3101 finalization. Issue #3101 is a tracking and compatibility reference only, not a normative prerequisite; this statement does not assert that #3101 has been approved or implemented.

- A read MUST use an epoch current for the applicable policy domain at the read admission boundary.
- A revocation event, epoch high-water advance, stream gap, replay gap, or unavailable authoritative registry invalidates older cached evidence for the affected policy domain.
- While the stream is known to be incomplete or its durable high-water cannot be established within the fixed 250 ms synchronization window, protected reads MUST fail closed with `PERMISSION_EPOCH_UNAVAILABLE`. A policy-domain-local circuit breaker MUST open after 5 consecutive synchronization failures and remain open for 30 seconds; while open, protected reads MUST fail closed with the same result. Synchronization MUST NOT exceed 3 attempts, each bounded by 100 ms, with 25 ms and 50 ms delays before attempts two and three. Failure MUST occur before `ForgetFenceEvidence::issue`, `VerifiedReadAuthority::verify`, or storage access. An unbounded wait, stale-cache fallback, cross-domain epoch substitution, and disclosure of whether an epoch, tenant, or policy domain exists are forbidden. These parameters are fixed by this contract; Issue #3101 is a tracking and compatibility reference only.
- A newer epoch in any bound evidence than the transport epoch is not silently reconciled by overwriting one field. It is a mismatch and the request is rejected.
- Recovery MUST re-resolve and re-mint the complete evidence set; it MUST NOT mutate an already-bound request's epoch in place.

### Relationship to Issue #3114 — concurrent Forget/Read/Replay master issue

PermissionEpoch revocation and final-disclosure linearization

This contract defines its own final-disclosure rule and does not depend on an unmerged implementation or approval state of Issue #3114 or any other upstream work item.

The authoritative PermissionEpoch provider MUST expose a durable, linearizable, partition-scoped PermissionEpochAdmissionGate with shared-read admission and exclusive-revocation operations.

A protected read MUST acquire a shared admission lease after validating the persisted high-water and before F-to-D handoff. The lease MUST bind the exact authenticated (policy_domain, issuer), PermissionEpoch, invalidation sequence, and gate epoch.

The read MUST retain the lease through storage admission, complete result buffering, final authorization-currentness validation, and the final response-publication linearization point.

A revocation MUST acquire exclusive admission for the affected partition. Exclusive admission MUST prevent new read leases and MUST wait for existing read leases to complete publication or abort before committing the new PermissionEpoch high-water.

If revocation obtains exclusive admission first, subsequent reads MUST observe the new high-water and reject stale evidence. If a read obtains shared admission first, that read MUST either complete publication before the revocation commits or abort with no externally visible result. Exactly one ordering MUST be established by the durable gate.

Lease acquisition MUST complete within 250 ms. Final protected response publication MUST complete within 2 seconds of acquisition. Failure to acquire, maintain, validate, or release the lease MUST abort the entire read and MUST NOT publish buffered results.

The storage transaction MUST recheck the exact bound epoch and invalidation sequence against the authoritative high-water while holding the applicable admission lease. A process-local PermissionEpochRegistry or cached epoch MUST NOT satisfy this check.

A read MUST NOT publish after its lease expires, is revoked, or becomes unverifiable. A response already buffered in memory MUST be discarded if final validation fails.

EPOCH_EXPIRED, PERMISSION_EPOCH_MISMATCH, PERMISSION_EPOCH_UNAVAILABLE, and STORAGE_TRANSACTION_UNAVAILABLE MUST remain distinct internal failure classifications. All MUST map to a non-disclosing protected-read denial or unavailable result.

Any failure MUST produce zero externally visible records, content, cursor, page count, provenance, trust/taint metadata, candidate identifiers, or partial response. Public error shape MUST NOT reveal the revocation state, resource existence, policy-domain state, or internal gate state.

This admission protocol MUST be used by both list_changes and read_verified. Replay MUST use the same partition-scoped ordering and MUST NOT bypass it through a lower-level storage call.

The shared-read/exclusive-revocation gate is the normative synchronization boundary. A check performed only at F verification or only at storage transaction start is insufficient to prove final-disclosure currentness.

Issue #3114 is retained solely as a tracking and compatibility example and does not own normative authority under this contract; its approval or completion is not a normative prerequisite. This contract is the BMCP H → F → D production-read child contract.

- The read is bound to one causally consistent cut containing PermissionEpoch, Forget-fence generation/cursor, canonical commit cursor, and the applicable typed watermark.
- A read MUST NOT combine a newer epoch with an older fence, a newer commit cursor with an older watermark, or observations from different tenant/policy domains.
- The F-to-D handoff MUST carry enough immutable observed dimensions for D to reject a read if the authoritative high-water advances before storage admission.
- A Forget fence activated before D admission MUST block the read. A fence activated after the read's transaction snapshot MUST be serialized after the read or invalidate it; it MUST NOT be invisible to a read that claims a later causal cut.
- Replay MUST use the same currentness rules and MUST NOT bypass the read gate by invoking a lower-level storage enumeration path.
- This contract does not redefine #3114's global linearization point, replay state machine, or cross-domain coordinator.

### ForgetFence concurrent read linearization

ForgetFenceAdmissionGate is the normative synchronization boundary for concurrent protected reads and ForgetFence activation. It MUST be backed by a durable, linearizable authority partitioned by authenticated (policy_domain, issuer). A process-local registry, cached fence observation, evidence snapshot, or storage-transaction snapshot MUST NOT substitute for this authority.

The following protocol is mandatory:

1. Read admission. Before ForgetFence evidence verification (F), every protected read MUST acquire a shared read lease from ForgetFenceAdmissionGate. The lease MUST be bound to the authenticated policy_domain, issuer, and the authoritative ForgetFence generation observed at acquisition. Missing identity binding, unknown generation, unavailable authority, or an unprovable generation MUST reject the read.

2. Fence verification. F MUST verify the ForgetFence evidence against the exact generation bound to the shared lease. Evidence referring to another generation, an older generation, or an unprovable generation MUST be rejected. Successful F verification MUST NOT independently grant permission to bypass or release the admission lease.

3. Exclusive activation. Any ForgetFence activation or generation-changing transition MUST acquire an exclusive admission lease from the same authoritative partition. Exclusive acquisition MUST prevent new shared read leases from being admitted and MUST wait until all previously admitted shared leases have either completed final response publication or been aborted and discarded. The activation MUST NOT commit its new generation or become externally authoritative before this drain completes.

4. Linearization. A protected read MUST retain its shared lease throughout authorization, storage admission, data retrieval, response construction, and the final response publication linearization point. The gate MUST provide an atomic publication-and-release operation, or an equivalent linearizable protocol, which verifies that the lease remains valid and commits final response publication at the same linearization boundary at which the shared lease is released. A release acknowledgment MUST NOT be treated as successful publication if the atomic operation fails. An exclusive activation MUST linearize only after all previously admitted reads have published successfully or aborted without publication.

5. Global acquisition order and deadlock prevention. All operations that require multiple admission authorities MUST acquire those authorities in the same global order, regardless of whether the operation is a protected read or a coordinated revocation, activation, or restore transition:

The mandatory global acquisition order is:

PermissionEpochAdmissionGate

ForgetFenceAdmissionGate

RestoreAdmissionGate

For protected production reads requiring all three authorities, the operation MUST acquire a shared lease from PermissionEpochAdmissionGate first, then a shared lease from ForgetFenceAdmissionGate, and finally a shared lease from RestoreAdmissionGate.

For coordinated revocation or activation operations requiring exclusive access to multiple authorities, including installation, activation, replacement, or removal of a restore fence, the operation MUST acquire the required exclusive leases in exactly the same global order: PermissionEpochAdmissionGate first, ForgetFenceAdmissionGate second, and RestoreAdmissionGate third. Shared and exclusive acquisition MUST preserve the same relative ordering. An operation requiring only a subset of these authorities MUST preserve the relative order of the authorities it acquires.

An operation MUST NOT acquire any admission authority in reverse order. It MUST NOT hold a later-acquired lease while attempting to acquire an earlier authority. It MUST NOT introduce cross-order acquisition, nested re-entry, or lock-order inversion through nested calls, callbacks, retries, replay, restore orchestration, coordinated revocation or activation, or error handling. An operation MUST NOT reacquire an already-held admission authority through nested or re-entrant execution.

This single global acquisition order MUST be enforced across all production read paths, authority transitions, restore transitions, and all associated code paths. Bounded acquisition deadlines MUST NOT substitute for, weaken, or waive this ordering invariant.

All acquired leases MUST be released or aborted on every success, failure, timeout, cancellation, and error exit path. Retries, Replay, Restore orchestration, restore-fence installation or activation, and coordinated revocation or activation MUST preserve the same global acquisition order without exception.

Implementations MUST demonstrate that no possible execution interleaving can create a circular wait or deadlock among PermissionEpochAdmissionGate, ForgetFenceAdmissionGate, and RestoreAdmissionGate, including interleavings involving shared readers, exclusive transitions, nested operations, retries, and restore orchestration. The demonstration MUST cover all three authorities rather than relying solely on pairwise ordering checks.

6. Fixed deadlines. Shared lease acquisition MUST complete within 250 ms. The complete protected-read operation, including any required lease renewal, storage work, response construction, and final response publication, MUST complete within 2 seconds. Exclusive admission acquisition MUST complete within 2 seconds. Implementations MUST NOT extend these deadlines through unbounded retries.

7. Lease validity and failure. Lease renewal MUST preserve the original authority partition and generation binding. Acquisition failure, renewal failure, lease expiry, authority discontinuity, invalid lease ownership, or failure of the atomic publication-and-release operation MUST fail closed. The implementation MUST abort the read, discard every buffered row and constructed response, and return no content, partial page, cursor, candidate identifier, provenance, trust metadata, or other protected-read metadata. A failed or expired lease MUST NEVER be treated as valid based on a cached observation.

8. Activation failure. Exclusive acquisition timeout, failure to drain existing readers, authority unavailability, or failure to commit the activation MUST NOT be interpreted as successful activation or successful read admission. The authority MUST preserve its last provable generation and MUST reject any operation whose current fence state cannot be established. No partial activation or partially visible read is permitted.

9. Scope of guarantee. This protocol is a normative synchronization requirement, not an implementation-status assertion. F-stage evidence verification alone is insufficient because a fence can activate after verification. A storage-transaction starting snapshot alone is also insufficient because it does not serialize the complete interval through final response publication. Both are insufficient substitutes for the shared/exclusive admission protocol defined here.

The implementation MUST demonstrate that every protected production read, including MemoryReadVersion, MemoryReadAggregate, MemoryListChanges, zero-limit enumeration, and replay enumeration, participates in this same admission protocol. No production read entrypoint may bypass the gate.

This section defines required future behavior. It does not assert that ForgetFenceAdmissionGate, atomic publication-and-release, or the associated synchronization guarantees are currently implemented or runtime-verified.

## 5. Storage RESTORE_FENCED contract

### State model

The storage adapter MUST expose an authoritative restore-admission state with at least:
- RESTORE_FENCED: restore is in progress, activation is incomplete, or the restored authority has not yet been proven current;
- READ_ACTIVE: restore activation and all required authority checks have completed and protected reads may be admitted;
- UNKNOWN: the state cannot be established, the record is absent/corrupt, or the authority source is unavailable.

Only READ_ACTIVE admits list_changes. RESTORE_FENCED and UNKNOWN both deny.

### Read-only projection from the #3188 10-state restore coordinator

Normative independence and local restore-admission interface

This contract is self-contained and does not depend on the merged, approved, or otherwise completed state of PR #3188. References to #3188 and its ten-state mapping below are informative compatibility examples only. They MUST NOT constitute an implementation prerequisite, an authority assertion, or an assumption that the referenced document exists in the target branch.

The normative interface is defined entirely by this contract:

D MUST expose a backend-neutral RestoreAdmissionGate with acquire_shared(authority_partition, deadline), acquire_exclusive(authority_partition, deadline), and release(lease_id) operations.

The gate MUST maintain durable, monotonically increasing gate_epoch and one of three states: READ_ACTIVE, RESTORE_FENCED, or UNKNOWN.

READ_ACTIVE permits shared read admission. RESTORE_FENCED denies shared admission. UNKNOWN, missing state, corrupt state, unavailable authority, or unverifiable epoch MUST deny admission.

Shared leases MUST be bound to the exact authority partition and gate epoch. They MUST remain valid through the final response-publication linearization point.

Installing or changing a restore fence MUST acquire exclusive admission. The exclusive operation MUST prevent new shared leases, wait for existing shared leases to complete or abort, and durably commit the new gate state before releasing exclusivity.

Shared lease acquisition MUST have a maximum wait of 250 ms. A read MUST complete its protected work and publication within 2 seconds of lease acquisition. A lease that cannot be maintained or renewed within this deadline MUST be invalidated, and the entire buffered response MUST be discarded.

Exclusive acquisition MUST have a maximum wait of 2 seconds. Timeout MUST NOT permit a fence transition to be reported as complete or permit a protected read to bypass the gate.

Gate state, epoch, lease ownership, and transition ordering MUST be maintained by one durable, linearizable authority per applicable authority partition. Process-local mutexes, SQLite-local observations without cross-domain coordination, cached state, and wall-clock ordering MUST NOT substitute for this authority.

A failed or ambiguous acquire, renew, release, or transition MUST fail closed. No buffered content, provenance, trust information, candidate metadata, or cursor may be published.

The existing three-state mapping remains valid as an abstract projection: READ_ACTIVE admits; RESTORE_FENCED denies; UNKNOWN denies.

The ten-state coordinator table and subsequent #3188 references are non-normative illustrations of possible mappings. If any illustrative statement conflicts with this locally defined interface, this interface takes precedence.

This contract normatively defines its own **read-only 3-state read-gate interface** (`READ_ACTIVE`, `RESTORE_FENCED`, `UNKNOWN`) and the mapping rules consumed by `ensure_restore_activated()`. PR #3188 (`10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`) is retained solely as a tracking and compatibility example for a proposed 10-state, five-domain restore coordinator; it does not own this contract's read-gate interface, is not a normative prerequisite, and its state model is not required for this contract's rules to apply. The mapping below is defined by this contract and does not assert that PR #3188 has been approved or implemented:

| #3188 coordinator state | Projected §5 read-gate state | Read admission | Required durable precondition & boundary |
|---|---|---|---|
| `READY` | `READ_ACTIVE` | Admit | Durable `READY` transition record, independent Witness seal, and matching committed `RestoreId` / `CoordinatorEpoch` / `state_digest` are read back; global admission barrier is released. |
| `IDLE` | `READ_ACTIVE` | Admit | No restore is admitted, no #3188 global Forget/restore admission barrier is active, and durable steady-state authority/anchor verification succeeds; if absent/unverified, project to `UNKNOWN`. |
| `RESTORE_FENCED` | `RESTORE_FENCED` | Deny | Umbrella closed-gate state; all protected reads fail closed. |
| `PHASE_1_FENCE_SNAPSHOT` | `RESTORE_FENCED` | Deny | Gates closed while snapshot manifest and phase-1 Witness seal are captured. |
| `PHASE_2_STAGE_VALIDATE` | `RESTORE_FENCED` | Deny | Private staging/validation in progress; no staged state is visible. |
| `PHASE_3_RECONCILE` | `RESTORE_FENCED` | Deny | Cross-domain authority reconciliation in progress; gates remain closed. |
| `PHASE_4_COMMIT_PREPARED` | `RESTORE_FENCED` | Deny | Durable `COMMIT` decision and commit-prepared receipts persisted; gates remain closed until phase 5 completes. |
| `PHASE_5_ACTIVATE` | `RESTORE_FENCED` | Deny | Participant activation in progress; gates remain closed until durable `READY` record and Witness seal are read back. |
| `DEGRADED_FENCED` | `RESTORE_FENCED` | Deny | Availability-fenced with global admission barrier closed; timeout or partial acknowledgement never weakens gating. |
| `ABORTED_ROLLBACK_DETECTED` | `RESTORE_FENCED` | Deny | Terminal rollback/fork/integrity quarantine for that `RestoreId`; requires a new operator-authorized recovery lineage and newer Witness tuple. |
| Absent / corrupt / unreadable / stale `CoordinatorEpoch` or `state_digest` mismatch | `UNKNOWN` | Deny | Fail-closed when coordinator state, global barrier, or Witness-bound digest cannot be established. |

- **Persistence boundary**: The production read path MUST treat the coordinator state as a read-only durable projection and MUST NOT write, advance, clear, or locally synthesize coordinator transitions. This contract itself defines the persistence boundary: durable coordinator journal writes, Witness seals, global admission-barrier updates, and `release_restore_gate` transitions are outside the production read path and MUST be performed only by the authority defined by this contract, not by local read-path components. #3188 is retained solely as a tracking and compatibility example; it owns no normative authority under this contract and is not a normative prerequisite.
- **Read-path consumption and atomic barrier-serialization rule**: Because this contract itself defines the authoritative admission gate and its linearization rules, the production read path MUST consume the durable coordinator state only as a read-only projection and MUST NOT write, advance, clear, or locally synthesize coordinator transitions. A read MUST acquire the contract-defined epoch-bound shared read-admission lease before protected work and MUST hold that lease through final response publication. The lease MUST serialize against the contract-defined exclusive admission-barrier transition: an exclusive transition MUST prevent new shared admissions and MUST wait for all previously admitted shared leases to be released or aborted before it proceeds. The read path MUST accept only verified, durable, current state whose `gate_epoch`, `CoordinatorEpoch`, and `state_digest` satisfy this contract's validation rules; `READ_ACTIVE` permits admission, `RESTORE_FENCED` denies admission, and `UNKNOWN` fails closed. If shared-lease acquisition cannot complete within 250 ms, or final response publication cannot complete within 2 s, the read MUST fail closed. On any lease, epoch, barrier, or verification failure, the read path MUST discard all buffered response content and MUST NOT publish protected data. It MUST NOT treat cached, pre-`READY`, unleased, or unverified observations as admission authority. #3188 is retained solely as a tracking and compatibility example; it owns no normative authority under this contract and is not a normative prerequisite.

### ensure_restore_activated() transaction contract

The future helper ensure_restore_activated() MUST:

1. Run after acquiring the transaction/serialization boundary and before reading commit_log, memory rows, scope metadata, or cursor state.
2. Read the authoritative restore state and its activation generation/anchor in the same transaction as list_changes.
3. Verify that the restore activation record is complete, authentic, and current; verify monotonic anti-rollback dimensions for D fence generation, I permission epoch, and D commit cursor against their authoritative high-water marks.
4. Verify that no restore activation is pending and no restore participant remains fenced. A locally restored SQLite file alone MUST NOT clear a cross-store restore fence.
5. Return success only for READ_ACTIVE with a complete, non-regressing activation witness. Return the dedicated internal RESTORE_FENCED denial for the fenced state; return an unavailable/invalid-authority denial for UNKNOWN or unreadable state.
6. Keep the gate observation valid through the list_changes query by holding the same transaction or equivalent admission lock until the complete page is formed and the transaction closes.
7. Never advance, clear, or rewrite a restore fence as a side effect of reading. Reads are observers, not restore coordinators.

The restore transition MUST be monotonic: RESTORE_FENCED may become READ_ACTIVE only after successful authenticated restore validation, live-authority revalidation, required participant activation, and durable commit of the activation witness. A failed or interrupted restore remains fenced. No automatic rollback to READ_ACTIVE is permitted after a partial activation.

The current restore_gate.rs implementation already has authenticated anti-rollback anchors and non-regression checks in write_authenticated_anti_rollback_anchor, bind_restore_anchor, validate_restore_candidate_details_with_key, validate_live_authority_for_restore, and restore_backup_with_authenticated_gate. Those facilities are inputs to the future gate, not proof that a live RESTORE_FENCED read-admission state currently exists. The inspected source has no ensure_restore_activated() symbol and no such check in list_changes.

### Transaction and page atomicity

- Gate check, currentness comparison, commit-log enumeration, scope filtering, and cursor derivation MUST share one serialized read-admission boundary.
- The zero-limit path MUST still execute authority and restore admission. It MUST NOT return a caller-supplied cursor before the gate passes.
- A gate denial or any row/schema/scope-integrity error MUST return no records and no next_cursor.
- A partial iterator result MUST NOT escape. The adapter MUST complete all checks before publishing a ChangePage.
- If the transaction cannot start, the gate state cannot be read, or a concurrent state transition cannot be serialized, the read fails closed.
- Storage error translation MUST preserve the internal reason for trusted audit while keeping the public protocol response non-disclosing.

## 6. Deterministic fail-closed decision matrix

The internal evaluation order for these three conditions is fixed:

1. **PermissionEpoch currentness** — compare all bound evidence epochs and the authoritative policy-domain high-water. A stale, mismatched, or unprovable epoch rejects first.
2. **ForgetFence currentness** — only a known Inactive state admits. Active, Completed, Unknown, unavailable, or a fence activated before the admission boundary rejects.
3. **Restore admission** — only READ_ACTIVE admits. RESTORE_FENCED, UNKNOWN, incomplete activation, or an unprovable activation witness rejects.

This end-to-end order is a required future orchestration invariant, not a property currently guaranteed by `VerifiedReadAuthority::verify`. The inspected `crates/memory-runtime/src/evidence_verify.rs:117-140` compares only the three evidence epochs with one another, then evaluates the ForgetFence state; it does not read or compare a persisted policy-domain high-water. `crates/memory-authorization/src/epoch_registry.rs:89-94` explicitly defines `PermissionEpochRegistry` as process-local and not durable authorization authority. In addition, `crates/memory-runtime/src/evidence.rs:69-93` shows `ForgetFenceEvidence::issue` evaluates the effective fence and may reject Active/Unknown before `verify` is ever called. Therefore epoch-first MUST be enforced across the entire pipeline: persisted high-water/continuity check → `ForgetFenceEvidence::issue` → `VerifiedReadAuthority::verify` (including its evidence-equality and fence checks) → D restore gate. The current verifier’s internal equality-before-fence ordering alone does not close this gap. This deterministic order MUST NOT be exposed as a resource-existence or cursor side channel.

| Scenario | Internal decision | Required classification | Public result |
|---|---|---|---|
| PermissionEpoch is lower than the bound fence/commit epoch | Reject before fence or storage enumeration | EPOCH_EXPIRED | Generic protected-read denial |
| PermissionEpoch values differ but the request is not strictly older than both other evidence epochs | Reject before fence or storage enumeration | PERMISSION_EPOCH_MISMATCH | Generic protected-read denial |
| Authoritative PermissionEpoch high-water is unavailable, gapped, or cannot be replayed within this contract's fixed PermissionEpoch synchronization limits | Reject; no cached fallback | PERMISSION_EPOCH_UNAVAILABLE | Generic unavailable/denied result; no data |
| ForgetFence is Active | Reject at evidence issuance or F verification | FORGET_FENCE_ACTIVE / FenceBlocked | Generic protected-read denial |
| ForgetFence is Completed, Unknown, or unavailable | Reject; only Inactive is admissible | FORGET_FENCE_UNKNOWN or FENCE_AUTHORITY_UNAVAILABLE | Generic protected-read denial |
| Restore state is RESTORE_FENCED | Reject in D before commit-log access | RESTORE_FENCED | Generic unavailable/denied result; no data |
| Restore state is UNKNOWN, absent, corrupt, stale, or unreadable | Reject in D before commit-log access | RESTORE_GATE_UNAVAILABLE | Generic unavailable/denied result; no data |
| All three conditions are present | Epoch denial wins; F stops before fence evaluation and D is not entered | EPOCH_EXPIRED or PERMISSION_EPOCH_MISMATCH | Same generic protected-read denial |
| Epoch is current, ForgetFence blocks, and restore is fenced | ForgetFence denial wins; D is not entered | FORGET_FENCE_ACTIVE / FenceBlocked | Same generic protected-read denial |
| Epoch current and ForgetFence Inactive, but restore is fenced | D denies before enumeration | RESTORE_FENCED | Same generic unavailable/denied result |

Any denial response MUST NOT contain:
- any ChangeRecord or a partially accumulated list;
- next_cursor, previous cursor, commit sequence, page count, or a cursor-derived boolean;
- resource identifiers, tenant existence, memory/version existence, scope metadata, restore generation, or fence metadata;
- different externally visible response shapes that reveal which protected resource or fence exists.

The public mapping MUST preserve the existing JSON-RPC/tool error-layer separation in mcp-transport-and-memory-read-contract.md: a protected-read denial is a tool execution result, not JSON-RPC Invalid Params. The public response MUST NOT turn Unauthorized into NotFound or imply that an absent resource was authoritatively established.

## 7. Error, audit, and observability contract

### Internal error taxonomy

The implementation MUST preserve typed internal categories at the trusted boundary:
- EPOCH_EXPIRED, PERMISSION_EPOCH_MISMATCH, PERMISSION_EPOCH_UNAVAILABLE;
- FORGET_FENCE_ACTIVE, FORGET_FENCE_UNKNOWN, FENCE_AUTHORITY_UNAVAILABLE;
- RESTORE_FENCED, RESTORE_GATE_UNAVAILABLE;
- VERIFIED_READ_EVIDENCE_MISSING, VERIFIED_READ_BINDING_MISMATCH;
- CANONICAL_COMMIT_BEHIND_FENCE, STORAGE_TRANSACTION_UNAVAILABLE.

The first two epoch/fence classes map to the existing EvidenceVerificationError categories where applicable (EpochExpired, PermissionEpochMismatch, FenceBlocked, UnknownField). RESTORE_FENCED and RESTORE_GATE_UNAVAILABLE are proposed storage classifications and are not present in the current StorageError enum. The implementation MUST NOT claim these new storage variants already exist.

### Trusted audit fields

A denial audit event SHOULD include:
- request/trace correlation ID;
- decision code and deterministic decision stage;
- component and contract version;
- tenant/policy-domain pseudonymous reference;
- principal pseudonymous reference (never credential material);
- observed and required PermissionEpoch values;
- observed Forget-fence generation/cursor and normalized fence state;
- restore state and activation generation, if known;
- canonical commit cursor used for the internal decision;
- transaction/admission-boundary identifier;
- timestamp and outcome.

Audit records MUST be append-only or equivalently tamper-evident under the repository's audit policy. They MUST NOT contain credentials, bearer tokens, cookies, raw AuthorizationEvidence payloads, memory content, or unredacted resource identifiers. Audit data MUST remain internal and MUST NOT be copied into tool error text.

### External error mapping

- Transport authentication failure remains an authentication/dispatch denial with no identity detail.
- Evidence mismatch and active ForgetFence map to the existing non-disclosing protected-read denial category (normally Unauthorized).
- RESTORE_FENCED and restore-authority unavailability map to a generic non-disclosing unavailable/denied result; they MUST NOT expose restore phase, participant count, anchor, or cursor.
- All internal categories are logged with the trusted audit fields above. No detailed error string is returned to the caller.
- JSON-RPC envelope errors, tool-parameter errors, transport-authentication failures, authorization denials, and storage/runtime failures remain distinct layers. The error layer MUST NOT be rewritten as Invalid Params merely because the read was denied.

## 8. Implementation debt — frozen until separately unfrozen

The following is a required implementation register, not a report of completed changes. The current task changes no Rust files. Each row remains OPEN and requires separate authorization after the pure-architecture freeze is lifted.

| Debt ID | Target crate/file and verified symbol | Required change after unfreeze |
|---|---|---|
| D-3129-01 | crates/bmcp-server/src/transport_auth.rs — AuthenticatedTransportIdentity, from_verified_claims, TransportAuthenticator | Add required typed PermissionEpoch and AuthorizationEvidence propagation; reject missing/mismatched values; do not mint evidence from raw claims. |
| D-3129-02 | crates/bmcp-server/src/composition.rs — ProductionMemoryReadComposition::open, handle_request | Replace direct SQLite read-port production composition with runtime-owned verified-read orchestration; inject backend-neutral storage port. |
| D-3129-03 | crates/bmcp-server/src/sqlite_memory_read.rs — SqliteMemoryReadPort::search_candidates, read_verified | Remove direct production list_changes, read_memory, read_revision, and read_content_trust calls from BMCP production read handlers; route all reads through memory-runtime. Ensure replay and zero-limit enumeration use the same gate. |
| D-3129-04 | crates/memory-runtime/src/evidence_verify.rs — VerifiedReadAuthority::verify | Preserve exact evidence binding; expose only immutable verified snapshot dimensions required for the storage-port handoff; retain fail-closed error precedence. |
| D-3129-05 | crates/memory-runtime/src/evidence.rs and verified_read.rs — ForgetFenceEvidence, CommitEvidence, VerifiedReadAuthority | Bind the read snapshot to the request's principal/tenant/scope/operation/epoch/fence/commit cut; prevent stale evidence reuse and cross-request substitution. |
| D-3129-06 | crates/memory-storage/src/lib.rs — StorageError and storage read port contract | Define a backend-neutral verified-read handoff shape and typed restore-fence denial without importing memory-runtime or creating a crate cycle. |
| D-3129-07 | crates/memory-storage-sqlite/src/lib.rs — SqliteMemoryStorage::list_changes | Add same-transaction restore admission, high-water recheck, atomic page buffering, and ensure_restore_activated() before every fast or query path. |
| D-3129-08 | crates/memory-storage-sqlite/src/restore_gate.rs — bind_restore_anchor, validate_live_authority_for_restore, restore_backup_with_authenticated_gate | Add a durable authoritative RESTORE_FENCED/READ_ACTIVE state and activation witness integrated with existing anti-rollback anchor checks; keep failed restores fenced. |
| D-3129-09 | crates/bmcp-server/src/memory_read.rs — MemoryReadPortError and tool_error_text | Map internal denials to non-disclosing stable tool results while preserving error-layer separation. |
| D-3129-10 | crates/memory-authorization/src/epoch_registry.rs and crates/memory-authorization/src/forget_fence.rs — PermissionEpochRegistry, ForgetFenceState | Integrate the contract-defined authoritative PermissionEpoch high-water and fence-currentness checks at the read-admission cut; no stale cache fallback. |

| D-3129-11 | Persisted authorization authority boundary; `PolicyDomain` in crates/memory-authorization/src/epoch_registry.rs:14-30 and process-local `PermissionEpochRegistry` at :89-94 | Define/integrate a durable high-water and continuity interface keyed by authenticated `(policy_domain, issuer)`; verify exact domain binding, contiguous invalidation sequence, monotonic epoch/high-water, and fail closed on gaps/unavailability. This persisted check is the first read-admission phase and MUST precede fence evidence issuance. |
| D-3129-12 | crates/memory-runtime/src/evidence.rs:69-93 — `ForgetFenceEvidence::issue` | Reorder the full pipeline so persisted PermissionEpoch high-water is proven before this method is called; prevent Active/Unknown fence short-circuit from outranking an expired epoch. Make the precondition structurally enforced or explicitly pass an immutable epoch-currentness proof. |
| D-3129-13 | crates/bmcp-server/src/sqlite_memory_read.rs:232-272 — `SqliteMemoryReadPort::read_verified` | Route content reads through the same H → F → D gate as `list_changes`; bind `MemoryReadVersion` / `MemoryReadAggregate` to `FenceOperation::Read`; gate before `read_memory`, `read_revision`, and `read_content_trust` and keep all reads in one transaction snapshot. |

No row may be marked implemented, verified, or closed by this documentation PR.

## 9. Post-unfreeze verification matrix

The implementation PR MUST add tests for every row below. Unit tests alone are insufficient for transaction races; the required integration tests must use independent SQLite connections or equivalent concurrent actors.

| Test ID | Required setup | Required assertion |
|---|---|---|
| V-01 | Missing PermissionEpoch in transport identity | Request rejected before any storage call. |
| V-02 | Missing AuthorizationEvidence | Request rejected; no synthetic/default evidence. |
| V-03 | Identity principal or tenant differs from AuthorizationEvidence | Binding mismatch; no storage call. |
| V-04 | Identity epoch differs from AuthorizationEvidence epoch | Binding mismatch; no storage call. |
| V-05 | Authorization, fence, and commit evidence carry stale/mismatched epochs | EpochExpired or PermissionEpochMismatch per deterministic rule; no fence/storage query after epoch rejection. |
| V-06 | #3101 revocation stream has a gap or authority provider is unavailable | Protected read fails closed; stale cache is not used; policy-domain isolation is preserved. |
| V-07 | ForgetFence Active | FenceBlocked; no list_changes query and no page/cursor. |
| V-08 | ForgetFence Completed, Unknown, or unavailable | Rejected; only Inactive is accepted. |
| V-09 | Commit cursor is zero or behind observed fence | Rejected; no data or cursor. |
| V-10 | Restore state RESTORE_FENCED | Storage returns internal RESTORE_FENCED; no commit_log statement/row access; no checkpoint/cursor. |
| V-11 | Restore state absent, corrupt, UNKNOWN, or unreadable | Fail closed as RESTORE_GATE_UNAVAILABLE. |
| V-12 | limit = 0 with stale epoch, active fence, or RESTORE_FENCED | Gate still runs; caller-supplied cursor is not echoed on denial. |
| V-13 | Restore fence activates concurrently between F verification and D admission | D detects/serializes the transition; no stale read crosses the fence. |
| V-14 | Restore fence activates during list_changes | Activation and read serialize; the read is either wholly before the fence or wholly denied, never partially visible. |
| V-15 | Row decode/scope/schema error after some rows have been buffered | Entire page is discarded; next_cursor is absent. |
| V-16 | PermissionEpoch, ForgetFence, and RESTORE_FENCED all fail simultaneously | Deterministic epoch-first internal classification; generic public response; no data/cursor/metadata. |
| V-17 | Two tenants issue concurrent Read/Forget/Replay | No cross-tenant evidence, epoch, fence, or cursor mixing; behavior conforms to #3114. |
| V-18 | Replay invokes every production enumeration entrypoint | No replay path bypasses F or D gates. |
| V-19 | Authenticated restore is interrupted before activation witness commit | State remains RESTORE_FENCED after restart. |
| V-20 | Restore anchor or live high-water regresses | Activation rejected; read remains fenced. |
| V-21 | Audit event is emitted for each negative path | Required internal fields present; no credentials/content/raw resource IDs; public response remains non-disclosing. |
| V-22 | Error mapping across transport, JSON-RPC, tool, runtime, and storage boundaries | Error layers remain distinct; no protected denial becomes Invalid Params or existence-revealing NotFound. |

| V-23 | AuthorizationEvidence, ForgetFenceEvidence, and CommitEvidence carry mutually equal epochs, but that epoch is below the durable high-water; ForgetFence is Active and/or restore is RESTORE_FENCED | Durable epoch-first check rejects as expired before `ForgetFenceEvidence::issue`, `VerifiedReadAuthority::verify` fence-state evaluation, or D restore admission; no fence/restore/data result is observable. |
| V-24 | Same mutually equal evidence epochs are stale against durable high-water; ForgetFence is Unknown or its authority is unavailable | Reject on the durable PermissionEpoch phase first; do not let `ForgetFenceEvidence::issue` return FenceUnknown/FenceUnavailable ahead of the epoch result. |
| V-25 | `read_verified` request has stale or mismatched permission_epoch, including equal evidence epochs that are stale against durable high-water | Reject before any content read; no `read_memory`, `read_revision`, or `read_content_trust` call and no response metadata. |
| V-26 | `read_verified` with ForgetFence Active, Unknown, Completed, or unavailable | Fail closed through verified authority; no content/trust/provenance or partial response. |
| V-27 | `read_verified` with RESTORE_FENCED, missing/corrupt/UNKNOWN restore state, or invalid activation witness | Same-transaction restore gate rejects before the first content read; zero content/trust/provenance/metadata leakage. |
| V-28 | Restore fence activates concurrently between F verification and, or during, `read_verified` content reads | Transaction/serialization boundary orders the read wholly before activation or rejects it; on rejection no content, trust, taint, provenance, candidate ID, or partial response escapes. |
| V-29 | Delay or disable PermissionEpochAdmissionGate shared lease acquisition beyond 250 ms, or make the authenticated policy-domain/issuer high-water unprovable. Require rejection before ForgetFenceAdmissionGate shared admission, F verification, or storage access. | Acquisition MUST terminate within 250 ms. No ForgetFence lease or storage operation occurs. No F verification occurs. All buffered response state remains absent. Zero content, partial response, cursor, provenance, trust metadata, or other protected metadata is externally observable. |
| V-30 | Hold existing shared readers active while a coordinated exclusive revocation or activation requests admission to the required authorities. Prevent exclusive acquisition from completing within 2 seconds. | Exclusive acquisition MUST terminate within 2 seconds and MUST be rejected. No new generation becomes authoritative and no activation is reported successful. Existing readers either complete valid publication or abort and discard their responses. No partial activation, partial response, cursor, or protected metadata is exposed. |
| V-31 | Independently cause renewal of a shared lease from PermissionEpochAdmissionGate, ForgetFenceAdmissionGate, or RestoreAdmissionGate to fail, or cause any one of the three shared leases to expire before final response publication. Exercise each authority as a separate failure scenario. | The protected read MUST abort in every scenario. Every buffered row and constructed response MUST be discarded. Atomic publication-and-release MUST NOT commit. Zero response or partial response, content, cursor, candidate identifier, provenance, trust metadata, or other protected metadata MUST be published or externally observable. |
| V-32 | Cause shared lease release or atomic publication-and-release to fail, including invalid lease ownership or a missing, invalid, or failed release acknowledgment. | Final publication MUST be rejected. No successful publication is recorded. All buffered data and response metadata MUST be discarded. No content, partial page, cursor, provenance, trust metadata, or other protected metadata becomes externally observable. Release failure MUST NOT be treated as successful publication. |
| V-33 | Cause a protected read to exceed the 2-second end-to-end deadline, including storage work, lease renewal, response construction, and final response publication. | The operation MUST terminate within the 2-second deadline and MUST abort publication. No response, including partial buffered content, cursor, candidate identifiers, provenance, trust metadata, or other protected metadata, is published. No timeout or cancellation path bypasses any admission gate. |
| V-34 | Emit trusted audit records for successful lease lifecycle transitions and negative paths. Attempt unauthorized modification, deletion, truncation, and reordering of persisted audit records. | Append-only or equivalent tamper-evident verification MUST detect every attempted unauthorized mutation. Required audit events remain verifiable and correctly ordered. Audit records contain no credentials, bearer tokens, cookies, raw AuthorizationEvidence, memory content, or unredacted resource identifiers. Audit failure MUST NOT cause protected content or cursor leakage. |
| V-35 | Delay or disable ForgetFenceAdmissionGate shared lease acquisition beyond 250 ms, or make its authenticated policy-domain/issuer generation unprovable. Additionally, execute a concurrent interleaving in which a protected reader acquires shared leases in the order PermissionEpochAdmissionGate → ForgetFenceAdmissionGate → RestoreAdmissionGate, while a coordinated revocation, activation, or restore-fence installation requests exclusive leases from the required authorities. | ForgetFence shared acquisition MUST terminate within 250 ms. On acquisition failure, rejection occurs before F verification or storage access, and zero content, partial page, cursor, candidate identifier, provenance, trust metadata, or other protected metadata is published. Concurrent execution MUST demonstrate that shared and exclusive operations preserve the same global acquisition order PermissionEpochAdmissionGate → ForgetFenceAdmissionGate → RestoreAdmissionGate; no operation acquires or holds authorities in reverse order, performs nested re-entry, or introduces cross-order acquisition. No circular wait or deadlock occurs. Every acquired lease is released or aborted on every exit path. |

## 10. Acceptance criteria and change boundary

This contract is complete only when all of the following remain true:

1. Every production BMCP change-list read follows H → F → D; no production BMCP composition or adapter calls SqliteMemoryStorage::list_changes without successful runtime verification.
2. AuthenticatedTransportIdentity carries a required PermissionEpoch and the original typed AuthorizationEvidence, bound immutably to the same request.
3. F verifies AuthorizationEvidence, ForgetFenceEvidence, and CommitEvidence through VerifiedReadAuthority::verify before storage admission.
4. D checks RESTORE_FENCED through ensure_restore_activated() inside the list_changes transaction/admission boundary, rechecks current high-water dimensions, and emits no partial page or cursor on failure.
5. The three negative conditions and their stacked states follow the deterministic priority in section 6 and disclose no resource/cursor/metadata side channel.
6. This contract itself defines the persistence boundary, synchronization, and admission semantics for the PermissionEpoch revocation stream. #3101 and #3114 are retained solely as tracking and compatibility examples; neither owns normative authority under this contract. This contract does not supersede the #3114 work item and does not make its approval or completion a normative prerequisite.
7. The implementation debt in section 8 is separately authorized, implemented, and verified by the tests in section 9 before any implementation status can be upgraded.
8. This pure-architecture PR changes exactly the three new documentation files named by its bilingual counterpart metadata and no source, CI, workflow, issue, or pre-existing contract file.
9. A durable PermissionEpoch high-water and continuity check keyed by the authenticated policy-domain/issuer partition is the first end-to-end admission phase. It MUST complete before `ForgetFenceEvidence::issue` or any ForgetFence evaluation; process-local `PermissionEpochRegistry` is not authoritative.
10. `read_verified` content access MUST follow H → F → D using the actual `MemoryReadVersion` / `MemoryReadAggregate` authorization operation mapped to `FenceOperation::Read`; `ensure_restore_activated()` / `RESTORE_FENCED` admission MUST precede `read_memory`, `read_revision`, and `read_content_trust` within one transaction snapshot, with zero leakage on any failure.
