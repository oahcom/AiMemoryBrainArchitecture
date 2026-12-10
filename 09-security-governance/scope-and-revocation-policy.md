---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "eaf9aeaa6e3c7f02f2f55369cf3a1ee69f0408a4310c42325b01280038f2b7a5"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Source branch session-i-security-governance-2026-11-16 @ 8abddf814467b271344a9814613a6b7ca6a446c6; original blob 71df6aaf21bb1767cd9fe5c947581b871325e023"
        - "AID-2026-109 — bounded restoration provenance; no Owner approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "Original source body bytes are preserved after this metadata block. Restoration does not grant normative approval, cross-owner acceptance or implementation conformance."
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
    canonical_status: Canonical
    canonical_scope: "I policy semantics for Scope authorization, revocation, cache freshness and reauthorization"
    canonical_scope_id: "security-governance/scope-revocation"
    canonical_scope_keywords:
      - scope
      - revocation
      - cache
      - reauthorization
      - permission-epoch
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/09-security-governance/scope-and-revocation-policy.md"
    zh-CN: "docs/zh-CN/09-security-governance/scope-and-revocation-policy.md"
---
# Scope and Revocation Policy

- Owner: Session I
- Status: **DECIDED (Phase 1):** Revocation semantics, monotonic `PermissionEpoch` advancement and propagation, boundary-specific reauthorization matrix, and prohibition of silent reinstatement. External recipient proof and end-to-end enforcement evidence remain **OPEN**; these evidence gaps do not change or downgrade the DECIDED Phase 1 semantics.
- Related: INT-P0-02, INT-P1-03, INT-X-03, INT-X-04.

## 1. Scope is a domain boundary, not a grant

B defines ScopeRef as a typed domain reference. I defines how Scope participates in authorization. Four independent dimensions must be evaluated:

1. authenticated Principal / ActorRef;
2. resource ownership Scope;
3. resource applicability Scope;
4. action-specific Permission and obligations.

A match in any one dimension does not substitute for the others. No broadening by display name, Agent family, project label, environment name or inferred parent-child relationship is permitted.

## 2. Scope resolution

A ScopeRef resolves to an authoritative, versioned registry entry with:
- opaque scope ID and registered kind;
- owner/tenant boundary;
- optional parent reference and explicit relationship type;
- status (active, suspended, retired);
- issuer/source of binding;
- effective interval and registry version;
- classification and applicable policy profile.

The security binding tuple is tenant/user/project/Agent/Agent-instance/task/session/environment. Each operation class declares its required subset. The tuple is carried as authenticated, resolved context, not trusted from request text.

### 2.1 Ownership and applicability

Ownership Scope is singular for ordinary protected assets unless B explicitly defines a composite owner. Applicability Scope may be zero or more typed contexts. Applicability narrows semantic use; it does not make content readable. A share grant can authorize a recipient to access a resource without changing its owner.

Cross-scope relation traversal requires independent authorization of:
- the edge/relation;
- each endpoint object;
- every expanded evidence/provenance reference;
- any derived aggregate or summary returned.

Phase 1 MUST prevent existence leakage through graph counts, ranking effects, error codes, or canonical response-body structure. F must filter before candidate emission; post-filtering is insufficient. Constant-time execution and timing-side-channel resistance are deferred to Phase 2+ and are not Phase 1 requirements.

### 2.2 Scope DAG Ancestor Deny Ceiling (Phase 1)

Consistent with the structural DAG boundary and no-implicit-inheritance rule in `02-domain-model/scope-and-permission-model.md` (§17.1–§17.2), structural parent-child edges never implicitly cascade an ancestor `Allow` downward; ungranted operations fail closed with `SCOPE_DENIED`.

**Explicit Ancestor Deny Ceiling:** Any explicit `Deny` on any ancestor Scope along any valid ancestor path in the Scope DAG — including multi-parent DAG diamonds — unconditionally takes precedence over any explicit `Allow` on a descendant or sibling Scope and MUST reject the operation fail-closed with `SCOPE_DENIED`.

| Case ID | Scenario | Ancestor / DAG Input | Expected Outcome | Required Error Code |
|---|---|---|---|---|
| `DAG-TT-07` | Ancestor `Deny` ceiling over descendant explicit `Allow` (single-path and multi-parent DAG) | `Environment(Deny) -> Project(Allow) -> Task(Allow)` (and multi-parent DAGs where any valid ancestor path carries an explicit `Deny` while another ancestor or descendant carries an explicit `Allow`) | `REJECTED` | `SCOPE_DENIED` |

## 3. Reauthorization matrix

| Stage | Reauthorization required | Revocation effect |
|---|---|---|
| Ingress | Producer, `event.ingest`, source scope, retention class | Reject new ingress; queued work rechecked |
| Compile start / each dereference | Actor, source/content, purpose, current scope | Cancel or quarantine work; no new derivation |
| Derivative creation/publication | Current permission + Forget fence at commit/publication | Reject stale job output; register dependencies before visibility |
| Canonical commit / lifecycle | Actor, action, owner scope, expected version, current epoch/fence | Commit rejected if stale at linearization point |
| Retrieval candidate generation | Scope + action before candidate/count/fusion | Candidate never emitted to caller |
| Retrieval finalization | Recheck every candidate and evidence reference | Drop or fail-closed if revocation raced |
| Cache read/write | Principal, scopes, environment, permission epoch, Forget epoch and version | Cache invalidated/bypassed; no stale protected hit |
| Evidence/Provenance dereference | Independent resource-level authorization | Deny even if parent Memory is visible |
| Context plan/edit/reconcile | Entry's exact MemoryVersion, scope, permission, lifecycle, Forget | Tombstone/block invalid entries |
| Context snapshot/delta delivery | Recipient, session/environment, target version, current epochs | Cancel/quarantine pending delivery |
| Adapter apply / reconnect | Fresh policy/fence, capability epoch and snapshot version | Must clear/quarantine stale managed region before use |
| Final inference request | Reauthorize exact managed region immediately before submission | Block request or omit/quarantine Memory region; never silently submit stale content |
| Export / backup / restore | Destination and retention/Forget policy | Deny copy or restore under suppression fence |

