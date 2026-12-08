---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: reference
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
      last_verified_date: "2026-12-06"
      last_verification_note: "领域语义与事务边界内容属于条件性非规范草案，未获相关 Owner 的完整批准，也不代表事务实现或恢复行为已验证。"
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
    canonical_scope: "Non-normative canonical domain semantics, transaction boundary proposal, and conditional contract resolution"
    canonical_scope_id: "architecture-convergence/arch-convergence-001-canonical-transaction"
    canonical_scope_keywords:
      - "architecture-convergence"
      - "canonical-domain"
      - "transaction-boundary"
      - "contract-resolution"
      - "recovery"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# ARCH-CONVERGENCE-001 — Canonical Transaction Contract
# ARCH-CONVERGENCE-001 — 规范事务合同

- Workstream: B — Domain Semantics & Canonical Transaction
- Status: **DRAFT / CONDITIONAL CONTRACT RESOLUTION / NON-NORMATIVE**
- Baseline: `main@40afc35eb83761aa0f64dac893198bb064542a49`
- HISTORICAL SOURCE SNAPSHOT @ e52594f181d2edb77448adcfed64a0fbdffaf3aa
- Sources: B `session-b-domain-model-phase3@2faf8ec38f14dba49e7263d7a60804dae1a74ee2`; D `session-d-memory-brain-2026-11-16@194c4c8d64972547cdbcf3fe64bd806c4d1d6a2f`; E `session-e-memory-compiler-2026-11-16@ee098e14747d9915de5b3efb63b3a8dd77f670ed`; Storage `session-storage-consistency-forget-atomicity-2026-11-16@830a559bd2f4ec72608f5a51e1a0b43779f2b989`.
- Authority rule: this proposal does not reapprove the current Fact/Claim Owner Decision file version, accept downstream B/D/E/F/G/H mappings, amend D contracts, or select an L4 storage engine.

历史来源说明：本文件中继承自旧版本的内容，曾以 `HISTORICAL SOURCE SNAPSHOT @ e52594f181d2edb77448adcfed64a0fbdffaf3aa` 为来源；该来源不是本轮在固定基线 `40afc35eb83761aa0f64dac893198bb064542a49` 上重新取证的结果。本轮控制基线仅为 `40afc35eb83761aa0f64dac893198bb064542a49`。

## 1. Executive disposition / 执行结论

The minimum viable domain must remain typed and evidence-linked. It cannot bypass the unaccepted downstream Fact/Claim implementation contract by placing arbitrary JSON into a generic memory payload. The historical `OWNER-DECISION-FACT-CLAIM-001.md` decision body selects separate Fact attestation / Claim proposition semantics and I1 stable Claim identity with immutable revisions; however, its current mainline metadata is `decision_status: Approved`, `approval_applicability: Not-Applicable-To-Current-Version`, and `modification_status: Pending-Reapproval`. B ADR-001 therefore remains **ADR-BLOCKED for schema freeze and downstream consumer mapping**, not because no semantic choice exists. Until the current decision-file version is reapproved and D/B consumer mapping is accepted, E must emit typed candidate-neutral `CandidateProposition/ExtractionIR`, D must retain a neutral proposition envelope, and F/G/H must not assume implementation-ready canonical FactRef or ClaimRef contracts.

D remains the semantic authority for Canonical Memory identity, immutable MemoryVersion, canonical commit and lifecycle event ordering. Storage supplies the physical transaction/visibility substrate but does not acquire D semantics. The Storage/D serialization ADR selects **L1 Option A**: one logical serializable transaction domain per Canonical Memory authority. Its **L4 physical engine/deployment remains OPEN**.

The earliest honest canonical vertical slice is therefore: durable E acceptance → D producer admission → deterministic typed candidate compilation → Evidence/Provenance validation → D-owned canonical commit through the selected Storage serialization domain → durable outbox. It is not yet a verified runnable slice.

最小可行领域模型必须保持强类型和证据关联。不得通过把任意 JSON 放入通用 Memory Payload 来绕过尚未获接受的 Fact/Claim 下游实现合同。历史 `OWNER-DECISION-FACT-CLAIM-001.md` 决议正文已选择 Fact attestation / Claim proposition 分离语义及 I1 稳定 Claim 身份与不可变修订；但其当前 mainline metadata 为 `decision_status: Approved`、`approval_applicability: Not-Applicable-To-Current-Version`、`modification_status: Pending-Reapproval`。因此，B ADR-001 仍因 schema freeze 和下游消费者映射而处于 **ADR-BLOCKED**，并非因为不存在语义选择。在当前决议文件版本重新批准且 D/B 消费者映射获接受之前，E 必须输出强类型候选中立 `CandidateProposition/ExtractionIR`，D 必须保留中立命题封套，F/G/H 不得假定实现就绪的规范 FactRef 或 ClaimRef 合同。

D 仍是 Canonical Memory 身份、不可变 MemoryVersion、规范提交和生命周期事件顺序的语义权威。Storage 提供物理事务/可见性底座，但不取得 D 的语义权威。Storage/D 序列化 ADR 选择 **L1 Option A**：每个 Canonical Memory Authority 使用一个逻辑 Serializable Transaction Domain。其 **L4 物理数据库和部署仍为 OPEN**。

因此，目前能够诚实定义的最早规范垂直切片是：E 持久接收 → D Producer Admission → 确定性强类型候选编译 → Evidence/Provenance 校验 → 经选定的 Storage 序列化域执行 D 规范提交 → 持久 Outbox。该切片尚不是经过验证的可运行切片。

## 2. Minimum domain model / 最小领域模型

