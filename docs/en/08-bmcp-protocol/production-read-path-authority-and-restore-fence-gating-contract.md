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
        - "Issue #3223: pure-architecture compliance replacement for #3129 (production BMCP read-path H -> F -> D linearized authority snapshot and RESTORE_FENCED gating)"
        - "Issue #3129 (closed/not_planned, superseded by #3223): historical origin and freeze-boundary record"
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
- Source revision: 32562d3ef8366923294c8bb4945e55d7ebc036c6

`canonical_status: Non-Canonical` in the frontmatter of all three language files follows the convention used by the sibling `08-bmcp-protocol` contracts named in `bilingual_counterpart`: it records that this document is not entered in the repository canonical-document register, and it does not withdraw normative force. This root `.md` is the bilingual source for the EN and zh-CN mirrors and `normative_status: Normative` is the authority in force for the contract below.

# Production Read-Path Authority and Restore-Fence Gating Contract

- Contract version: **1.0.0 (Draft)**
- Status: **DRAFT / UNVERIFIED / PURE-ARCHITECTURE CONTRACT**
- Scope: Issue #3223 (formal pure-architecture compliance authority superseding closed Issue #3129); production BMCP read path H → F → D.
- Authority boundary: this document defines required architecture and acceptance criteria. It does not approve, implement, or attest to Rust changes.

## 1. Purpose, scope, and non-claims

This contract closes the production read path from BMCP transport authentication (H), through memory-runtime authority verification (F), to canonical storage (D). A production BMCP read MUST NOT reach SQLite change enumeration unless the request passed the runtime verified-authority gate and the storage transaction independently passed the restore-fence gate.

It covers transport identity and authorization-evidence binding; immutable PermissionEpoch propagation and revocation currentness; cross-evidence verification by `VerifiedReadAuthority`; storage-side `RESTORE_FENCED` admission in the same transaction boundary as `list_changes`; deterministic fail-closed decisions, error classification, audit evidence, and no-side-channel responses; and implementation-debt registration with post-unfreeze verification.

This is a pure architecture/documentation stage. The freeze boundary recorded in Issue #3129 comment IC_kwDOVwHcdc8AAAABwLWAxA remains controlling. No `crates/**`, `scripts/ci/**`, generated code, or existing contract is changed here. Every Rust change listed below remains **OPEN IMPLEMENTATION DEBT** until separately authorized and implemented, and no statement here means the Rust code already satisfies it.

## 2. Verified source baseline and current gaps

Observations from the target-branch source, not proposed behavior. Sources are cited by file and symbol rather than by line number, because line positions are volatile and symbols are the stable anchor.