## 4. Revocation semantics

Revocation is an authoritative policy event with a monotonically increasing PermissionEpoch. It can revoke:
- Principal credentials and ProducerIdentity;
- delegation grants and descendants;
- resource/action grants;
- external recipient permissions;
- Adapter capability registration;
- session/task/environment bindings.

Revocation has two effects:

- **Admission stop:** new operations under the revoked authority are denied.
- **In-flight invalidation:** work not yet past its defined commit/disclosure linearization point must revalidate and abort if the new epoch denies it.

No system can retract bytes already disclosed to a recipient. For already-disclosed copies, I starts the applicable external recipient/Forget workflow and records what can and cannot be confirmed.

### 4.1 Epoch propagation

Each policy domain publishes an ordered epoch/invalidation stream. Consumers store the highest contiguous applied epoch. A gap, missing event, unknown epoch, offline state or failed subscriber is not equivalent to current state. The consumer must:
1. stop protected reads/writes/delivery requiring the affected `(policy_domain, issuer)` pair (multi-domain operations MUST stop if any required domain is uncertain; operations confined to independently healthy domains MAY continue);
2. synchronously obtain authoritative current policy/epoch and affected fence state;
3. invalidate local decision/cache/lease state bound to the affected `(policy_domain, issuer)` pair;
4. resume only after successful reconciliation.

**Bounded resynchronization.** Any transition into an uncertain epoch state (including a stream gap, missing event, unknown epoch, offline state, disconnection, or failed subscriber) starts one monotonic resynchronization deadline of **5 seconds** for the affected `(policy_domain, issuer)` pair. The consumer MAY make at most **3** authoritative resynchronization attempts within that single deadline, with exponential backoff capped at **1 second**; subsequent uncertain-state transitions, reconnects, and retries MUST NOT reset or extend the deadline. Each successful response MUST authenticate the same issuer and policy domain and prove a complete, contiguous event view through the returned authoritative high-water mark, including current policy and affected fence state. A response that is stale, incomplete, mismatched or unavailable does not restore freshness. No protected operation requiring that domain may execute while its resynchronization is pending. The deadline is a hard upper bound, not a target for unbounded retries.

**Domain-isolated degradation and recovery.** Resynchronization state, retry budget, degradation and recovery MUST be keyed independently by `(policy_domain, issuer)`. Expiry of one domain's deadline MUST NOT open a global circuit breaker, invalidate healthy domains, or block operations whose required policy domains remain fresh. An operation that requires multiple domains MUST be rejected if any one of its required domains is degraded; unrelated operations confined to healthy domains MAY continue. A degraded domain returns to healthy only after its own authoritative response confirms a fresh epoch and a complete contiguous event view through the authoritative high-water mark, with the affected fence state reconciled. Recovery MUST NOT be inferred from another domain's epoch, reconnect signal, cache TTL or global health flag.

A stale cache entry cannot be used just because its TTL has not expired. TTL is a maximum lifetime, not revocation proof.
### 4.2 Leases

A decision lease is bound to principal, actor, action, resource class/ID, ownership/applicability scopes, audience, purpose, policy version, PermissionEpoch and expiry. Leases are short-lived and non-transferable. High-risk operations require online check at commit/disclosure. Offline mode may serve only explicitly classified non-sensitive data under an approved bounded-staleness policy; it cannot claim current authorization for protected Memory or confirm Forget completion.

### 4.3 Reinstatement after revocation

**DECIDED (Phase 1):**

1. Silent reinstatement is prohibited. Once revocation takes effect, permissions or data availability MUST NOT be restored by rewriting the status of an existing object, reusing an old identifier, changing `revoked` or `closed` back to `active`, clearing revocation timestamps, or replaying an old decision, lease, or cache entry.

2. Reinstatement has only one valid form: append a new Revision, Claim, or grant carrying new provenance and a new epoch. The new provenance MUST identify a new actor, timestamp, reason, approval evidence, and policy version. The old object MUST remain immutable as a historical fact; its status semantics may only point to its successor.

3. History MUST be strictly append-only. Historical records MUST NOT be rewritten. Every successor created through reinstatement MUST be distinguishable from its revoked predecessor, and the audit record MUST allow both the historical revocation and the newly appended successor to be observed simultaneously.

4. A new authorization grant after revocation is not reinstatement of the old authorization. The new grant MUST be an independent object with its own identifier, independent epoch, and independent validity period.

5. If the validity of the reinstatement provenance cannot be established, the operation MUST result in DENY.

## 5. Boundary-specific rules

### E — Ingress and compile
Payload `producer_id`, `actor_ref`, tenant, project and environment fields are claims only. E compares them with authenticated transport context. Source dereference, extraction, entity matching, consolidation, replay, DLQ and retry all reauthorize. A durable Accepted receipt is not a standing permission.

