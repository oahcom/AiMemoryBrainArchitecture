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
    source: null
    en: "docs/en/08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md"
---

# Production Read-Path Authority and Restore-Fence Gating Contract / 生产读取路径权威与恢复围栏门控契约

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
- Credentials, tokens, cookies, raw authorization payloads, and secret material MUST never be included in audit records or protocol errors.

### Persisted PermissionEpoch high-water — mandatory first phase

The authoritative source MUST be durable and external to the process-local `PermissionEpochRegistry`. Its lookup and continuity interface MUST be keyed by the authenticated policy partition and issuer (the in-tree `PolicyDomain` itself contains tenant, grant_domain, and issuer; issuer remains an explicit authenticated partition dimension), and MUST return the persisted high-water `PermissionEpoch` together with the durable invalidation sequence/watermark needed to prove continuity. The interface MUST atomically establish: (a) exact policy-domain/issuer binding; (b) no sequence gap, replay gap, partition gap, or unavailable authority; (c) non-regressing epoch and sequence progression; and (d) the evidence epoch is current at the admission cut. A process-local cache or `PermissionEpochRegistry` result may assist sequencing but MUST NOT substitute for this persisted authority.

The end-to-end stage order is normative and applies before any fence evaluation: **resolve and validate the persisted PermissionEpoch high-water first; only after it succeeds may the orchestrator call `ForgetFenceEvidence::issue`; only after issuance may it call `VerifiedReadAuthority::verify`; only after F succeeds may D evaluate restore admission and read data**. An expired, ahead-of-authority, mismatched, gapped, or unprovable epoch MUST stop the pipeline before `ForgetFenceEvidence::issue` can inspect/short-circuit on Active or Unknown fence state. The current `ForgetFenceEvidence::issue` API itself evaluates the effective fence before minting evidence, so callers MUST NOT invoke it before this first phase; the post-unfreeze API/orchestration MUST make that ordering structurally enforceable rather than relying on call-site convention.

### Relationship to Issue #3101 — PermissionEpoch revocation stream

Issue #3101 owns the authoritative PermissionEpoch revocation/invalidation stream and its sequencing, replay, high-water, policy-domain isolation, and bounded recovery behavior. This contract consumes that authority; it does not redefine the stream or duplicate its source of truth.

- A read MUST use an epoch current for the applicable policy domain at the read admission boundary.
- A revocation event, epoch high-water advance, stream gap, replay gap, or unavailable authoritative registry invalidates older cached evidence for the affected policy domain.
- While the stream is known to be incomplete or its high-water cannot be established within the bounded recovery policy owned by #3101, protected reads MUST fail closed. An unbounded wait, stale-cache fallback, or cross-domain epoch substitution is forbidden.
- A newer epoch in any bound evidence than the transport epoch is not silently reconciled by overwriting one field. It is a mismatch and the request is rejected.
- Recovery MUST re-resolve and re-mint the complete evidence set; it MUST NOT mutate an already-bound request's epoch in place.

### Relationship to Issue #3114 — concurrent Forget/Read/Replay master issue

Issue #3114 remains the cross-operation master for concurrent Forget, Read, and Replay. This contract is the BMCP H → F → D production-read child contract.

- The read is bound to one causally consistent cut containing PermissionEpoch, Forget-fence generation/cursor, canonical commit cursor, and the applicable typed watermark.
- A read MUST NOT combine a newer epoch with an older fence, a newer commit cursor with an older watermark, or observations from different tenant/policy domains.
- The F-to-D handoff MUST carry enough immutable observed dimensions for D to reject a read if the authoritative high-water advances before storage admission.
- A Forget fence activated before D admission MUST block the read. A fence activated after the read's transaction snapshot MUST be serialized after the read or invalidate it; it MUST NOT be invisible to a read that claims a later causal cut.
- Replay MUST use the same currentness rules and MUST NOT bypass the read gate by invoking a lower-level storage enumeration path.
- This contract does not redefine #3114's global linearization point, replay state machine, or cross-domain coordinator.

## 5. Storage RESTORE_FENCED contract

### State model

The storage adapter MUST expose an authoritative restore-admission state with at least:
- RESTORE_FENCED: restore is in progress, activation is incomplete, or the restored authority has not yet been proven current;
- READ_ACTIVE: restore activation and all required authority checks have completed and protected reads may be admitted;
- UNKNOWN: the state cannot be established, the record is absent/corrupt, or the authority source is unavailable.

Only READ_ACTIVE admits list_changes. RESTORE_FENCED and UNKNOWN both deny.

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
- A partial iterator result MUST never escape. The adapter MUST complete all checks before publishing a ChangePage.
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
| Authoritative PermissionEpoch high-water is unavailable, gapped, or cannot be replayed within #3101 policy | Reject; no cached fallback | PERMISSION_EPOCH_UNAVAILABLE | Generic unavailable/denied result; no data |
| ForgetFence is Active | Reject at evidence issuance or F verification | FORGET_FENCE_ACTIVE / FenceBlocked | Generic protected-read denial |
| ForgetFence is Completed, Unknown, or unavailable | Reject; only Inactive is admissible | FORGET_FENCE_UNKNOWN or FENCE_AUTHORITY_UNAVAILABLE | Generic protected-read denial |
| Restore state is RESTORE_FENCED | Reject in D before commit-log access | RESTORE_FENCED | Generic unavailable/denied result; no data |
| Restore state is UNKNOWN, absent, corrupt, stale, or unreadable | Reject in D before commit-log access | RESTORE_GATE_UNAVAILABLE | Generic unavailable/denied result; no data |
| All three conditions are present | Epoch denial wins; F stops before fence evaluation and D is not entered | EPOCH_EXPIRED or PERMISSION_EPOCH_MISMATCH | Same generic protected-read denial |
| Epoch is current, ForgetFence blocks, and restore is fenced | ForgetFence denial wins; D is not entered | FORGET_FENCE_ACTIVE / FenceBlocked | Same generic protected-read denial |
| Epoch current and ForgetFence Inactive, but restore is fenced | D denies before enumeration | RESTORE_FENCED | Same generic unavailable/denied result |

