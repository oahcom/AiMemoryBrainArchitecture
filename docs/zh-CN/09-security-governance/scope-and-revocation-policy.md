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
        value: "dde10ab6b1f0613fca9cd2c72bd41e54685f7d0c3c50cb4e257a364da38bbc29"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Canonical source blob 71df6aaf21bb1767cd9fe5c947581b871325e023 on session-i-security-governance-2026-11-16"
        - "AID-2026-109 bilingual source mirror; translation parity not implied"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "English body is preserved; Chinese mirror has a translated summary and retained source text. Full semantic translation parity is NOT_VERIFIED."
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
    canonical_status: Non-Canonical
    canonical_scope: "security-governance/scope-revocation bilingual mirror"
    canonical_scope_id: "security-governance/scope-revocation"
    canonical_scope_keywords:
      - security-governance
      - bilingual-mirror
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/scope-and-revocation-policy.md"
---
# Scope 与撤销政策

## 中文镜像状态

本文件定义 Scope 授权、撤销、缓存新鲜度与重新授权要求。当前权限检查不得由历史 receipt 或过期缓存替代。

**翻译状态：** 本镜像目前提供中文标题与摘要；为防止未经审定的政策译文被误认为权威，下方保留英文 canonical 正文逐字副本。完整中文逐段译文及语义一致性尚未完成独立审核。本文件为 Informative，不得单独作为中文规范性依据。

**本次语义收敛摘要：**

- 撤销句柄绑定目标类型、目标标识、issuer、policy domain、PermissionEpoch 和权威事件序号；权威事件流追加推进 epoch 的事件时撤销生效。
- 消费者只有在对应 domain+issuer 的高水位达到句柄 epoch，且包含句柄事件在内的全部事件已认证、完整、连续应用后，才能认定撤销已应用。
- 在途操作以自身 commit/disclosure 线性化点为界：越过前必须复查，若新 epoch 拒绝则中止；越过后不得声称能够撤回，必须停止后续工作并记录竞态。
- 每个 policy domain+issuer 独立维护连续应用 epoch 高水位。Admission（接受或启动受保护工作前）、canonical commit、disclosure/final inference、cache read/write、lease reuse（受保护复用前）、adapter apply/reconnect、export、backup/restore 均为强制复查点。§3 的 13 个阶段映射到 §9 的 9 个边界类，再由 §12 的 8 个强制复查点覆盖；详细逐项归属见英文规范正文 §9。
- 事件缺失、不完整、序列 gap、issuer 不匹配、domain 映射未知或离线撤销状态均使高水位进入 `uncertain`。不确定期间必须停止所有受保护操作，同步对账、失效旧决策/缓存/租约并恢复连续高水位后才能继续。
- 撤销 grantor 底层权限时，全部直接及间接依赖 delegation 和后代在同一 PermissionEpoch 一次性失效，不依赖逐条撤销。
- 委托必须显式允许 `delegate`，深度必须有界，环必须拒绝；完整链的签名/issuer、audience、purpose、time、grantor authority/epoch、revocation、actions/Scope、depth/cycle 任一条件无法验证即阻断。
- 每个受保护决策缓存键必须包含以下**十二个绑定维度**，顺序与英文规范正文 §14 完全一致：（1）authenticated Principal；（2）authenticated ActorRef；（3）action；（4）resource identifier and class；（5）ownership ScopeRef；（6）applicability ScopeRef or complete applicable ScopeRef set；（7）audience；（8）purpose；（9）environment；（10）policy version；（11）PermissionEpoch；（12）ForgetFence version。§4.2 的 decision lease 必须绑定同一十二维，并额外绑定 lease expiry；§5 的六个 cache namespace 桶是这十二维的分组投影，分别为 principal（维度 1、2）、scope（维度 3、4、5、6、7、8）、environment（维度 9）、permission epoch（维度 11）、canonical version/watermark（维度 10 及额外的 canonical 内容新鲜度标识）、Forget fence（维度 12）。canonical version/watermark 不是第十三个决策绑定维度。
- 决策缓存及租约按以下**八种失效事件**中最早发生者失效：（1）decision expiry；（2）credential expiry；（3）delegation expiry；（4）session expiry；（5）policy validity end；（6）ownership/applicability Scope binding invalidation；（7）advancement of the applicable PermissionEpoch；（8）receipt of an applicable revocation event。PermissionEpoch 前进必须使绑定到受影响旧 epoch 的决策及租约失效；收到适用撤销事件必须立即使匹配的决策、租约及受保护缓存条目失效。两者均不得等待 TTL 或周期刷新，也不得被本地缓存或租约有效期覆盖。TTL 只是最长生命周期，不是授权或撤销状态证明。
- capability 撤销、授权变更、决策缓存失效分别沿独立链路传播：capability epoch 前进并 quarantine；PermissionEpoch 前进并使旧决策及租约失效；缓存按 PermissionEpoch 和撤销事件立即失效。三种 epoch/fence 不得混用。
- Break-glass 最长 15 分钟，必须绑定 reason code、审批证据、审计记录、action/resource/scope/audience 限定及 PermissionEpoch，并在每次受保护操作检查有效性，到期自动失效；不得越权、绕过 fail-closed、隐式授予 `delegate`、使下游委托合法、恢复已撤销权限或用于常态自动化。

