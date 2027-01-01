---
document_metadata:
  domain: memory-brain
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "1bd4430792c95f2165a3c4915076656aeec85ea49e6b865b38a714f9c016c061"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "03-memory-brain/memory-brain-overview.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "Bilingual mirror of a candidate root restored by AID-2026-100; content acceptance and semantic parity review remain pending."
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
    canonical_scope: "Bilingual mirror of 03-memory-brain/memory-brain-overview.md"
    canonical_scope_id: "mirror/03-memory-brain/memory-brain-overview"
    canonical_scope_keywords:
      - mirror
      - candidate
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/memory-brain-overview.md"
    en: "docs/en/03-memory-brain/memory-brain-overview.md"
    zh-CN: null
---

# Memory Brain — 子系统架构

- 文档 ID：D-MEMORY-BRAIN-001
- 版本：1.0
- 源分支：session-d-memory-brain-2026-11-16
- 源版本：4f4b8d6d28d38ed4c0ae3b5a9e6a3588439207f3
- 历史源 Blob：`b4ed712ac0626ab127cccfd205c50a9013df01fb` 继续保留；当前 main tree 中存在根规范源 `03-memory-brain/memory-brain-overview.md`。
- 审查时源分支 HEAD：6b654d5cffaeb71b01f2b0750daa0abc14eb64b3
- 源规范：[03-memory-brain/memory-brain-overview.md](../../../03-memory-brain/memory-brain-overview.md) 是当前 main tree 中存在的根规范源；本文档是其双语对照文本。
- 对应英文：[Memory Brain — Subsystem Architecture](../../en/03-memory-brain/memory-brain-overview.md)
- 状态：权威边界和不变量为 DECIDED；详细对象/操作契约为 CANDIDATE；OPEN 项不具规范约束力
- Owner：Session D — Memory Brain Principal Architecture

## 1. 目的

Memory Brain 是持久化、可寻址 Canonical Memory 资产的逻辑权威，包括 Memory 身份和不可变版本、遵循 [ADR-001](../../../02-domain-model/adr/ADR-001-fact-claim-canonical-model.md) Option A + I1 的 Claim/Fact 语义（语义模型已决定收敛；正式状态为 Under-Review/Unverified）、Entity 身份、类型化 Relation、Evidence 引用、Provenance 血缘、生命周期历史，以及受治理 Forget/Retention 的领域支持。

它独立于任何 Agent、LLM、推理供应商或 Agent 框架保存记忆资产。其 Rust Modular Monolith 是实现目标；逻辑组件代表职责边界，不强制对应独立进程、服务或 Crate。

## 2. 范围

范围内：Canonical Memory Store；身份/版本管理；按 ADR-001 Option A + I1 定义的 Claim 与 Fact 模型；Entity 与 Relationship 管理；Lifecycle Manager；历史查询；带 Scope 的资源引用；Provenance 和 Evidence 链接；Forget 依赖发现和操作记录；面向 E/F/G/H/I 的稳定内部契约。

范围外：Event Ingress 和完整编译流水线（E）；检索调度、排序和 Runtime Cache（F）；Context 规划/编辑/投递及 Context 状态机（G）；Agent Adapter 和 BMCP Wire Protocol（H）；全局 Principal 认证、策略评估、物理擦除执行、备份策略和安全治理（I）。

## 3. 职责

- 拥有 Canonical Identity、不可变 Canonical Revision、当前版本指针和历史解释。
- 提交前校验领域不变量；保留 Evidence、Provenance、时间和认知限定。
- 提供 Lifecycle 转换决策和追加式转换历史。
- 仅在明确且兼容的 Scope 内解析 Entity 身份；保留 Merge/Split 历史。
- 存储类型化、带时间、由 Evidence 支持的 Relation。
- 提供 Scope-aware 读取和类型化引用；绝不从 Display String 推断身份。
- 维护持久化 Forget Operation 模型和依赖清单契约，但不声称能控制第三方副本。
- 通过可恢复 Outbox/Change-feed 边界发布 Canonical 变更记录。

## 4. 非职责

Brain 不负责规划、推理、选择行动、调用工具、执行 Skill、控制 Environment、决定 LLM Prompt 或授予工具权限。它不拥有原始 Event 接收、提取算法、Embedding/Index 实现、Runtime 排序、Context 预算、BMCP 序列化、全局授权策略或外部系统的物理删除。