### D — Canonical store and lifecycle
D checks the current policy decision and Forget fence in the transaction's final commit path. A check performed before a long-running validation phase is insufficient. If policy or fence advances between check and commit, the commit aborts or restarts against current state.

### F — Retrieval and caches
F must scope-filter before lexical, ANN, structured, temporal, graph, evidence or provenance candidates can influence output. Canonical status and Forget fences override stale projections. Cache namespaces include principal, scope, environment, permission epoch, canonical version/watermark and Forget fence. Query-result counts and ranking features are also disclosure.

### G/H/C — Context, delivery and inference
G reauthorizes at Context mutation and reconciliation; H revalidates before Adapter application; C defines the protected final-request boundary. A stale/offline Adapter remains Pending/Unknown and must not reapply an old snapshot. Full Applied is not asserted unless H can observe the exact final request and current epochs. Applied does not prove model attention or behavioral compliance.

## 6. Failure and degraded mode

Fail closed for:
- identity/issuer/credential ambiguity;
- missing required Scope binding;
- policy service unavailable for protected access;
- unknown/stale PermissionEpoch or unresolved stream gap;
- PermissionEpoch resynchronization deadline expired, authority unavailable, or authoritative state remained stale/incomplete;
- missing or stale ForgetFence;
- unverified delegation or external recipient;
- Evidence/Provenance target not independently authorized;
- Adapter offline when protected Memory would be applied;
- backup restore unable to consult Forget ledger.

A degraded mode must name the data class, permitted action, maximum staleness, expiry, owner and approval. “Best effort” is not a policy.

### 6.1 Audit-Sink I/O Failure Handling Contract & Negative Fail-Closed Vectors

Runtime audit-sink I/O failure handling for scoped authorization decisions is governed by a static, fail-closed rule with zero policy-language dependency:

1. **`VALIDATED` Path Audit Rule:** Before entering `VALIDATED` or allowing any downstream protected operation, scope-filtered execution, or side effect to begin, the authorization boundary MUST durably complete the pre-execution authorization decision audit write. If that audit write fails, the request MUST transition to `REJECTED` and fail closed with `AUDIT_UNAVAILABLE` (zero silent allow, zero downstream execution).
2. **`REJECTED` Path Audit Rule:** Deterministic rejection (`SCOPE_DENIED`, `SCOPE_INVALID`, or `SCOPE_CYCLE_DETECTED`) occurs strictly BEFORE audit write. If the subsequent audit write fails, the boundary MUST preserve and return the original rejection error code (never masked by an audit error) and MUST increment the mandatory `scope_audit_write_failure_total` alert/metric (never silently swallowed).

After an authorized (`VALIDATED`) protected operation executes, the authorization boundary MUST durably write a separate post-execution outcome audit record that records the operation outcome. If this post-execution audit write fails after the protected operation has executed, the runtime MUST NOT retroactively convert the completed outcome into `AUDIT_UNAVAILABLE` or trigger a duplicate retry of the protected operation; it MUST preserve the operation outcome, MUST increment `scope_audit_write_failure_total`, and MUST durably enqueue the pending outcome audit record for subsequent reconciliation.

| Vector ID | Fault / Negative Input | Expected Boundary Outcome | Required Error Code & Observable Effect |
|---|---|---|---|
| `SP-NEG-04` | Request passes scope and permission checks (`VALIDATED` path) but mandatory audit sink returns I/O error | `REJECTED` | `AUDIT_UNAVAILABLE`; fail-closed, zero silent allow, zero downstream execution. |
| `SP-NEG-05` | Request fails with `SCOPE_DENIED` (`REJECTED` path) and subsequent audit sink returns I/O error | `REJECTED` | Preserves original `SCOPE_DENIED` code (not masked) AND increments mandatory `scope_audit_write_failure_total` alert/metric. |

### 6.2 PermissionEpoch resynchronization failure and domain isolation

If the §4.1 resynchronization deadline expires, the authority is unavailable, or the returned epoch/event view remains stale, incomplete, non-contiguous or issuer/domain-mismatched, the consumer MUST reject every protected operation requiring that policy domain before execution with the deterministic error code `PERMISSION_EPOCH_RESYNC_FAILED`. The rejection MUST NOT be converted to ALLOW, treated as a cache miss, deferred into an unbounded wait, or retried after the deadline. The rejection remains scoped to the affected `(policy_domain, issuer)`; independent healthy domains MUST remain usable as specified in §4.1.

The boundary MUST emit an observable structured resynchronization-failure event/metric `permission_epoch_resync_failure_total`, recording the affected policy domain and issuer, failure cause (`timeout`, `authority_unavailable`, `stale_or_incomplete`, or `issuer_domain_mismatch`), elapsed time and observed/authoritative high-water marks when available. The event MUST NOT include protected payload content. The denial decision MUST follow §6.1's pre-execution audit ordering and error-preservation rules: an audit-sink failure MUST NOT mask `PERMISSION_EPOCH_RESYNC_FAILED`; the applicable audit-write failure metric MUST still be incremented. No protected side effect may begin before the required pre-execution audit write succeeds.

Recovery is permitted only for the failed domain after its own authoritative fresh epoch, issuer/domain binding, contiguous high-water mark and affected fence state have been verified and local decisions, caches and leases bound to the prior epoch have been invalidated. Recovery in one domain MUST NOT clear or satisfy another domain's degraded state.