---

## 英文源正文（逐字保留）

# Scope and Revocation Policy

- Owner: Session I
- Status: **DECIDED — Phase 1 scope、revocation、Epoch 与 authorization semantics; end-to-end enforcement conformance remains TO_VALIDATE**
- ActorRef / ScopeRef 强类型以 `crates/memory-domain`、`crates/memory-authorization` 已合入实现为权威基准。
- Epoch 必须单调；授权判定只允许使用当前有效 Epoch。RevocationPending、Revoked、Expired、Unknown 均不得授权受保护操作。
- 外部身份联邦、跨域信任、密钥轮换及高扇出传播协议为 **CANDIDATE (Phase-2)**，不阻塞 Phase 1。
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

A caller cannot infer an inaccessible endpoint from a graph count, ranking effect, error detail or timing side channel. F must filter before candidate emission; post-filtering is insufficient.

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
| Export / backup / restore | Destination and retention/Forget policy | Deny copy or restore under suppression fence. The stage-to-boundary mapping is declared before the §9 boundary table; see §9 for the 13-to-9 mapping and the corresponding §12 mandatory recheck coverage. |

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
1. stop protected reads/writes/delivery;
2. synchronously obtain authoritative current policy/epoch and affected fence state;
3. invalidate local decision/cache/lease state;
4. resume only after successful reconciliation.

A stale cache entry cannot be used just because its TTL has not expired. TTL is a maximum lifetime, not revocation proof.

### 4.2 Leases

A decision lease MUST be bound to the same twelve binding dimensions defined normatively in §14: authenticated Principal, authenticated ActorRef, action, resource identifier and class, ownership ScopeRef, applicability ScopeRef or complete applicable ScopeRef set, audience, purpose, environment, policy version, PermissionEpoch and ForgetFence version. The earlier ten-item description compressed ownership and applicability scopes into one item and omitted environment and ForgetFence; it MUST NOT be interpreted as a reduced binding set. A lease MUST additionally be bound to its expiry. Leases are short-lived and non-transferable. High-risk operations require online check at commit/disclosure. Offline mode may serve only explicitly classified non-sensitive data under an approved bounded-staleness policy; it cannot claim current authorization for protected Memory or confirm Forget completion.

## 5. Boundary-specific rules

### E — Ingress and compile
Payload `producer_id`, `actor_ref`, tenant, project and environment fields are claims only. E compares them with authenticated transport context. Source dereference, extraction, entity matching, consolidation, replay, DLQ and retry all reauthorize. A durable Accepted receipt is not a standing permission.

### D — Canonical store and lifecycle
D checks the current policy decision and Forget fence in the transaction's final commit path. A check performed before a long-running validation phase is insufficient. If policy or fence advances between check and commit, the commit aborts or restarts against current state.