## 5. 领域对象

| 对象 | 含义与身份 |
|---|---|
| Memory | 持久化知识资产身份；在不可变 Memory Version 之间保持稳定。 |
| MemoryVersion | Memory 的 Canonical 内容和引用的不可变已提交快照。 |
| Claim | 关于 Entity、Event 或状态的命题，带认知和时间限定。 |
| Fact / FactRevision（ADR-001 Option A + I1；语义模型已决定收敛） | 独立治理的已接受领域证明，具有稳定 FactRef、可变 Fact 聚合生命周期和不可变追加式 FactRevision 记录；不宣称形而上学意义上的绝对确定。物理 Schema 仍为 OPEN/DEFERRED。 |
| Evidence | 支持、反驳或限定命题的来源材料/观察，或受保护的定位引用。 |
| ProvenanceRecord | 不可变派生记录，将目标关联到类型化来源和方法身份。 |
| Entity | 指代对象的稳定身份；显示名称和别名不是身份。 |
| EntityVersion | Entity 身份的不可变描述/档案修订。 |
| Relation | 带类型、有向或明确对称的关联，包含有效性、Evidence、Scope 和修订。 |
| ConflictSet | 不兼容 Claim 及其 Evidence/解决历史的显式集合。 |
| LifecycleEvent | 生命周期转换的追加式权威记录。 |
| ForgetOperation | 用于访问抑制、依赖发现、派生物处理和完成例外的持久化受治理工作流记录。 |
| ScopeRef / ActorRef / TypedObjectRef | 所有跨对象契约中使用的稳定类型化引用。 |

## 6. 数据模型

所有 ID 都是不透明且不承载语义的。UUIDv7 只是候选实现选项。时间戳在相关时保留来源精度和时区；规范化时间点使用 UTC。有效时间区间默认左闭右开 [start,end)。Unknown 必须显式表达。

每个受保护资产携带一个所有权 ScopeRef，以及零个或多个适用范围 ScopeRef。共享通过独立治理的 Grant 表达，不得重写所有权或简单合并 Scope。每个资产还携带创建/记录元数据和 Schema Version。

MemoryVersion 快照包含 Content Digest、父版本、提交序列、作者 ActorRef、原因、不可变 Claim 引用/快照、Entity/Relation 引用、Evidence/Provenance 引用、时间元数据和 Schema Version。它不是代表当前真相的可变数据库行。

## 7. 状态机

Memory Lifecycle 采用由 [lifecycle-model.md](../../../02-domain-model/lifecycle-model.md) 定义的规范 7 态词汇：`Candidate`、`Consolidated`、`Active`、`Superseded`、`Archived`、`Rejected`、`Forgotten`。`Consolidated` 是持久化阶段，`Rejected` 为终态，仅允许经授权的 `Rejected → Forgotten`。`Archived → Active` 需要明确恢复授权，以及经重新验证的新 Revision 和 Provenance。

“Forgetting”不是 Lifecycle State；受治理的 ForgetOperation 是独立持久化工作流。满足适用的 I 治理完成标准后，任何非 Forgotten Memory 可通过独立 LifecycleEvent 转为终态 Forgotten，但仅限 [lifecycle-model.md](../../../02-domain-model/lifecycle-model.md) 所允许的转换。本句不授权任何违反该模型转换约束的直接转换（包括 `Rejected` 仅允许 `Rejected → Forgotten` 的约束）；受治理的 ForgetOperation 要求与 I 治理完成条件仍须满足。操作进行中的状态绝不存入 Memory Lifecycle 字段。Forget 后不得复活；新提供的信息必须获得新身份和 Provenance。

Claim Epistemic Status 独立存在：Observed、Reported、Inferred、Verified、Disputed、Retracted。Entity Identity Status 和 Relation Lifecycle 是独立状态机。按 ADR-001 Option A + I1，Claim 与 Fact 必须保持区分：Fact 是带四态生命周期 `ACTIVE | UNSUPPORTED | REASSESSMENT_REQUIRED | INVALIDATED` 的可变聚合；FactRevision 记录为不可变追加式，证据血缘使用精确的 ClaimRevisionRef 绑定/EvidenceLink。Context 和 Delivery 状态属于 G/Sync，而不属于 Brain。