No denial response may contain:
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
| D-3129-10 | crates/memory-authorization/src/epoch_registry.rs and crates/memory-authorization/src/forget_fence.rs — PermissionEpochRegistry, ForgetFenceState | Integrate the #3101 authoritative epoch high-water and #3114 fence currentness at the read admission cut; no stale cache fallback. |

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

## 10. Acceptance criteria and change boundary

This contract is complete only when all of the following remain true:

1. Every production BMCP change-list read follows H → F → D; no production BMCP composition or adapter calls SqliteMemoryStorage::list_changes without successful runtime verification.
2. AuthenticatedTransportIdentity carries a required PermissionEpoch and the original typed AuthorizationEvidence, bound immutably to the same request.
3. F verifies AuthorizationEvidence, ForgetFenceEvidence, and CommitEvidence through VerifiedReadAuthority::verify before storage admission.
4. D checks RESTORE_FENCED through ensure_restore_activated() inside the list_changes transaction/admission boundary, rechecks current high-water dimensions, and emits no partial page or cursor on failure.
5. The three negative conditions and their stacked states follow the deterministic priority in section 6 and disclose no resource/cursor/metadata side channel.
6. #3101 remains the authority for PermissionEpoch revocation-stream semantics; #3114 remains the authority for concurrent Forget/Read/Replay linearization; this contract does not supersede either.
7. The implementation debt in section 8 is separately authorized, implemented, and verified by the tests in section 9 before any implementation status can be upgraded.
8. This pure-architecture PR changes exactly the three new documentation files named by its bilingual counterpart metadata and no source, CI, workflow, issue, or pre-existing contract file.
9. A durable PermissionEpoch high-water and continuity check keyed by the authenticated policy-domain/issuer partition is the first end-to-end admission phase. It MUST complete before `ForgetFenceEvidence::issue` or any ForgetFence evaluation; process-local `PermissionEpochRegistry` is not authoritative.
10. `read_verified` content access follows H → F → D using the actual `MemoryReadVersion` / `MemoryReadAggregate` authorization operation mapped to `FenceOperation::Read`; `ensure_restore_activated()` / `RESTORE_FENCED` admission precedes `read_memory`, `read_revision`, and `read_content_trust` within one transaction snapshot, with zero leakage on any failure.


---

# 中文规范正文

## 1. 目的、范围与非声明

本契约收口 BMCP 生产读取链路：传输认证 H → memory-runtime 权威校验 F → canonical storage D。任何生产 BMCP 读取，在通过 runtime 的 VerifiedReadAuthority 校验和 storage 事务内的恢复围栏门控之前，MUST NOT 进入 SQLite 变更枚举。

本契约涵盖：
- 传输身份与授权证据绑定；
- PermissionEpoch 不可变透传及撤销当前性；
- VerifiedReadAuthority 跨证据验证；
- list_changes 同一事务边界内的 RESTORE_FENCED 准入；
- 确定性 fail-closed 决策、错误分类、审计证据与无侧信道响应；
- 待解冻实施债务登记及解冻后的验收。

本任务属于纯架构/文档阶段。Issue #3129 评论 IC_kwDOVwHcdc8AAAABwLWAxA 记录的冻结边界继续有效。本次不修改 crates/**、scripts/ci/**、生成代码或任何既有契约。下文列出的 Rust 改动全部属于**待解冻实施债务**，必须另行授权后方可实施。本契约不表示当前 Rust 代码已经满足目标要求。

## 2. 已核实源码基线与当前缺口

以下是目标分支源码的实证事实，不是目标行为：

| 源文件 | 当前已核实结构 | 本契约收口的缺口 |
|---|---|---|
| crates/bmcp-server/src/transport_auth.rs:13-19, 21-57 | AuthenticatedTransportIdentity 包含 principal_id、tenant_id、principal_class、scopes、capabilities；from_verified_claims 校验非空。 | 当前没有 permission_epoch 和 AuthorizationEvidence 字段。 |
| crates/bmcp-server/src/composition.rs:12-24, 27-39 | ProductionMemoryReadComposition::open 直接打开 SqliteMemoryStorage 并构造 SqliteMemoryReadPort。 | 生产组合路径绕过 memory-runtime 权威编排。 |
| crates/bmcp-server/src/sqlite_memory_read.rs:156-176 | SqliteMemoryReadPort::search_candidates 仅校验 principal 非空、派生 tenant scope，随后直接调用 store.list_changes。 | H 在没有 VerifiedReadAuthority::verify 的情况下直达 D。 |
| crates/memory-runtime/src/evidence_verify.rs:14-30, 59-83, 99-171 | VerifiedReadAuthority::verify 接受 AuthorizationEvidence、ForgetFenceEvidence、CommitEvidence，并校验 principal、tenant、scope、operation、epoch、fence、commit。 | 当前生产 BMCP 组合路径没有经过该 verifier。 |
| crates/memory-authorization/src/evidence.rs:81-87, 89-146, 148-171 | AuthorizationEvidence 的 principal、tenant、scopes、operation、PermissionEpoch 均为私有字段，由可信 mint 路径签发。 | 传输身份当前没有端到端携带该证据。 |
| crates/memory-runtime/src/evidence.rs:39-45, 68-117 | ForgetFenceEvidence 仅能在实际 fence 为 Inactive 时签发；Unknown 和阻塞状态均拒绝。 | 当前生产读取路径没有使用该证据门控。 |
| crates/memory-storage-sqlite/src/lib.rs:1412-1488 | SqliteMemoryStorage::list_changes 校验 scope、对 limit=0 提前返回，并查询 commit_log、过滤 canonical 和 authoritative Forget fence。 | 没有 RESTORE_FENCED 检查，也没有包围读取的恢复准入事务。 |
| crates/memory-storage-sqlite/src/lib.rs:4663-4667；crates/memory-storage-sqlite/src/restore_gate.rs:265-475, 684-855 | 模块导出认证防回滚锚点、binding、候选验证和认证恢复。bind_restore_anchor 使用 BEGIN IMMEDIATE 和单调性比较；认证恢复在激活前复核 live authority。 | 检查到的源码没有 ensure_restore_activated()，list_changes 也没有恢复门控。 |
| crates/memory-storage/src/lib.rs:10-38 | StorageError 包含 PermissionDenied、InvalidSchema、TransactionUnavailable、StaleVersion 等。 | 当前基线没有专用 RESTORE_FENCED 错误变体。 |
| crates/bmcp-server/src/memory_read.rs:179-207 | MemoryReadPortError 暴露稳定的 Unknown、Unavailable、InvalidRequest、Unauthorized、NotFound、IntegrityFailure 分类。 | 不得增加泄露资源是否存在或内部恢复进度的公开错误。 |