### F — Retrieval and caches
F must scope-filter before lexical, ANN, structured, temporal, graph, evidence or provenance candidates can influence output. Canonical status and Forget fences override stale projections. Cache namespaces MUST project the twelve decision-binding dimensions defined normatively in §14 into the following six namespace buckets: (1) principal contains authenticated Principal and authenticated ActorRef; (2) scope contains action, resource identifier and class, ownership ScopeRef, applicability ScopeRef or complete applicable ScopeRef set, audience and purpose; (3) environment contains environment; (4) permission epoch contains PermissionEpoch; (5) canonical version/watermark contains policy version and the applicable canonical version/watermark; and (6) Forget fence contains ForgetFence version. The canonical version/watermark is an additional content-freshness discriminator, not a thirteenth decision-binding dimension or a substitute for policy version. These six buckets are a grouping projection only: they MUST preserve every applicable value of all twelve dimensions, and MUST NOT permit sharing across differing values. Query-result counts and ranking features are also disclosure.

### G/H/C — Context, delivery and inference
G reauthorizes at Context mutation and reconciliation; H revalidates before Adapter application; C defines the protected final-request boundary. A stale/offline Adapter remains Pending/Unknown and must not reapply an old snapshot. Full Applied is not asserted unless H can observe the exact final request and current epochs. Applied does not prove model attention or behavioral compliance.

## 6. Failure and degraded mode

Fail closed for:
- identity/issuer/credential ambiguity;
- missing required Scope binding;
- policy service unavailable for protected access;
- unknown/stale PermissionEpoch or unresolved stream gap;
- missing or stale ForgetFence;
- unverified delegation or external recipient;
- Evidence/Provenance target not independently authorized;
- Adapter offline when protected Memory would be applied;
- backup restore unable to consult Forget ledger.

A degraded mode must name the data class, permitted action, maximum staleness, expiry, owner and approval. “Best effort” is not a policy.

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

端到端 enforcement conformance 为 **TO_VALIDATE**，不因语义冻结而宣称实现验证通过。外部身份联邦、密钥轮换、跨域信任及高扇出传播细节为 **CANDIDATE (Phase-2)**，不阻塞 Phase 1。

### 7. PermissionEpoch contract

PermissionEpoch is an opaque typed generation issued by I's policy authority for a named policy domain. Its domain identifier, issuer, generation, policy version, effective time and revocation-stream position are part of its verification context. The generation is monotonic only within that exact domain and issuer. No cross-domain arithmetic or ordering is valid.

A policy-domain change affecting a Principal, delegation, grant, ProducerIdentity, AdapterIdentity, scope membership or protected resource increments the affected epoch(s) according to the authority's published fan-out map. A consumer may rely on an epoch only when it has a contiguous, authenticated view through the required point or has synchronously revalidated with the authority. Unknown partition mapping, gap, issuer mismatch, stale cache or offline revocation state fails closed.

PermissionEpoch expiry is not a permission grant. A cached decision or lease MUST become invalid at the earliest of the eight invalidation events defined normatively in §14: decision expiry, credential expiry, delegation expiry, session expiry, policy validity end, ownership/applicability Scope binding invalidation, advancement of the applicable PermissionEpoch, or receipt of an applicable revocation event. Advancement of the applicable PermissionEpoch MUST invalidate decisions and leases bound to the prior affected epoch. Receipt of an applicable revocation event MUST immediately invalidate matching decisions, leases and protected cache entries. Neither event may be deferred, overridden or masked by TTL, local cache state or lease validity. At any such invalidation the consumer must reauthorize; it cannot extend the prior ALLOW locally.

### 8. Forget concurrency

Permission revocation and Forget are distinct concurrent workflows:
- revocation denies future actions under the revoked authority and invalidates in-flight operations not past their declared commit/disclosure point;
- Forget suppression remains governed by D's ForgetFence and I's global completion policy;
- revoking the requester does not roll back a committed fence or convert pending targets to complete;
- if the requester loses authority before the Forget authorization/fence commit, the operation must stop or be reauthorized by a currently authorized Principal;
- cleanup after requester revocation may continue only under a registered service Principal with a scoped, auditable delegation/policy grant;
- evidence binds both the applicable PermissionEpoch and D ForgetFence reference separately.

### 9. Boundary reauthorization requirements