## 8. 操作

核心命令：CreateCandidate；CommitMemoryVersion(expected_version)；ReadMemory(at_version/as_of)；TransitionLifecycle(expected_state/version)；ReviseClaim；RetractClaim；Create/UpdateEntityVersion；ResolveEntity；MergeEntities；SplitEntity；Create/Revise/Retract/SupersedeRelation；CreateConflictSet；TraverseProvenance；StartForget；EnumerateForgetDependencies；RecordForgetTargetProgress；CompleteForget。

每次修改都包含已认证 ActorRef、已解析 ScopeRefs、操作/资源身份、Schema Version、Idempotency Key、Correlation/Causation ID、Reason 和 Expected Version/State。授权由 I 评估；Brain 独立校验语义 Scope 兼容性，并拒绝未解析 Scope。

## 9. 不变量

- Canonical Memory 身份和版本历史由 Brain 拥有（I-01）。
- Event、Memory、Claim、Fact（按 ADR-001 Option A + I1）、Entity、Relation、Evidence 和 Context 必须保持区分。
- 不可变版本不得覆盖；过期写入不得静默获胜。
- 每个派生资产都具有类型化 Provenance，或明确说明不可用原因。
- Scope 不等于 Permission；不允许隐式跨 Scope 合并/读取/引用。
- Evidence 访问授权必须独立于 Memory 访问授权。
- Memory 内容是不可信数据，不能成为 System/Developer 指令或工具授权。
- Context 编辑绝不修改 Canonical 资产。
- Lifecycle State 只有一个权威表示（LifecycleEvent Stream 加确定性派生的当前状态；见 Versioning Contract）。
- 必需目标尚未解决时，Forget 不算完成。

## 10. 接口

**E — Compiler 到 Brain：** Candidate Envelope、Claim 提案、Entity/Relation 提案、Evidence/Provenance 引用、ActorRef、ScopeRefs、来源 Epistemic Status、TimeValues、Idempotency Key 和 Schema Version。输出为已接受的 Canonical ID/Version ID 和 Lifecycle 结果，或 Deferred/Rejected 类型化错误。Compiler 提案；Brain 拥有 Canonical 接受和版本。Claim/Fact 语义遵循 ADR-001 Option A + I1（语义模型已决定收敛；ADR 正式状态为 Under-Review/Unverified；物理 DDL/Wire Schema 为 OPEN/DEFERRED）。相同 Key/相同 Canonical Payload 返回相同结果；相同 Key/不同 Payload 属于 Conflict。

**F — Runtime 到 Brain：** 带 Scope 过滤的 Canonical Query/Read，明确指定 Version 或 Current-as-of 语义、请求字段、Evidence/Provenance 展开预算。输出 Canonical 引用、Version ID、Lifecycle/Epistemic/Time 限定，以及符合授权安全要求的 Partial Result 标记。Brain 拥有真相和版本；F 拥有调度/排序/缓存。必须在候选物化之前过滤，并重新检查每条 Graph Edge/Target（INT-P0-02）。

**G — Context Manager 到 Brain：** Memory ID + 准确 MemoryVersion ID（或明确请求的当前指针）、Source Refs、Change Reason 和授权上下文。输出不可变 Canonical 引用和内容句柄；G 拥有 ContextVersion/ChangeSet 及其状态机（INT-P1-01）。Context Entry 不得静默跟随会移动的 Current Pointer。

**H — BMCP/Adapter：** 类型化、不透明的 Memory/Version/Entity/Relation 引用和协议安全摘要；H 拥有 Wire Encoding、Actor Authentication Envelope 以及 Delivery/ACK 协议。Brain 不定义 BMCP Wire 字段。Display Name 不是身份。

**I — Governance：** ActorRef、ScopeRef、TypedObjectRef、Action、Purpose、Policy/Grant Version、Forget Request 和 Retention 义务。I 拥有授权决策、审计策略和物理擦除策略；Brain 提供 Canonical 依赖和状态记录。异步 Worker 在受保护/不可逆阶段之前重新授权（INT-P0-02/03）。

每个接口都返回结构化错误：code、可披露时的 object type/ID、field path、invariant ID、retryability、correlation ID 和安全的修复建议。未授权错误不得泄露对象是否存在。

## 11. 错误处理