| Vector ID | Fault / Negative Input | Expected Boundary Outcome | Required Error Code & Observable Effect |
|---|---|---|---|
| `SP-NEG-06` | A required policy-domain stream disconnects and three resynchronization attempts fail to establish a contiguous authoritative view before the 5-second deadline | `REJECTED` before protected execution | `PERMISSION_EPOCH_RESYNC_FAILED`; no protected side effect; emit `permission_epoch_resync_failure_total` with `timeout` cause; no unbounded wait or fail-open. |
| `SP-NEG-07` | Domain A's resynchronization deadline expires while independent Domain B retains a fresh authoritative contiguous view | Reject only operations requiring Domain A; Domain B operations continue | `PERMISSION_EPOCH_RESYNC_FAILED` for Domain A; no global circuit-breaker transition or false-positive degradation of Domain B. |
| `SP-NEG-08` | Domain A reconnects but its view is stale/incomplete, or Domain B is fresh while A remains stale; later A's own authoritative view becomes fresh and contiguous | Keep A rejected until A is verified; then recover A only | No recovery from reconnect or B's epoch; clear A's degradation only after A's authoritative epoch/high-water mark and fence are verified and A-bound cache/lease state is invalidated. |

## 7. Adversarial cases

- Forged tenant/user/Agent/environment field in payload.
- Principal A reuses Principal B's idempotency key or cached response.
- Revocation races with commit, evidence dereference, cache hit or final inference submission.
- Parent Memory readable but attached Evidence restricted.
- Graph edge visible but endpoint outside caller's Scope.
- Stale adapter reconnects with older ContextVersion and permission epoch.
- ANN global top-k leaks cross-scope candidate counts before filtering.
- Permission event stream has a missing epoch or consumer is partitioned.

## 8. Open dependencies

- B must approve typed ScopeRef/ActorRef and explicit scope hierarchy semantics.
- H must bind authenticated transport principal, audience, producer and capability epoch; no I wire fields are prescribed here.
- C must expose the final inference boundary and distinguish managed-region inclusion from model behavior.
- D/E/F/G must map local reauthorization to their transaction, worker, query, cache and delivery linearization points.
- A must register common typed epochs/cursors without conflating PermissionEpoch, ForgetFence, canonical commit sequence, index watermark, ContextVersion or Adapter capability epoch.

---

## Phase 3 targeted remediation — permission epoch, revocation and boundary obligations

**Status: DECIDED — Phase 1 scope、revocation、Epoch 与 authorization semantics.**

ActorRef / ScopeRef 强类型及 Epoch 单调性校验以 `crates/memory-domain`、`crates/memory-authorization` 已合入实现为权威基准。授权判定必须使用当前有效 Epoch；撤销状态及重新授权规则不得被本地缓存、过期授权或旧 Epoch 绕过。

端到端 enforcement conformance 为 **TO_VALIDATE**，不因语义冻结而宣称实现验证通过。外部身份联邦、自动密钥轮换编排、跨域信任及高扇出传播细节为 **CANDIDATE (Phase-2)**，不阻塞 Phase 1。

### 7. PermissionEpoch contract

PermissionEpoch is an opaque typed generation issued by I's policy authority for a named policy domain. Its domain identifier, issuer, generation, policy version, effective time and revocation-stream position are part of its verification context. The generation is monotonic only within that exact domain and issuer. No cross-domain arithmetic or ordering is valid.

A policy-domain change affecting a Principal, delegation, grant, ProducerIdentity, AdapterIdentity, scope membership or protected resource increments the affected epoch(s) according to the authority's published fan-out map. A consumer may rely on an epoch only when it has a contiguous, authenticated view through the required point or has synchronously revalidated with the authority. Unknown partition mapping, gap, issuer mismatch, stale cache or offline revocation state fails closed.

PermissionEpoch expiry is not a permission grant. A decision expires at the earliest of decision expiry, credential expiry, delegation expiry, session expiry, policy validity end or resource/Scope binding expiry. At expiry the consumer must reauthorize; it cannot extend the prior ALLOW locally.

### 8. Forget concurrency

Permission revocation and Forget are distinct concurrent workflows:
- revocation denies future actions under the revoked authority and invalidates in-flight operations not past their declared commit/disclosure point;
- Forget suppression remains governed by D's ForgetFence and I's global completion policy;
- revoking the requester does not roll back a committed fence or convert pending targets to complete;
- if the requester loses authority before the Forget authorization/fence commit, the operation must stop or be reauthorized by a currently authorized Principal;
- cleanup after requester revocation may continue only under a registered service Principal with a scoped, auditable delegation/policy grant;
- evidence binds both the applicable PermissionEpoch and D ForgetFence reference separately.

### 9. Boundary reauthorization requirements

| Boundary | Required identity/policy evidence | Fail-closed behavior |
|---|---|---|
| Ingress / producer registration | authenticated Principal, Issuer, ProducerIdentity, ActorRef claim match, ScopeRef and current PermissionEpoch | reject acceptance/registration |
| Compiler execution / replay | producer + actor binding, source ScopeRef, purpose, delegation, current PermissionEpoch and D fence | cancel/quarantine work; no dereference/publication |
| Canonical commit | actor/principal, action/resource, ownership ScopeRef, current permission decision and D fence at commit | abort/retry against current policy |
| Runtime candidate/finalization | caller identity, requested ScopeRef, current epoch and target authorization | filter before emission; fail closed if final recheck unavailable |
| Cache / Working Set | principal, scope, environment, PermissionEpoch, ForgetFence and version namespace | bypass/invalidate; never serve stale protected hit |
| Context reconciliation/delivery | recipient Principal/AdapterIdentity, Context target, ScopeRef, PermissionEpoch and D fence | pending/unknown; no stale apply |
| Adapter reconnect/final inference | authenticated AdapterIdentity, capability epoch, current PermissionEpoch, D fence and G target | quarantine managed region until reconciled |
| External recipient/export | authenticated recipient identity, audience, purpose, ScopeRef, current epoch and retention policy | stop new export; revoke credentials and issue withdrawal |
| Backup/restore | storage workload Principal, restore target scope, current permission and persistent Forget ledger | restore to quarantine; no serving before reconciliation |