还必须保留以下源码已有不变量：
- AuthorizationEvidence 没有公开 unchecked 构造器，也不能从不可信传输输入反序列化。
- ForgetFenceState::is_blocking 将所有非 Inactive 状态视为阻塞；ForgetFenceEvidence::issue 只接受 Inactive。
- VerifiedReadAuthority::verify 先比较 epoch，再检查 Forget fence 状态；当授权 epoch 同时低于另外两个 epoch 时分类为 EpochExpired，否则为 PermissionEpochMismatch。
- 当前认证恢复逻辑检查 D fence generation、I permission epoch、D commit cursor 不回退。这些防回滚能力不能替代生产读取时的实时恢复准入围栏。

## 3. H → F → D 生产调用拓扑

唯一允许的生产读取拓扑：

    H：bmcp-server 传输认证与请求绑定
       ↓ 已认证身份 + 不可变授权证据
    F：memory-runtime 已验证读取编排
       ↓ VerifiedReadAuthority::verify(auth, forget_fence, commit)
       ↓ 不可变已验证读取快照 / storage-port 调用
    D：memory-storage port → memory-storage-sqlite
       ↓ 同一事务内 RESTORE_FENCED 准入
       ↓ 完整 ChangePage 或 fail-closed 错误
    H：协议结果映射（拒绝时无部分页、游标或元数据）

### H — 传输与 dispatch

1. 凭据字节 MUST 来自 JSON-RPC 参数和工具参数之外。AuthenticatedTransportIdentity MUST 只能由可信 TransportAuthenticator 在凭据验证成功后生成。
2. H MUST 将 principal、tenant、principal class、scopes、capabilities、permission_epoch、AuthorizationEvidence 绑定到同一已认证请求和同一授权决策。
3. H MUST NOT 从客户端参数、缓存 DTO 默认值、数据库行或未经权威 PermissionEpoch 源核验的传输声明推断 permission_epoch。
4. H MUST NOT 根据请求字符串自行 mint AuthorizationEvidence。它 MUST 接收可信授权解析器已签发的类型化证据。
5. 身份、证据、epoch 缺失，principal/tenant/scope 为空，或认证失败时，MUST 在任何 memory-storage 调用之前终止 dispatch。

### F — runtime 权威验证

1. memory-runtime 是 BMCP 与 storage port 之间唯一的生产读取编排边界。
2. F MUST 使用同一 principal、tenant、operation、scope、PermissionEpoch 对应的 AuthorizationEvidence、ForgetFenceEvidence、CommitEvidence 调用 VerifiedReadAuthority::verify。
3. 变更枚举 operation MUST 为 MemoryListChanges，并且 MUST 映射为 FenceOperation::Read。
4. runtime MUST 将 canonical scope set、tenant、principal、permission epoch、observed Forget fence、canonical commit 作为一组绑定证据校验。MUST NOT 混用分别有效但属于不同请求上下文的证据。
5. authority Unknown/unavailable、证据字段缺失、epoch 过期、Forget fence 非 Inactive、commit cursor 落后于 observed fence，均 MUST NOT 被视为成功读取。
6. 只有 F 验证成功后才能调用 storage。BMCP 生产代码 MUST NOT 直接构造或调用 SqliteMemoryStorage::list_changes。
7. storage adapter MUST 保持在 backend-neutral storage port 之后。memory-storage-sqlite MUST NOT 反向依赖 memory-runtime 形成 crate 循环；verified orchestration 负责向下调用并传递 storage race check 所需的已验证快照维度。

### 内容/版本读取——同等的 F → D 门控

`SqliteMemoryReadPort::read_verified` 是受保护的生产内容读取路径，并非通过门控后的便利步骤。实读 `crates/bmcp-server/src/sqlite_memory_read.rs:232-272` 可见其直接调用 `read_memory`、`read_revision` 和 `read_content_trust`；因此，这三项调用都 MUST 只能在与变更枚举相同的 runtime-owned `VerifiedReadAuthority` 准入成功后执行。请求 MUST 携带与实际语义相符的授权 operation：真实枚举包含 `AuthorizationOperation::MemoryReadVersion` 和 `AuthorizationOperation::MemoryReadAggregate`，且 `crates/memory-runtime/src/evidence_verify.rs:33-49` 将二者以及 `MemoryListChanges` 都映射为 `FenceOperation::Read`。禁止为了复用证据而将内容读取错误标记为 `MemoryListChanges`。

对 `read_verified`，D MUST 在 `read_memory`、`read_revision` 或 `read_content_trust` 之前执行 `ensure_restore_activated()` / 权威 `RESTORE_FENCED` 准入，并 MUST 将门控观察、全部三项内容/信任读取、ownership/scope 检查和响应构造保持在同一个 SQLite 事务或等价的串行化读取快照中。任何 fenced、unknown、损坏、不可用或并发激活的恢复状态都 MUST 中止整个响应：不得泄漏 content、provenance、trust/taint、candidate metadata 或部分结果。`search_candidates` 在 `list_changes` 后逐条读取 memory/revision/trust 时也适用相同快照规则。

### D — canonical storage 与恢复门控