| Object | Minimum meaning | Authority / constraint |
|---|---|---|
| Event | Captured occurrence/report/observation; acceptance is not truth | E owns ingress receipt; B defines meaning |
| Memory | Addressable retained knowledge asset; not a truth guarantee | D owns canonical identity |
| MemoryVersion | Immutable snapshot of one Memory revision | D; append-only, exact version references |
| Proposition candidate | Typed, pre-canonical assertion proposal | E creates; B historical Option A + I1 semantics; no implementation identity/schema mapping until current decision-file reapproval and downstream acceptance |
| Claim / Fact | Separate Claim proposition and Fact attestation semantics selected in historical decision body; current file metadata is Pending-Reapproval | **BLOCKED** for implementation schema/wire and downstream consumer acceptance; semantic decision body is not absent |
| Entity | Identity-bearing referent, not a mention string | Domain semantics; D canonical identity mapping |
| Relation | Typed, scoped association with endpoint semantics | Domain semantics; no co-occurrence inference |
| Evidence | Source material/observation supporting, refuting or qualifying a proposition | Evidence authority; exact write/record ownership must be reconciled |
| Provenance | Origin and derivation lineage | E binds candidate lineage; canonical references are committed by D |
| LifecycleEvent | Append-only canonical lifecycle transition record | D; event and enclosing canonical transaction commit atomically |
| Context / ContextEntry | Versioned task-oriented selection of immutable canonical refs | G; not a second canonical Memory |
| Projection | Search/index/cache/graph derivative | F or adapter; never truth and always revalidated |

| 对象 | 最低语义 | 权威 / 约束 |
|---|---|---|
| Event | 已捕获的发生事件/报告/观察；接收不等于事实成立 | E 拥有入口 Receipt；B 定义语义 |
| Memory | 可寻址、保留的知识资产；不保证其内容为真 | D 拥有规范身份 |
| MemoryVersion | 某个 Memory 修订版的不可变快照 | D；只追加，引用必须精确到版本 |
| Proposition candidate | 规范化之前的强类型断言提案 | E 创建；B 历史 Option A + I1 决议定义语义；当前决议文件版本重新批准及下游接受之前，不建立实现身份/schema 映射 |
| Claim / Fact | 历史决议正文已选择 Claim proposition 与 Fact attestation 分离语义；当前文件 metadata 为 Pending-Reapproval | 实现 Schema/Wire 和下游消费者接受仍 **BLOCKED**；不得表述为不存在语义决议 |
| Entity | 具有身份的指称对象，不是提及字符串 | 领域语义；D 负责规范身份映射 |
| Relation | 具有类型、Scope 和端点语义的关联 | 领域语义；不得从共现推断 |
| Evidence | 支持、反驳或限定命题的来源材料/观察 | Evidence 权威；具体写入/记录所有权必须协调明确 |
| Provenance | 来源和派生链路 | E 绑定候选链路；规范引用由 D 提交 |
| LifecycleEvent | 只追加的规范生命周期转换记录 | D；事件与所属规范事务必须原子提交 |
| Context / ContextEntry | 面向任务、版本化的不可变规范引用集合 | G；不是第二个规范 Memory |
| Projection | Search/Index/Cache/Graph 派生物 | F 或 Adapter；不是事实来源，且必须重新验证 |

### 2.1 Typed neutral proposition boundary / 强类型中立命题边界

While current-version reapproval and downstream consumer mapping remain blocked:

- E may persist a versioned typed `CandidateProposition/ExtractionIR` proposal with source EventRef, provenance/evidence references, typed subject/predicate/value candidates, scope and temporal/epistemic qualifiers only where the existing E/B contract defines them.
- This proposal is not a canonical Claim, Fact, MemoryVersion, attestation or verified truth.
- D may accept a neutral proposition envelope as part of a canonical MemoryVersion only after the current Owner Decision file version is reapproved and D accepts the exact consumer mapping. The historical semantic decision body already selects Option A + I1; it does not itself accept D's mapping or freeze D's canonical schema.
- Do not replace the unresolved model with untyped JSON, a free-form key/value blob, model-generated schema, or product-native memory object.
- No downstream F/G/H wire field may make a candidate identifier appear to be a canonical FactRef/ClaimRef.

当前版本重新批准及下游消费者映射仍受阻期间：

- E 可以持久化带版本的强类型 `CandidateProposition/ExtractionIR` 提案，其中仅包含现有 E/B 合同已定义的来源 EventRef、Provenance/Evidence 引用、类型化 subject/predicate/value 候选、Scope 以及时间/认知限定。
- 该提案不是规范 Claim、Fact、MemoryVersion、Attestation 或 Verified Truth。
- 只有在当前 Owner 决议文件版本重新获批且 D 接受精确消费者映射之后，D 才可以将中立命题封套作为规范 MemoryVersion 的一部分接受。历史决议正文已经选择 Option A + I1，但其本身不代表 D 已接受映射，也不冻结 D 的规范 Schema。
- 不得使用无类型 JSON、自由格式键值 Blob、模型生成 Schema 或产品原生 Memory 对象替代尚未解决的模型。
- F/G/H 的下游 Wire 字段不得将候选标识符表现成规范 FactRef/ClaimRef。

## 3. Identity and idempotency contract / 身份与幂等合同

The following identity families are already distinguished in E/D contracts. They must not be collapsed into a single generic ID.