### 10. Revocation state and recovery

**Status: DECIDED.** Revocation states are `Active | RevocationPending | Revoked | Expired | Unknown`. Only Active with a current, verified, monotonically valid Epoch may authorize. RevocationPending/Unknown blocks protected actions. Recovery requires authenticated resynchronization, current policy decision, invalidation of old decision/cache/lease state and audit record. A late invalidation cannot be ignored because a local cache is still within TTL.

ActorRef / ScopeRef 强类型及 Epoch 单调性校验以 `crates/memory-domain`、`crates/memory-authorization` 已合入实现为权威基准。

**Reinstatement（撤销后恢复）— DECIDED:** Phase 1 禁止静默恢复；恢复必须以新 provenance 追加新 Revision / Claim（append-only），不得复活、重新激活或覆盖旧 Revision / Claim。恢复不得沿用旧实体的 provenance 作为新授权依据。

### 11. Revocation handle and linearization

A revocation handle MUST bind exactly one target type and target identifier, issuer, policy domain, PermissionEpoch and authoritative revocation event sequence number. The target pair MUST resolve to the revoked Principal, ProducerIdentity, delegation, grant, resource/action permission, external recipient permission, Adapter capability registration or session/task/environment binding; the issuer MUST identify the authoritative event issuer, the domain and epoch the affected authorization generation, and the sequence number that event in that issuer's ordered domain stream.

Revocation becomes effective at the instant the authoritative event stream durably appends the event advancing the affected PermissionEpoch. This append is its effective linearization point; event creation, notification, subscriber receipt and TTL expiry are not. A consumer MUST treat the handle as applied only when its high-water mark for that exact policy domain+issuer is at least the handle epoch AND every event through that mark, including the identified sequence, is authenticated, complete and continuously applied without a gap. A numerically larger epoch from another issuer or domain MUST NOT satisfy this condition.

Every in-flight protected operation MUST carry authorization context identifying its own commit/disclosure linearization point and MUST recheck current policy decision, affected PermissionEpoch, revocation state and required ForgetFence immediately before that point. If it has not crossed that point and the new epoch denies it, it MUST abort without commit or disclosure. If it has crossed that point, the system MUST NOT claim retroactive withdrawal of committed mutations or disclosed bytes; it MUST stop subsequent work and disclosure, prevent further use of the revoked authority and record the race, handle, epoch and operation outcome.

### 12. Epoch high-water mark and mandatory recheck points

Each consumer MUST maintain a separate maximum continuously applied PermissionEpoch high-water mark keyed by exact policy domain+issuer. It represents the greatest epoch for which every preceding required event is authenticated, complete and applied in order, NOT the greatest epoch merely observed or received. The consumer MUST recheck its applicable high-water mark and continuity at all eight points: admission before accepting or starting protected work; canonical commit immediately before commit linearization; disclosure/final inference immediately before protected content, evidence, provenance or managed Memory crosses its disclosure/final-request point; cache read/write before reading cached ALLOW or protected results and before publishing/updating protected entries; lease reuse before any protected reuse; Adapter apply/reconnect before applying a managed region and before resuming after reconnect; export before each protected export/delivery disclosure; backup/restore before restored content enters serving state or becomes accessible.

A missing or incomplete event, sequence gap, issuer mismatch, unknown domain mapping or offline revocation state MUST put the affected domain+issuer high-water mark into `uncertain`. `uncertain` MUST block every protected operation regardless of cached decision, lease or credential age. While uncertain, consumers MUST stop protected reads, writes, commits, disclosure, export, delivery, cache reuse and Adapter application; obtain authoritative stream and policy state, authenticate and reconcile missing events, invalidate affected decisions/caches/leases and establish a continuous high-water mark before resuming. Timeout or an assumption that no revocation occurred MUST NOT clear uncertainty. Synchronous revalidation counts only when the authoritative issuer establishes the current decision and applicable epoch for the exact domain; inability to establish issuer identity or event completeness MUST fail closed. PermissionEpoch, ForgetFence and Adapter capability epoch MUST remain separate typed namespaces and MUST NOT be combined into a scalar, compared across namespaces or substituted for one another.

### 13. Delegation revocation and chain validation

Delegation MUST be deny-by-default and explicitly granted. A delegate MUST NOT exceed the intersection of the grantor's current authority, delegated actions, scopes, audience, purpose and time, and MUST NOT acquire ownership or data subject rights. Revoking a grantor's underlying authority MUST invalidate every directly or indirectly dependent delegation and descendant at the same affected PermissionEpoch. This cascade MUST occur through that epoch change, NOT through individually issued, received or applied descendant revocations; it is one epoch-wide invalidation. Further delegation MUST be denied unless `delegate` is explicitly granted. Delegation depth MUST have a finite configured maximum and cycles MUST be rejected.