1. D 仅允许 runtime 所拥有的已验证读取路径执行受保护的生产变更枚举。禁止 BMCP 直接、未经验证地访问 SQLite。
2. SqliteMemoryStorage::list_changes MUST 在任何产生结果的工作之前调用 ensure_restore_activated()，包括 limit=0 快速路径、游标处理、语句准备、行迭代和页元数据构造。
3. ensure_restore_activated() MUST 与 list_changes 查询处于同一个 SQLite 事务或等价的串行化准入边界。事务外、另一连接或过期缓存中的检查均不充分。
4. 门控 MUST 读取权威恢复状态。RESTORE_FENCED、状态未知、状态缺失/损坏、状态不可读、激活证据过期、事务/锁失败均 MUST 拒绝读取。
5. storage 事务 MUST 将恢复状态观察与查询快照绑定。围栏检查成功与 commit-log 读取之间 MUST NOT 出现恢复围栏激活竞态。实现 MUST 使用可提供该保证的事务/锁协议串行化围栏激活和读取准入；BEGIN IMMEDIATE 等 SQLite 事务模式是可能机制之一，不代表当前 list_changes 已使用该机制。
6. 若已验证快照携带 permission-epoch、Forget-fence、canonical-commit 观察值，D MUST 在同一事务中与权威 storage high-water 比较。F 验证之后出现更新的撤销或 Forget fence 时，MUST 使读取失效，不能留下 TOCTOU 窗口。
7. D MUST 缓冲完整页，仅在每行、scope 检查及门控全部成功后派生 next_cursor。任何失败 MUST 丢弃整页并回滚/关闭事务。

## 4. AuthenticatedTransportIdentity 扩展与证据绑定

未来 AuthenticatedTransportIdentity MUST 包含以下必选、不可选字段：

| 字段 | 必选语义 |
|---|---|
| permission_epoch | 来自权威授权/撤销解析器的类型化 PermissionEpoch；不是客户端选择的整数或可选默认值。 |
| authorization_evidence | 由可信授权签发器 mint 的类型化 AuthorizationEvidence；不是原始 JSON、序列化断言或从私有字段重建的副本。 |
| principal_id / tenant_id | 与 AuthorizationEvidence 绑定的精确身份对；禁止跨 tenant 替换。 |
| scopes / capabilities | 规范化请求授权维度；投影时禁止扩大、回退或默认授权。 |

绑定不变量：

- identity.permission_epoch MUST 等于 identity.authorization_evidence.permission_epoch()。
- 证据 principal 和 tenant MUST 分别等于已认证身份 principal_id、tenant_id。
- 证据 scopes MUST 与该操作下已认证身份的 canonical scopes 精确绑定；禁止子集扩权、scope 合并、隐式通配符或有损规范化。
- 变更枚举的证据 operation MUST 为 `MemoryListChanges`；内容读取 MUST 使用请求语义实际选择的 `MemoryReadVersion` 或 `MemoryReadAggregate`。verifier 会将这些读取 operation 分别映射为 `FenceOperation::Read`。
- 请求生命周期内证据不可变。middleware、retry、replay handler、adapter、storage 在 F 验证后均不得替换 epoch 或 authorization evidence。
- 必须透传原始 AuthorizationEvidence 对象。禁止从 principal/tenant/scope/epoch 字符串重建。
- 边界缺失或不匹配必须 fail-closed。禁止引入静默填充 epoch/evidence、将缺失视为零或接受旧式未认证读取的兼容构造器。
- 凭据、token、cookie、原始授权载荷和密钥材料 MUST NOT 写入审计或协议错误。

### 持久化 PermissionEpoch high-water——强制第一阶段

权威 source MUST 持久化，且 MUST 独立于进程内 `PermissionEpochRegistry`。其查询与连续性接口 MUST 以经过认证的 policy partition 和 issuer 为键（仓库中的 `PolicyDomain` 本身包含 tenant、grant_domain 和 issuer；issuer 仍须作为显式认证的分区维度），并返回持久化 high-water `PermissionEpoch` 以及证明连续性所需的持久化 invalidation sequence/watermark。接口 MUST 原子证明：(a) policy-domain/issuer 精确绑定；(b) 不存在 sequence gap、replay gap、partition gap 或权威不可用；(c) epoch 与 sequence 单调不回退；(d) 证据 epoch 在准入切面仍然 current。进程内缓存或 `PermissionEpochRegistry` 结果可以辅助序列处理，但 MUST NOT 替代持久化权威。

端到端阶段顺序属于规范性要求，并适用于任何 ForgetFence 评估之前：**首先解析并校验持久化 PermissionEpoch high-water；只有成功后才允许调用 `ForgetFenceEvidence::issue`；只有签发成功后才允许调用 `VerifiedReadAuthority::verify`；只有 F 成功后 D 才能评估恢复准入并读取数据**。过期、超前于权威、不匹配、存在 gap 或无法证明 current 的 epoch MUST 在流水线中止，且不得先让 `ForgetFenceEvidence::issue` 检查/短路 Active 或 Unknown fence。当前 `ForgetFenceEvidence::issue` API 本身会在 mint evidence 前评估 effective fence，因此调用方 MUST NOT 在第一阶段前调用它；解冻后的 API/编排 MUST 从结构上强制该顺序，而不是依赖调用点约定。

### 与 Issue #3101 — PermissionEpoch 撤销流的关系

Issue #3101 负责权威 PermissionEpoch 撤销/失效流及其序列、重放、high-water、policy-domain 隔离和有界恢复行为。本契约消费该权威，不重新定义撤销流，也不复制其 source of truth。

- 读取 MUST 使用适用 policy domain 在准入边界处仍然当前的 epoch。
- 撤销事件、epoch high-water 前进、stream gap、replay gap 或权威 registry 不可用时，受影响 policy domain 的旧缓存证据立即失效。
- 当 stream 已知不完整，或无法在 #3101 规定的有界恢复策略内确定 high-water 时，受保护读取 MUST fail-closed。禁止无限等待、回退旧缓存或跨 domain 替换 epoch。
- 任何绑定证据中的较新 epoch 都不得通过覆盖某个字段来静默协调；这属于 mismatch，必须拒绝请求。
- 恢复时 MUST 重新解析并重新 mint 完整证据集；MUST NOT 原地修改已绑定请求的 epoch。