| Identity | Stability | Issuer/owner | Retry rule |
|---|---|---|---|
| EventRef | Immutable | E | Same accepted source event |
| AcceptedReceiptId | Immutable | E | Same logical accepted submission returns same receipt |
| CallerIdempotencyKey + SemanticRequestDigest | Stable scoped pair | E/I scope binding | Same key+digest returns original; same key+different digest conflicts |
| CompileIntentId | Stable across retries | E | One logical compile intent |
| ProducerWorkItemId | Stable across retries of one work item | D ledger / E consumer | D registration lookup resolves ACK loss |
| DerivationRunId | New for each recompile/run | E | A recompile is a new derivation lineage |
| AttemptId | New for every execution attempt | E | Never used as logical work identity |
| LeaseId | New for every lease | E | Expiry invalidates lease, not work |
| DependencyRegistrationId | Stable idempotency key | D dependency inventory | Same digest returns receipt; changed digest conflicts |
| PublicationOperationId | Stable idempotency key | D/Storage interface | Ambiguous result remains private until lookup |
| MemoryId / MemoryVersionId | Stable identity + immutable version | D | Never reuse ID; version CAS protects head |
| CanonicalCommitCursor | One successful transaction position within one `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` partition; cross-partition incomparable | D | Assigned only on durable successful commit |

Caller idempotency namespace must be bound to authenticated issuer, Principal, ProducerIdentity, security domain and validated Scope. Receipt lookup is authorization checked. Raw payload-supplied IDs are claims, not authority.

以下身份类别已在 E/D 合同中区分，不得折叠成单一通用 ID。

| 身份 | 稳定性 | 签发方/Owner | 重试规则 |
|---|---|---|---|
| EventRef | 不可变 | E | 指向同一个已接收的来源事件 |
| AcceptedReceiptId | 不可变 | E | 相同逻辑接收提交返回相同 Receipt |
| CallerIdempotencyKey + SemanticRequestDigest | 稳定的作用域内组合 | E/I Scope 绑定 | 相同 Key+Digest 返回原结果；相同 Key+不同 Digest 冲突 |
| CompileIntentId | 跨重试稳定 | E | 一个逻辑 Compile Intent |
| ProducerWorkItemId | 同一 Work Item 的重试期间稳定 | D Ledger / E Consumer | 通过 D Registration 查询解决 ACK 丢失 |
| DerivationRunId | 每次重新编译/运行都新建 | E | 重新编译形成新的派生链路 |
| AttemptId | 每次执行尝试都新建 | E | 不得用作逻辑 Work Identity |
| LeaseId | 每次 Lease 都新建 | E | 过期使 Lease 失效，不使 Work 终止 |
| DependencyRegistrationId | 稳定的幂等 Key | D Dependency Inventory | 相同 Digest 返回 Receipt；不同 Digest 冲突 |
| PublicationOperationId | 稳定的幂等 Key | D/Storage Interface | 结果不明确时保持私有，直至查询确认 |
| MemoryId / MemoryVersionId | 稳定身份 + 不可变版本 | D | 不得复用 ID；Version CAS 保护 Head |
| CanonicalCommitCursor | 单个 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 分区内一次成功事务的位置；跨分区不可比较 | D | 仅在持久成功提交时分配 |

调用方幂等命名空间必须绑定经过认证的 Issuer、Principal、ProducerIdentity、安全域和已验证 Scope。Receipt 查询必须经过授权检查。Payload 自带的原始 ID 只是声明，不构成权威。

## 4. Canonical transaction contract / 规范事务合同

### 4.1 Semantic owner vs physical substrate / 语义 Owner 与物理底座

- **B:** canonical domain meaning and typed object semantics follow the historical Option A + I1 decision body; current file-version reapproval is pending and downstream schema/consumer mapping remains blocked.
- **D:** canonical Memory identity, immutable versions, aggregate-head CAS, LifecycleEvent, CanonicalCommit receipt/cursor and canonical Forget records.
- **Storage:** physical serializable transaction domain, durable visibility/outcome/outbox and restore mechanics.
- **E:** durable acceptance, compilation attempts, candidate/provenance preparation and producer work; E cannot write D store internals.
- **I:** principal, authorization, PermissionEpoch, revocation and policy decision; not delegated to the database or PDP product.
- **F/G/H/C:** consume typed references and current authority checks; no independent canonical write authority.

- **B：** 规范领域含义和强类型对象语义遵循历史 Option A + I1 决议正文；当前文件版本仍待重新批准，下游 schema/消费者映射仍受阻。
- **D：** 负责规范 Memory 身份、不可变版本、Aggregate Head CAS、LifecycleEvent、CanonicalCommit Receipt/Cursor 和规范 Forget 记录。
- **Storage：** 负责物理 Serializable Transaction Domain、持久可见性/结果/Outbox 以及恢复机制。
- **E：** 负责持久接收、编译尝试、候选/Provenance 准备和 Producer Work；E 不得写入 D Store 内部数据。
- **I：** 负责 Principal、授权、PermissionEpoch、撤销和策略决策；不得将这些职责委托给数据库或 PDP 产品。
- **F/G/H/C：** 消费强类型引用并执行当前权威检查；不拥有独立的规范写入权。

### 4.2 Atomic canonical commit set / 原子规范提交集合

One successful canonical transaction must atomically commit, or use a formally proven recoverable equivalent:

1. New canonical object/version writes and immutable payload references.
2. Expected-parent/current-head CAS and aggregate-head advancement.
3. Required typed references and Evidence/Provenance linkage or an explicit permitted-unavailable reason.
4. LifecycleEvent append if the operation changes lifecycle.
5. CanonicalCommit record and idempotency receipt.
6. One D-issued partition-scoped `CanonicalCommitCursor` `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` in that partition's serialized successful commit order (cross-partition incomparable).
7. Durable outbox intent for downstream projections.

A rejected/aborted/CAS-failed transaction produces no visible canonical version, no head update, no lifecycle event, no outbox intent and no committed cursor. Readers observe the entire transaction or none of it.

一次成功的规范事务必须原子提交以下内容，或使用经过正式证明、具有等价恢复保证的机制：