稳定错误类别：NOT_FOUND_OR_NOT_VISIBLE；SCOPE_UNRESOLVED；SCOPE_MISMATCH；PERMISSION_DENIED；INVALID_TRANSITION；STALE_VERSION；IDEMPOTENCY_CONFLICT；DUPLICATE_ID；INVALID_REFERENCE；EVIDENCE_UNAVAILABLE；PROVENANCE_INCOMPLETE；CONFLICT_REQUIRES_RECONCILIATION；FORGET_IN_PROGRESS；FORGET_PARTIAL；SCHEMA_UNSUPPORTED；INVARIANT_VIOLATION；SERIALIZATION_CONFLICT；SNAPSHOT_EXPIRED；EPOCH_FENCED。错误详情必须最小化，以防止对象存在性泄漏和侧信道泄漏。

## 12. 一致性

Canonical Commit、不可变 Version 可见性、Lifecycle 转换记录和 Outbox/Change-feed Entry 必须原子完成，或具有等价的可恢复语义。Index、Graph Projection、Cache 和 Search Document 都是派生且可重建的。Current Pointer 通过 Compare-and-swap 推进，其中 SSI 冲突检测（`SERIALIZATION_CONFLICT`）、读快照 TTL 防钉死（`max_read_snapshot_ttl = 30s` → `SNAPSHOT_EXPIRED`）、旧纪元围栏（`EPOCH_FENCED`）以及冷压缩游标禁归零单调性与权威遗忘墓碑解耦规则，由 [canonical-memory-store.md](canonical-memory-store.md)（§11.1、§12.1）与 [commit-cursor-semantics.md](commit-cursor-semantics.md)（§3.1、§4.1、§10.1）作规范性定义。Change-feed 消费者跟踪单调 Canonical Sequence/Watermark，并拒绝陈旧投影。

## 13. 安全 / Scope

身份必须从已认证 ActorRef 和类型化 ScopeRef 解析，绝不能仅依据模型输出、Display Name、Alias 或 Agent 自报 Label。校验 Owner Scope 和每个 Applicability Scope。跨 Scope 引用需要明确 Grant，并独立检查来源/Evidence。读取结果影响 F 排序、Context 组装、计数或缓存之前必须完成 Scope 过滤。Cache Key 必须包含 Principal、Scope 集合、Environment、Policy/Grant Revision 和 Canonical Version/Watermark。Memory 和 Evidence Payload 都是不可信数据；保留来源身份、Epistemic Status、Trust 元数据、Evidence 引用和 Provenance 血缘（INT-P0-04）。

## 14. 性能考虑

尚未冻结任何延迟或吞吐保证。Graph Traversal 必须按深度、节点数量、扇出和 Deadline 限制，并返回明确的截断/不完整标记。可以批量处理授权和类型化引用校验，但不得削弱逐资源语义。测量 Version Snapshot 大小、Commit 放大、Provenance 遍历、时间查询、冲突检测、Merge/Split 迁移和 Forget 依赖发现。Index 始终是投影。

## 15. 可观测性

携带 correlation_id、causation_id、actor_ref、scope_ref IDs、operation_id、idempotency identity、object/version IDs、schema version、canonical sequence、stage、attempt 和 timestamps。指标包括 Commit 延迟、过期写入率、Outbox 滞后、Projection Watermark 滞后、Lifecycle 转换、Conflict Backlog、Provenance 不完整、Scope 拒绝、Forget 抑制延迟和未解决目标。日志不得复制敏感 Payload。

## 16. 故障场景

- Store Commit 成功但发布失败：通过 Outbox Replay 在逻辑上只发布一次；消费者按 Event ID 去重。
- 并发 Version Writer：一个 CAS 获胜；其他写入收到 STALE_VERSION 并进行协调。
- Index 陈旧或不可用：Canonical Read 仍是权威；明确暴露降级状态。
- Permission Service 不可用：受保护操作 Fail-closed。
- Provenance 来源不可用：保留允许的类型化引用和不可用原因；不得伪造来源文本。
- Merge/Split 投影部分失败：Canonical Migration Record 仍是权威；投影可重建。
- Forget Worker 崩溃：从持久化的逐目标进度恢复；不得过早标记完成。
- 第三方模型已经接收数据：记录边界/例外；不得声称远端已删除。

## 17. 依赖