Before every protected operation relying on delegation, the complete chain MUST establish all eight conditions for every entry: valid signature and authenticated issuer; correct audience; matching purpose; validity time covering the authorization point; current grantor authority and applicable PermissionEpoch; current revocation state of the entry and all ancestors; compliance with delegated actions and Scope restrictions; and compliance with maximum depth and absence of cycles. Unknown issuer, invalid signature, issuer mismatch, wrong audience, purpose mismatch, expired/not-yet-valid entry, revoked entry, unavailable chain, uncertain epoch or unverifiable ancestor MUST block the operation. A previous ALLOW MUST NOT establish chain validity. Every dependent descendant MUST be denied at the resulting epoch even if its individual expiry has not passed and no individual revocation event was received.

### 14. Decision cache and lease validity

**Phase 1 Stateless Authorization Gate (DECIDED):** Phase 1 MUST NOT enable cross-request authorization decision caching or decision leases, regardless of revocation binding; every protected request MUST be evaluated statelessly against the authoritative current policy, `PermissionEpoch`, and `ForgetFence` state. Implicit caching, silent fallback, or silent degradation to cached decisions is prohibited. Cross-request authorization decision caching and decision leases are deferred to Phase 2; when introduced in Phase 2, they MUST satisfy all twelve-dimension binding, invalidation, and epoch-continuity invariants below.

Every protected decision cache key MUST contain all twelve binding dimensions: authenticated Principal, authenticated ActorRef, action, resource identifier and class, ownership ScopeRef, applicability ScopeRef or complete applicable ScopeRef set, audience, purpose, environment, policy version, PermissionEpoch and ForgetFence version. Entries MUST NOT be shared across differing values; missing, ambiguous or unverified dimensions MUST prevent a protected hit.

A cached decision or lease MUST become invalid at the earliest of these eight events: decision expiry, credential expiry, delegation expiry, session expiry, policy validity end, ownership/applicability Scope binding invalidation, advancement of the applicable PermissionEpoch, or receipt of an applicable revocation event. The same rule MUST govern lease reuse; a lease MUST NOT extend its decision or survive invalidation of a bound dimension. PermissionEpoch advancement MUST invalidate decisions and leases bound to the prior affected epoch; receipt of an applicable revocation MUST immediately invalidate matching decisions, leases and protected cache entries without waiting for TTL or periodic refresh.

Cache reads MUST establish that the bound PermissionEpoch remains current and its high-water mark continuous; cache writes MUST establish the same before publication. Failure MUST cause bypass/invalidation and denial or synchronous reauthorization. TTL is only an upper lifetime bound, NOT proof of active authorization, absence of revocation or application of the current epoch. An unexpired TTL MUST NOT preserve a stale hit, compensate for uncertainty, extend an ALLOW or justify lease reuse.

### 15. Capability propagation and Break-glass boundary

Revocation MUST propagate through three independent paths: (1) Adapter capability registration revocation MUST advance H's applicable capability epoch and immediately quarantine the affected managed region; H MUST NOT apply/reapply snapshots under that capability, and reuse requires authenticated AdapterIdentity, current capability epoch, current PermissionEpoch, current ForgetFence and region reconciliation; an old capability epoch MUST NOT be accepted because a snapshot or lease remains available. (2) Authorization grant, revoke or policy change MUST advance the affected PermissionEpoch under its policy domain+issuer, invalidate decisions and leases bound to the prior epoch, and require reauthorization at each protected commit/disclosure point. (3) Cache entries MUST bind PermissionEpoch and ForgetFence version; an applicable revocation event or bound epoch advancement MUST immediately invalidate affected entries, and a protected hit MUST NOT continue because TTL remains. Capability epoch, PermissionEpoch and ForgetFence MUST remain independent; verification or advancement of one MUST NOT establish another's validity.

Break-glass is a separate, short-lived human/admin path and MUST NOT be treated as implicit superuser access or exemption from fail-closed requirements. Each authorization MUST satisfy all seven conditions: maximum duration of 15 minutes from recorded activation; a non-empty reason code; verifiable approval evidence; auditable activation, use, expiry and termination records; explicit restrictions on actions, resources, ownership/applicability scopes and audience; recording of the applicable PermissionEpoch at activation and checking its current validity at every protected operation; and automatic expiry at the maximum duration or any earlier bound credential, policy, session or scope expiry.

Break-glass MUST NOT authorize outside its explicit action/resource/Scope/audience bindings, bypass issuer verification, identity binding, epoch continuity, revocation checks, ForgetFence checks or any fail-closed condition. An unavailable policy authority, uncertain high-water mark or unverifiable revocation state MUST block protected Break-glass operations. Break-glass MUST NOT implicitly grant `delegate`, validate downstream delegation, or extend/reinstate revoked grantor authority; downstream delegation MUST independently satisfy Section 13. Break-glass MUST NOT be used for routine automation, scheduled jobs, background retries, ordinary Adapter operation or recurring service authorization. Automated operations MUST use independently verifiable Principal, scope and authorization; an expired Break-glass record MUST NOT be reused as standing permission. The detailed Break-Glass grant schema, dual-approver attestations, continuing approver qualification and validation sequence are governed separately under Issue #3247.


<a id="partial-scope-projection-and-anti-leakage"></a>
#### 15.1 Partial-scope projection and anti-leakage

This subsection is the sole normative authority for partial-scope reads and collection projection under Issue #3123. It incorporates Owner-selected #1128 Option B (convergence path 3) and records the #1191 Option C dependency boundary. The standalone addendum is superseded; historical traceability and negative vectors remain recorded under Issue #3123.

**Negative Fail-Closed Verification Vectors**

