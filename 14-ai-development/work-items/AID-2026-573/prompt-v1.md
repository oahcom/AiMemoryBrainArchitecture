---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Task snapshot records the authorized scope and the documents delivered to the session verbatim. Original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

你是一名安全治理规范文档作者。任务：把仓库文档 `09-security-governance/scope-and-revocation-policy.md` 的撤销/纪元语义，与权威合同 `09-security-governance/principal-actor-and-authorization-contract.md` 对齐，使语义**可判定**（可被实现与测试判定真伪）。

只输出文本，不解释过程。严格按下面三个输出块，块标记不得改动：

<<<TABLE>>>
（Markdown 表格，表头必须是：`位置 | 现状 | 规范要求 | 处理`；8–14 行；必须覆盖这四个重点：(1) 撤销如何传播到 capability/epoch/决策缓存；(2) epoch high-watermark 何时复查；(3) 委托撤销是否级联；(4) Break-glass 是否被写成隐式超级用户。位置列写明章节号或小节标题）
<<<END TABLE>>>

<<<ROOT>>>
（修订后的 `09-security-governance/scope-and-revocation-policy.md` **完整全文**，从 `---` front matter 第一行开始到文件最后一行结束，逐字可落盘。front matter 保持与原文完全一致，不得增删字段）
<<<END ROOT>>>

<<<ZHHEAD>>>
（`docs/zh-CN/09-security-governance/scope-and-revocation-policy.md` 的中文镜像头：从 `# Scope 与撤销政策` 这一行开始，到 `## 英文源正文（逐字保留）` 这一行结束，包含这两行本身。front matter 不要输出）
<<<END ZHHEAD>>>

写作硬约束：
1. 只用英文正文（ROOT 块）+ 中文摘要（ZHHEAD 块）；ROOT 是规范性正文，措辞用 MUST / MUST NOT / MUST NOT be treated as 这类可判定句式，不要用 “should consider / best effort / where possible”。
2. 不新增虚构的模块、字段格式或协议名；只允许引用 B/C/D/E/F/G/H/I 这些既有所有者代号与既有类型名（PermissionEpoch、ForgetFence、CapabilityEpoch、ActorRef、ScopeRef、ProducerIdentity、AdapterIdentity、PolicyDecision、RevocationState）。
3. 不删除既有规范性内容，只允许改写、收紧或在其后就地补充；保留原文所有章节标题与编号，新增内容作为 Phase 3 remediation 之后的 `### 11.`–`### 15.` 追加小节。
4. 篇幅预算：ROOT 相对原文，新增行 ≤ 120 行、删除行 ≤ 40 行；不要重排原有段落。
5. 表格里每一行的“处理”必须能在 ROOT 里找到对应落点（写章节号）。
6. 不得引入“未授权”“合规审批”这类流程前置条件去替代技术判定；语义必须落在“在哪个点、检查什么、不满足怎么办”。

必须被写成可判定的语义（缺一不可，且要给出具体判据）：
A. 撤销句柄（revocation handle）与其**生效线性化点**：句柄由什么构成（目标类型、目标标识、issuer、policy domain、epoch、事件序号）、何时算生效（权威事件流追加该 epoch 的那一刻）、消费者何时算已生效（已连续应用的 epoch ≥ 句柄 epoch 且事件完整）。在途操作以“是否已越过自身 commit/disclosure 线性化点”二分：未越过必须复查并中止，已越过不得假装撤回，只能停止后续并记录竞态。
B. epoch **高水位（high-water mark）复查点**：按 domain+issuer 维度维护最大连续已应用 epoch；必须逐项枚举复查时刻（admission、canonical commit、disclosure/final inference、cache read/write、lease 复用、adapter apply/reconnect、export、backup/restore）；出现 gap/missing event/issuer mismatch/offline 时高水位进入 uncertain，受保护操作一律停止直到同步对账。
C. **委托撤销级联**：撤销上游授权（grantor 的底层权限）即令全部后代 delegation 在同一 epoch 上失效；未显式授予 `delegate` 的委托不得再委托；深度有界、环拒绝；链上任一项无法验证（签名/issuer/audience/purpose/time/revocation 状态）即阻断。明确“级联不是逐条撤销，而是随 epoch 一次性失效”。
D. **决策缓存/租约上限**：缓存键必须包含全部绑定维度（principal、actor、action、resource、ownership/applicability scope、audience、purpose、environment、policy version、PermissionEpoch、ForgetFence 版本）；失效时刻 = 以下最早者：decision expiry、credential expiry、delegation expiry、session expiry、policy validity end、scope 绑定失效、epoch 前进、收到撤销。TTL 只是上限，不是撤销证明。
E. **Break-glass 边界**：必须短时（声明最大时长）、必须绑定 reason code + 审批证据 + 审计记录、必须限定 action/resource/scope/audience、必须记录 epoch、到期自动失效、不得绕过 fail-closed 判定、不得作为隐式超级用户、不得让下游委托因此合法、不得用于常态自动化。
F. **撤销传播到 capability/epoch/决策缓存**三条链路要分别写清：Adapter capability 撤销 → capability epoch 前进、受管区域进入 quarantine；授权变更 → PermissionEpoch 前进、决策与租约失效；缓存 → 键含 epoch 且撤销即失效，不得以 TTL 未到为由继续命中。