1. 新规范对象/版本写入及不可变 Payload 引用。
2. Expected-parent/Current-head CAS 和 Aggregate Head 前移。
3. 必需的强类型引用及 Evidence/Provenance 关联，或明确允许缺失的原因。
4. 操作改变生命周期时追加 LifecycleEvent。
5. CanonicalCommit 记录和幂等 Receipt。
6. 在所属 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 分区的串行化成功提交顺序中由 D 签发的一个分区级 `CanonicalCommitCursor`（跨分区不可比较）。
7. 面向下游 Projection 的持久 Outbox Intent。

被拒绝、回滚或 CAS 失败的事务不得产生可见规范版本、Head 更新、LifecycleEvent、Outbox Intent 或已提交 Cursor。读取方只能观察到完整事务，或完全观察不到该事务。

### 4.3 Storage L1 anchor / Storage L1 锚点

For **Phase 1 Local-first**, single-node persistence freezes **`SQLiteDurabilityProfile-V1`** (aligned with the V3 architecture freeze design target OD-01: single `brain.sqlite` coordinated by one `SqliteUnitOfWork`, using short physical transactions and a persistent Intent/Lease state machine with monotonic fencing tokens; holding physical SQLite write locks across coordinator waits is prohibited). Per `01-system-architecture/system-boundaries.md` §16.3, no tenth Owner exists outside Owners A–I: **Owner D** retains canonical transaction/Fence/Cursor and publish-gate semantics, **Owner I** governs anti-rollback Witness custody and restore anti-rollback adjudication, and the physical storage execution role provides physical execution and evidence only.

For **Phase 2** (multi-partition distributed 2PC, COC/GID, multi-replica synchronous consensus, and server-side multi-backend selection such as PostgreSQL), backend selection and L4 implementation proofs remain open. If any engine cannot satisfy the selected serialization/atomicity assumptions, it is non-conforming; do not weaken to check-then-write, process mutex, queue ordering or outbox-only coordination.

在 **Phase 1 Local-first** 中，单机持久化冻结 **`SQLiteDurabilityProfile-V1`**（与 V3 架构冻结设计目标 OD-01 对齐：单一 `brain.sqlite` 由单一 `SqliteUnitOfWork` 协调，采用短物理事务 + 携带单调 fencing token 的持久化 Intent/Lease 状态机，严禁跨协调器等待持有物理 SQLite 写锁）。依据 `01-system-architecture/system-boundaries.md` §16.3，Owner A–I 之外不存在第十 Owner：**Owner D** 保留规范事务/Fence/Cursor 与发布门控语义，**Owner I** 治理防回滚 Witness 保管与恢复防回滚裁决，物理存储执行角色仅提供物理执行与证据。

在 **Phase 2**（多分区分布式 2PC、COC/GID、多副本同步共识及服务端多后端选型如 PostgreSQL）中，后端选型与 L4 实现证明仍保持开放。如果任何数据库引擎无法满足已选定的序列化/原子性假设，则不符合要求；不得弱化为 Check-then-write、进程 Mutex、队列排序或仅依赖 Outbox 协调。

### 4.4 Cursor namespaces / Cursor 命名空间

| Cursor/version | Authority | Meaning |
|---|---|---|
| CanonicalCommitCursor | D | Partition-scoped committed transaction order within one `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` partition; cross-partition incomparable (normative `commit_identity` all-or-none contract per `system-boundaries.md` §§15.6–15.8; distributed cross-partition 2PC/COC/Raft-Paxos protocol is Phase 2) |
| AggregateRevision | D | Revision within one aggregate |
| LifecycleEventCursor | D | Per-Memory lifecycle event order |
| IndexWatermark | F | Contiguous canonical prefix accounted for by one index partition |
| ForgetFenceCursor | D | Forget operation/generation/target-set suppression namespace |
| PermissionEpoch | I | Policy/revocation freshness |
| ContextVersion | G | Context aggregate version |
| AdapterCapabilityEpoch | H | Adapter capability snapshot |

| Cursor/版本 | 权威方 | 含义 |
|---|---|---|
| CanonicalCommitCursor | D | 单个 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 分区内的已提交事务偏序；跨分区不可比较（`commit_identity` 全有/全无规范契约见 `system-boundaries.md` §§15.6–15.8；跨分区分布式 2PC/COC/Raft-Paxos 协议属 Phase 2） |
| AggregateRevision | D | 单个 Aggregate 内的修订版本 |
| LifecycleEventCursor | D | 每个 Memory 的生命周期事件顺序 |
| IndexWatermark | F | 单个 Index Partition 已处理的连续规范前缀 |
| ForgetFenceCursor | D | Forget 操作/代次/目标集合的抑制命名空间 |
| PermissionEpoch | I | 策略/撤销的新鲜度 |
| ContextVersion | G | Context Aggregate 版本 |
| AdapterCapabilityEpoch | H | Adapter 能力快照 |

These values are typed and incomparable across namespaces. An IndexWatermark is not Forget proof; a CanonicalCommitCursor is not Applied evidence; a PermissionEpoch is not a ForgetFence.

这些值具有各自类型，不同命名空间之间不可比较。IndexWatermark 不是 Forget 证明；CanonicalCommitCursor 不是 Applied 证据；PermissionEpoch 不是 ForgetFence。

## 5. Transaction and ingestion state model / 事务与摄取状态模型

This is a conditional integration state model, not a replacement for E or D Owner state machines.

这是条件性集成状态模型，不替代 E 或 D Owner 状态机。