| Vector | Required Phase 1 result |
|---|---|
| Unauthorized vs. non-existent entity lookup | Return identical `NOT_FOUND_OR_DENIED` codes and identical canonical response-body structure. |
| Mixed-scope collection query | Zero unauthorized count, cursor, or ranking leakage. |
| Unverifiable projection context | Fail closed with `SCOPE_DENIED`; do not widen to Tenant or Global Scope. |
| Strict mode (`allow_partial_projection = false`) with vs. without hidden members | Decision depends strictly on Owner-I full-subtree Scope authorization, never on hidden-member presence; the same caller without full-subtree authorization receives identical `SCOPE_DENIED` whether hidden items exist or not. |

**Single-item anti-leakage.** When a caller queries a single target item (Memory, MemoryVersion, Claim, Entity, Relation, or provenance artifact) by identifier, the boundary MUST apply this decision table before disclosing any target metadata:

| Target state | Caller authorization | Required error code | Canonical response body shape |
|---|---|---|---|
| Target exists | Authorized for target and every disclosed field | `OK` | Authorized payload (canonical for full-scope access; explicitly non-canonical projection for partial-scope access) |
| Target exists | Unauthorized, scope-denied, revoked, or hidden | `NOT_FOUND_OR_DENIED` | Canonical error envelope with zero resource metadata and zero owner, scope, or existence hints |
| Target does not exist | Not applicable | `NOT_FOUND_OR_DENIED` | Byte-structurally identical canonical error envelope to the unauthorized case |
| Target state or projection context cannot be verified | Unverifiable or uncertain high-water mark | `SCOPE_DENIED` | Fail-closed denial; MUST NOT widen to tenant or global scope |

For Phase 1, unauthorized and non-existent single-item queries MUST return the same error code and identical canonical response-body structure. Constant-time execution and timing-side-channel resistance are explicitly out of scope.

**Mixed-permission collection projection.** For a collection, search, retrieval, change feed, or Context assembly spanning a parent Scope with authorized and unauthorized child Scopes or Claims, the boundary MUST apply the following rules before serialization:

| Query mode | Required handling before serialization | Metadata, counts, cursors and digests | Verdict |
|---|---|---|---|
| Default Phase 1 mode (scrubbed partial projection) | Compute the Owner-I-authorized visible ClaimRevision subset before constructing aggregate references, summaries, counts, or cursors. Silently exclude unauthorized child Scopes and hidden Claims. | Scrub `total_count`, `returned_count`, `has_more`, `next_cursor`, `truncated`, `entity_refs`, `relation_refs`, `source_refs`, `provenance_refs`, summaries, and `content_digest` so every field reflects only the authorized subset. Cursors MUST NOT encode offsets, sequence IDs, or gaps that reveal hidden items. | `OK`; mark the result explicitly non-canonical whenever any member was filtered. |
| Strict mode (`allow_partial_projection = false`) | Require Owner-I policy-layer proof of full-subtree authorization over the entire requested parent-Scope policy boundary, independent of stored hidden-member presence; if full-subtree authorization cannot be proven, fail closed unconditionally regardless of whether any unauthorized child Scope or hidden Claim currently exists. | Emit zero partial items and zero existence hints; return identical `SCOPE_DENIED` whether hidden members exist or not. | `SCOPE_DENIED` (when full-subtree authorization is absent) / `OK` (canonical full-scope result only when full-subtree authorization is proven) |
| Unverifiable context (missing/ambiguous `ScopeSet`, uncertain high-water mark, or unprovable Claim-to-target binding) | Abort before serialization. | Suppress the reference or abort the query; inability to prove authorization is denial. | `SCOPE_DENIED` |

**Strict-mode Owner-I full-subtree proof.** For `allow_partial_projection = false`, Owner I MUST determine full-subtree coverage solely from authoritative Owner-I Scope DAG topology and policy/revocation metadata; it MUST NOT read, probe, enumerate, or infer whether hidden resource members currently exist. The proof MUST cover the requested parent Scope boundary itself and every descendant Scope node reachable from it in the DAG. For a multi-parent DAG, every applicable parent path MUST resolve explicitly to `Allow`; an explicit `Deny`, missing `Allow`, revocation, or unresolved multi-parent ambiguity at any reachable node or path MUST unconditionally return `SCOPE_DENIED`. Each decision MUST atomically bind `scope_registry_revision`, `policy_revision`, and `PermissionEpoch` from one verifiable snapshot; any revision/epoch drift or unverifiable snapshot MUST fail closed with `SCOPE_DENIED`. The auditable Owner-I policy decision record MUST include the requested parent Scope boundary, the boolean `full_subtree_coverage_proven`, `scope_registry_revision`, `policy_revision`, and `permission_epoch`; it MUST NOT include hidden child-resource identifiers or existence counts.

**Non-canonical MemoryVersion projection and #1191 dependency.**

- **Option B (convergence path 3):** When a reader is authorized for only a proper subset of Claims in a `MemoryVersion`, return an explicitly non-canonical, Scope-specific projection with `is_canonical: false`, an independent `projection_id` bound to `(authorized_scope_set, permission_epoch, visible_claim_revision_refs)`, and a recomputed `projection_digest` calculated strictly over the filtered visible membership and its derived projections.
- **Canonical immutability:** The canonical `MemoryVersion` remains immutable. Its canonical `memory_version_id` (when it could act as a canonical-digest oracle) and full canonical `content_digest` MUST NOT be copied into the projection, used as its `projection_digest`, or disclosed to a partial-scope reader.
- **#1191 Option C dependency:** `claim_revision_refs` is authoritative membership; `entity_refs`, `relation_refs`, `source_refs`, and `provenance_refs` are deterministic derived projections. Derive aggregate references only from the Owner-I-authorized visible ClaimRevision subset; never copy them from canonical arrays. This records the dependency and does not claim #1191 implementation or closure.
- **Independent target authorization:** A visible ClaimRevision does not authorize its referenced targets. Every emitted Entity, Relation, Source, or Provenance reference MUST have both a verifiable binding to an Owner-I-authorized visible ClaimRevision and independent Owner I authorization for the target. If either check fails, suppress the reference without target identity or metadata leakage. If binding or target authorization is unverifiable (including uncertain high-water mark or unverifiable provenance), fail closed with `SCOPE_DENIED`.
- **Selector is not authorization:** A caller-supplied `ScopeSet` is only a projection selector. Intersect it with and validate it against an Owner I authorization result at the disclosure boundary. It MUST NEVER widen access.