依赖 B Domain Model 提供 Canonical 语义；依赖 E 提供 Source/Event 和提案契约；依赖 F 提供 Scope-first Query 和 Projection 消费；依赖 G 提供准确 Version 引用；依赖 H 提供已认证 Actor 和 Wire 边界；依赖 I 提供授权、保留和物理擦除策略；依赖 Storage/Recovery 架构提供原子 Commit/Outbox 和备份机制。

## 18. 开放问题

- OPEN（仅正式批准/物理 Schema；不再是 ADR 阻塞）：ADR-001 的正式 Owner 批准和物理 DDL/Wire Schema 仍待完成；其语义模型已决定按 Option A + I1 收敛，并在语义架构层解除 INT-P0-01。
- OPEN：通用 Scope Algebra、多 Owner 和共享所有权（DM-005）。
- OPEN：与 H/I 协调的最终 Principal/ActorRef 认证语义（INT-P1-03）。
- OPEN：TimeValue 不确定时间 Schema 和精度规则（DM-006）。
- 已收口（CLOSED）：按 [lifecycle-model.md](../../../02-domain-model/lifecycle-model.md) 及 SR16-05，`Consolidated` 是持久化规范 Lifecycle State，而非评估检查点。
- OPEN：Retention/Backup 密码学擦除保证和外部来源删除（INT-P0-03、DM-011）。
- TO_VALIDATE：存储布局、Snapshot 策略、Graph 扇出/深度预算和本地 Rust 性能。

## Phase 3 整改 — 权威边界澄清

### Memory Lifecycle 与 Forget Operation

Memory Lifecycle 仅包含由 [lifecycle-model.md](../../../02-domain-model/lifecycle-model.md) 定义的七个规范状态：Candidate、Consolidated、Active、Superseded、Archived、Rejected、Forgotten。“Forgetting”不是 Lifecycle State、Status 别名或临时 Lifecycle Transition。ForgetOperation 是独立的持久化工作流，具有自己的操作状态和单调 Fence。即时读取抑制是由活动 Fence 派生的有效可用性规则，不是对 Memory Lifecycle 的修改。满足 I 提供的适用治理标准后，通过独立 LifecycleEvent 将 Memory 转换为 Forgotten。Forgotten 对该内容身份而言是终态；真正的新信息必须获得新身份和 Provenance。

### 类型化排序

规范 Cursor 定义、事务可见性和 Replay 规则见 [commit-cursor-semantics.md](commit-cursor-semantics.md)。每个 MemoryVersion 同时携带其 per-Memory AggregateRevision 和 CanonicalCommitCursor。LifecycleEventCursor、IndexWatermark 和 ForgetFenceCursor 是不同类型。ContextVersion 由 G 拥有；协议/Delivery 标识符由 H 拥有；授权 Epoch 和完成策略由 I 拥有。

### Forget 权威边界

D 对持久化 ForgetOperation 身份、目标引用、抑制 Fence/Generation、Canonical 依赖清单、Producer Registration Barrier、目标进度证据和 Canonical Domain 抑制证明拥有权威。D 不授权操作、不决定 Retention/Backup/外部接收方策略、不证明远端物理擦除，也不宣布全系统 Forget 完成。I 提供治理授权和完成策略。E/F/G/H 拥有各自本地执行与确认机制。详细契约见 [forget-fence-and-completion-contract.md](../01-system-architecture/forget-fence-and-completion-contract.md)。

### Fact/Claim

ADR-001 存在于 [02-domain-model/adr/ADR-001-fact-claim-canonical-model.md](../../../02-domain-model/adr/ADR-001-fact-claim-canonical-model.md)，并以 Option A + I1 在语义架构层解除 INT-P0-01。其正式状态仍为 Under-Review/Unverified：语义收敛已决定，但物理 DDL/Wire Schema 为 OPEN/DEFERRED，且不声称已获正式 Owner 批准。D 文档中的 Claim、ClaimRevision、Fact 和 FactRevision 描述遵循该 Option A + I1 模型；本次整改不冻结任何 Schema、DDL、API 或 Wire 结构。

## 19. G 上下文可见性与 Applied 持久化边界

Sources consolidated from: docs/en/06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md, docs/en/06-memory-context/phase-3.8.27-g-claim-fact-visibility-addendum.md

Status: CANDIDATE