```text
IngressReceived
  -> AuthenticatedAndScoped (I)
  -> IdempotencyResolved (E)
  -> AcceptedReceiptCommitted (E + durable storage)
  -> DProducerRegistrationPending
  -> DProducerRegistered
  -> CompileQueued -> Leased -> Running
  -> CandidateStaged (private)
  -> EvidenceAndProvenanceValidated
  -> DCanonicalCommitPending
  -> CanonicalCommitted (D + Storage atomic boundary)
  -> ProjectionOutboxPending -> ProjectionPublished (F; derived only)
```

独立结果：

- `Rejected`: no Accepted receipt unless a separately defined durable rejection receipt exists.
- `Retry`: same logical IDs; new AttemptId and LeaseId; fresh auth/fence check.
- `LeaseExpired`: old lease invalid; work remains open.
- `DeadLettered`: operational queue state, not terminal while replay remains possible.
- `UNKNOWN/IN_DOUBT`: do not infer success or failure; resolve by the same stable operation identity.
- `CanonicalCommitted`: D proof only; not index publication, Context Applied or Forget completion.

Independent outcomes:

- `Rejected`：除非另有明确定义的持久拒绝 Receipt，否则不得产生 Accepted Receipt。
- `Retry`：保持相同逻辑 ID；创建新的 AttemptId 和 LeaseId；重新检查授权/Fence。
- `LeaseExpired`：旧 Lease 失效；Work 保持开放。
- `DeadLettered`：属于运维队列状态；只要仍允许 Replay，就不是终态。
- `UNKNOWN/IN_DOUBT`：不得推断成功或失败；使用同一个稳定操作身份查询解决。
- `CanonicalCommitted`：仅表示 D 层证明；不代表 Index Publication、Context Applied 或 Forget 完成。

## 6. Failure and retry semantics / 故障与重试语义

| Failure | Required result | Forbidden result |
|---|---|---|
| Duplicate ingress, same key+digest | Return original receipt and logical IDs | Duplicate Event/CompileIntent |
| Same key, different digest | IDEMPOTENCY_CONFLICT | Overwrite original request |
| Concurrent same logical fact | Serialize/dedupe or preserve explicit conflict under approved identity rules | Silent overwrite or arbitrary merge |
| Crash before canonical commit | No visible canonical effect; retry by same stable operation | Partial MemoryVersion or consumed commit cursor |
| Crash after commit before ACK | Read back original receipt/cursor | Second semantic commit |
| CAS conflict | Reject stale parent; reread/reconcile | Last-writer-wins overwrite |
| Outbox duplicate | Idempotent consumer by event/aggregate identity | Duplicate projection side effect |
| Worker lease expiry | New attempt; registration remains barrier-open | Treat lease expiry as terminal |
| PermissionEpoch/ForgetFence advances | Stale attempt is rejected/suppressed | Refresh old result without revalidation |
| Unknown transaction outcome | Hold private; query same operation tuple | Assume success after timeout |

| 故障 | 必须产生的结果 | 禁止产生的结果 |
|---|---|---|
| 重复 Ingress，Key+Digest 相同 | 返回原 Receipt 和逻辑 ID | 创建重复 Event/CompileIntent |
| Key 相同、Digest 不同 | `IDEMPOTENCY_CONFLICT` | 覆盖原请求 |
| 相同逻辑事实并发提交 | 按已批准的身份规则串行化/去重，或保留明确冲突 | 静默覆盖或任意合并 |
| 规范提交前崩溃 | 不产生可见规范效果；使用相同稳定操作身份重试 | 部分 MemoryVersion 或已消耗的 Commit Cursor |
| 提交后、ACK 前崩溃 | 读取原 Receipt/Cursor | 第二次语义提交 |
| CAS 冲突 | 拒绝过期 Parent；重新读取/协调 | Last-writer-wins 覆盖 |
| Outbox 重复投递 | Consumer 按 Event/Aggregate 身份幂等处理 | 重复 Projection 副作用 |
| Worker Lease 过期 | 创建新 Attempt；Registration 仍保持 Barrier-open | 将 Lease 过期视为终态 |
| PermissionEpoch/ForgetFence 前移 | 拒绝/抑制过期 Attempt | 不重新验证就刷新旧结果 |
| 事务结果未知 | 保持私有；查询相同操作元组 | 超时后假定成功 |

## 7. Minimum executable acceptance definitions / 最小可执行验收定义

These are test definitions only. No test is claimed as executed by this proposal.

以下仅为测试定义。本提案不声称任何测试已经执行。

| Test ID | Setup / action | Required assertion |
|---|---|---|
| B-TX-01 | Commit MemoryVersion + head CAS + lifecycle event + commit receipt + outbox | All visible atomically with one cursor, or none |
| B-TX-02 | Force CAS failure / stale expected version | No new revision, lifecycle event, outbox or cursor |
| B-TX-03 | Crash immediately before commit | Restart sees no canonical mutation; same idempotency key may retry |
| B-TX-04 | Crash immediately after durable commit before response | Retry/readback returns same immutable commit receipt and cursor |
| B-TX-05 | Duplicate ingress same key+digest, then same key+different digest | First dedupes; second conflicts; no duplicate compile intent |
| B-TX-06 | Duplicate/out-of-order outbox delivery | Effects idempotent; contiguous projection watermark cannot jump a gap |
| B-TX-07 | Worker lease expires during Forget or PermissionEpoch advance | Lease invalidated; work remains open; stale result cannot publish |
| B-TX-08 | Concurrent same-identity candidate proposals | No silent overwrite; outcome follows approved identity/conflict rule |
| B-TX-09 | Attempt to submit arbitrary JSON as canonical Claim/Fact while current-version reapproval / downstream mapping remains blocked | Reject or retain only as typed, non-canonical candidate; do not mint implementation-ready canonical ClaimRef/FactRef before reapproval and D/B consumer acceptance |
| B-TX-10 | Storage restore from snapshot older than Forget/commit high-water | RESTORE_FENCED until control high-waters and owner evidence reconcile |