The thirteen §3 stages are grouped into the nine §9 boundary classes as follows: Ingress maps to Ingress / producer registration; Compile start / each dereference and Derivative creation/publication map to Compiler execution / replay; Canonical commit / lifecycle maps to Canonical commit; Retrieval candidate generation, Retrieval finalization and Evidence/Provenance dereference map to Runtime candidate/finalization; Cache read/write maps to Cache / Working Set; Context plan/edit/reconcile and Context snapshot/delta delivery map to Context reconciliation/delivery; Adapter apply / reconnect and Final inference request map to Adapter reconnect/final inference; Export maps to External recipient/export; and backup/restore maps to Backup/restore. Evidence/Provenance dereference is included in Runtime candidate/finalization because each referenced resource requires independent resource-level authorization, regardless of parent Memory visibility.

The nine §9 boundary classes are covered by the eight §12 mandatory recheck points; the mapping is not a one-to-one count. Admission covers Ingress and Compiler execution / replay, including protected work acceptance/start, compilation and dereference. Canonical commit covers Canonical commit and lifecycle changes at their commit linearization point. Disclosure/final inference covers Runtime candidate/finalization, including retrieval finalization and Evidence/Provenance disclosure, as well as the final inference request immediately before submission. Cache read/write covers Cache / Working Set. Lease reuse is an additional mandatory recheck point because a lease may be reused independently of the lifecycle stage that originally obtained it; it is not an additional §3 stage or §9 boundary class. Adapter apply/reconnect covers Context reconciliation/delivery where it applies a managed region and Adapter reconnect/final inference before resuming use. Export covers External recipient/export. Backup/restore covers Backup/restore before restored content enters serving state.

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

Each consumer MUST maintain a separate maximum continuously applied PermissionEpoch high-water mark keyed by exact policy domain+issuer. It represents the greatest epoch for which every preceding required event is authenticated, complete and applied in order, NOT the greatest epoch merely observed or received. The consumer MUST recheck its applicable high-water mark and continuity at all eight points: admission before accepting or starting protected work; canonical commit immediately before commit linearization; disclosure/final inference immediately before protected content, evidence, provenance or managed Memory crosses its disclosure/final-request point; cache read/write before reading cached ALLOW or protected results and before publishing/updating protected entries; lease reuse before any protected reuse; Adapter apply/reconnect before applying a managed region and before resuming after reconnect; export before each protected export/delivery disclosure; backup/restore before restored content enters serving state or becomes accessible. These eight recheck points cover the thirteen §3 stages through the nine §9 boundary classes according to the mapping declared before the §9 boundary table; they are mandatory control points, not a count of lifecycle stages or boundary classes.

A missing or incomplete event, sequence gap, issuer mismatch, unknown domain mapping or offline revocation state MUST put the affected domain+issuer high-water mark into `uncertain`. `uncertain` MUST block every protected operation regardless of cached decision, lease or credential age. While uncertain, consumers MUST stop protected reads, writes, commits, disclosure, export, delivery, cache reuse and Adapter application; obtain authoritative stream and policy state, authenticate and reconcile missing events, invalidate affected decisions/caches/leases and establish a continuous high-water mark before resuming. Timeout or an assumption that no revocation occurred MUST NOT clear uncertainty. Synchronous revalidation counts only when the authoritative issuer establishes the current decision and applicable epoch for the exact domain; inability to establish issuer identity or event completeness MUST fail closed. PermissionEpoch, ForgetFence and Adapter capability epoch MUST remain separate typed namespaces and MUST NOT be combined into a scalar, compared across namespaces or substituted for one another.

### 13. Delegation revocation and chain validation

Delegation MUST be deny-by-default and explicitly granted. A delegate MUST NOT exceed the intersection of the grantor's current authority, delegated actions, scopes, audience, purpose and time, and MUST NOT acquire ownership or data subject rights. Revoking a grantor's underlying authority MUST invalidate every directly or indirectly dependent delegation and descendant at the same affected PermissionEpoch. This cascade MUST occur through that epoch change, NOT through individually issued, received or applied descendant revocations; it is one epoch-wide invalidation. Further delegation MUST be denied unless `delegate` is explicitly granted. Delegation depth MUST have a finite configured maximum and cycles MUST be rejected.