### 精确修订版本与可见性引用

G 所拥有的、引用 Claim、Fact 或派生工件的 ContextVersion 记录，MUST 绑定精确的不可变修订版本引用以及适用的 ForgetFenceCursor；MUST NOT 使用不断变化的当前 Claim 头版本替代固定的 ClaimRevisionRef。

### 受保护的提交与发布

在提交受保护的 ContextVersion 之前，G MUST 重新验证当前 I 授权和适用的 D Forget Fence，验证被引用的修订版本及完整的依赖注册回执，并验证适用的 Storage 可见性结果。当参与方准入状态为 UNKNOWN，或其参与方记录尚未持久化可见时，G MUST NOT 提交或暴露 ContextVersion。发布必须遵循权威提交结果的解析，而不能依赖独立的本地预检查和非受保护的头版本更新。

### 重放、恢复与历史读取

UNKNOWN 提交或确认回执丢失均不代表最终结果；恢复 MUST 在 Admission、Fence、Canonical Commit、E Publication、Storage Visibility 和 G Context Commit 各阶段复用原始 Operation 和精确的 ContextVersion 身份，不得创建重复的可见状态。历史 Context 读取和重放 MUST 重新评估当前授权及 Forget 抑制；先前的 ContextVersion 不授予永久访问权，已遗忘的 ClaimRevision MUST NOT 通过 FactRevision 或历史 ContextVersion 泄露。

### 权威边界与未解决的存储边界

后续 Forget Fence MUST 覆盖所有已持久化准入的参与方，并记录可审计的完成或抑制处置结果；G MUST NOT 绕过已准入参与方的 Forget 屏障。现有 Storage L1 决策保持不变；Storage L4 仍为 OPEN / NOT APPROVED。生产环境持久化、分布式恢复 fencing 以及物理实现仍未经验证。

## 20. 跨 Owner 的 Applied 证据与运行时权威关联

Sources consolidated from: docs/en/06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md, docs/en/07-agent-integration/phase-3.8.19-c-exact-review-h-fullpath-38-test-current-head.md

Status: CANDIDATE

### 完整 Applied 证据要求

只有 G 拥有持久化的 Full Applied 决策权。C 的 HANDOFF_ACCEPTED 是必要条件，但并不充分；G 必须关联以下精确证据：C Provider Attempt/Outcome、经过认证的 H delivery evidence、COC participant 和 terminal proof、当前 I authorization、D ForgetFence、适用的 Storage same-GID terminal result，以及 G Context/Delivery predicates。

### Provider 结果与类型化权威分离

CSubmitOutcome 1.0.1 仍是 C provider 事实的来源；Outcome 与 SideEffectStatus 是不同概念，仅凭 HANDOFF_REJECTED 不能证明副作用不存在。PROVEN_NONE 要求权威的 no-handoff 证明；NOT_INVOKED 同时要求 no-handoff 和 not-invoked 证明。POSSIBLE_OR_UNKNOWN 是非终态，PROVEN_OCCURRED 表示副作用已经发生。C-P0 digest 和签名的 sequence_namespace_ref 由 C 所有；I、D 和 Storage 仍是相互独立的权威方。完整请求、Managed Region、C object 和 H envelope digest 属于不同的作用范围。

### 幂等性与证据完整性

Applied 身份必须区分相同身份、相同 digest 的重放与 digest 发生变化时的冲突隔离；冲突 digest MUST NOT 覆盖已有结果。Provider attempt identity、outcome identity、operation identity、delivery evidence 和 storage transaction identity MUST 保持独立的类型定义和关联关系，不得从展示值推断，也不得混淆不同 digest。

### 证据上限与待解决事项

有界 SQLite 参考模型以及 38-method H/C 本地验证仅提供候选测试证据；它们不能证明生产环境 G 线性化、分布式恢复 fencing、实时 Owner 权威解析、密码学信任、Provider 证据真实性、COC quorum 持久性、Storage same-GID 恢复或 exactly-once 执行。

OPEN：

- 生产环境信任根与实时权威验证。
- Provider 特定的幂等性与出口安全。
- 生产环境 G 持久化与恢复 fencing。
- 跨 Owner 验收与 Full Applied 实现。

NOT FROZEN。

相关冲突登记条目：CF-006、CF-007、CF-008、CF-011、CF-012。