| 测试 ID | 设置 / 操作 | 必须满足的断言 |
|---|---|---|
| B-TX-01 | 提交 MemoryVersion + Head CAS + Lifecycle Event + Commit Receipt + Outbox | 全部以一个 Cursor 原子可见，或全部不可见 |
| B-TX-02 | 强制 CAS 失败/Expected Version 过期 | 不产生新 Revision、Lifecycle Event、Outbox 或 Cursor |
| B-TX-03 | 在提交前立即崩溃 | 重启后看不到规范变更；允许使用相同幂等 Key 重试 |
| B-TX-04 | 持久提交后、响应前立即崩溃 | Retry/Readback 返回相同不可变 Commit Receipt 和 Cursor |
| B-TX-05 | 先使用相同 Key+Digest 重复 Ingress，再使用相同 Key+不同 Digest | 前者去重；后者冲突；不产生重复 Compile Intent |
| B-TX-06 | Outbox 重复/乱序投递 | 副作用幂等；连续 Projection Watermark 不得跨越缺口 |
| B-TX-07 | Forget 或 PermissionEpoch 前移期间 Worker Lease 过期 | Lease 失效；Work 保持开放；过期结果不得发布 |
| B-TX-08 | 相同身份的候选提案并发提交 | 不得静默覆盖；结果遵循已批准的身份/冲突规则 |
| B-TX-09 | 当前版本重新批准/下游映射仍受阻时，尝试将任意 JSON 作为规范 Claim/Fact 提交 | 拒绝，或仅保留为强类型、非规范候选；在重新批准及 D/B 消费者接受前，不得铸造实现就绪的规范 ClaimRef/FactRef |
| B-TX-10 | 从早于 Forget/Commit High-water 的快照恢复 Storage | 在控制 High-water 和 Owner 证据协调完成前保持 `RESTORE_FENCED` |

## 8. Required ADR / Owner decisions / 必需 ADR / Owner 决策

| Decision | Current source status | Required decision authority | Gate |
|---|---|---|---|
| B ADR-001 Fact/Claim | Historical Owner Decision body selects Option A + I1; current file metadata is `Approved` but `Not-Applicable-To-Current-Version`, with `modification_status: Pending-Reapproval`; B ADR-001 remains ADR-BLOCKED for schema freeze and downstream mapping | Architecture Governance with B; D/E/F/G/H/I consulted | Blocks implementation schema and downstream consumer acceptance, not existence of a historical semantic decision |
| D Canonical Store | Authority/immutability DECIDED; detailed layout/transaction implementation CANDIDATE | Owner D (with physical storage execution evidence; no tenth Owner outside Owners A–I) | Blocks physical schema and transaction implementation |
| D CanonicalCommitCursor | D domain semantics DECIDED; engine implementation and E/F/G conformance OPEN | Owner D (physical storage realization under D governance); E/F/G acceptance | Blocks end-to-end cursor claims |
| Storage L1 topology | Option A selected in §8; L4 physical engine/deployment OPEN | Owners D & I (physical storage execution role provides evidence only; no tenth Owner) | Blocks physical runnable profile |
| E Accepted Receipt / Producer Admission | E candidate; D APIs and physical storage realization OPEN | Owners E + D + I (with physical storage execution evidence under D/I governance) | Blocks durable ingress implementation |
| Evidence record/write authority | B/D/E semantics are distributed across current source docs | Explicit Brain Owner decision | Blocks provenance-complete canonical write |

| 决策 | 当前来源状态 | 必需决策权威 | 门禁 |
|---|---|---|---|
| B ADR-001 Fact/Claim | 历史 Owner 决议正文已选择 Option A + I1；当前文件 metadata 虽为 `Approved`，但 `Not-Applicable-To-Current-Version` 且 `modification_status: Pending-Reapproval`；B ADR-001 仍因 schema freeze 和下游映射而 ADR-BLOCKED | Architecture Governance 与 B；征询 D/E/F/G/H/I | 阻塞实现 Schema 和下游消费者接受，而非否认历史语义决议存在 |
| D Canonical Store | 权威/不可变性为 DECIDED；详细布局/事务实现为 CANDIDATE | Owner D（由物理存储执行角色提供证据；Owner A–I 之外无第十 Owner） | 阻塞物理 Schema 和事务实现 |
| D CanonicalCommitCursor | D 领域语义为 DECIDED；引擎实现及 E/F/G 一致性为 OPEN | Owner D（D 治理下的物理存储实现）；E/F/G 验收 | 阻塞端到端 Cursor 声明 |
| Storage L1 topology | 已在 §8 选择 Option A；L4 物理引擎/部署为 OPEN | Owner D 与 Owner I（物理存储执行角色仅提供证据；无第十 Owner） | 阻塞物理可运行配置 |
| E Accepted Receipt / Producer Admission | E 为 candidate；D API 和物理存储实现为 OPEN | Owner E + D + I（在 D/I 治理下由物理存储执行角色提供证据） | 阻塞持久 Ingress 实现 |
| Evidence record/write authority | B/D/E 语义分布在当前来源文档中 | 明确的 Brain Owner 决策 | 阻塞 Provenance 完整的规范写入 |

### ADR-BLOCKED guardrail / ADR-BLOCKED 防护约束

Although the historical Owner Decision body selects Option A + I1, the current file version is not covered by that approval (`approval_applicability: Not-Applicable-To-Current-Version`; `modification_status: Pending-Reapproval`). Until the current version is reapproved and the downstream consumer mapping is accepted:

- no canonical Fact/Claim DDL, ID, public API, wire discriminant or migration is frozen;
- E uses candidate-neutral typed proposals;
- D keeps neutral proposition envelopes and does not create canonical Claim/Fact identities;
- F/G/H use existing immutable MemoryVersion references and candidate-neutral references only where their contracts permit;
- no module may claim the Fact/Claim blocker is bypassed by JSON or a product-native schema.

尽管历史 Owner 决议正文已选择 Option A + I1，当前文件版本并不适用该批准（`approval_applicability: Not-Applicable-To-Current-Version`；`modification_status: Pending-Reapproval`）。在当前版本重新获批且下游消费者映射得到接受之前：

- 不得冻结规范 Fact/Claim DDL、ID、Public API、Wire Discriminant 或 Migration；
- E 使用候选中立的强类型提案；
- D 保留中立命题封套，不创建规范 Claim/Fact 身份；
- F/G/H 仅在各自合同允许的范围内使用现有不可变 MemoryVersion 引用和候选中立引用；
- 任何模块均不得声称可以通过 JSON 或产品原生 Schema 绕过 Fact/Claim 阻塞。

## 9. Implementation boundary / 实现边界

A first modular-monolith implementation may colocate B domain validation, E compiler, D canonical services, Storage adapter and SQL outbox in one process/crate workspace, but logical authority remains separate in APIs, types, transaction ownership and tests. This does not authorize a particular crate layout or engine. The Storage L1 anchor and D/I semantic gates must be enforced in the actual transaction boundary, not only in application code.

首个 Modular Monolith 实现可以在同一进程/Crate Workspace 中部署 B Domain Validation、E Compiler、D Canonical Services、Storage Adapter 和 SQL Outbox，但逻辑权威仍必须在 API、类型、事务所有权和测试中保持分离。这不授权采用任何特定 Crate 布局或数据库引擎。Storage L1 锚点以及 D/I 语义门禁必须在实际事务边界中强制执行，而不能仅依赖应用层代码。

## 10. Pinned V3 transaction boundary / 固定 V3 事务边界

This section is the controlling transaction-implementation supplement for this document at the pinned baseline. SOT remains the sole fact register. The subsections below reference SOT fact IDs and constrain transaction behavior; they do not redefine or duplicate those facts.

本节是本文件在固定基线上的事务实现控制性补充。SOT 仍是唯一事实登记来源。以下小节引用 SOT 事实 ID 并约束事务行为，不重新定义或重复登记这些事实。

### 10.1 Transaction ownership and write boundary / 事务所有权与写入边界

This document adds no new definition to the facts recorded by SOT-F-03 and SOT-F-04. Its transaction constraint is that every write participating in a canonical commit must use the approved D/Storage transaction boundary. A writer that bypasses that boundary, opens an independent write path, or attempts to assemble atomicity across separate transactions must be rejected. B-TX-01 and B-TX-02 cover the atomic commit and failed-CAS acceptance boundary.

本文件不为 SOT-F-03 和 SOT-F-04 登记的事实增加新定义。本文件的事务约束是：参与规范提交的每项写入都必须使用获批准的 D/Storage 事务边界。绕过该边界、开启独立写入路径或试图跨独立事务拼接原子性的 Writer 必须被拒绝。B-TX-01 和 B-TX-02 覆盖原子提交及 CAS 失败的验收边界。

### 10.2 Atomic canonical commit set / 原子规范提交集合

The write set defined in §4.2 is the transaction-level acceptance boundary for this document. A partial write set is not a successful canonical commit. On rejection, abort, CAS failure or an unresolved outcome, no partial canonical state may be exposed. This subsection adds no separate fact definition; it constrains the transaction behavior covered by SOT-F-03 and SOT-F-04. B-TX-01 through B-TX-04 cover atomic visibility, failed CAS, pre-commit crash and post-commit response loss.

本文件以 §4.2 定义的写入集合，作为事务层面的验收边界。部分写入集合不构成成功的规范提交。发生拒绝、Abort、CAS 失败或结果未决时，不得暴露部分规范状态。本小节不另行定义事实；它约束 SOT-F-03 和 SOT-F-04 所覆盖的事务行为。B-TX-01 至 B-TX-04 覆盖原子可见性、CAS 失败、提交前崩溃和提交后响应丢失。

### 10.3 Storage L1 enforcement boundary / Storage L1 强制执行边界

This subsection adds no new physical-engine or durability claim. The implementation must enforce the selected L1 transaction boundary in the actual storage transaction, including all writes required by §4.2. Application-level sequencing, a process mutex, queue ordering, a second connection or outbox-only coordination is not an acceptable substitute. If the selected engine cannot enforce the required boundary, the implementation must be rejected as non-conforming. B-TX-01 through B-TX-04 and B-TX-10 define the relevant transaction and restore acceptance boundaries.

本小节不增加任何物理数据库引擎或持久性声明。实现必须在实际 Storage Transaction 中强制执行已选定的 L1 事务边界，包括 §4.2 要求的全部写入。应用层排序、进程 Mutex、队列排序、第二连接或仅依赖 Outbox 协调均不可作为替代方案。如果所选引擎无法强制执行所需边界，则该实现必须被拒绝为不符合要求。B-TX-01 至 B-TX-04 及 B-TX-10 定义相关事务和恢复验收边界。

### 10.4 Cursor and Epoch namespace enforcement / Cursor 与 Epoch 命名空间强制约束

This subsection adds no new namespace definitions; see SOT-F-07. Transaction code must preserve each typed namespace without cross-namespace comparison, conversion, max/min merging or default synthesis. A cursor from one namespace must be rejected wherever a different namespace is required. B-TX-06 and B-TX-07 cover projection watermark continuity and stale-attempt rejection; they do not establish equivalence between cursor namespaces.