### 与 Issue #3114 — 并发 Forget/Read/Replay 主单的关系

Issue #3114 继续作为并发 Forget、Read、Replay 的跨操作主单。本契约是 BMCP H → F → D 生产读取子契约。

- 读取绑定到同一个因果一致切面，包含 PermissionEpoch、Forget-fence generation/cursor、canonical commit cursor 和适用的 typed watermark。
- 读取 MUST NOT 混合较新 epoch 与较旧 fence、较新 commit cursor 与较旧 watermark，或不同 tenant/policy domain 的观察值。
- F 到 D 的交接 MUST 携带足够的不可变观察维度，使 D 能拒绝 F 验证后、storage 准入前发生 high-water 前进的读取。
- D 准入前激活的 Forget fence MUST 阻止读取。若 fence 在读取事务快照之后激活，则必须排在读取之后串行化，或使读取失效；MUST NOT 对声称属于较新因果切面的读取不可见。
- Replay MUST 使用相同当前性规则，MUST NOT 通过调用底层 storage 枚举路径绕过读取门控。
- 本契约不重新定义 #3114 的全局线性化点、replay 状态机或跨域协调器。

## 5. Storage RESTORE_FENCED 契约

### 状态模型

storage adapter MUST 提供权威恢复准入状态，至少包含：
- RESTORE_FENCED：恢复进行中、激活未完成，或恢复后的 authority 尚未证明当前；
- READ_ACTIVE：恢复激活及全部必要权威检查已经完成，允许受保护读取；
- UNKNOWN：无法确定状态、记录缺失/损坏或权威源不可用。

只有 READ_ACTIVE 允许 list_changes。RESTORE_FENCED 和 UNKNOWN 均拒绝。

### ensure_restore_activated() 事务契约

未来 helper ensure_restore_activated() MUST：

1. 在取得事务/串行化边界后、读取 commit_log、memory 行、scope 元数据或 cursor 状态前运行。
2. 在与 list_changes 相同事务内读取权威恢复状态及其 activation generation/anchor。
3. 验证恢复激活记录完整、可信且当前；针对权威 high-water 校验 D fence generation、I permission epoch、D commit cursor 的单调防回滚。
4. 验证不存在待激活恢复，且没有任何恢复参与方仍处于 fenced 状态。仅恢复本地 SQLite 文件 MUST NOT 清除跨存储恢复围栏。
5. 仅当 READ_ACTIVE 且 activation witness 完整、不回退时返回成功；fenced 状态返回专用内部 RESTORE_FENCED 拒绝；UNKNOWN 或不可读状态返回不可用/权威无效拒绝。
6. 通过保持同一事务或等价准入锁，确保门控观察在完整 ChangePage 形成和事务关闭期间持续有效。
7. 读取不得推进、清除或重写恢复围栏。读取只是观察者，不是恢复协调器。

恢复状态转换 MUST 单调：只有认证恢复验证、live-authority 再验证、必要参与方激活、activation witness 持久提交全部完成后，RESTORE_FENCED 才可转为 READ_ACTIVE。恢复失败或中断必须保持 fenced。部分激活后禁止自动回退为 READ_ACTIVE。

当前 restore_gate.rs 已有认证防回滚锚点，以及 write_authenticated_anti_rollback_anchor、bind_restore_anchor、validate_restore_candidate_details_with_key、validate_live_authority_for_restore、restore_backup_with_authenticated_gate 中的单调性检查。这些设施是未来门控的输入，不证明当前已经存在实时 RESTORE_FENCED 读取准入状态。实读源码中没有 ensure_restore_activated()，list_changes 中也没有此检查。

### 事务与页面原子性

- 门控检查、当前性比较、commit-log 枚举、scope 过滤、cursor 派生 MUST 共享同一串行化读取准入边界。
- limit=0 路径仍 MUST 执行权威和恢复准入；门控通过前 MUST NOT 回显调用方提供的 cursor。
- 门控拒绝或任何行、schema、scope 完整性错误 MUST 返回无 records、无 next_cursor。
- 迭代器部分结果 MUST NOT 逃逸。adapter 必须在发布 ChangePage 前完成全部检查。
- 事务无法启动、门控状态无法读取或并发状态转换无法串行化时，读取 fail-closed。
- Storage 错误转换 MUST 在可信审计边界保留内部原因，同时保持公开协议响应不泄漏。

## 6. 确定性 fail-closed 决策矩阵

这三类条件的内部评估顺序固定为：

1. **PermissionEpoch 当前性**：比较所有绑定证据 epoch 与权威 policy-domain high-water。过期、不匹配或无法证明当前的 epoch 最先拒绝。
2. **ForgetFence 当前性**：只有已知 Inactive 才允许。Active、Completed、Unknown、不可用，或准入边界前已激活的 fence 均拒绝。
3. **恢复准入**：只有 READ_ACTIVE 允许。RESTORE_FENCED、UNKNOWN、激活不完整或 activation witness 无法证明均拒绝。

该端到端顺序是未来编排必须满足的不变量，并非当前 `VerifiedReadAuthority::verify` 已保证的属性。实读 `crates/memory-runtime/src/evidence_verify.rs:117-140` 仅比较三类证据彼此的 epoch，然后评估 ForgetFence state；它没有读取或比较持久化 policy-domain high-water。`crates/memory-authorization/src/epoch_registry.rs:89-94` 明确声明 `PermissionEpochRegistry` 仅为进程内模型，不是持久化授权权威。此外，`crates/memory-runtime/src/evidence.rs:69-93` 表明 `ForgetFenceEvidence::issue` 会先评估 effective fence，可能在 `verify` 被调用前就因 Active/Unknown 而拒绝。因此 epoch-first MUST 在整个流水线强制执行：持久化 high-water/连续性校验 → `ForgetFenceEvidence::issue` → `VerifiedReadAuthority::verify`（包括其证据相等性与 fence 检查）→ D 恢复门控。当前 verifier 内部先比较证据 epoch 再检查 fence，并不能单独闭合此缺口。该确定性顺序 MUST NOT 对外暴露为资源存在性或 cursor 侧信道。