| Source | Verified current structure | Gap this contract closes |
|---|---|---|
| `transport_auth.rs` — `AuthenticatedTransportIdentity`, `from_verified_claims` | Carries `principal_id`, `tenant_id`, `principal_class`, `scopes`, `capabilities`; `from_verified_claims` validates non-empty values. | No `permission_epoch` and no `AuthorizationEvidence` field. |
| `composition.rs` — `ProductionMemoryReadComposition::open` | Opens `SqliteMemoryStorage` and constructs `SqliteMemoryReadPort` directly. | The production composition bypasses memory-runtime authority orchestration. |
| `sqlite_memory_read.rs` — `SqliteMemoryReadPort::search_candidates`, `read_verified` | `search_candidates` validates only a non-empty principal, derives a tenant scope, then calls `store.list_changes`; `read_verified` calls `read_memory`, `read_revision`, `read_content_trust` directly. | Both production read-port methods reach storage without `VerifiedReadAuthority::verify`. |
| `evidence_verify.rs` — `VerifiedReadAuthority::verify` | Accepts `AuthorizationEvidence`, `ForgetFenceEvidence`, `CommitEvidence`; validates principal, tenant, scope, operation, epoch, fence, commit. | The production BMCP composition does not route its read through this verifier. |
| `memory-authorization` `evidence.rs` — `AuthorizationEvidence` | Private principal, tenant, scopes, operation, and `PermissionEpoch` fields; trusted minting validates them. | Transport identity does not carry this evidence end to end. |
| `memory-runtime` `evidence.rs` — `ForgetFenceEvidence` | Privately minted; issued only when the effective fence is `Inactive`; `Unknown` and blocking states fail. | The production read path does not use this evidence gate. |
| `memory-storage-sqlite` `lib.rs` — `SqliteMemoryStorage::list_changes` | Validates scopes, returns early for limit zero, queries `commit_log` while filtering canonical and authoritative Forget fences. | No `RESTORE_FENCED` check and no enclosing restore-admission transaction. |
| `restore_gate.rs` and adapter re-exports — `write_authenticated_anti_rollback_anchor`, `bind_restore_anchor`, candidate validation, live-authority validation, authenticated restore | Implements anchor and currentness checks; `bind_restore_anchor` and activation use `BEGIN IMMEDIATE`. | No `list_changes` storage restore-admission gate (the historical placeholder name `ensure_restore_activated()` does not exist in baseline and is retired per Issue #3223). |
| `memory-storage` `lib.rs` — `StorageError` | `PermissionDenied`, `InvalidSchema`, `TransactionUnavailable`, `StaleVersion` and related categories. | No dedicated `RESTORE_FENCED` variant in this baseline. |
| `bmcp-server` `memory_read.rs` — `MemoryReadPortError` | Stable `Unknown`, `Unavailable`, `InvalidRequest`, `Unauthorized`, `NotFound`, `IntegrityFailure`. | No public restore-state detail may be added if it would reveal resource existence or restore progress. |

The inspected source also establishes invariants to preserve:

- `AuthorizationEvidence` has no public unchecked constructor and is not deserializable from untrusted transport input.
- `ForgetFenceState::is_blocking` treats every state other than `Inactive` as blocking, and `ForgetFenceEvidence::issue` rejects `Unknown` and every blocking state.
- `VerifiedReadAuthority::verify` checks epoch equality before evaluating the fence; a mismatch is `EpochExpired` when the authorization epoch is lower than both others, otherwise `PermissionEpochMismatch`.
- Existing authenticated restore logic checks non-regressing fence generation, permission epoch, and commit cursor. That anti-rollback behavior is not a substitute for a live read-admission fence.

## 3. H → F → D production topology

The only permitted production read topology is:

    H: bmcp-server transport authentication and request binding
       → authenticated identity + immutable authorization evidence
    F: memory-runtime verified-read orchestration
       → VerifiedReadAuthority::verify(auth, forget_fence, commit)
       → immutable verified read snapshot / storage-port invocation
    D: memory-storage port → memory-storage-sqlite
       → same-transaction RESTORE_FENCED admission
       → complete ChangePage or fail-closed error
    H: protocol result mapping (no partial page, cursor, or metadata on denial)

### H — transport and dispatch

1. Credential bytes MUST originate outside JSON-RPC parameters and tool arguments; `AuthenticatedTransportIdentity` MUST only be produced by the trusted `TransportAuthenticator` after successful credential validation.
2. H MUST bind principal, tenant, principal class, scopes, capabilities, `permission_epoch`, and `AuthorizationEvidence` to the same authenticated request and the same authorization decision.
3. H MUST NOT infer `permission_epoch` from a client argument, a cached DTO default, a database row, or a transport claim that has not been checked against the authoritative PermissionEpoch source.
4. H MUST NOT mint `AuthorizationEvidence` from request-supplied strings; it MUST receive the already-issued typed evidence from the trusted authorization resolver.
5. Missing identity, evidence, or epoch, an empty principal/tenant/scope, or a failed authentication result MUST terminate dispatch before any memory-storage call.

### F — runtime authority verification

1. memory-runtime is the sole production orchestration boundary between BMCP and the storage port for protected reads.
2. F MUST call `VerifiedReadAuthority::verify` with the `AuthorizationEvidence`, `ForgetFenceEvidence`, and `CommitEvidence` for the same principal, tenant, operation, scopes, and `PermissionEpoch`.
3. The operation MUST be `MemoryListChanges` for change enumeration and MUST map to `FenceOperation::Read`.
4. The runtime MUST verify the canonical scope set, tenant, principal, epoch, observed Forget fence, and canonical commit as one bound evidence set; it MUST NOT combine individually valid evidence minted for different request contexts.
5. F MUST NOT treat an Unknown or unavailable authority, an absent evidence field, a stale epoch, a non-`Inactive` fence, or a commit cursor behind the observed fence as a successful read.
6. The storage invocation MUST be reachable only after successful F verification; production BMCP code MUST NOT construct or call `SqliteMemoryStorage::list_changes` directly.
7. The adapter MUST remain behind the backend-neutral storage port; `memory-storage-sqlite` MUST NOT import memory-runtime; the verified orchestration owns the downward call and supplies the verified snapshot dimensions storage needs for its race checks.

### Content/version reads — same F → D gate

`SqliteMemoryReadPort::read_verified` is a protected production content-read path, not a post-gate convenience operation. It calls `read_memory`, `read_revision`, and `read_content_trust` directly, so each of those calls MUST be reachable only after the same runtime-owned `VerifiedReadAuthority` admission as change enumeration. The request MUST carry the operation actually authorized for its semantics: `AuthorizationOperation::MemoryReadVersion` and `AuthorizationOperation::MemoryReadAggregate` are real variants, and the verifier maps both, as well as `MemoryListChanges`, to `FenceOperation::Read`. A content read MUST NOT be relabelled `MemoryListChanges` merely to reuse its evidence.

For `read_verified`, D MUST execute the storage restore-admission check (`RestoreGatePhase` read-only projection verification) before `read_memory`, `read_revision`, or `read_content_trust`, and MUST keep the gate observation, all three content and trust reads, ownership and scope checks, and response construction within one SQLite transaction or equivalent serialized read snapshot. Any fenced, unknown, corrupt, unavailable, or concurrently activated restore state MUST abort the whole response: no content, provenance, trust or taint, candidate metadata, or partial result may escape. The same snapshot rule applies to `search_candidates` when it follows `list_changes` with per-record reads.

### D — canonical storage and restore gate

1. D MUST accept protected change enumeration only from the runtime-owned verified-read path; direct unverified BMCP-to-SQLite access is prohibited.
2. `list_changes` MUST execute the storage restore-admission check (`RestoreGatePhase` read-only projection verification) before any result-bearing work, including the limit-zero fast path, cursor processing, statement preparation, row iteration, and page metadata construction.
3. That storage restore-admission check MUST execute within the same SQLite transaction or equivalent serialized admission boundary as the `list_changes` query; a check performed before the transaction, on a different connection, or from a stale cache is insufficient.
4. The gate MUST read authoritative restore state; `RESTORE_FENCED`, unknown, missing or corrupt, unreadable, stale activation evidence, or a transaction or lock failure MUST reject the read.
5. The storage transaction MUST bind the restore observation to the query snapshot, and a fence activation MUST NOT race between a successful gate check and the commit-log read. Serialization MUST be provided by a transaction or lock protocol; a mode such as `BEGIN IMMEDIATE` is one possible mechanism, not an assertion about the current `list_changes` implementation.
6. If the verified snapshot carries epoch, fence, and canonical-commit observations, D MUST compare them with the authoritative high-water marks under the same transaction; a newer revocation or fence observed after F verification MUST invalidate the read rather than leave a time-of-check/time-of-use gap.
7. D MUST buffer the complete page and derive `next_cursor` only after every row, scope check, and gate succeeds; any failure MUST discard the whole page and roll back or close the transaction.

## 4. AuthenticatedTransportIdentity extension and evidence binding

The future `AuthenticatedTransportIdentity` contract MUST include these required, non-optional fields:

| Field | Required semantics |
|---|---|
| `permission_epoch` | Typed `PermissionEpoch` from the authoritative authorization/revocation resolver; not a caller-selected integer or optional default. |
| `authorization_evidence` | Typed `AuthorizationEvidence` minted by the trusted issuer; not raw JSON, a serialized assertion, or a reconstructed copy of its private fields. |
| `principal_id` / `tenant_id` | Exact identity pair bound by the evidence; no cross-tenant substitution. |
| `scopes` / `capabilities` | Canonical request dimensions; no broadening, fallback, or default grant during projection. |

Binding invariants:

- `identity.permission_epoch` MUST equal `identity.authorization_evidence.permission_epoch()`.
- The evidence principal and tenant MUST equal the authenticated identity `principal_id` and `tenant_id`.
- The evidence scopes MUST exactly bind the canonical scopes of the authenticated identity for the operation; subset widening, scope union, implicit wildcard, and lossy normalization are forbidden.
- For change enumeration the evidence operation MUST be `MemoryListChanges`; for content reads it MUST be the actual `MemoryReadVersion` or `MemoryReadAggregate`. Each of these read operations maps to `FenceOperation::Read`.
- The evidence is immutable for the request lifetime; no middleware, retry, replay handler, adapter, or storage layer may replace its epoch or evidence after F verification.
- The original evidence object MUST pass through the trusted call chain; reconstructing it from principal, tenant, scope, or epoch strings is prohibited.
- Missing or mismatched fields fail closed at the boundary, and a compatibility constructor that silently fills epoch or evidence, treats missing values as zero, or accepts legacy unauthenticated reads MUST NOT be introduced.
- Credentials, tokens, cookies, raw authorization payloads, and secret material MUST NOT appear in audit records or protocol errors.

### I-owned PermissionEpoch authority and BMCP read-path consumption

`I` (`09-security-governance/principal-actor-and-authorization-contract.md` and `09-security-governance/scope-and-revocation-policy.md`) remains the **sole normative owner** of `PermissionEpoch` issuance, revocation policy, and policy-domain/issuer authorization semantics. This `08-bmcp-protocol` contract MUST NOT define, duplicate, or alter those semantics. The BMCP read path MUST consume I's authoritative durable high-water and revocation/continuity interface for the authenticated request; a process-local `PermissionEpochRegistry` or cached value MUST NOT substitute for I's authority.

The BMCP consumer stage order is normative and applies before any fence evaluation: **resolve and validate I's authoritative persisted high-water first; only after it succeeds may the orchestrator call `ForgetFenceEvidence::issue`; only after issuance may it call `VerifiedReadAuthority::verify`; only after F succeeds may D evaluate restore admission and read data.** An expired, ahead-of-authority, mismatched, gapped, or unprovable epoch MUST stop the pipeline before issuance can inspect or short-circuit on an `Active` or `Unknown` fence state. Because `ForgetFenceEvidence::issue` itself evaluates the effective fence before minting evidence, callers MUST NOT invoke it before this phase, and the post-unfreeze API MUST make that ordering structurally enforceable rather than a call-site convention.

### Relationship to Issue #3101 — bounded revocation synchronization

Issue #3101 is a tracking and compatibility reference only; its approval or completion is not a normative prerequisite. The values below define **BMCP consumer-side synchronization bounds, circuit-breaker defaults, and fail-closed read-admission behavior only**; they do not define `PermissionEpoch` issuance, revocation policy, partitioning, issuer authorization, or authoritative-provider semantics, which remain exclusively owned by I.

- The BMCP consumer MUST resolve I's authoritative durable `PermissionEpoch` high-water and continuity/invalidation proof for the authenticated request before evidence issuance. It MUST NOT create, issue, advance, or reinterpret the epoch, invalidation sequence, policy-domain partition, or issuer binding.
- One synchronization attempt MUST last at most 100 ms; an operation MUST make at most three attempts with retry delays of 25 ms and 50 ms; total synchronization MUST NOT exceed 250 ms including connection establishment and response processing.
- No retry, backoff, or queue wait may extend the 250 ms deadline, and implementations MUST NOT silently increase these parameters or substitute unbounded retries.
- Each partition MUST have an independent circuit breaker: five consecutive synchronization failures open it for 30 seconds, and other partitions MUST remain unaffected.
- An open breaker, missing high-water, invalid signature, sequence gap, replay gap, epoch regression, partition mismatch, issuer mismatch, or deadline expiry MUST produce `PERMISSION_EPOCH_UNAVAILABLE`, which MUST terminate the request before evidence issuance, F verification, or any storage access.
- A request MUST NOT fall back to `PermissionEpochRegistry`, a stale cache, another issuer, or another policy domain.
- An epoch mismatch MUST produce `EPOCH_EXPIRED` or `PERMISSION_EPOCH_MISMATCH` per the deterministic classification in section 6.
- Every failure MUST discard buffered results, and the public response MUST contain no records, content, cursor, page count, provenance, trust metadata, resource-existence information, or partial response.
- Internal audit MUST record the partition-scoped failure classification and synchronization outcome without credentials, raw authorization evidence, memory content, or unredacted resource identifiers.
- A newer epoch in any bound evidence than the transport epoch is a mismatch, never a field to overwrite; recovery MUST re-resolve and re-mint the complete evidence set and MUST NOT mutate an already-bound request's epoch in place.

### Relationship to Issue #3114 — concurrent Forget/Read/Replay admission

Issue #3114 remains a tracking and compatibility reference only; its approval or completion is not a normative prerequisite and does not transfer authority from I. I remains the sole normative owner of `PermissionEpoch` issuance, revocation policy, and policy-domain/issuer authorization semantics. This contract defines only how the BMCP consumer synchronizes protected reads against I's authoritative durable high-water and revocation interface.

The BMCP read path MUST consume I's authoritative read-admission/revocation interface. This contract MUST NOT define the provider's epoch issuance, revocation transitions, partitioning, or issuer-authorization semantics.

- A protected read MUST acquire a shared admission lease after validating the persisted high-water and before the F-to-D handoff, and the lease MUST bind the exact authenticated `(policy_domain, issuer)`, `PermissionEpoch`, invalidation sequence, and gate epoch.
- High-water validation and shared-lease acquisition MUST form one linearizable admission step, or the acquisition MUST revalidate the expected epoch, invalidation sequence, and gate epoch before admission; an epoch whose revocation already committed MUST NOT obtain a valid shared lease.
- The read MUST retain the lease through storage admission, complete result buffering, final authorization-currentness validation, and the final response-publication linearization point.
- The BMCP consumer MUST retain its read-side admission lease through storage admission, complete result buffering, final authorization-currentness validation, and the final response-publication linearization point. If I's authority reports revocation, lease invalidation, or an epoch change, the BMCP consumer MUST abort and discard the complete buffered response.
- The ordering of revocation commits and read-side admission is determined exclusively by I's authoritative interface. BMCP MUST publish only when that interface confirms the read remains admitted at the publication cut; otherwise it MUST fail closed with no externally visible result.
- Lease acquisition MUST complete within 250 ms and final publication within 2 seconds of acquisition; failure to acquire, maintain, validate, or release MUST abort the entire read and MUST NOT publish buffered results.
- The storage transaction MUST recheck the bound epoch and invalidation sequence against the authoritative high-water while holding the lease; a process-local registry or cached epoch MUST NOT satisfy this check.
- A read MUST NOT publish after its lease expires, is revoked, or becomes unverifiable, and a buffered response MUST be discarded if final validation fails.
- `EPOCH_EXPIRED`, `PERMISSION_EPOCH_MISMATCH`, `PERMISSION_EPOCH_UNAVAILABLE`, and `STORAGE_TRANSACTION_UNAVAILABLE` MUST remain distinct internal classifications and MUST all map to a non-disclosing denial or unavailable result with zero externally visible records, content, cursor, page count, provenance, trust or taint metadata, candidate identifiers, or partial response.
- The public error shape MUST NOT reveal revocation state, resource existence, policy-domain state, or internal gate state.
- The protocol MUST be used by both `list_changes` and `read_verified`, and Replay MUST use the same ordering and MUST NOT bypass it through a lower-level storage call.
- A read is bound to one causally consistent cut containing the epoch, the fence generation and cursor, the canonical commit cursor, and the applicable typed watermark; it MUST NOT combine a newer epoch with an older fence, a newer commit cursor with an older watermark, or observations from different tenants or policy domains.
- The F-to-D handoff MUST carry enough immutable observed dimensions for D to reject a read if the authoritative high-water advances before storage admission. A fence activated before D admission MUST block the read, and a fence activated after the read's transaction snapshot MUST serialize after the read or invalidate it; it MUST NOT be invisible to a read that claims a later causal cut.
- A check performed only at F verification or only at transaction start is insufficient to prove final-disclosure currentness.

### ForgetFence concurrent read linearization

`ForgetFenceAdmissionGate` is the normative synchronization boundary for concurrent protected reads and ForgetFence activation. It MUST be backed by a durable, linearizable authority partitioned by authenticated `(policy_domain, issuer)`; a process-local registry, cached fence observation, evidence snapshot, or storage-transaction snapshot MUST NOT substitute for it. The protocol is mandatory:

1. **Read admission.** Before F evidence verification, every protected read MUST acquire a shared read lease bound to the authenticated policy domain, issuer, and the authoritative generation observed at acquisition. Missing identity binding, unknown generation, unavailable authority, or an unprovable generation MUST reject the read.
2. **Fence verification.** F MUST verify the evidence against the exact generation bound to the lease; evidence for another, older, or unprovable generation MUST be rejected. Successful verification MUST NOT independently grant permission to bypass or release the lease.
3. **Exclusive activation.** Any activation or generation-changing transition MUST acquire an exclusive lease from the same authoritative partition. Exclusivity MUST prevent new shared leases and MUST wait until every previously admitted shared lease has published or aborted, and the activation MUST NOT commit its new generation or become externally authoritative before that drain completes.
4. **Linearization.** A read MUST retain its lease through authorization, storage admission, retrieval, response construction, and the publication linearization point. The gate MUST provide an atomic publication-and-release operation, or an equivalent linearizable protocol, that verifies lease validity and commits publication at the same boundary at which the lease is released; a release acknowledgment MUST NOT be treated as successful publication if that operation fails. An exclusive activation MUST linearize only after all previously admitted reads published successfully or aborted without publication. When a read holds shared leases from more than one admission authority, publication MUST be all-or-nothing across every lease it holds: the atomic operation MUST release them together or fail as a whole, a failure for any one lease MUST abort publication and discard the response, and a partial release MUST NOT be reported as successful publication.
5. **BMCP read-side acquisition order and deadlock prevention.** A protected BMCP read MUST acquire shared admission from I's authoritative `PermissionEpoch` read-admission interface, then `ForgetFenceAdmissionGate`, then `RestoreAdmissionGate`; a read needing a subset MUST preserve this relative order. This clause governs BMCP consumer-side shared-read acquisition only. I, F, and D retain exclusive ownership of their respective revocation, activation, replacement, removal, and restore-fence transition semantics; this contract does not prescribe provider-side exclusive transitions. A BMCP read MUST NOT acquire in reverse order, hold a later-acquired lease while acquiring an earlier authority, or introduce cross-order acquisition, nested re-entry, or lock-order inversion through nested calls, callbacks, retries, replay, or error handling.

**Cross-authority commit protocol.** Releasing leases held across more than one admission authority MUST be driven by a single commit coordinator that owns the only publication linearization point for the whole set. The coordinator MUST assign a stable transaction ID, bind an immutable participant-set digest and a commit-record version, durably persist the prepared state of every participant, and own recovery. The durable commit record is the sole publication linearization point: a participant's logical release becomes durable only once that record exists, physical release MAY complete afterwards but MUST be idempotent and is never externally observable on its own, and no participant may complete an irreversible release before it. A crash before the commit record resolves to abort; a crash after it resolves to commit on recovery; replay after recovery MUST be idempotent, duplicate commit requests MUST converge to the same recorded outcome, and external publication MUST occur only after the commit record exists and only through the idempotent publication-and-release operation. Delivery to the external publisher MUST use the stable transaction ID as its idempotency key, a duplicate publication request MUST NOT produce a second visible result, and the published result MUST remain reconcilable against the commit record after recovery.
6. **Fixed deadlines.** Shared lease acquisition MUST complete within 250 ms; the complete protected read, including renewal, storage work, response construction, and publication, MUST complete within 2 seconds; exclusive acquisition MUST complete within 2 seconds. Bounded deadlines MUST NOT substitute for, weaken, or waive the ordering invariant and MUST NOT be extended through unbounded retries.
7. **Lease validity and failure.** Renewal MUST preserve the original authority partition and generation binding. Acquisition failure, renewal failure, expiry, authority discontinuity, invalid lease ownership, or a failed atomic publication-and-release MUST fail closed: abort the read, discard every buffered row and constructed response, and return no content, partial page, cursor, candidate identifier, provenance, trust metadata, or other protected-read metadata. A failed or expired lease MUST NEVER be treated as valid from a cached observation.
8. **Activation failure.** Exclusive acquisition timeout, failure to drain readers, authority unavailability, or failure to commit MUST NOT be interpreted as successful activation or successful read admission; the authority MUST preserve its last provable generation and MUST reject any operation whose fence state cannot be established. No partial activation or partially visible read is permitted.
9. **Scope of guarantee.** This is a normative synchronization requirement, not an implementation-status assertion. F verification alone is insufficient because a fence can activate afterwards, and a transaction starting snapshot alone is insufficient because it does not serialize the interval through publication.

Every acquired lease MUST be released or aborted on every success, failure, timeout, cancellation, and error exit path. The implementation MUST demonstrate that no interleaving among the three authorities can produce a circular wait or deadlock, covering shared readers, exclusive transitions, nested operations, retries, and restore orchestration across all three authorities rather than pairwise ordering checks alone, and that every protected read — `MemoryReadVersion`, `MemoryReadAggregate`, `MemoryListChanges`, zero-limit enumeration, and replay enumeration — participates in this protocol with no bypassing entry point. This section defines required future behavior; it does not assert that `ForgetFenceAdmissionGate`, atomic publication-and-release, or these guarantees are currently implemented or runtime-verified.

## 5. Storage RESTORE_FENCED contract

### SSOT boundary and read-only protocol projection (Issue #3223)

`10-storage-consistency` (Issue `#3221` and `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`) is the **sole SSOT** for the storage restore state machine (`RestoreGatePhase`) and the global five-domain lock order (`D4 → D1 → D2 → D3 → D5`). This `08-bmcp-protocol` specification MUST NOT duplicate or redefine the storage restore state machine; it defines only the **read-only protocol admission projection** consumed by BMCP protected reads:

- `READ_ACTIVE` — projected exclusively from Issue `#3221` normative SSOT state `RestoreActivated`, and only after all five participant release receipts are durably recorded and the global `DENY → OPEN` admission-barrier CAS has committed, with a valid, non-regressing activation witness (informative PR `#3188` post-activation alias: `IDLE` only); protected reads may be admitted;
- `RESTORE_FENCED` — projected from every non-activated Issue `#3221` normative SSOT state (`RestoreFenced`, `AnchorAndWitnessVerified`, `DomainWatermarksReconciled`, `ProjectionsPurgedOrRebuilt`, and anomaly-isolation state `Quarantined` — permanently fail-closed until explicit admin audited re-trigger — plus informative PR `#3188` fenced aliases `READY` (never an activation alias; it remains fenced unless and until the SSOT reports `RestoreActivated`, and in particular while participant releases or the global `DENY → OPEN` admission-barrier CAS are incomplete), `RESTORE_FENCED`, `PHASE_1_FENCE_SNAPSHOT`..`PHASE_5_ACTIVATE`, `DEGRADED_FENCED`, `ABORTED_ROLLBACK_DETECTED`); protected reads MUST be denied;
- `UNKNOWN` — projected when SSOT restore state is absent, corrupt, unreadable, stale, or fails `state_digest` verification; protected reads MUST fail closed.

Only `READ_ACTIVE` admits `list_changes` and `read_verified`; `RESTORE_FENCED` and `UNKNOWN` deny.

### Two-step atomic serialization and cross-process single-linearization contract (Issue #3223)

Per Issue #3223 (anchored to `09-security-governance/scope-and-revocation-policy.md`), every protected BMCP read MUST bind the cross-domain four-tuple `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration)` across two strictly ordered steps:

1. **Step 1 — Short read transaction snapshot (memory-only assembly, zero wire bytes):** Inside a short SQLite read-only transaction snapshot bound to `SnapshotId` (an immutable durable snapshot anchor / canonical commit cursor), capture and verify `(RestoreGatePhase == RestoreActivated, PermissionEpoch, FenceGeneration)` and the held `fencing_token: u64`, then assemble the complete candidate response buffer strictly in memory. Zero plaintext bytes MUST be emitted to the transport sink during Step 1. Immediately after in-memory assembly completes, Step 1 MUST close its SQLite read transaction; no WAL read mark may remain pinned across Step 2, coordinator waits, or transport I/O. The immutable in-memory response buffer remains bound to its Step 1 `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration)` tuple and held `fencing_token`; Step 2 MUST NOT re-read or substitute a new snapshot.
2. **Step 2 — Phase 1 cross-process single-linearization authority, lock tiering & full `fencing_token: u64` lifecycle:** Because `sqlite_memory_read.rs` currently holds only an in-process `Mutex`, Phase 1 designates the authoritative physical SQLite database (`brain.sqlite` single-writer `BEGIN IMMEDIATE` commit order paired with a bounded host/daemon cross-process barrier) as the sole cross-process linearization authority; an in-process `Mutex` alone MUST NOT be claimed as cross-process serialization. This step MUST align with `10-storage-consistency/storage-physical-consistency-contract.md` §2.3 `SQLiteDurabilityProfile-V1`: Phase 1 MUST use short, bounded local-only physical SQLite transactions on `brain.sqlite`, with zero network round-trips, transport I/O, or remote coordinator waits inside any open SQLite transaction. Holding any physical SQLite read or write lock across network/transport I/O or coordinator waits is PROHIBITED in Phase 1 to prevent writer and WAL checkpoint starvation. Step 2 MUST use a separate writer connection to the same authoritative `brain.sqlite` database and execute a short local-only `BEGIN IMMEDIATE` transaction, paired with the bounded host/daemon cross-process barrier. In that transaction it MUST atomically compare the Step 1 captured `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration)` tuple and held `fencing_token: u64` against authoritative durable local metadata/fence rows, including the latest locally synchronized `PermissionEpoch` supplied by I, `FenceGeneration` from F/D, and `RestoreGatePhase` from D. **Unified single publication linearization point (Sections 4 and 5).** In the Phase 1 Local-first single-node realization under `SQLiteDurabilityProfile-V1`, Step 2's short local-only `BEGIN IMMEDIATE` commit on `brain.sqlite` IS the Section 4 commit coordinator's durable commit record and the sole durable publication linearization point across Sections 4 and 5. Within that single atomic short transaction it MUST bind the stable cross-authority transaction ID, immutable participant-set digest, commit-record version, durable prepared-state confirmation for every participating admission authority, and the Step 1 `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration)` tuple plus held `fencing_token: u64`; there MUST be exactly one durable publication linearization point. The writer transaction and writer connection MUST close immediately upon commit, strictly before the idempotent publication-and-release first-byte handoff under the bounded host/daemon cross-process barrier; zero SQLite transactions or locks may be held across coordinator or transport I/O. Whenever a cross-authority coordinator commit record is maintained outside `brain.sqlite`, that coordinator's durable commit record remains the sole publication linearization point under Section 4, and first-byte/chunk publication MUST occur only after that durable commit record exists and only through the idempotent publication-and-release operation, while preserving short SQLite transactions and zero SQLite locks across coordinator or transport I/O. The host/daemon cross-process barrier (with no open SQLite transaction or connection held across transport I/O) gates the bounded local first-byte handoff and MUST remain held through that handoff. Step 1's read transaction MUST already be closed before Step 2 begins; Step 2 MUST NOT re-read or substitute a new snapshot. If any captured value differs, any authority high-water is unavailable or `uncertain`, or the short `BEGIN IMMEDIATE` transaction cannot commit, the entire buffered response MUST be discarded and the read MUST abort with zero bytes. At the publication decision, the BMCP read MUST recheck the captured tuple against authoritative current values, including the `PermissionEpoch` supplied by I; if the current tuple cannot be proven, the read MUST fail closed before emitting bytes. This contract specifies only that consumer-side recheck and abort behavior; it does not prescribe when or how I issues or advances `PermissionEpoch`. I's epoch changes, F's fence-generation changes, and D's restore-state transitions remain governed by their respective normative SSOTs and MUST be observed through those authorities. The BMCP read-side cross-process barrier and `brain.sqlite` `BEGIN IMMEDIATE` publication check MUST respect the applicable global five-domain lock order `D4 → D1 → D2 → D3 → D5`, with no upstream lock reacquisition while holding `D1`–`D5`. Full `fencing_token: u64` lifecycle rules: (a) `brain.sqlite` single-writer `BEGIN IMMEDIATE` is the sole issuer of strictly monotonic `fencing_token: u64` in durable metadata/fence tables; (b) every increment MUST execute atomically inside a durable `BEGIN IMMEDIATE` transaction; (c) after any coordinator or process restart, issuance MUST resume from durable high-water `persisted_max + 1`; (d) resetting to zero, reusing, or rolling back `fencing_token` is strictly forbidden (including fail-closed exhaustion at u64::MAX with zero wrap-around or reuse); (e) authority writes and disclosure commits (first-byte Sink Emission and every streaming chunk boundary commit) MUST participate in the same bidirectional cross-process atomic serialization domain, atomically verifying before first byte and before every streaming chunk that the held `fencing_token` equals the authoritative latest generation and `(RestoreGatePhase, PermissionEpoch, FenceGeneration)` matches strictly; (f) any paused/resumed stale process holding a stale `fencing_token` MUST be rejected atomically before commit with zero bytes emitted and non-erasable tamper-evident audit evidence (read-only latching, self-certifying from the initial snapshot, or emit-then-verify are strictly non-compliant). If an authority write linearizes first, the read MUST execute zero-byte `abort-before-first-byte` (or `terminate-stream` before the next chunk plus non-erasable audit); if disclosure commits first, previously emitted bytes follow `09-security-governance/scope-and-revocation-policy.md` §11 “Revocation handle and linearization” while every subsequent request or next chunk MUST observe the new generation (including `uncertain`) and fail closed immediately. Coordinator unavailability, lock timeout, or `uncertain` state MUST fail closed with zero bytes emitted.
3. **Deterministic zero-byte Fail-Closed error classification table (SSOT; every Wire Code strictly from the 27 registered codes in `#3116`, every Logical Error strictly from `09-security-governance/principal-actor-and-authorization-contract.md:258`; each blocking condition has one unique Fixed Structured Reason; Wire Code and Logical Error are deterministic many-to-one projections, not unique identifiers):**

| Blocking Condition | `#3116` Wire Code (projection) | `09:258` Logical Error (projection) | Unique Fixed Structured Reason |
|---|---|---|---|
| Fence generation stale or `FenceGeneration` advanced before emission | `STALE_FENCE_ABORT` | `FORGET_FENCE_ACTIVE` | `FENCE_GENERATION_ADVANCED` |
| `PermissionEpoch` revoked or stale (retiring unregistered `PERMISSION_EPOCH_REVOKED`) | `GRANT_INVALID` | `PERMISSION_EPOCH_STALE` | `PERMISSION_EPOCH_STALE` |
| Revocation authority unavailable or `09-security-governance/scope-and-revocation-policy.md` §12 “Epoch high-water mark and mandatory recheck points” `uncertain` | `GRANT_REVOCATION_UNAVAILABLE` | `AUTHORIZATION_INDETERMINATE` | `REVOCATION_AUTHORITY_UNCERTAIN` |
| System in `RESTORE_FENCED` restore-isolation state (state indicator, not a top-level wire code) | `WATERMARK_UNAVAILABLE` | `AUTHORIZATION_INDETERMINATE` | `RESTORE_FENCED` |
| Snapshot consistency mismatch (`SnapshotId` binding tuple verification failure) | `STALE_FENCE_ABORT` | `AUTHORIZATION_INDETERMINATE` | `SNAPSHOT_INCONSISTENT` |
| Cross-process serialization coordinator unavailable, lock timeout, or stale `fencing_token` rejected | `WATERMARK_UNAVAILABLE` | `AUTHORIZATION_INDETERMINATE` | `COORDINATOR_UNAVAILABLE` |

**Supersession of the Issue #3223 wire-code uniqueness claim.** The inline table in Issue #3223 states that every row carries a unique `#3116` wire code and a unique `09-security-governance/principal-actor-and-authorization-contract.md:258` logical error, yet its own six rows reuse `STALE_FENCE_ABORT` for both fence-generation advancement and snapshot inconsistency, and `WATERMARK_UNAVAILABLE` for both `RESTORE_FENCED` isolation and coordinator unavailability, inside a closed 27-code registry that offers no further applicable code for these conditions. This section therefore supersedes that uniqueness claim for BMCP protected reads only: a blocking condition's required classification is the unique triple of wire code, logical error, and fixed structured reason, while the wire-code and logical-error columns are deterministic many-to-one projections onto their closed sets. No other clause of Issue #3223 is modified, no unregistered wire code is invented, and the Issue's inline table MUST be amended by its owner before it is cited as a source of per-condition-unique wire codes.

### Restore admission gate — read-only protocol consumer interface

The five-phase durable `RestoreGatePhase` state machine SSOT is owned exclusively by `10-storage-consistency` (tracked by upstream dependency Issue `#3221` / PR `#3188` under Issue `#3223`'s `#3229 → A1 → A2 → A4 → A3 → A5` architecture sequence). This `08-bmcp-protocol` contract defines only the read-only protocol admission projection without duplicating the storage state machine; runtime activation MUST NOT proceed before the `#3221` SSOT lands, and any absent or unreadable `RestoreGatePhase` fails closed as `UNKNOWN` (`WATERMARK_UNAVAILABLE` / `AUTHORIZATION_INDETERMINATE`).

D MUST expose a backend-neutral `RestoreAdmissionGate` with `acquire_shared(authority_partition, deadline)`, `acquire_exclusive(authority_partition, deadline)`, and `release(lease_id)`. The gate MUST maintain a durable, monotonically increasing `gate_epoch` and exactly one of the three states above. Shared leases MUST bind the exact partition and gate epoch and MUST remain valid through the publication linearization point. Installing or changing a restore fence MUST acquire exclusive admission, prevent new shared leases, wait for existing shared leases to complete or abort, and durably commit the new state before releasing exclusivity. Shared acquisition MUST wait at most 250 ms and the read MUST complete protected work and publication within 2 seconds, otherwise the lease MUST be invalidated and the entire buffered response discarded. Exclusive acquisition MUST wait at most 2 seconds, and a timeout MUST NOT report a transition complete or let a read bypass the gate. State, epoch, ownership, and transition ordering MUST be maintained by one durable, linearizable authority per partition, and process-local mutexes, SQLite-local observations without cross-domain coordination, cached state, and wall-clock ordering MUST NOT substitute for it. A failed or ambiguous acquire, renew, release, or transition MUST fail closed with no buffered content, provenance, trust information, candidate metadata, or cursor published.

The ten-state coordinator model of PR #3188 is retained only as an informative projection: `IDLE` with Issue `#3221` `RestoreActivated`, all five participant release receipts durably recorded, and the committed global `DENY → OPEN` admission-barrier CAS projects to `READ_ACTIVE`; `READY` projects to `RESTORE_FENCED` (and MUST NOT alias `READ_ACTIVE`), including whenever participant releases or the global `DENY → OPEN` admission-barrier CAS are incomplete; `RESTORE_FENCED`, `PHASE_1_FENCE_SNAPSHOT`, `PHASE_2_STAGE_VALIDATE`, `PHASE_3_RECONCILE`, `PHASE_4_COMMIT_PREPARED`, `PHASE_5_ACTIVATE`, `DEGRADED_FENCED`, `ABORTED_ROLLBACK_DETECTED`, and Issue `#3221` `Quarantined` project to `RESTORE_FENCED`; an absent, corrupt, unreadable, or stale state, or a `state_digest` mismatch, projects to `UNKNOWN`. If an illustrative statement conflicts with the locally defined interface above, the interface takes precedence.

The production read path MUST treat coordinator state as a read-only durable projection and MUST NOT write, advance, clear, or locally synthesize transitions; durable journal writes, Witness seals, global admission-barrier updates, and release transitions belong to the authority defined here, not to read-path components. A read MUST accept only verified, durable, current state whose `gate_epoch`, `CoordinatorEpoch`, and `state_digest` satisfy this contract, and MUST NOT treat cached, pre-`RestoreActivated` (未达到 `RestoreActivated`), unleased, or unverified observations as admission authority.

### Storage restore-admission transaction contract

The storage read-admission check (replacing the retired baseline-absent placeholder `ensure_restore_activated()` per Issue #3223) MUST:

1. run after acquiring the transaction or serialization boundary and before reading `commit_log`, memory rows, scope metadata, or cursor state;
2. read the authoritative restore state and its activation generation or anchor in the same transaction as `list_changes`;
3. verify that the activation record is complete, authentic, and current, and verify monotonic anti-rollback dimensions for the D fence generation, the I permission epoch, and the D commit cursor against their authoritative high-water marks;
4. verify that no activation is pending and no restore participant remains fenced; a locally restored SQLite file alone MUST NOT clear a cross-store restore fence;
5. return success only for `READ_ACTIVE` with a complete, non-regressing witness, the dedicated internal `RESTORE_FENCED` denial for the fenced state, and an unavailable or invalid-authority denial for `UNKNOWN` or unreadable state;
6. keep the observation valid through the query by holding the same transaction or equivalent admission lock until the complete page is formed and the transaction closes;
7. never advance, clear, or rewrite a restore fence as a side effect of reading — reads observe, they do not coordinate restore.

The restore transition MUST be monotonic: `RESTORE_FENCED` may become `READ_ACTIVE` only after successful authenticated restore validation, live-authority revalidation, required participant activation, and durable commit of the activation witness. A failed or interrupted restore stays fenced, and no automatic rollback after a partial activation is permitted.

The current restore adapter already provides authenticated anti-rollback anchors and non-regression checks through `write_authenticated_anti_rollback_anchor`, `bind_restore_anchor`, candidate validation, live-authority validation, and authenticated restore. Those facilities are inputs to the future gate, not proof that a live `RESTORE_FENCED` read-admission state exists: the inspected source has no `list_changes` restore-admission check (and `ensure_restore_activated()` does not exist in baseline and is retired per Issue #3223).

### Transaction and page atomicity

- Gate check, currentness comparison, commit-log enumeration, scope filtering, and cursor derivation MUST share one serialized read-admission boundary.
- The zero-limit path MUST still execute authority and restore admission and MUST NOT return a caller-supplied cursor before the gate passes.
- A gate denial or any row, schema, or scope-integrity error MUST return no records and no `next_cursor`.
- A partial iterator result MUST NOT escape; the adapter MUST complete all checks before publishing a `ChangePage`.
- If the transaction cannot start, the gate state cannot be read, or a concurrent state transition cannot be serialized, the read fails closed.
- Storage error translation MUST preserve the internal reason for trusted audit while keeping the public protocol response non-disclosing.

## 6. Deterministic fail-closed decision matrix

The internal evaluation order for these three conditions is fixed:

1. **PermissionEpoch currentness** — compare all bound evidence epochs against the authoritative policy-domain high-water; a stale, mismatched, or unprovable epoch rejects first.
2. **ForgetFence currentness** — only a known `Inactive` state admits; `Active`, `Completed`, `Unknown`, unavailable, or a fence activated before the admission boundary rejects.
3. **Restore admission** — only `READ_ACTIVE` admits; `RESTORE_FENCED`, `UNKNOWN`, incomplete activation, or an unprovable activation witness rejects.

This order is a required future orchestration invariant, not a property the current verifier guarantees. `VerifiedReadAuthority::verify` compares only the three evidence epochs with one another and then evaluates fence state, without reading a persisted policy-domain high-water; `PermissionEpochRegistry` is explicitly process-local and not durable authorization authority; and `ForgetFenceEvidence::issue` evaluates the effective fence and may reject `Active` or `Unknown` before `verify` is ever called. Epoch-first MUST therefore be enforced across the whole pipeline — persisted high-water and continuity check, then evidence issuance, then F verification including its evidence-equality and fence checks, then the D restore gate — and MUST NOT be exposed as a resource-existence or cursor side channel.

| Scenario | Internal decision | Required classification | Public result |
|---|---|---|---|
| PermissionEpoch is strictly lower than both the bound fence epoch and the commit epoch | Reject before fence evaluation or storage enumeration | `EPOCH_EXPIRED` | Generic protected-read denial |
| Epochs differ, but PermissionEpoch is not strictly lower than both other evidence epochs (the complement of the row above) | Reject before fence evaluation or storage enumeration | `PERMISSION_EPOCH_MISMATCH` | Generic protected-read denial |
| Authoritative high-water is unavailable, gapped, or cannot be replayed within the fixed synchronization limits | Reject; no cached fallback | `PERMISSION_EPOCH_UNAVAILABLE` | Generic unavailable/denied result; no data |
| ForgetFence is `Active` | Reject at evidence issuance or F verification | `FORGET_FENCE_ACTIVE` / `FenceBlocked` | Generic protected-read denial |
| ForgetFence is `Completed`, `Unknown`, or unavailable | Reject; only `Inactive` is admissible | `FORGET_FENCE_UNKNOWN` or `FENCE_AUTHORITY_UNAVAILABLE` | Generic protected-read denial |
| Restore state is `RESTORE_FENCED` | Reject in D before commit-log access | `RESTORE_FENCED` | Generic unavailable/denied result; no data |
| Restore state is `UNKNOWN`, absent, corrupt, stale, or unreadable | Reject in D before commit-log access | `RESTORE_GATE_UNAVAILABLE` | Generic unavailable/denied result; no data |
| PermissionEpoch is ahead of the authoritative high-water | Reject; the authority cannot prove that epoch | `PERMISSION_EPOCH_MISMATCH` | Generic protected-read denial |
| Bound evidence is missing a required field | Reject at the trusted boundary | `VERIFIED_READ_EVIDENCE_MISSING` | Generic protected-read denial |
| Evidence principal, tenant, scope, or operation differs from the request binding | Reject at the trusted boundary | `VERIFIED_READ_BINDING_MISMATCH` | Generic protected-read denial |
| Canonical commit cursor is behind the observed fence | Reject before enumeration | `CANONICAL_COMMIT_BEHIND_FENCE` | Generic protected-read denial |
| Transaction cannot start, gate state cannot be read, or a concurrent transition cannot be serialized | Reject in D before commit-log access | `STORAGE_TRANSACTION_UNAVAILABLE` | Generic unavailable/denied result; no data |
| All three conditions are present | Epoch denial wins; F stops before fence evaluation and D is not entered | `EPOCH_EXPIRED` or `PERMISSION_EPOCH_MISMATCH` | Same generic protected-read denial |
| Epoch is current, ForgetFence blocks, and restore is fenced | ForgetFence denial wins; D is not entered | `FORGET_FENCE_ACTIVE` / `FenceBlocked` | Same generic protected-read denial |
| Any admission-lease lifecycle failure — acquisition, renewal, expiry, ownership invalidation, release, or atomic publication-and-release — on any of the three authorities | Abort the read and discard every buffered row and response | `ADMISSION_LEASE_FAILURE` with the internal sub-reason | Generic protected-read denial; no partial output |
| The trusted audit sink is unavailable or rejects the required event | Fail closed before publishing a protected response | `AUDIT_SINK_UNAVAILABLE` | Generic unavailable/denied result; no data |
| Transport credential is absent or invalid, the authenticated identity is incomplete, or principal, tenant, or scope is empty | Terminate dispatch before any memory-storage call | `TRANSPORT_AUTHENTICATION_FAILED` or `TRANSPORT_IDENTITY_INCOMPLETE` | Authentication or dispatch denial with no identity detail |
| Epoch current and ForgetFence `Inactive`, but restore is fenced | D denies before enumeration | `RESTORE_FENCED` | Same generic unavailable/denied result |

Any denial response MUST NOT contain any `ChangeRecord` or partially accumulated list; `next_cursor`, previous cursor, commit sequence, page count, or a cursor-derived boolean; resource identifiers, tenant existence, memory or version existence, scope metadata, restore generation, or fence metadata; or differing response shapes that reveal which protected resource or fence exists.

The public mapping MUST preserve the JSON-RPC and tool error-layer separation of `mcp-transport-and-memory-read-contract.md`: a protected-read denial is a tool execution result, not JSON-RPC Invalid Params, and the response MUST NOT turn Unauthorized into NotFound or imply that an absent resource was authoritatively established.

## 7. Error, audit, and observability contract

### Internal error taxonomy

The implementation MUST preserve typed internal categories at the trusted boundary: `EPOCH_EXPIRED`, `PERMISSION_EPOCH_MISMATCH`, `PERMISSION_EPOCH_UNAVAILABLE`; `FORGET_FENCE_ACTIVE`, `FORGET_FENCE_UNKNOWN`, `FENCE_AUTHORITY_UNAVAILABLE`; `RESTORE_FENCED`, `RESTORE_GATE_UNAVAILABLE`; `VERIFIED_READ_EVIDENCE_MISSING`, `VERIFIED_READ_BINDING_MISMATCH`; `CANONICAL_COMMIT_BEHIND_FENCE`, `STORAGE_TRANSACTION_UNAVAILABLE`; `ADMISSION_LEASE_FAILURE` with its internal sub-reason; `AUDIT_SINK_UNAVAILABLE`; `TRANSPORT_AUTHENTICATION_FAILED`, `TRANSPORT_IDENTITY_INCOMPLETE`.

The epoch and fence classes map to the existing `EvidenceVerificationError` categories where applicable (`EpochExpired`, `PermissionEpochMismatch`, `FenceBlocked`, `UnknownField`). `RESTORE_FENCED` and `RESTORE_GATE_UNAVAILABLE` are proposed storage classifications absent from the current `StorageError` enum, and the implementation MUST NOT claim these new storage variants already exist.

### Trusted audit fields

A denial audit event SHOULD include the request or trace correlation ID; the decision code and deterministic decision stage; component and contract version; pseudonymous tenant, policy-domain, and principal references; observed and required `PermissionEpoch`; observed fence generation and cursor and normalized fence state; restore state and activation generation if known; the canonical commit cursor used for the decision; the transaction or admission-boundary identifier; and a timestamp with the outcome.

Audit records MUST be append-only or equivalently tamper-evident under the repository audit policy and MUST NOT contain credentials, bearer tokens, cookies, raw `AuthorizationEvidence` payloads, memory content, or unredacted resource identifiers; audit data MUST remain internal and MUST NOT be copied into tool error text.

### External error mapping

- Transport authentication failure remains an authentication or dispatch denial with no identity detail.
- Evidence mismatch and an active ForgetFence map to the existing non-disclosing protected-read denial category, normally Unauthorized.
- `RESTORE_FENCED` and restore-authority unavailability map to a generic non-disclosing unavailable or denied result and MUST NOT expose restore phase, participant count, anchor, or cursor.
- All internal categories are logged with the trusted audit fields above, and no detailed error string is returned to the caller.
- JSON-RPC envelope errors, tool-parameter errors, transport-authentication failures, authorization denials, and storage or runtime failures MUST remain distinct layers, and a denied read MUST NOT be rewritten as Invalid Params.

## 8. Implementation debt — frozen until separately unfrozen

The following is a required implementation register, not a report of completed changes. The current task changes no Rust file. Each row remains OPEN and requires separate authorization after the pure-architecture freeze is lifted.

| Debt ID | Target file and verified symbol | Required change after unfreeze |
|---|---|---|
| D-3129-01 | `bmcp-server/transport_auth.rs` — `AuthenticatedTransportIdentity`, `from_verified_claims`, `TransportAuthenticator` | Add required typed PermissionEpoch and AuthorizationEvidence propagation; reject missing or mismatched values; never mint evidence from raw claims. |
| D-3129-02 | `bmcp-server/composition.rs` — `ProductionMemoryReadComposition::open`, `handle_request` | Replace the direct SQLite read-port production composition with runtime-owned verified-read orchestration and an injected backend-neutral storage port. |
| D-3129-03 | `bmcp-server/sqlite_memory_read.rs` — `SqliteMemoryReadPort::search_candidates`, `read_verified` | Remove direct production `list_changes`, `read_memory`, `read_revision`, and `read_content_trust` calls from BMCP read handlers; route all reads through memory-runtime and keep replay and zero-limit enumeration on the same gate. |
| D-3129-04 | `memory-runtime/evidence_verify.rs` — `VerifiedReadAuthority::verify` | Preserve exact evidence binding, expose only immutable verified snapshot dimensions needed for the storage-port handoff, and retain fail-closed error precedence. |
| D-3129-05 | `memory-runtime/evidence.rs`, `verified_read.rs` — `ForgetFenceEvidence`, `CommitEvidence`, `VerifiedReadAuthority` | Bind the read snapshot to the request's principal, tenant, scope, operation, epoch, fence, and commit cut; prevent stale evidence reuse and cross-request substitution. |
| D-3129-06 | `memory-storage/lib.rs` — `StorageError` and the storage read-port contract | Define a backend-neutral verified-read handoff shape and typed restore-fence denial without importing memory-runtime or creating a crate cycle. |
| D-3129-07 | `memory-storage-sqlite/lib.rs` — `SqliteMemoryStorage::list_changes` | Add same-transaction restore admission, high-water recheck, atomic page buffering, and the `RestoreGatePhase` read-admission check before every fast or query path. |
| D-3129-08 | `memory-storage-sqlite/restore_gate.rs` — `bind_restore_anchor`, `validate_live_authority_for_restore`, `restore_backup_with_authenticated_gate` | Add a durable authoritative `RESTORE_FENCED`/`READ_ACTIVE` state and activation witness integrated with the existing anti-rollback anchor checks; keep failed restores fenced. |
| D-3129-09 | `bmcp-server/memory_read.rs` — `MemoryReadPortError` and `tool_error_text` | Map internal denials to non-disclosing stable tool results while preserving error-layer separation. |
| D-3129-10 | `memory-authorization/epoch_registry.rs`, `memory-authorization/forget_fence.rs` — `PermissionEpochRegistry`, `ForgetFenceState` | Integrate BMCP consumer-side checks against I's authoritative high-water and F's fence-currentness at the read-admission cut, with no stale-cache fallback; do not implement or redefine I's authority. |
| D-3129-11 | I-owned persisted authorization authority; BMCP consumer integration | Consume I's durable high-water and continuity interface for the authenticated request as the first BMCP read-admission phase before fence evidence issuance; fail closed on gaps or unavailability. Issuance, partitioning, issuer binding, and authoritative sequence/high-water semantics remain owned by I and are not defined or implemented by this contract. |
| D-3129-12 | `memory-runtime/evidence.rs` — `ForgetFenceEvidence::issue` | Reorder the pipeline so the persisted high-water is proven before this method is called, preventing an `Active` or `Unknown` fence short-circuit from outranking an expired epoch; make the precondition structurally enforced or pass an immutable epoch-currentness proof. |
| D-3129-13 | `bmcp-server/sqlite_memory_read.rs` — `SqliteMemoryReadPort::read_verified` | Route content reads through the same H → F → D gate as `list_changes`, bind `MemoryReadVersion` and `MemoryReadAggregate` to `FenceOperation::Read`, and gate before `read_memory`, `read_revision`, and `read_content_trust` within one transaction snapshot. |
| D-3129-14 | BMCP read-admission integration — I-owned PermissionEpoch interface, `ForgetFenceAdmissionGate`, `RestoreAdmissionGate` | Consume I's authoritative PermissionEpoch read-admission interface and implement BMCP consumer-side shared-lease handling, bounded acquisition, renewal, expiry and release on every exit path, all-or-nothing response publication across the read leases, and the required cross-authority publication coordination; do not implement or redefine I's epoch issuance, revocation, or provider-side gate semantics. Ship the deadlock-freedom demonstration and concurrent integration tests V-29 to V-38. |
| D-3129-15 | Trusted audit sink — append-only or tamper-evident audit storage | Provide the append-only or tamper-evident mechanism, ordering verification, and the mutation-detection test V-34 requires. |
| D-3129-16 | `memory-runtime` admission orchestration — high-water to lease atomicity | Make high-water validation and shared-lease acquisition one linearizable step, or revalidate epoch, sequence, and gate epoch after acquisition, and add the paused-reader race test V-36. |
| D-3129-17 | BMCP consumer-side revocation synchronization adapter — signature/continuity verification, retry scheduler, circuit breaker | Consume I's authoritative revocation interface and implement only the BMCP consumer-side 100 ms attempt, three-attempt, 250 ms total, and five-failure/30-second breaker defaults; partition and issuer semantics remain I-owned. Cover V-06, V-07, and V-39 without defining I's revocation stream. |

No row may be marked implemented, verified, or closed by this documentation PR.

## 9. Post-unfreeze verification matrix

The implementation PR MUST add tests for every row below. Unit tests alone are insufficient for transaction races; the required integration tests must use independent SQLite connections or equivalent concurrent actors.

| Test ID | Required setup | Required assertion |
|---|---|---|
| V-01 | Missing PermissionEpoch in transport identity | Request rejected before any storage call. |
| V-02 | Missing AuthorizationEvidence | Request rejected; no synthetic or default evidence. |
| V-03 | Identity principal or tenant differs from the evidence | Binding mismatch; no storage call. |
| V-04 | Identity epoch differs from the evidence epoch | Binding mismatch; no storage call. |
| V-05 | Authorization, fence, and commit evidence carry stale or mismatched epochs | `EpochExpired` or `PermissionEpochMismatch` per the deterministic rule; no fence or storage query after epoch rejection. |
| V-06 | Revocation stream has a gap, or the authority provider is unavailable | Protected read fails closed; no stale cache; policy-domain isolation preserved. |
| V-07 | ForgetFence `Active` | `FenceBlocked`; no `list_changes` query and no page or cursor. |
| V-08 | ForgetFence `Completed`, `Unknown`, or unavailable | Rejected; only `Inactive` is accepted. |
| V-09 | Commit cursor is zero or behind the observed fence | Rejected; no data or cursor. |
| V-10 | Restore state `RESTORE_FENCED` | Internal `RESTORE_FENCED`; no `commit_log` statement or row access; no checkpoint or cursor. |
| V-11 | Restore state absent, corrupt, `UNKNOWN`, or unreadable | Fail closed as `RESTORE_GATE_UNAVAILABLE`. |
| V-12 | `limit = 0` with a stale epoch, active fence, or `RESTORE_FENCED` | Gate still runs; a caller-supplied cursor is not echoed on denial. |
| V-13 | Restore fence activates concurrently between F verification and D admission | D detects or serializes the transition; no stale read crosses the fence. |
| V-14 | Restore fence activates during `list_changes` | Activation and read serialize; the read is wholly before the fence or wholly denied, never partially visible. |
| V-15 | Row decode, scope, or schema error after some rows were buffered | Entire page discarded; `next_cursor` absent. |
| V-16 | PermissionEpoch, ForgetFence, and `RESTORE_FENCED` fail simultaneously | Deterministic epoch-first classification; generic public response; no data, cursor, or metadata. |
| V-17 | Two tenants issue concurrent Read, Forget, and Replay | No cross-tenant evidence, epoch, fence, or cursor mixing. |
| V-18 | Replay invokes every production enumeration entry point | No replay path bypasses the F or D gates. |
| V-19 | Authenticated restore is interrupted before the activation witness commits | State remains `RESTORE_FENCED` after restart. |
| V-20 | Restore anchor or live high-water regresses | Activation rejected; the read remains fenced. |
| V-21 | Audit event emitted for each negative path | Required internal fields present; no credentials, content, or raw resource identifiers; public response non-disclosing. |
| V-22 | Error mapping across transport, JSON-RPC, tool, runtime, and storage boundaries | Error layers remain distinct; no denial becomes Invalid Params or existence-revealing NotFound. |
| V-23 | Evidence epochs are mutually equal but below the durable high-water, with ForgetFence `Active` or `RESTORE_FENCED` | Durable epoch-first check rejects as expired before evidence issuance, F fence evaluation, or D restore admission; no fence, restore, or data result is observable. |
| V-24 | Mutually equal evidence epochs stale against the durable high-water, with `Unknown` fence or unavailable fence authority | Reject on the durable epoch phase first; fence classification must not outrank the epoch result. |
| V-25 | `read_verified` with a stale or mismatched permission epoch, including equal-but-stale evidence epochs | Reject before any content read; no `read_memory`, `read_revision`, or `read_content_trust` call and no response metadata. |
| V-26 | `read_verified` with ForgetFence `Active`, `Unknown`, `Completed`, or unavailable | Fail closed through verified authority; no content, trust, provenance, or partial response. |
| V-27 | `read_verified` with `RESTORE_FENCED`, missing, corrupt, or `UNKNOWN` restore state, or an invalid activation witness | Same-transaction restore gate rejects before the first content read; zero content, trust, provenance, or metadata leakage. |
| V-28 | Restore fence activates concurrently between F verification and, or during, `read_verified` content reads | The transaction boundary orders the read wholly before activation or rejects it; on rejection no content, trust, taint, provenance, candidate ID, or partial response escapes. |
| V-29 | Delay or disable acquisition of the I-owned PermissionEpoch read-admission lease beyond 250 ms, or make I's authoritative high-water unprovable | Acquisition terminates within 250 ms; no ForgetFence lease, F verification, or storage operation occurs; no buffered state or protected metadata becomes observable. |
| V-30 | Hold shared readers active while a coordinated exclusive revocation or activation requests admission, and prevent exclusive acquisition from completing within 2 seconds | Exclusive acquisition terminates within 2 seconds and is rejected; no new generation becomes authoritative and no activation is reported successful; existing readers publish validly or abort and discard; no partial activation or protected metadata is exposed. |
| V-31 | Independently fail renewal of a shared lease from each of the three authorities, or expire any one shared lease before publication | The read aborts in every scenario; every buffered row and constructed response is discarded; atomic publication-and-release does not commit; nothing is published or observable. |
| V-32 | Fail shared lease release or atomic publication-and-release, including invalid ownership or a missing or failed release acknowledgment | Publication is rejected and no success recorded; all buffered data and metadata are discarded; release failure is never treated as successful publication. |
| V-33 | Exceed the 2-second end-to-end deadline, including storage work, renewal, response construction, and publication | The operation terminates within 2 seconds and aborts publication; no timeout or cancellation path bypasses an admission gate. |
| V-34 | Emit audit records for lease lifecycle transitions and negative paths, then attempt unauthorized modification, deletion, truncation, and reordering | Append-only or equivalent tamper-evident verification detects every attempted mutation; required events stay verifiable and ordered; no credentials, tokens, cookies, raw evidence, content, or unredacted identifiers; audit failure leaks nothing. |
| V-35 | Delay or disable the BMCP consumer's shared read-admission lease from I's authoritative PermissionEpoch interface beyond 250 ms, or make the ForgetFence generation unprovable, while a protected read acquires shared leases in the required order and I/F/D-owned exclusive transitions proceed under their respective SSOTs | BMCP acquisition terminates within 250 ms; failure rejects before F verification or storage access with zero protected output; concurrent execution preserves the BMCP read-side order I → `ForgetFenceAdmissionGate` → `RestoreAdmissionGate` without reverse acquisition, nested re-entry, cross-order acquisition, circular wait, or deadlock, and every read lease is released or aborted on every exit path. |
| V-36 | Pause a protected reader between the durable high-water read and its shared-lease acquisition, commit a revocation in that window, then resume the reader | The reader MUST reject with `EPOCH_EXPIRED` or `PERMISSION_EPOCH_MISMATCH`; it MUST NOT obtain a valid shared lease or publish any protected output. |
| V-37 | Hold shared leases from all three authorities, then fail the release of exactly one while the others succeed; separately fail the combined publication-and-release after a partial release | Publication MUST be rejected as a whole with no success recorded, all buffered data and metadata discarded, and no partial release observable as successful publication. |
| V-38 | Inject each crash window separately: before the commit record is durable, after it is durable but before one participant applies it, during recovery of a partially applied set, and during final response publication after a duplicate commit request | Abort resolves every pre-record crash; post-record crashes converge to the recorded commit; replay and duplicate requests are idempotent and produce exactly one externally visible publication or none. |
| V-39 | Drive the revocation synchronization executor with a bad signature, a sequence gap, a partition mismatch, deadline exhaustion, and five consecutive failures on one partition | Each case fails closed as `PERMISSION_EPOCH_UNAVAILABLE` before evidence issuance, only the affected partition's breaker opens, other partitions stay serviceable, and no cache fallback or cross-partition substitution occurs. |
| V-40 | Coordinator is `READY` with zero participant release receipts | MUST project to `RESTORE_FENCED` and deny with zero protected output. |
| V-41 | Coordinator is `READY` with fewer than five participant release receipts | MUST project to `RESTORE_FENCED` and deny with zero protected output. |
| V-42 | All five participant release receipts are recorded, but the global `DENY → OPEN` admission-barrier CAS is not committed | MUST remain `RESTORE_FENCED` and deny with zero protected output. |
| V-43 | A stale cached `OPEN` / `READ_ACTIVE` observation remains after a failed or incomplete activation transition | Authoritative recheck MUST fail closed as `RESTORE_FENCED` or `UNKNOWN`, with zero protected output. |

## 10. Acceptance criteria and change boundary

This contract is complete only while all of the following remain true:

1. Every production BMCP change-list read follows H → F → D, and no production composition or adapter calls `SqliteMemoryStorage::list_changes` without successful runtime verification.
2. `AuthenticatedTransportIdentity` carries a required `PermissionEpoch` and the original typed `AuthorizationEvidence`, bound immutably to the same request.
3. F verifies `AuthorizationEvidence`, `ForgetFenceEvidence`, and `CommitEvidence` through `VerifiedReadAuthority::verify` before storage admission.
4. D enforces the `10-storage-consistency` `RestoreGatePhase` read-only projection and `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration)` two-step atomic serialization inside the `list_changes` transaction or admission boundary, rechecks current high-water dimensions, and emits no partial page or cursor on failure.
5. The three negative conditions and their stacked states follow the deterministic priority in section 6 and disclose no resource, cursor, or metadata side channel.
6. I (`09-security-governance/principal-actor-and-authorization-contract.md` and `09-security-governance/scope-and-revocation-policy.md`) remains the sole normative owner of `PermissionEpoch` issuance, revocation policy, and policy-domain/issuer authorization semantics. This contract consumes I's authoritative durable high-water and revocation interface and defines only BMCP consumer-side read-path synchronization bounds, circuit-breaker defaults, and fail-closed read-admission requirements; Issues #3101 and #3114 remain tracking and compatibility references only.
7. The implementation debt in section 8 is separately authorized, implemented, and verified by the tests in section 9 before any implementation status can be upgraded.
8. This pure-architecture PR changes the three bilingual contract documents and the `AID-2027-106` WorkItem evidence files, and no source, CI, workflow, issue, or pre-existing contract file.
9. A durable high-water and continuity check keyed by the authenticated policy-domain and issuer partition is the first end-to-end admission phase and MUST complete before `ForgetFenceEvidence::issue` or any ForgetFence evaluation; the process-local `PermissionEpochRegistry` is not authoritative.
10. `read_verified` content access follows H → F → D using the actual `MemoryReadVersion` or `MemoryReadAggregate` operation mapped to `FenceOperation::Read`, and the `RestoreGatePhase` / `RESTORE_FENCED` read-admission check MUST precede `read_memory`, `read_revision`, and `read_content_trust` within one transaction snapshot with zero leakage on any failure.
11. This contract governs canonical-memory BMCP reads (`list_changes` / `read_verified`) only. G-controlled Context delivery (`ContextVersion`, delivery intent, delivery-state projection, and `Applied` decisions) remains exclusively governed by G (`06-memory-context` / `07-agent-integration`) and MUST NOT be replaced by F or this BMCP read path.