**Phase 1 domain-model freeze boundary.** This contract MUST NOT introduce or imply any of the following:

| Phase 1 freeze non-goal | Required boundary |
|---|---|
| Policy DSL | No policy DSL or grammar is frozen; use fixed typed contracts and deterministic error codes. |
| Distributed multi-domain consensus | No distributed consensus is introduced; Phase 1 remains Local-first with single-node monotonic `PermissionEpoch` and local control high-water marks. |
| ID algorithm, wire format, or physical storage schema | `OpaqueId`, projection identifiers and nonce remain algorithm-agnostic logical contracts; no wire encoding or physical storage schema is frozen. |
| Physical Forget semantics | Logical `ForgetFence` remains under Owner D; physical erasure and witness requirements remain under existing Owner I contracts. |


<a id="credential-freshness-key-rollover-anti-replay"></a>
## 16. Credential freshness, key rollover and anti-replay

Every cryptographically authenticated protected request MUST be evaluated against a bounded evidence window and a single-use replay identity. The verification context MUST bind the issuer, authenticated Principal, credential ID, registered key ID/version, supported algorithm/version, audience, action/resource/Scope, signed time, not-before/expiry bounds and a nonce or unique request ID. Payload identity fields remain claims and cannot supply any of these bindings.

The canonical payload encoding, protected-header structure, signature envelope and exact signing-input byte construction are normative requirements defined by [the Principal/Actor authorization contract](principal-actor-and-authorization-contract.md#canonical-signed-payload-and-signature-envelope). This section consumes that contract and MUST NOT define an alternative serialization or signature format.

- **Freshness:** Owner I MUST define a finite maximum evidence age and permitted clock-skew bound for each credential class. A request passes only when its signed time is not beyond the allowed future skew, its credential is currently within not-before/expiry bounds, and its evidence age does not exceed the configured maximum. Missing bounds, stale/expired evidence, invalid timestamps or time beyond the future-skew bound MUST be denied. Trusted time or freshness-policy unavailability MUST fail closed. No universal numeric window is implied by this policy.
- **Key/algorithm version:** The verifier MUST accept only a registered key version and an explicitly supported algorithm version. Any overlap during rotation MUST have a registered start and end boundary. A retired key MAY be accepted only within that bounded overlap, only while not revoked, and only for credentials whose own validity window remains current. Unknown key versions, unsupported/deprecated algorithms, downgrade attempts and old-key credentials after the overlap end MUST be denied. Revocation takes precedence over overlap.
- **Revocation:** The verifier MUST establish current issuer/domain revocation state and its continuous PermissionEpoch/event high-water mark. A revoked credential/key, stale snapshot, missing event, sequence gap or unavailable revocation authority MUST deny the request regardless of credential signature validity, local TTL or prior ALLOW.
- **Anti-replay:** The nonce/request ID MUST be unique within its issuer/principal/audience/action binding and validity interval. First use MUST be atomically recorded before the protected action crosses its commit/disclosure point. Duplicate or expired values MUST be denied. Replay-state read/write failure or uncertain state MUST deny; it MUST NOT be treated as a cache miss or fresh request.
- **Service failure and recovery:** Verification timeout, service unavailability, malformed response or indeterminate result MUST deny protected operations across all boundaries. After recovery, a boundary MUST authenticate the verifier, reconcile authoritative trust and revocation state through a continuous high-water mark, invalidate stale decisions/leases/caches and reauthorize before resuming. It MUST NOT replay an earlier ALLOW or require manual deletion of stale state.

The contract freezes verification behavior and bounded old-key acceptance only. Automated key rotation, KMS scheduling/orchestration and transparent credential migration remain Phase 2 candidates.


<a id="mandatory-adversarial-rejection-cases-a10-2"></a>
### 17. Mandatory adversarial rejection cases (A10-2)

| Attack/request condition | Required verdict | Governing check |
|---|---|---|
| Signature is valid but the Principal has no grant for the requested action/resource/Scope | DENY | Identity-to-Authorization Binding |
| Credential or signing key is revoked | DENY | Current authoritative RevocationState / PermissionEpoch |
| Signed evidence is stale, expired or outside the permitted future clock skew | DENY | Evidence Freshness Window |
| A previously accepted nonce/request ID is replayed | DENY | Atomic Anti-Replay state |
| Signature uses an unsupported or deprecated algorithm | DENY | Registered Key/Algorithm Version policy |
| Credential uses a retired key after the registered overlap/grace boundary | DENY | Bounded legacy-key handling |

A revocation event that races an in-flight request MUST be checked again at the request's own commit/disclosure linearization point. If that point has not passed, the request aborts when the current epoch denies it; if it has passed, no retroactive rollback of disclosed bytes is claimed, but all subsequent protected work is stopped and the race is audited.