| 场景 | 内部决策 | 必须分类 | 公开结果 |
|---|---|---|---|
| PermissionEpoch 低于绑定 fence/commit epoch | 在 fence 或 storage 枚举前拒绝 | EPOCH_EXPIRED | 通用受保护读取拒绝 |
| PermissionEpoch 不相等，但请求并非严格低于另外两个证据 epoch | 在 fence 或 storage 枚举前拒绝 | PERMISSION_EPOCH_MISMATCH | 通用受保护读取拒绝 |
| 权威 PermissionEpoch high-water 不可用、有 gap，或无法按 #3101 策略重放 | 拒绝；不回退缓存 | PERMISSION_EPOCH_UNAVAILABLE | 通用 unavailable/denied；无数据 |
| ForgetFence 为 Active | 证据签发或 F 验证时拒绝 | FORGET_FENCE_ACTIVE / FenceBlocked | 通用受保护读取拒绝 |
| ForgetFence 为 Completed、Unknown 或不可用 | 拒绝；仅 Inactive 可准入 | FORGET_FENCE_UNKNOWN 或 FENCE_AUTHORITY_UNAVAILABLE | 通用受保护读取拒绝 |
| 恢复状态为 RESTORE_FENCED | D 在 commit-log 访问前拒绝 | RESTORE_FENCED | 通用 unavailable/denied；无数据 |
| 恢复状态 UNKNOWN、缺失、损坏、过期或不可读 | D 在 commit-log 访问前拒绝 | RESTORE_GATE_UNAVAILABLE | 通用 unavailable/denied；无数据 |
| 三类条件同时存在 | epoch 拒绝优先；F 停止，D 不会进入 | EPOCH_EXPIRED 或 PERMISSION_EPOCH_MISMATCH | 相同通用受保护读取拒绝 |
| epoch 与 ForgetFence 均阻塞，且恢复也 fenced | ForgetFence 拒绝优先；D 不会进入 | FORGET_FENCE_ACTIVE / FenceBlocked | 相同通用受保护读取拒绝 |
| epoch 当前、ForgetFence Inactive，但恢复 fenced | D 在枚举前拒绝 | RESTORE_FENCED | 相同通用 unavailable/denied |

任何拒绝响应均 MUST NOT 包含：
- 任何 ChangeRecord 或部分累积列表；
- next_cursor、previous cursor、commit sequence、页计数或 cursor 派生布尔值；
- resource ID、tenant 是否存在、memory/version 是否存在、scope 元数据、restore generation 或 fence 元数据；
- 能揭示受保护资源或 fence 是否存在的不同响应结构。

公开映射 MUST 保留 mcp-transport-and-memory-read-contract.md 中既有 JSON-RPC/tool 错误层级区分：受保护读取拒绝属于 tool execution result，而不是 JSON-RPC Invalid Params。公开响应 MUST NOT 把 Unauthorized 转成 NotFound，或暗示已权威确认资源不存在。

## 7. 错误、审计与可观测性契约

### 内部错误分类

实现 MUST 在可信边界保留类型化内部分类：
- EPOCH_EXPIRED、PERMISSION_EPOCH_MISMATCH、PERMISSION_EPOCH_UNAVAILABLE；
- FORGET_FENCE_ACTIVE、FORGET_FENCE_UNKNOWN、FENCE_AUTHORITY_UNAVAILABLE；
- RESTORE_FENCED、RESTORE_GATE_UNAVAILABLE；
- VERIFIED_READ_EVIDENCE_MISSING、VERIFIED_READ_BINDING_MISMATCH；
- CANONICAL_COMMIT_BEHIND_FENCE、STORAGE_TRANSACTION_UNAVAILABLE。

前两类 epoch/fence 错误在适用时映射到现有 EvidenceVerificationError 分类（EpochExpired、PermissionEpochMismatch、FenceBlocked、UnknownField）。RESTORE_FENCED 和 RESTORE_GATE_UNAVAILABLE 是拟议的 storage 分类，当前 StorageError enum 中并不存在。实现 MUST NOT 声称这些新 storage variant 已经存在。

### 可信审计字段

拒绝审计事件 SHOULD 包含：
- request/trace correlation ID；
- decision code 与确定性决策阶段；
- component 与 contract version；
- tenant/policy-domain 假名化引用；
- principal 假名化引用（绝不包含凭据材料）；
- observed 和 required PermissionEpoch；
- observed Forget-fence generation/cursor 及规范化 fence state；
- restore state 与 activation generation（若可知）；
- 内部决策使用的 canonical commit cursor；
- transaction/admission-boundary ID；
- timestamp 与 outcome。

审计记录 MUST 按仓库审计策略追加写入或具有等价防篡改能力。MUST NOT 包含凭据、bearer token、cookie、原始 AuthorizationEvidence 载荷、记忆内容或未脱敏资源 ID。审计数据 MUST 保持内部属性，MUST NOT 复制到工具错误文本。

### 对外错误映射

- 传输认证失败保持为认证/dispatch 拒绝，不暴露身份细节。
- 证据不匹配和 ForgetFence 激活映射为现有非泄漏受保护读取拒绝类别（通常为 Unauthorized）。
- RESTORE_FENCED 和恢复权威不可用映射为通用、非泄漏 unavailable/denied 结果；MUST NOT 暴露恢复阶段、参与方数量、anchor 或 cursor。
- 所有内部分类均通过上述可信审计字段记录；不向调用方返回详细错误字符串。
- JSON-RPC envelope 错误、工具参数错误、传输认证失败、授权拒绝、storage/runtime 失败必须保持为不同层级。不能因为读取被拒绝而将错误层级改写成 Invalid Params。