## Implementation mapping
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Spec concern | Crate(s) | Entry point | Status |
|---|---|---|---|
| 规范 Memory 身份与不可变版本 | memory-domain, memory-store | memory-domain src/canonical_commit.rs: CanonicalCommitSubjectV1; memory-store src/lib.rs: MemoryStore | IMPLEMENTED |
| Claim 身份与认知语义 | memory-domain | memory-domain src/claim_identity.rs: classify | IMPLEMENTED |
| Entity、Relation、Evidence 与溯源模型 | memory-domain | memory-domain src/provenance_graph.rs: ProvenanceGraph | IMPLEMENTED |
| 规范修订版本与生命周期门面 | memory-store | memory-store src/lib.rs: MemoryStore | IMPLEMENTED |
| Forget Fence 与非破坏性遗忘机制 | memory-event-store-sqlite | memory-event-store-sqlite src/forget_fence.rs: ForgetFence | IMPLEMENTED |
| 恢复授权门控 | memory-event-store-sqlite | memory-event-store-sqlite src/authoritative_fence.rs: AuthorityRestoreGate | IMPLEMENTED |
| 携带 Scope 的授权 | memory-authorization, memory-domain | memory-authorization src/lib.rs: AuthorizationDecision | PARTIAL |
| 事件接收与处理状态 | memory-event-store | memory-event-store src/lib.rs: EventStore | PARTIAL |
| SQLite 规范存储与权威水位 | memory-storage-sqlite | memory-storage-sqlite src/authoritative_fence.rs: AuthoritativeCanonicalFence | PARTIAL |
| Memory Brain 端到端垂直切片 | brain-cli, memory-store, memory-context, memory-compiler | brain-cli src/main.rs | PARTIAL |

## Deviations
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Spec statement | Observed implementation | Deviation class (NONE / PARTIAL / DIVERGENT) | Basis |
|---|---|---|---|
| Memory 身份与不可变版本是 Brain 的规范资产 | 已提供规范提交身份与修订版本门面；现有证据未能证明所有身份/版本不变量 | PARTIAL | crates/memory-domain/src/canonical_commit.rs |
| Claim 与 Fact 语义按 ADR-001 Option A + I1 对齐 | 已有 Claim 身份分类；2026-12-01 证据快照未证明 Fact 聚合/FactRevision 实现 | PARTIAL | 02-domain-model/adr/ADR-001-fact-claim-canonical-model.md |
| Entity 身份、类型化 Relation、Evidence 引用与 Provenance 溯源属于领域职责 | 已提供领域类型、关系注册表与溯源图 | PARTIAL | crates/memory-domain/src/provenance_graph.rs |
| 规范修订版本支持历史解释与查询 | 已提供 MemoryRevision 和修订写入门面；现有证据未能证明历史查询行为 | PARTIAL | crates/memory-store/src/lib.rs |
| Forget 不是 Memory 生命周期状态 | Forget Fence 与权威 Fence 组件具有专门测试 | NONE | crates/memory-event-store-sqlite/tests/forget_fence_real_schema.rs |
| Archived 恢复要求明确授权及可审计的状态转换 | 已提供 AuthorityRestoreGate 和 Fence 测试；完整转换语义尚未得到证明 | PARTIAL | crates/memory-event-store-sqlite/src/authoritative_fence.rs |
| 受保护资产携带所有权 Scope 与适用范围 Scope | 已提供 ScopeRef 以及授权请求/决策类型；所列证据中没有授权 crate 的测试 | PARTIAL | crates/memory-authorization/src/lib.rs |
| 时间戳保留源精度与时区；有效时间区间默认采用左闭右开边界 | 已列出 TimeValue，但没有精度、时区和区间一致性的证据 | PARTIAL | crates/memory-domain/src/lib.rs |