---
以下是权威合同（只读，不得修改，仅作约束来源）中被引用条款的逐字原文：

### 1.4 Issuer and trust
An Issuer is accepted only if its trust configuration is active for the relevant tenant, audience, credential type and time. Issuer trust is not transitive by default. Key rotation supports overlap windows, explicit key IDs, revocation and audit. Unknown issuer, unknown key, invalid signature, wrong audience, expired/not-yet-valid credential or revoked credential fails closed.

### 3 Delegation
Rules:
1. Delegation is deny-by-default and explicitly opt-in.
2. A delegate may not exceed the intersection of grantor authority, delegated actions, scopes, audience, purpose and time.
3. Delegation depth is bounded; cycles are rejected.
4. A delegate cannot further delegate unless `delegate` is explicitly granted.
5. Revoking a grantor's underlying authority invalidates dependent delegations.
6. Expiry or uncertainty about chain validity blocks the operation.
7. Delegation never transfers ownership or data subject rights.
8. Human/admin break-glass is a separate, short-lived, reasoned and audited path; it is not implicit superuser access.

### 4.1 Decision evaluation order
1. Verify transport/session authentication and issuer trust.
2. Resolve authenticated Principal and registered ProducerIdentity.
3. Compare payload actor/producer claims to authenticated binding.
4. Resolve ownership and applicability ScopeRefs from authoritative registries.
5. Validate required tenant/user/project/Agent/task/session/environment dimensions.
6. Validate delegation chain, purpose, audience, time and revocation.
7. Check resource lifecycle, retention, legal hold and Forget fence.
8. Evaluate action/resource policy and obligations.
9. Return ALLOW only when all mandatory facts are established.
10. Recheck epoch/fence at the operation's commit or disclosure linearization point.

### 4.2 Fail-closed rules
- Missing or conflicting identity, unknown issuer, revoked/expired credential: deny.
- Policy service unavailable or response indeterminate: deny protected read/write/export/delivery.
- Permission epoch cannot be checked or is stale: do not use cached ALLOW; refresh or deny.
- Scope dimension required but absent/ambiguous: deny.
- Delegation chain unavailable, expired, revoked or over-depth: deny.
- Resource's owner or current lifecycle cannot be established: deny or return disclosure-safe unavailable.
- Evidence/Provenance target authorization cannot be independently established: do not dereference.
- A previous ALLOW is not a perpetual capability; leases must be short and revocable.
- Non-sensitive public metadata may use a separately declared availability policy; this does not weaken protected content checks.

### 5 Permission epochs and linearization
PermissionEpoch is a monotonic generation scoped to a policy domain (at minimum tenant + subject/grant domain; exact partitioning is an implementation decision). A decision records the epoch it evaluated. On grant/revoke/policy change, the authority advances the affected epoch and publishes an invalidation event.

Every consumer maintains a high-water mark. A request may proceed only if its decision epoch is current under the declared consistency profile. A delayed invalidation, missing sequence, partition gap or disconnected subscriber means the consumer cannot prove currency: it must synchronously revalidate or fail closed.

For sensitive disclosure and irreversible mutation, reauthorization must occur at the final linearization point, not only at request admission. In-flight operations carry a cancellation/revocation token and must be checked immediately before commit or disclosure. If an operation has already crossed the defined disclosure/commit point, the system cannot retroactively undo the disclosed bytes; it must stop subsequent work and record the race.