## 8. 实施债务登记 — 解冻前保持冻结

以下为必需的实施登记，不是已完成改动报告。本任务不修改任何 Rust 文件。每一项均保持 OPEN，待纯架构冻结解除后另行授权。

| 债务 ID | 目标 crate/文件与已核实符号 | 解冻后所需改动 |
|---|---|---|
| D-3129-01 | crates/bmcp-server/src/transport_auth.rs — AuthenticatedTransportIdentity、from_verified_claims、TransportAuthenticator | 增加必选类型化 PermissionEpoch 和 AuthorizationEvidence 透传；拒绝缺失/不匹配；不得从原始 claims mint 证据。 |
| D-3129-02 | crates/bmcp-server/src/composition.rs — ProductionMemoryReadComposition::open、handle_request | 将直接 SQLite read-port 生产组合替换为 runtime 所有的 verified-read 编排；注入 backend-neutral storage port。 |
| D-3129-03 | crates/bmcp-server/src/sqlite_memory_read.rs — SqliteMemoryReadPort::search_candidates | 删除直接生产 list_changes 调用；改由 memory-runtime 路由。所有读取入口，包括 replay 和 limit=0 枚举，使用相同门控。 |
| D-3129-04 | crates/memory-runtime/src/evidence_verify.rs — VerifiedReadAuthority::verify | 保留精确证据绑定；只暴露 storage-port handoff 所需的不可变已验证快照维度；保留 fail-closed 错误优先级。 |
| D-3129-05 | crates/memory-runtime/src/evidence.rs、verified_read.rs — ForgetFenceEvidence、CommitEvidence、VerifiedReadAuthority | 将读取快照绑定到请求 principal/tenant/scope/operation/epoch/fence/commit 切面；防止旧证据复用和跨请求替换。 |
| D-3129-06 | crates/memory-storage/src/lib.rs — StorageError 与 storage read port 契约 | 定义 backend-neutral verified-read handoff 形状和类型化恢复围栏拒绝；不得依赖 memory-runtime 或形成 crate 循环。 |
| D-3129-07 | crates/memory-storage-sqlite/src/lib.rs — SqliteMemoryStorage::list_changes | 增加同事务恢复准入、high-water 复核、页面原子缓冲，以及每条快速/查询路径之前的 ensure_restore_activated()。 |
| D-3129-08 | crates/memory-storage-sqlite/src/restore_gate.rs — bind_restore_anchor、validate_live_authority_for_restore、restore_backup_with_authenticated_gate | 增加持久化权威 RESTORE_FENCED/READ_ACTIVE 状态与 activation witness，集成现有防回滚 anchor 检查；恢复失败时保持 fenced。 |
| D-3129-09 | crates/bmcp-server/src/memory_read.rs — MemoryReadPortError、tool_error_text | 将内部拒绝映射为不泄漏的稳定工具结果，同时保留错误层级区分。 |
| D-3129-10 | crates/memory-authorization/src/epoch_registry.rs、crates/memory-authorization/src/forget_fence.rs — PermissionEpochRegistry、ForgetFenceState | 在读取准入切面集成 #3101 权威 epoch high-water 和 #3114 fence 当前性；不得回退旧缓存。 |

| D-3129-11 | 持久化授权权威边界；`crates/memory-authorization/src/epoch_registry.rs:14-30` 的 `PolicyDomain` 与 :89-94 的进程内 `PermissionEpochRegistry` | 定义/集成以认证 `(policy_domain, issuer)` 为键的持久化 high-water 与连续性接口；验证精确域绑定、连续 invalidation sequence、epoch/high-water 单调性，并在 gap/不可用时 fail-closed。该持久化检查是读取准入第一阶段，MUST 先于 fence evidence 签发。 |
| D-3129-12 | `crates/memory-runtime/src/evidence.rs:69-93` — `ForgetFenceEvidence::issue` | 重排完整流水线，确保调用本方法前已证明持久化 PermissionEpoch high-water；防止 Active/Unknown fence 短路优先于过期 epoch。通过结构强制前置条件，或显式传入不可变的 epoch-currentness proof。 |
| D-3129-13 | `crates/bmcp-server/src/sqlite_memory_read.rs:232-272` — `SqliteMemoryReadPort::read_verified` | 将内容读取路由到与 `list_changes` 相同的 H → F → D 门控；将 `MemoryReadVersion` / `MemoryReadAggregate` 绑定到 `FenceOperation::Read`；在 `read_memory`、`read_revision`、`read_content_trust` 前门控，并在同一事务快照中完成全部读取。 |

本 PR 不得将任何一项标记为 implemented、verified 或 closed。

## 9. 解冻后验证矩阵

实现 PR MUST 为下列每一项增加测试。仅有单元测试不足以证明事务竞态；所需集成测试必须使用独立 SQLite 连接或等价并发 actor。