本小节不增加新的命名空间定义；参见 SOT-F-07。事务代码必须保留各命名空间的类型边界，不得跨命名空间比较、转换、执行 max/min 合并或合成默认值。在需要某一命名空间的位置提供其他命名空间的 Cursor，必须被拒绝。B-TX-06 和 B-TX-07 覆盖 Projection Watermark 连续性及过期 Attempt 拒绝；它们不建立不同 Cursor 命名空间之间的等价关系。

### 10.5 ACK and external Applied evidence boundary / ACK 与外部 Applied 证据边界

This document does not define or assert an equivalence or non-equivalence between a G-side ACK and an external `AppliedAttestation`. The corresponding fact remains governed by SOT-F-09 and its recorded evidence status. For transaction handling, an ACK, local persistence result or successful outbox send must not be promoted to external Applied evidence unless the responsible Owner contract explicitly authorizes that interpretation and identifies its verifiable evidence. Where that proof is absent or unresolved, the external outcome must remain `UNKNOWN/IN_DOUBT`; it must not be reported as Applied. This subsection adds no new protocol fact. The acceptance boundary is that transaction success and external application success remain separately evidenced.

本文件不定义或断言 G 侧 ACK 与外部 `AppliedAttestation` 之间等价或不等价。对应事实由 SOT-F-09 及其记录的证据状态约束。在事务处理方面，除非负责的 Owner 合同明确授权该解释并指出可验证证据，否则 ACK、本地持久化结果或 Outbox 发送成功均不得升级为外部 Applied 证据。缺少该证明或证明尚未解决时，外部结果必须保持 `UNKNOWN/IN_DOUBT`，不得报告为 Applied。本小节不增加新的协议事实。其验收边界是：事务成功与外部应用成功必须分别提供证据。

### 10.6 Production publication gate / 生产发布门禁

This subsection adds no new production-status fact; see SOT-F-04 and SOT-F-05. Transaction acceptance must not infer production publication authorization from a test-only injected authority, a local commit, a successful validation path or an outbox result. Where the applicable production gate returns `Suppressed`, the operation must remain non-published and must not be represented as production-authorized. B-TX-06 and B-TX-07 cover downstream projection delivery and stale-result suppression; neither constitutes production publication approval.

本小节不增加新的生产状态事实；参见 SOT-F-04 和 SOT-F-05。事务验收不得根据仅用于测试的注入式 Authority、本地提交、成功的验证路径或 Outbox 结果推断生产发布已获授权。如果适用的生产门禁返回 `Suppressed`，该操作必须保持未发布状态，不得被描述为已获生产授权。B-TX-06 和 B-TX-07 覆盖下游 Projection 投递及过期结果抑制；二者均不构成生产发布批准。

### 10.7 Acceptance and evidence boundary / 验收与证据边界

Approval of V3, partial test passage, production gate status and end-to-end acceptance are separate claims and must be recorded separately. Evidence for only part of the RT requirements must not be generalized into full RT acceptance or production-path acceptance. This subsection adds no new fact definition; see SOT-F-02 and SOT-F-08. B-TX-01 through B-TX-10 are acceptance definitions only. They do not establish that fixtures exist, tests have run, tests have passed or production has been released.

V3 获批、部分测试通过、生产门禁状态和端到端验收是彼此独立的声明，必须分别记录。仅覆盖部分 RT 要求的证据不得被泛化为全部 RT 验收通过或生产路径验收通过。本小节不增加新的事实定义；参见 SOT-F-02 和 SOT-F-08。B-TX-01 至 B-TX-10 仅为验收定义，不证明测试夹具已经存在、测试已经运行、测试已经通过或生产已经发布。

**Implementation-ready canonical schema remains BLOCKED until all of the following are satisfied:**

1. The current Fact/Claim Owner Decision file version is reapproved by the named governance authority.
2. B/D/E consumer mapping and typed identity contract are accepted.
3. D/Storage publish exact row ownership, transaction anchor and operation boundaries.
4. Storage L4 engine/deployment profile is selected with workload and recovery evidence.
5. E/D producer admission, dependency registration and commit ACK recovery are accepted.
6. Evidence/Provenance record authority and retention/Forget behavior are explicit.
7. B-TX-01..10 have executable fixtures and actual run evidence.

**可用于实现冻结的规范 Schema 仍处于 BLOCKED 状态，直至满足以下全部条件：**

1. 当前 Fact/Claim Owner 决议文件版本由指定治理权威重新批准。
2. B/D/E 消费者映射和强类型身份合同得到接受。
3. D/Storage 明确发布精确的行所有权、事务锚点和操作边界。
4. Storage L4 引擎/部署配置通过工作负载和恢复证据选定。
5. E/D Producer Admission、Dependency Registration 和 Commit ACK 恢复合同得到接受。
6. Evidence/Provenance 记录权威及其保留/Forget 行为得到明确规定。
7. B-TX-01..10 具备可执行测试夹具和真实运行证据。

Until then this document is a conditional architecture proposal, not a runnable implementation specification.

在满足上述条件之前，本文件是条件性架构提案，不是可运行的实现规范。

**This proposal grants no new ADR approval. The current Fact/Claim Owner Decision file version remains Pending-Reapproval. No Owner contract is amended. No physical engine is selected. No tests are claimed as run.**

**本提案不授予新的 ADR 批准。当前 Fact/Claim Owner 决议文件版本仍为 Pending-Reapproval。没有 Owner 合同被修改。没有物理数据库引擎被选定。本文件不声称任何测试已经运行。**

**BILINGUAL-MANIFEST: COMPLETE**