### 12 Epoch separation and final authorization (excerpt)
`PermissionEpoch`, `ForgetFenceGeneration`, D producer-registration barrier, I ProducerDomainInventoryEpoch, F IndexWatermark, G ContextVersion and H capability epoch are separate typed namespaces with separate owners and ordering semantics. They MUST NOT be combined into a scalar, numerically compared, or used as substitutes.

---
## 目标文件现状：09-security-governance/scope-and-revocation-policy.md 全文（逐字，含 front matter）

```markdown
---
document_metadata:
  domain: security-governance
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
      evidence_reference:
        - "Source branch session-i-security-governance-2026-11-16 @ 8abddf814467b271344a9814613a6b7ca6a446c6; original blob 71df6aaf21bb1767cd9fe5c947581b871325e023"
        - "AID-2026-109 — bounded restoration provenance; no Owner approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Original source body bytes are preserved after this metadata block. Restoration does not grant normative approval, cross-owner acceptance or implementation conformance."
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
    normative_status: Informative
  bilingual_counterpart:
    en: "docs/en/09-security-governance/scope-and-revocation-policy.md"
    zh-CN: "docs/zh-CN/09-security-governance/scope-and-revocation-policy.md"
---
# Scope and Revocation Policy

- Owner: Session I
- Status: **CANDIDATE policy; end-to-end enforcement proof OPEN**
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
1. stop protected reads/writes/delivery;
2. synchronously obtain authoritative current policy/epoch and affected fence state;
3. invalidate local decision/cache/lease state;
4. resume only after successful reconciliation.

A stale cache entry cannot be used just because its TTL has not expired. TTL is a maximum lifetime, not revocation proof.

### 4.2 Leases

A decision lease is bound to principal, actor, action, resource class/ID, ownership/applicability scopes, audience, purpose, policy version, PermissionEpoch and expiry. Leases are short-lived and non-transferable. High-risk operations require online check at commit/disclosure. Offline mode may serve only explicitly classified non-sensitive data under an approved bounded-staleness policy; it cannot claim current authorization for protected Memory or confirm Forget completion.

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

**Status: CANDIDATE policy semantics; implementation conformance OPEN.**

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

Revocation states are `Active | RevocationPending | Revoked | Expired | Unknown`. Only Active with a current, verified epoch may authorize. RevocationPending/Unknown blocks protected actions. Recovery requires authenticated resynchronization, current policy decision, invalidation of old decision/cache/lease state and audit record. A late invalidation cannot be ignored because a local cache is still within TTL.



```

---
## 现有 docs/zh-CN/09-security-governance/scope-and-revocation-policy.md 的中文头部（front matter 之后，逐字；其后再接的就是 ROOT 英文正文逐字拷贝）

```markdown
---
# Scope 与撤销政策

## 中文镜像状态

本文件定义 Scope 授权、撤销、缓存新鲜度与重新授权要求。当前权限检查不得由历史 receipt 或过期缓存替代。

**翻译状态：** 本镜像目前提供中文标题与摘要；为防止未经审定的政策译文被误认为权威，下方保留英文 canonical 正文。完整中文逐段译文及语义一致性尚未完成独立审核。本文件为 Informative，不得单独作为中文规范性依据。

---

## 英文源正文
```

---
## 现有 docs/en/09-security-governance/scope-and-revocation-policy.md 的 front matter（逐字；其后再接的就是 ROOT 英文正文逐字拷贝）

```markdown
---
document_metadata:
  domain: security-governance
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
      evidence_reference:
        - "Canonical source blob 71df6aaf21bb1767cd9fe5c947581b871325e023 on session-i-security-governance-2026-11-16"
        - "AID-2026-109 bilingual source mirror; translation parity not implied"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror body is copied from the canonical source; semantic translation is not applicable to this English counterpart."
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
    canonical_scope: "security-governance/scope-revocation bilingual mirror"
    canonical_scope_id: "security-governance/scope-revocation"
    canonical_scope_keywords:
      - security-governance
      - bilingual-mirror
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/scope-and-revocation-policy.md"
---
# Scope and Revocation Policy

- Owner: Session I
- Status: **CANDIDATE policy; end-to-end enforcement proof OPEN**
```