Before every protected operation relying on delegation, the complete chain MUST establish all eight conditions for every entry: valid signature and authenticated issuer; correct audience; matching purpose; validity time covering the authorization point; current grantor authority and applicable PermissionEpoch; current revocation state of the entry and all ancestors; compliance with delegated actions and Scope restrictions; and compliance with maximum depth and absence of cycles. Unknown issuer, invalid signature, issuer mismatch, wrong audience, purpose mismatch, expired/not-yet-valid entry, revoked entry, unavailable chain, uncertain epoch or unverifiable ancestor MUST block the operation. A previous ALLOW MUST NOT establish chain validity. Every dependent descendant MUST be denied at the resulting epoch even if its individual expiry has not passed and no individual revocation event was received.

### 14. Decision cache and lease validity

Every protected decision cache key MUST contain all twelve binding dimensions: authenticated Principal, authenticated ActorRef, action, resource identifier and class, ownership ScopeRef, applicability ScopeRef or complete applicable ScopeRef set, audience, purpose, environment, policy version, PermissionEpoch and ForgetFence version. Entries MUST NOT be shared across differing values; missing, ambiguous or unverified dimensions MUST prevent a protected hit.

A cached decision or lease MUST become invalid at the earliest of these eight events: decision expiry, credential expiry, delegation expiry, session expiry, policy validity end, ownership/applicability Scope binding invalidation, advancement of the applicable PermissionEpoch, or receipt of an applicable revocation event. The same rule MUST govern lease reuse; a lease MUST NOT extend its decision or survive invalidation of a bound dimension. PermissionEpoch advancement MUST invalidate decisions and leases bound to the prior affected epoch; receipt of an applicable revocation MUST immediately invalidate matching decisions, leases and protected cache entries without waiting for TTL or periodic refresh.

Cache reads MUST establish that the bound PermissionEpoch remains current and its high-water mark continuous; cache writes MUST establish the same before publication. Failure MUST cause bypass/invalidation and denial or synchronous reauthorization. TTL is only an upper lifetime bound, NOT proof of active authorization, absence of revocation or application of the current epoch. An unexpired TTL MUST NOT preserve a stale hit, compensate for uncertainty, extend an ALLOW or justify lease reuse.

### 15. Capability propagation and Break-glass boundary

Revocation MUST propagate through three independent paths: (1) Adapter capability registration revocation MUST advance H's applicable capability epoch and immediately quarantine the affected managed region; H MUST NOT apply/reapply snapshots under that capability, and reuse requires authenticated AdapterIdentity, current capability epoch, current PermissionEpoch, current ForgetFence and region reconciliation; an old capability epoch MUST NOT be accepted because a snapshot or lease remains available. (2) Authorization grant, revoke or policy change MUST advance the affected PermissionEpoch under its policy domain+issuer, invalidate decisions and leases bound to the prior epoch, and require reauthorization at each protected commit/disclosure point. (3) Cache entries MUST bind PermissionEpoch and ForgetFence version; an applicable revocation event or bound epoch advancement MUST immediately invalidate affected entries, and a protected hit MUST NOT continue because TTL remains. Capability epoch, PermissionEpoch and ForgetFence MUST remain independent; verification or advancement of one MUST NOT establish another's validity.

Break-glass is a separate, short-lived human/admin path and MUST NOT be treated as implicit superuser access or exemption from fail-closed requirements. Each authorization MUST satisfy all seven conditions: maximum duration of 15 minutes from recorded activation; a non-empty reason code; verifiable approval evidence; auditable activation, use, expiry and termination records; explicit restrictions on actions, resources, ownership/applicability scopes and audience; recording of the applicable PermissionEpoch at activation and checking its current validity at every protected operation; and automatic expiry at the maximum duration or any earlier bound credential, policy, session or scope expiry.

Break-glass MUST NOT authorize outside its explicit action/resource/Scope/audience bindings, bypass issuer verification, identity binding, epoch continuity, revocation checks, ForgetFence checks or any fail-closed condition. An unavailable policy authority, uncertain high-water mark or unverifiable revocation state MUST block protected Break-glass operations. Break-glass MUST NOT implicitly grant `delegate`, validate downstream delegation, or extend/reinstate revoked grantor authority; downstream delegation MUST independently satisfy Section 13. Break-glass MUST NOT be used for routine automation, scheduled jobs, background retries, ordinary Adapter operation or recurring service authorization. Automated operations MUST use independently verifiable Principal, scope and authorization; an expired Break-glass record MUST NOT be reused as standing permission.