| 测试 ID | 必需设置 | 必需断言 |
|---|---|---|
| V-01 | 传输身份缺少 PermissionEpoch | 在任何 storage 调用前拒绝请求。 |
| V-02 | 缺少 AuthorizationEvidence | 拒绝请求；不得合成/默认证据。 |
| V-03 | identity principal 或 tenant 与 AuthorizationEvidence 不同 | binding mismatch；不调用 storage。 |
| V-04 | identity epoch 与 AuthorizationEvidence epoch 不同 | binding mismatch；不调用 storage。 |
| V-05 | authorization、fence、commit evidence epoch 过期/不匹配 | 按确定性规则返回 EpochExpired 或 PermissionEpochMismatch；epoch 拒绝后不继续 fence/storage 查询。 |
| V-06 | #3101 撤销流存在 gap 或 authority provider 不可用 | 受保护读取 fail-closed；不使用旧缓存；保持 policy-domain 隔离。 |
| V-07 | ForgetFence Active | FenceBlocked；不执行 list_changes 查询，无 page/cursor。 |
| V-08 | ForgetFence Completed、Unknown 或不可用 | 拒绝；仅 Inactive 接受。 |
| V-09 | commit cursor 为零或落后于 observed fence | 拒绝；无数据或 cursor。 |
| V-10 | 恢复状态 RESTORE_FENCED | storage 返回内部 RESTORE_FENCED；不访问 commit_log 语句/行；无 checkpoint/cursor。 |
| V-11 | 恢复状态缺失、损坏、UNKNOWN 或不可读 | 以 RESTORE_GATE_UNAVAILABLE fail-closed。 |
| V-12 | limit=0，且 epoch 过期、fence 激活或 RESTORE_FENCED | 仍执行门控；拒绝时不回显调用方 cursor。 |
| V-13 | F 验证与 D 准入之间并发激活恢复围栏 | D 检测/串行化转换；无旧读取越过围栏。 |
| V-14 | list_changes 期间激活恢复围栏 | 激活与读取串行化；读取要么完整发生在围栏前，要么整体拒绝，绝不部分可见。 |
| V-15 | 已缓冲部分行后出现行解码/scope/schema 错误 | 丢弃整页；next_cursor 不存在。 |
| V-16 | PermissionEpoch、ForgetFence、RESTORE_FENCED 同时失败 | 内部按 epoch-first 分类；公开响应通用；无数据/cursor/元数据。 |
| V-17 | 两个 tenant 并发执行 Read/Forget/Replay | 不混用跨 tenant 证据、epoch、fence 或 cursor；符合 #3114。 |
| V-18 | Replay 调用所有生产枚举入口 | 没有 replay 路径绕过 F 或 D 门控。 |
| V-19 | 认证恢复在 activation witness 提交前中断 | 重启后状态仍为 RESTORE_FENCED。 |
| V-20 | restore anchor 或 live high-water 回退 | 拒绝激活；读取保持 fenced。 |
| V-21 | 每条负向路径发出审计事件 | 内部必需字段完整；无凭据/内容/原始资源 ID；公开响应不泄漏。 |
| V-22 | transport、JSON-RPC、tool、runtime、storage 边界错误映射 | 错误层级保持区分；受保护拒绝不变成 Invalid Params 或泄漏存在性的 NotFound。 |

| V-23 | AuthorizationEvidence、ForgetFenceEvidence、CommitEvidence 的 epoch 彼此相等，但低于持久化 high-water；ForgetFence 为 Active 和/或恢复为 RESTORE_FENCED | 持久化 epoch-first 检查必须在 `ForgetFenceEvidence::issue`、`VerifiedReadAuthority::verify` 的 fence-state 评估及 D 恢复准入前以过期拒绝；不得观察到 fence/restore/data 结果。 |
| V-24 | 三类证据 epoch 彼此相等但相对持久化 high-water 已过期；ForgetFence 为 Unknown 或其 authority 不可用 | 首先由持久化 PermissionEpoch 阶段拒绝；不得让 `ForgetFenceEvidence::issue` 的 FenceUnknown/FenceUnavailable 抢先于 epoch 结果。 |
| V-25 | `read_verified` 请求的 permission_epoch 过期或不匹配，包括三类证据彼此相等但相对持久化 high-water 已过期 | 在任何内容读取前拒绝；不得调用 `read_memory`、`read_revision` 或 `read_content_trust`，也不得返回响应 metadata。 |
| V-26 | `read_verified` 遇到 ForgetFence Active、Unknown、Completed 或不可用 | 经 verified authority fail-closed；不得泄漏 content/trust/provenance 或部分响应。 |
| V-27 | `read_verified` 遇到 RESTORE_FENCED、恢复状态缺失/损坏/UNKNOWN 或 activation witness 无效 | 同一事务恢复门控必须在首次内容读取前拒绝；content/trust/provenance/metadata 零泄漏。 |
| V-28 | F 验证与 `read_verified` 内容读取之间或读取期间并发激活恢复围栏 | 事务/串行化边界确保读取完整排在激活前，或整体拒绝；拒绝时不得泄漏 content、trust、taint、provenance、candidate ID 或部分响应。 |

## 10. 验收标准与变更边界

仅当以下条件全部成立时，本契约才算闭环：

1. 每个生产 BMCP 变更读取遵循 H → F → D；没有生产 BMCP composition 或 adapter 在 runtime 验证成功前调用 SqliteMemoryStorage::list_changes。
2. AuthenticatedTransportIdentity 携带必选 PermissionEpoch 和原始类型化 AuthorizationEvidence，并与同一请求不可变绑定。
3. F 通过 VerifiedReadAuthority::verify 验证 AuthorizationEvidence、ForgetFenceEvidence、CommitEvidence 后才准入 storage。
4. D 在 list_changes 事务/准入边界内通过 ensure_restore_activated() 检查 RESTORE_FENCED，复核当前 high-water，并在失败时不产生部分页或 cursor。
5. 三类负向条件及叠加状态遵循第 6 节确定性优先级，不泄漏资源/cursor/元数据侧信道。
6. #3101 继续拥有 PermissionEpoch 撤销流语义；#3114 继续拥有并发 Forget/Read/Replay 语义；本契约不取代任一主单。
7. 第 8 节实施债务必须另行授权、实现，并由第 9 节测试验证后，才允许升级实现状态。
8. 本纯架构 PR 仅新增双语 counterpart 元数据声明的三个文档文件，不修改源码、CI、workflow、Issue 或任何既有契约。
9. 按认证 policy-domain/issuer 分区键查询的持久化 PermissionEpoch high-water 与连续性检查是端到端准入第一阶段。它 MUST 在 `ForgetFenceEvidence::issue` 或任何 ForgetFence 评估之前完成；进程内 `PermissionEpochRegistry` 不具备权威性。
10. `read_verified` 内容访问 MUST 使用实际的 `MemoryReadVersion` / `MemoryReadAggregate` 授权 operation 映射到 `FenceOperation::Read`，并遵循 H → F → D；`ensure_restore_activated()` / `RESTORE_FENCED` 门控 MUST 在同一事务快照中先于 `read_memory`、`read_revision`、`read_content_trust`，任何失败均零泄漏。