## Unimplemented items
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Item | Why not implemented | Owner of the gap | Blocking milestone |
|---|---|---|---|
| Fact 聚合/FactRevision 实现 | 在 2026-12-01 证据快照中列出了 Claim 类型和身份分类，但未证明 Fact 聚合/FactRevision 实现；ADR-001 现已提供语义模型（物理 Schema 为 OPEN/DEFERRED） | Architecture Owner | MO-2 |
| Scope 与权限执行一致性测试 | 已存在授权请求和决策类型，但没有列出授权测试 | CRATES/B | MO-2 |
| Event Store 接收一致性测试 | 已列出 EventStore 及其处理类型，但没有列出 Event Store 测试 | CRATES/E | MO-2 |
| SQLite 规范存储一致性测试 | 已列出 SqliteMemoryStorage 和权威 Fence 类型，但没有列出测试 | CRATES/Storage | MO-2 |
| 历史查询行为与时间边界一致性 | 所提供证据没有指出历史查询测试或时间边界一致性测试 | CRATES/Storage | MO-2 |
| 完整的恢复转换审计语义 | 已提供恢复门控，但所提供证据未能证明完整且可审计的生命周期转换契约 | D | MO-2 |

## 21. Phase 2+ 信仰修正与证据撤回契约（Issue #3148）
**状态：** 仅适用于 Phase 2+ / 研究储备的跨 Owner 候选契约。Owner B 负责 `02-domain-model` 协议中的领域语义；Owner D 负责此处所述 Brain 持久化、读路径强制校验与工作进程集成。Owner D 确认及独立审查仍待完成；本文不声称已获得 Owner D 批准。
**阶段一 — 来源保护：** Brain 持久化边界原子提交 `Evidence.availability_state = RETRACTED`、租户 epoch（`retraction_epoch`）与 `RevocationRegistry` 保护、将受影响 `Fact` 完整发现锚定至 `retraction_epoch` 的持久化 `RetractEvent(evidence_id, retraction_epoch)` outbox 传播意图/工作记录及幂等结果；该事务不得枚举或纳入下游 `EvidenceLink`/Fact/Claim 聚合，也不得在事务内执行下游派生图收缩。
**阶段二 — 披露围栏：** 每条 Fact 读取路径（包括缓存、索引、导出与投影）均校验来源可用性、当前 `aggregate_revision`、可见性围栏代数，以及 Owner B 协议定义的租户 epoch 域；校验缺失或不可验证时 fail-closed。必须执行支撑环境数量上限且不得截断；内部重新评估仅允许明确获授权的治理或重新评估参与者在其获授权的 Scope 内执行，且不得发布有效 Fact。
**阶段三 — 收敛：** Brain 工作进程强制执行显式完整发现保证（准入与撤回 epoch 串行化、满足 `lineage_index_watermark >= retraction_epoch` 的水位门控血缘发现，以及索引滞后或不可用时的 fail-closed 重试/权威扫描），幂等消费 outbox，单调推进验证水位，将同级冲突置为 `QUARANTINED`，并持续保留来源保护，直至授权重新评估、有效 V3 Attestation、逐 Fact CAS 与可见性提交全部成功。可见性恢复仅适用于仍有存活支撑的派生 Fact；不得逆转来源 Evidence 撤回，也不得复活已撤回的 ClaimRevision / `FactOutcome::Revoked`。命题重新确立须遵循 `epistemic-and-temporal-semantics.md` §2.1 `ReinstatementLink`，并满足独立授权 `Resolution` 与 `Attestation` 前提。
**边界：** 本节仅为架构契约，不声称已有运行时代码实现或生产一致性，也不改变 Phase 1 Local-first 契约。

## Responsible Owner
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Area | Responsible Owner | Evidence of ownership |
|---|---|---|
| 规范 Memory 身份、不可变版本与生命周期权威 | D | 03-memory-brain/canonical-memory-store.md |
| Claim、Entity、Relation、Evidence 与 Provenance 领域语义 | CRATES/B | 03-memory-brain/memory-brain-guide.md |
| 规范修订版本门面与持久化契约 | CRATES/Storage | crates/memory-store/src/lib.rs |
| Forget 机制、Forget Fence 与恢复权威 | D | 03-memory-brain/forget-fence-operation-and-publication-gate.md |
| 携带 Scope 的引用与权限语义 | CRATES/B | 03-memory-brain/memory-brain-overview.md |
| 事件接收与编译发布边界 | CRATES/E | crates/memory-compiler/src/admission.rs |
| Context 规划与交付边界 | CRATES/G | crates/memory-context/src/delivery_lifecycle.rs |
| Brain CLI 垂直切片集成 | CRATES/CLI | crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs |
| BMCP wire protocol 边界，不属于 Brain 职责 | H Owner | 03-memory-brain/memory-brain-overview.md |
