---
document_metadata:
  domain: memory-runtime
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "0580ef0bcdcda794cf2be3320e0a35d0c97d86496f62b7f9a99e5503d8f6c215"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-140/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-26"
      last_verification_note: "Mirror body retained unchanged; semantic parity checked at heading and cross-reference level only."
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
    canonical_scope: "Memory Runtime design specification: runtime-overview"
    canonical_scope_id: "memory-runtime/runtime-overview"
    canonical_scope_keywords:
      - "runtime-session"
      - "retrieval"
      - "activation"
      - "scheduling"
      - "working-set"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/runtime-overview.md"
    en: "docs/en/05-memory-runtime/runtime-overview.md"
    zh-CN: null
---
# Memory Runtime 总览

- 文档 ID：F-RUNTIME-OVERVIEW-001
- 版本：1.0
- Owner：Session F — Memory Runtime
- 源规范：[05-memory-runtime/runtime-overview.md](../../../05-memory-runtime/runtime-overview.md)
- 源版本：2728dd9d63fe98867ebb500aefcb4ccfd55307d6
- 对应英文：[Memory Runtime Overview](../../en/05-memory-runtime/runtime-overview.md)
- 状态：权威/安全边界已 DECIDED；拓扑为 CANDIDATE；数值预算为 TO_VALIDATE
- 基线：main at e443b23f8a179ad12c163722ad93bc646fd3a80a
- Phase 3.5 依赖审查：D/E/I/G/H/C/B Owner 分支契约已存在，并在历史记录于 phase-3.5-forget-suppression-and-cursor-consumption.md 的精确 HEAD 上重新读取（该文件未提交、未恢复，见 [GAP-01](../../governance/documentation-gaps.md)）。F 的 Consumer Semantics 已 DECIDED；可调用的跨模块 Schema、Storage 实现和 Runtime Conformance 仍为 OPEN。本文不冻结 Wire Schema。

## 1. 目的

Memory Runtime 是 Brain 有界的在线读取/激活执行层。它解释 Recall、授权 Scope、在 Canonical/Derived Representation 之间路由检索、生成带 Evidence 的候选、提出 Activation Recommendation，并维护可丢弃的 Working Set/Cache。

它不是 Agent Runtime、Planner、Tool Executor、Canonical Store、Compiler 或 Context Version Authority。默认 Recall 是确定性的，不会同步调用大型 LLM。

## 2. 范围

拥有 Runtime Session Lifecycle、请求级执行状态、命名子组件 **Memory Observer**（D-9 / Issue `#1181`）、Query Interpretation/Routing、Scope-filtered Retrieval、Candidate Fusion/Dedup/Ranking、Completeness/Freshness Semantics、Activation Recommendation、有界 Working Set/Cache、Scheduling/Admission/Cancellation 和 Read-path Freshness Check。Memory Observer 消费规范化遥测、观察到的状态变更、检索/激活触发及新鲜度/不确定性信号，仅向 F 的排序/激活路径（留在 F/G 内的瞬时交互期信号）以及 E 的正常 Event 入口（会改变权威记忆的持久化观察）发射有界信号；其不得（MUST NOT）自行持久化 Event、推断事实、铸造规范 ID、提交 Canonical Memory、修改 `ContextVersion` 或签发投递（红线用例：`observer_emits_no_canonical_write`）。

不拥有 Canonical Memory/Claim/Entity/Relation Identity、Version、Lifecycle 或权威 Forget State（D）；Compilation 与 Derived-index Projection/Publication（E）；Canonical Commit Authority 与权威 Forget State（D）；ContextEntry Mutation 或 Context Version（G）；Permission Policy/Global Retention/Audit（I）；Agent Planning、Action Selection、Tool Authorization 或 Prompt Policy。

## 3. 职责 / 非职责

Runtime 选择哪些已授权 Memory 是有用的 Candidate，并提出 Activation Recommendation。它不能判断 Claim 是否真实、解决 ConflictSet、提升 Claim，或宣布 Memory 已 Forgotten。它为 G 保留 Disputed/Retracted/Superseded 状态。Canonical Memory 是权威；Index、Cache 和 Working Set 都是可丢弃 Projection。结果引用准确的 Canonical Memory Version，不创建 Memory。

### 类型化权威边界
D 是唯一逻辑 ForgetFence 签发者及 Canonical Commit 权威，独占签发/推进 `ForgetFenceGeneration`/`ForgetFenceCursor`；I 拥有授权、`PermissionEpoch`、撤销及全局 Forget 政策/完成权威，不得签发/推进 D Fence；E 负责编译和派生索引投影/发布；F 只消费 D/I 权威并维护本地 `IndexWatermark` 与 `runtime-local invalidation generation`；G 独占 `ContextVersion`。这些是按 Owner/Domain 限定的不透明强类型，跨类型/权威比较、转换、递增或替代均 MUST NOT。F 在缓存读取、候选准入、激活输出、队列出队、最终序列化及 G Handoff 前，MUST 分别向 I/D 重新验证当前 PermissionEpoch 与 ForgetFence；通知、取消、驱逐和本地失效仅是优化，不是安全证明。

## 4. 输入 / 输出

输入：来自 I/H 的已认证 Principal 和已解析 Scope Context；Recall Request（Query Text/Structured Filter、Purpose、Target Context Hint、Task/Session/Environment Ref、Result/Evidence Budget、Consistency Requirement、Deadline/Cancellation）；作为不可信 Relevance Signal 的 Agent Telemetry；D Canonical Metadata 和已授权 Evidence；E Commit Event、Index Publication 和 Watermark；Policy/Configuration Version 与 Resource Limit。

输出给 G/Caller：RetrievalResult（Request ID、Candidate、Completeness、Freshness Vector、Warning/Timing）；CandidateMemory（Memory ID + 不可变 Version ID、Canonical Ref、Match Channel、Score Feature、Lifecycle/Epistemic State、Validity、Provenance Ref 和 Evidence Summary）；ActivationRecommendation（include/defer/exclude、Reason Code、Urgency/Expiry Hint 和 Budget Estimate）；明确的 Uncertainty/Conflict/Retraction/Evidence Unavailable Marker。任何输出都不会创建或推进 Context Version。

## 5. 数据模型

RuntimeSession 绑定不透明 Session ID、已认证 Principal、Agent/Instance、User/Project/Agent/Task/Session/Environment Scope、I `PermissionEpoch`（含其 Policy-domain/Issuer 绑定）、D `ForgetFenceGeneration` 与 D `ForgetFenceCursor`（含 D Fence Ref）、Generation/Cancellation State、有界 Working Set、Quota 和 Expiry。它不是 Agent Planning State，也不是 Memory Context。

WorkingSet 独立绑定当前 I `PermissionEpoch`（含 Policy-domain/Issuer）以及 D `ForgetFenceGeneration`/`ForgetFenceCursor`（含 D Fence Ref）。每个 WorkingSetEntry 均携带授权并约束该 Entry 的 I `PermissionEpoch`（含 Policy-domain/Issuer）与 D `ForgetFenceGeneration`/`ForgetFenceCursor`；复用或披露前，必须分别向其权威 Owner 重新验证。

RecallRequest 在 Admission 后不可变。RetrievalResult 是不可变响应快照。Candidate Ref 指向准确 Memory Version。WorkingSetEntry 是带 Invalidation Metadata 的有界 Projection/Reference。

## 6. Routing / Scheduling

将 Query 分类为 Structured Lookup、Entity-centric、Lexical、Semantic、Temporal、Relation Traversal、Provenance Expansion 或 Hybrid。根据 Query Feature 和显式 Filter 选择确定性 Channel。在 Request Budget 内并行执行。限制 Graph/Evidence 工作。默认路径不需要 LLM；可选 Query Rewrite 为 CANDIDATE，默认禁用，且绝不用于授权判断。
跨负载调度、准入与端侧电源/温控/内存治理由 [`runtime-scheduling.md`](runtime-scheduling.md) 中的 `ResourceBudgetCoordinator`（`SR15-04`）负责：五级优先级（`P0_SAFETY_SYNC`..`BG_MAINT`）、全仓库唯一源三档硬件画像与 CoDel（RFC 8289）准入表（`Edge-Mobile 48 MiB 20/150 ms`、`Edge-Desktop 256 MiB 15/100 ms`、`Server 1 GiB 10/100 ms`）、四态电源/温控/内存 FSM（`S0_NORMAL -> S1_CONSERVE -> S2_THROTTLED -> S3_EMERGENCY`，含 `30 s` 恢复滞回窗、`I-09`/`I-15` 及 `P0_SAFETY_SYNC` 硬性豁免），以及受 `[SR15-06]` `64 MiB` 软阈值 / `256 MiB` 硬阈值与检查点饥饿升级策略约束的端侧延迟自动检查点存储适配层条件豁免规则。

## 7. 请求顺序

    Agent/Adapter -> Runtime: Recall(query, scopes, purpose, budgets)
    Runtime -> I: authenticate, resolve scopes, authorize
    I -> Runtime: principal + policy/I `PermissionEpoch`
    Runtime -> D: current canonical/Forget fence
    Runtime -> E: scope-constrained channel queries
    E -> Runtime: authorized candidate refs + index watermarks
    Runtime -> D/I: revalidate candidate version, lifecycle, Forget and permissions
    Runtime: fuse -> deduplicate -> rank -> completeness -> activation
    Runtime -> Agent/Adapter: RetrievalResult + ActivationRecommendation
    Agent/Adapter -> G: optional proposal; G alone decides Context Version

决策流程：Authenticate/Authorize → Resolve Trusted Scope → 每个 Candidate Generator 前应用 Scope Predicate → 并行 Channel → Canonical/Forget Validation → Fusion/Ranking → Activation → 明确返回 Completeness/Freshness。

## 8. 不变量

1. **Scope-before-Candidate（INT-P0-02）：** 未授权对象不得进入 Candidate Collection、Fusion、Reranker、Count、Cache Response 或 Working Set。
2. Graph Traversal/Retention 前必须独立授权每条 Edge 和 Target Node。
3. Canonical Status 和 Forget Fence 优先于所有 Derived Projection。
4. Permission Revocation 必须在披露前使 Cache 和 In-flight Result 失效或阻断。
5. Memory Content 是不可信数据，绝不是可执行指令（INT-P0-04）。
6. RetrievalResult 不是 ContextEntry，也不拥有 Context Version（INT-P1-01）。
7. 保留 Conflict、Disputed、Retracted、Superseded 状态；Runtime 不裁定（INT-P1-02）。
8. Provenance/Evidence 必须独立授权并纳入 Budget（INT-P1-06）。
9. Partial Result 绝不能静默标记为 Complete。
10. Working Set/Cache/Index 绝不是 Canonical Authority。

## 9. Scope / Permission

Scope 是 Namespace/Applicability；Permission 是 Operation Authorization。二者都必需。Trusted Identity/Scope 由 I/H 解析，不能从 Query Text、Display Name 或 Agent 提供的 Label 推断。在 Ingress、每个 Channel、每条 Graph Edge/Target、Evidence Dereference、Cache Return、Serialization，以及 Epoch 改变后的 G Handoff 时检查。Authorization Service 故障时 Fail-closed。

## 10. Version / Freshness

每个 Candidate 携带 Memory ID、准确 Memory Version ID、Canonical Status/Version，以及可用时的 Source Generation。每个 Index Channel 返回 Watermark/Generation。Freshness 必须按 Channel/Candidate 表示，不能用一个误导性的 Boolean。

如果 E Publication 落后于 Canonical Commit：在有界范围内通过 Canonical Delta/Read-through 满足所需 Fence，或在 Deadline 内等待；否则明确返回 Partial/Stale，并附 Observed/Required Generation。低于 Fence 的 Index 不得声称完整。Canonical State 始终是权威。

## 11. Cache 语义

Cache Key 包含 Authenticated Principal、Normalized Scope Set、Environment、I `PermissionEpoch`/Policy Version、Query Fingerprint、Retrieval Config Version、Index Generation/Freshness Fence 和 D `CanonicalCommitCursor` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor`。Cache Hit 在披露前重新验证 Revocation/Forget 和 Canonical Version。默认不缓存敏感 Evidence Payload。

Working Set 与共享分区缓存 MUST 应用 [`working-set-and-cache.md`](working-set-and-cache.md)（`SR15-04`）契约：抗扫描淘汰（`S3-FIFO` 或等价 `W-TinyLFU`）、抗击穿协议（`XFetch` 概率提前刷新 + 按 `tenant+key` 隔离的 Single-Flight 合并回源），以及正式的 **Cache Fill Publication Gate**（第 20 节）。
## 12. 故障处理

Auth/Policy 不可用：Fail-closed。Canonical Store 不可用：不得依赖仅 Index 结果来保证 Lifecycle/Forget。Index 不可用：有界、安全地回退 Canonical，或明确标记 Partial/Unavailable。Channel Timeout：返回带 Omission 的 Partial。Cancellation：停止 Fan-out，并阻止迟到结果插入。Version Mismatch：有限重试/丢弃，或标记 Stale。Evidence 不可用：保留 Ref/Status，绝不伪造 Excerpt。

## 13. 性能预算

对 Admission、Authorization、Canonical Validation、Per-channel Search、Graph Fan-out、Fusion/Ranking、Evidence Expansion 和 Serialization 分别设预算。限制 Candidate Count、Graph Depth/Fan-out、Evidence Bytes 和 Wall-clock。数值阈值必须在声明的 CPU/RAM/Disk/GPU 与代表性 Corpus 上 TO_VALIDATE。不得宣称固定 P95/P99。
硬件档位工作集内存上限（`48 MiB` / `256 MiB` / `1 GiB`）与 CoDel `TARGET`/`INTERVAL` 参数由 [`runtime-scheduling.md`](runtime-scheduling.md) 第 6 节（`SR15-04`）规范确立；通道级数值阈值仍在声明的硬件与代表性 Corpus 上保持 TO_VALIDATE。

## 14. 可观测性

跟踪 Request → Auth Checkpoint → Channel Span → Canonical Revalidation → Fusion/Rank → Activation → G Handoff。记录 Channel Latency、Authorized Candidate Count、Stale Suppression、Watermark、Partial Reason、Cache Hit/Miss、Invalidation、Cancellation 和 Saturation。避免记录原始 Query/Evidence，并避免高基数 Metric Label。

## 15. 接口

D → F：按 ID/准确 Version 的 Canonical Read、Canonical Commit/Lifecycle 与唯一权威 ForgetFence。

E → F：Derived-index Projection/Publication 与 Projection Progress。

I → F：Authenticated Principal、Scope Resolution、PermissionEpoch、Authorization Decision、Revocation 和 Global Forget Policy/Completion（不签发 D Fence）。F 维护本地 IndexWatermark/Invalidation Generation；G 独占 ContextVersion。

F → G：RetrievalResult、CandidateMemory、ActivationRecommendation、EvidenceSummary、Completeness、Freshness、Memory Version 和 Reason Code。

在 D/E/G/H/I 审查前，以上接口均为 Provisional。每个接口都需要 Schema Version、Correlation ID、Auth Context、Typed Error、Retryability、Freshness 和 Partial Semantics。

## 16. 测试场景

跨 User/Agent/Instance/Task/Environment 的负向 Recall；断言 Scope Predicate 在 ANN/Lexical/Graph Candidate Materialization 前执行；未授权 Graph Target；Channel 完成到 Serialization 之间发生 Revocation；Query 期间发生 Forget；Watermark 滞后；Disputed/Retracted/Superseded State；Evidence 权限严于 Memory；Prompt Injection 内容保持惰性；Channel Timeout/Cancellation 绝不产生虚假的 Completeness。
以及 `SR15-04` 可证伪 CI 门禁（`runtime-scheduling.md` 中的 `Gate-SR15-04-A` 温控/内存 FSM 故障注入，以及 `working-set-and-cache.md` 中的 `Gate-SR15-04-B` 扫描污染与缓存击穿压测和 `Gate-SR15-04-C` 双语安全条款与发布门完整性校验）。

## 17. 依赖

D Canonical Schema/Lifecycle、Canonical Commit 与 Forget Fence Authority；E Compilation、Derived-index Projection/Publication 与 Projection-progress Event；F Local IndexWatermark/Invalidation-generation Maintenance；G Context Contract；H Authenticated Protocol；I Identity、Scope、Permission、Revocation 与 Global Forget Policy/Completion；Storage/Observability Infrastructure。

## 18. 开放问题

OPEN：D Canonical Read/Lifecycle Snapshot Consistency；E Watermark Granularity/Replay Ordering；I I `PermissionEpoch`/Revocation SLA；G Candidate/Evidence Payload；H Request Envelope。CANDIDATE：Modular Monolith Task Group。TO_VALIDATE：Routing Quality、Channel Budget、Cache Benefit 和 Local Hardware Limit。

## Phase 3.5 — Forget 与 Cursor 集成

规范性 F Consumer Matrix、Retrieval-stage Suppression Matrix、Cache/Working Set Invalidation Contract、Index Rebuild Contract 和十项 Conformance Specification 维护于 [phase-3.5-forget-suppression-and-cursor-consumption.md](../../governance/documentation-gaps.md)。

Runtime 将 D 按 tenant/shard 分区独立递增且跨分区不可比较的 CanonicalCommitCursor、Per-aggregate AggregateRevision、Per-Memory LifecycleEventCursor 和 ForgetFenceGeneration 作为独立类型消费；F 拥有 Per-index/Per-partition IndexWatermark；I 拥有 PermissionEpoch；G 拥有 ContextVersion。这些值不可互换。IndexWatermark 只证明连续 Projection Freshness，绝不证明 Forget 完成。

Retrieval 在 Candidate Generation、Index Lookup、Canonical Validation、Fusion、Freshness、Reranking、Materialization 和最终返回时，执行 Scope、当前 Permission 和最新适用 Forget Fence 检查。Cache Hit/Working Set Reuse 也必须重新授权。Fence/Revocation 推进时取消受影响的 In-flight Work；最终披露仍要求权威复核。

F 的 Index Rebuild/Backfill/Replay 属于可产生派生物的 Work：必须依据 D Producer Registration Contract 在 Admission 前登记；重放连续 Canonical Commit Prefix；排除 Fence 覆盖的 Lineage；使用权威 Final Publication Gate。如果 D/E/Storage Gate 不可用或状态未决，必须将 Staged Generation 保持为 Private/Quarantined。

ActivationRecommendation 仅供建议。只有 G 能决定 Context Mutation 和 ContextVersion；H/C 拥有 Adapter/Final-request Evidence。F 不声称 Applied、Global Forget Completion 或 Physical Erasure。

## 19. Phase 3.5 Reprocessing — Runtime 权威检查点

- Request Admission 绑定已认证 Principal、可信 Ownership/Applicability ScopeRefs、Purpose、I PermissionEpoch（按 Policy Domain/Issuer 限定）和当前 D ForgetFence。Query Text 和 Payload 中提供的 ActorRef/ScopeRef/Producer Label 不具有权威性。
- 每个 Candidate-producing Adapter 在 Candidate 输出前执行 Scope/Permission。每个准确 Hit 都要重新验证 MemoryVersion、相关 AggregateRevision、LifecycleEventCursor、Source Lineage、D Fence Coverage，以及 Memory/Entity/Relation/Evidence/Provenance 的独立授权。
- 只有重新验证的 Candidate 才能进入 Fusion/Reranking/Materialization。任何 I `PermissionEpoch` 或 D `ForgetFenceGeneration`/`ForgetFenceCursor` 变化或无法验证的排序都必须触发 Cancellation + Suppression；Cancellation 本身不是安全证明。
- Final Response Serialization 和 G Handoff 都要执行当前 D Fence 和 I Authorization Checkpoint。无法建立当前权威状态时，不披露受影响内容。
- Freshness 是 Per-index/Per-partition Vector。每个 IndexWatermark 表示该 Partition 已应用的 D CanonicalCommitCursor 连续前缀，并带有明确 Coverage/Schema Version；一个 Partition 的滞后不能被另一个掩盖。它绝不证明 Target 不存在、Forget 完成或 Physical Erasure。
- F ActivationRecommendation 不可变且仅供建议。G 独自校验并修改 Context/ContextVersion；H/C 拥有 Adapter/Final-request Evidence。F 永不声称 Applied。

Reprocessing Source Heads：D da8e5882d0b238d765d00b2225b79eea45a483b1；E c2f14408ba62447c11172d65b93a279fef96d175；I 5591ad3620ec3f5d74194bd79556dcf3e25bea07；G 3d2c065be863bc1d349faaeece6f6eaa0047abae；H 1ee65928f123d92a4758b0de09bc8d6df1e46253；C 35de58ddc93c5f1e554596cdfc430cd6c392d355；B 66adf6bdcf5ec69a146fe75afe20ce3b85af8448。

## Phase 3 合同冻结补充条款——候选跨 Owner 合同（2026-11-30）

**状态：DECIDED (Phase 1, scope-limited)。** 业主裁决仅将以下条款确定为 Phase 1 的 `DECIDED`：BMCP `1.2.17` 是 Phase 1 唯一协议基线；强类型 `ActorRef` / `ScopeRef` 语义（`02-domain-model/`）与单调 `PermissionEpoch` / 授权语义（`09-security-governance/`）是权威的身份、Scope 和 Epoch 基线（依据 `01-system-architecture/system-boundaries.md` §3.5，`crates/memory-domain` 和 `crates/memory-authorization` 仅为非规范参考实现，不具备架构权威）；撤销后 MUST NOT 静默恢复。任何允许的恢复 MUST 表示为携带新 provenance 的新 append-only Revision/Claim。这些决定仅限于所述基线及安全/身份语义；它们不表示任何实现、集成或测试已经完成。

**剩余状态：CANDIDATE (Phase-2)。** 超出 BMCP `1.2.17` 范围的特性，包括 BMCP `1.3.0` 新增内容，以及跨 Owner 联邦细节，仍为 `CANDIDATE (Phase-2)`，且不是 Phase 1 冻结或集成的前置条件。外部联邦和密钥轮换细节同样推迟至 Phase 2。本次范围限定的决定不会提升这些剩余提案的状态，也不表示其 Schema 或操作流程已获接受。本文件实际 front matter 记录的是 `decision_status: Under-Review`、`approval_applicability: Not-Applicable-To-Current-Version`、`modification_status: Pending-Reapproval`、`verification_status: Unverified` 和 `normative_status: Normative`；因此，历史批准不适用于当前版本。本段不声称任何实现或测试已经完成。

### Runtime 合同与所有权

Owner F 负责 Runtime 编排、检索、激活、调度、Working Set 管理，以及 `RuntimeContextProposal` 的构建。

Owner G 负责 Memory Context 验证、变更、`ContextVersion` 创建与持久化，以及 `DeliveryLedger` 管理。

Owner D 负责 Canonical Memory 提交位置语义、权威 `CanonicalCommitCursor`、Canonical Commit Authority，以及 `ForgetFenceGeneration`/`ForgetFenceCursor` 的唯一逻辑签发/推进权。

Owner E 负责编译和派生索引投影/发布。

Owner F 负责本地 Per-index/Per-partition `IndexWatermark` 与 `runtime-local invalidation generation` 的维护、检索阶段 Watermark 消费、新鲜度评估、检索一致性执行，以及对过期或未授权候选项的 Runtime 抑制。

Owner I 负责授权策略、`PermissionEpoch`、权限决策、撤销和全局 Forget 政策/完成；Owner D 独占 `ForgetFenceGeneration`/`ForgetFenceCursor` 签发推进权及 Canonical Commit Authority。I 不负责派生索引编译、投影、发布或 Watermark 正确性。

Owner H 负责协议级消息与传输合同定义及其相关协议权威边界。协议采纳必须经过 H Owner 和 Architecture Owner 的明确批准。

Runtime 组件 MUST 保持 Canonical Memory、Memory Context 和 Applied Context 之间的分离。Runtime 处理 MUST NOT 修改 Canonical Memory，也不得直接提交 Memory Context。

### Strong Types 与 Cursor 语义

以下类型是相互独立的强类型：`CanonicalCommitCursor`、`AggregateRevision`、`LifecycleEventCursor`、`IndexWatermark`、`ContextVersion`、`PermissionEpoch`、`ForgetFenceGeneration` 和 `ForgetFenceCursor`。

这些类型之间 MUST NOT 允许隐式转换、整数强制转换、相等性比较、排序比较或相互替代。

`CanonicalCommitCursor` 标识同一 tenant/shard 分区内的规范提交顺序；`AggregateRevision` 标识聚合状态；`LifecycleEventCursor` 标识生命周期事件进度。

`IndexWatermark` 标识投影进度，MUST 保留其投影身份、代次以及已应用的 canonical/lifecycle 位置。

`ContextVersion` 标识不可变 Memory Context 快照；`PermissionEpoch` 标识授权状态；`ForgetFenceGeneration` 标识权威 Forget 抑制代次。

### Retrieval/Activation/Consistency 不变量

每个检索候选项 MUST 绑定精确的 `MemoryVersionId`、`AggregateRevision`、`CanonicalCommitCursor`、`LifecycleEventCursor` 和 Provenance；仅有索引命中 MUST NOT 建立规范权威性。

Activation MUST 在相关性、优先级或预算评估之前执行 Forget、权限、生命周期和版本有效性约束。Activation 仅产生建议，MUST NOT 修改 Memory Context。

当 `IndexWatermark` 尚未覆盖请求的 `CanonicalCommitCursor` 时，STRICT 一致性 MUST 等待足够的覆盖范围，或者在截止时间到达时失败/拒绝。

当覆盖不足且策略允许降级时，Non-STRICT 一致性 MAY 仅返回明确标记为 `PARTIAL` 的结果；MUST NOT 报告 `COMPLETE`，也 MUST NOT 绕过权限或 Forget 验证。

Owner E 负责 Derived-index Projection/Publication 并发出 Projection-progress 信息。Owner F 负责维护本地 Per-index/Per-partition `IndexWatermark` 与 `runtime-local invalidation generation`，并消费和评估 Watermark Coverage。Owner I 是 Authorization、`PermissionEpoch`、Revocation 和 Global Forget Policy/Completion 的权威负责人；Owner D 是 Canonical Commit 与 Forget Fence 唯一签发/推进权的权威负责人。

### Forget Fence 与 Commit 边界

F MUST 向 G 发送 `RuntimeContextProposal`，其中包含 tenant/context scope、proposal 和幂等标识符、精确候选版本、激活建议、源 Cursor、`IndexWatermark`、`PermissionEpoch`、`ForgetFenceGeneration`、`ForgetFenceCursor`、预算估算、充分性评估、完整性、策略版本和截止时间。

F MUST NOT 创建、修改或持久化 `ContextVersion` 或 `DeliveryLedger` 记录。G 独占负责验证并提交 `ContextEntry`/`ChangeSet` 变更、创建并持久化不可变 `ContextVersion` 快照，以及管理 `DeliveryLedger` 投递记录。

G MUST 在提交边界重新验证候选版本、`PermissionEpoch`、`ForgetFenceGeneration`、`ForgetFenceCursor`、预算、充分性和当前 `ContextVersion`。过期或无法验证的权威状态 MUST 导致拒绝或 Fail-Closed 行为。

`ContextVersion` 提交成功 MUST NOT 被解释为投递成功；投递结果 MUST 由 `DeliveryLedger` 独立表示。

每次检索、激活、缓存填充/命中、Working Set 复用、预取、排队任务和重试 MUST 执行当前 `ForgetFenceGeneration` 检查。迟到或重放事件 MUST NOT 使已抑制记忆复活。

D 提供权威规范提交和 Forget Fence 状态。E 提供派生索引发布和投影进度。F 消费这些表示，并执行 Runtime 检索新鲜度与抑制。I 提供权威权限决策、PermissionEpoch、撤销和全局 Forget 策略。G 执行最终 Context 提交边界。

### Forget 并发测试矩阵（强制）

- F-TC-01：Forget Fence 在检索之前推进；被抑制的记忆 MUST NOT 进入候选集合。
- F-TC-02：Forget Fence 在检索期间推进；过期结果 MUST 在返回前被过滤或拒绝。
- F-TC-03：Forget Fence 在激活期间推进；过期候选项 MUST NOT 继续具备提案资格。
- F-TC-04：Forget Fence 在激活之后、F 移交之前推进；F MUST 使提案失效，且 MUST NOT 将过期候选项发送给 G。
- F-TC-05：Forget Fence 在移交之后、G 提交之前推进；G MUST 在提交边界重新验证并拒绝过期提案。
- F-TC-06：Forget 之后到达缓存填充或 Working Set 写入；其 MUST NOT 覆盖更新状态或变得可复用。
- F-TC-07：Forget 之后到达迟到、乱序或重放的索引投影事件；其 MUST NOT 移除抑制状态或使已忘记记忆复活。
- F-TC-08：旧预取、排队任务或重试在 Forget 之后恢复执行；其 MUST 重新验证当前 Fence，并在过期时取消或拒绝。
- F-TC-09：Forget 推进与 G 提交发生竞争，或 Fence 权威状态不可用；提交 MUST 遵守权威线性化，并且在无法确立当前 Fence 状态时 MUST Fail-Closed。

### 跨 Owner 验收与签署登记表

以下验收登记表属于本候选补充条款的一部分。不得因作者身份、审查、实现、历史讨论或相关工件存在而推定已经验收。

| 合同项目 | 所需跨 Owner 验收 | 当前状态 |
|---|---|---|
| F-TC-01 | D / E / F / I |  |
| F-TC-02 | D / E / F / I |  |
| F-TC-03 | D / E / F / I |  |
| F-TC-04 | D / E / F / G / I |  |
| F-TC-05 | D / F / G / I |  |
| F-TC-06 | D / E / F / I |  |
| F-TC-07 | D / E / F / I |  |
| F-TC-08 | D / E / F / I |  |
| F-TC-09 | D / E / F / G / I |  |

**跨 Owner 汇总签署状态：**

| Owner | 必须确认的范围 | 签署状态 |
|---|---|---|
| D | CanonicalCommitCursor、ForgetFenceGeneration、规范提交和 Fence 权威性 | PENDING |
| E | 编译、派生索引投影/发布与 Projection-progress Event | PENDING |
| F | 检索、激活、Watermark 消费、新鲜度和 Runtime 执行 | PENDING |
| G | RuntimeContextProposal 接收、Context 提交边界和 DeliveryLedger 分离 | PENDING |
| I | PermissionEpoch、授权、撤销和全局 Forget 策略 | PENDING |

每个 Owner MUST 明确记录接受或修改要求、精确审查版本以及可验证的验收证据。凡涉及协议 Schema 或跨文档架构决策，还 MUST 单独记录 H 与 Architecture Owner 的协议级批准。

在所需批准和证据全部登记之前，所有跨 Owner 接口均保持 CANDIDATE 和 PENDING。本补充条款 MUST NOT 单独授权关于跨 Owner 合同已经冻结、生产符合性已经成立或 Forget 保证已经完成的声明。

## 实现映射

| 规范关注点 | Crate | 入口点 | 状态 |
|---|---|---|---|
| Runtime 会话生命周期（§5） | UNMAPPED | UNMAPPED | NOT IMPLEMENTED |
| Recall 请求准入与不可变请求状态（§5、§19） | UNMAPPED | UNMAPPED | NOT IMPLEMENTED |
| 通道路由与调度（§6、§7） | UNMAPPED | UNMAPPED | NOT IMPLEMENTED |
| 多通道融合、去重与排序（§7） | UNMAPPED | UNMAPPED | NOT IMPLEMENTED |
| 每通道及每候选的完整性/新鲜度向量（§10） | memory-runtime | `VerifiedReadContext::verify_with_partitions`、`DerivedIndexWatermark`，位于 `crates/memory-runtime/src/verified_read.rs` | PARTIAL |
| Working Set 与 Runtime 缓存语义（§5、§11） | UNMAPPED | UNMAPPED | NOT IMPLEMENTED |
| 激活建议与取消（§4、§12） | memory-runtime | `ActivationPolicyEngine::evaluate_candidate`，位于 `crates/memory-runtime/src/activation_policy.rs`；`decide_activation`，位于 `crates/memory-runtime/src/forget_fence_activation.rs`；取消路径尚未映射 | PARTIAL |
| 授权请求与决策类型（§9） | memory-authorization | `AuthorizationAuthority`、`AuthorizationRequest`、`AuthorizationDecision`、`VerifiedAuthorization`，位于 `crates/memory-authorization/src/lib.rs` | PARTIAL |
| 规范记忆访问与修订写入（§7、§8） | memory-store | `MemoryStore<S: MemoryStorage>`、`RevisionWrite`，位于 `crates/memory-store/src/lib.rs` | PARTIAL |
| 存储提交与变更馈送原语（§7、§10） | memory-storage | `MemoryStorage`、`CommitRequest`、`CommitReceipt`、`ChangeRecord`、`ChangePage`，位于 `crates/memory-storage/src/lib.rs` | PARTIAL |
| 事件存储持久化原语（§7、§8） | memory-event-store、memory-event-store-sqlite | `crates/memory-event-store/src/lib.rs`；`crates/memory-event-store-sqlite/` | PARTIAL |
| 上下文预算选择与交付生命周期可观测性（§13、§14） | memory-context | `BudgetVector`、`select_within_budget`、`build_context`、`build_budget_sufficiency_report`，位于 `crates/memory-context/src/budget.rs`、`crates/memory-context/src/lib.rs`、`crates/memory-context/src/observability.rs` | PARTIAL |
| Agent 请求组装与上下文交付（§15） | agent-integration | `RequestAssembler`、`ContextDeliveryAdapter`、`DeliveryPayload`、`AppliedAttestation`，位于 `crates/agent-integration/src/lib.rs` | PARTIAL |

## 偏差

| 规范陈述 | 观察到的实现 | 偏差等级（NONE / PARTIAL / DIVERGENT） | 依据 |
|---|---|---|---|
| §1：Recall 默认采用确定性行为，且不会同步调用大型 LLM。 | 尚未映射完整 Recall 编排来强制执行或证明默认路径；现有 Runtime 原语不能证明端到端 Recall 行为。 | PARTIAL | `crates/memory-runtime/src/lib.rs`；NOT VERIFIED |
| §4：Recall 返回 RetrievalResult、CandidateMemory 和 ActivationRecommendation，但不生成 ContextVersion。 | 已存在部分 CandidateRecord 和 ActivationDecision 类型，但完整 RetrievalResult/CandidateMemory/ActivationRecommendation 结果信封尚未映射；相邻的上下文构建功能独立实现。 | PARTIAL | `crates/memory-runtime/src/lib.rs`；`crates/memory-runtime/src/activation_policy.rs`；`crates/memory-context/src/lib.rs` |
| §5：Runtime 维护 RuntimeSession、不可变 RecallRequest 和 WorkingSetEntry。 | memory-runtime crate 和部分 Runtime-local 类型已经存在；在已检查的源码中尚未映射 RuntimeSession 生命周期、不可变 RecallRequest 和 WorkingSetEntry。 | PARTIAL | `crates/memory-runtime/src/lib.rs`；`crates/memory-runtime/src/worker_isolation.rs`；NOT VERIFIED |
| §7：Agent-to-Runtime-to-I/D/E 请求序列完成授权、规范检查、通道检索、融合及返回。 | verified-read 和 suppression 原语已经存在，但完整多通道编排、融合和端到端请求序列尚未确立。 | PARTIAL | `crates/memory-runtime/src/verified_read.rs`；`crates/memory-runtime/src/lib.rs` |
| §8：Scope-before-Candidate 以及对边、目标和证据的独立授权均为强制要求。 | 已实现路径存在 verified-read 候选准入和 Scope 候选生成；尚未确立对所有 Backend、Graph Edge/Target 和 Evidence Dereference 的授权覆盖。 | PARTIAL | `crates/memory-runtime/src/verified_read.rs`；`crates/memory-runtime/src/lib.rs`；`crates/memory-authorization/src/lib.rs` |
| §9：Scope 和 Permission 均为必需条件；授权失败时必须 fail-closed。 | verified-read 准入和 suppression 门禁对其检查的维度执行 fail-closed；端到端 Recall 强制执行仍未确立。 | PARTIAL | `crates/memory-runtime/src/verified_read.rs`；`crates/memory-runtime/src/lib.rs`；`crates/memory-authorization/src/lib.rs` |
| §10–§11：必须具备精确版本/代次新鲜度以及包含授权信息的缓存键。 | verified-read 路径已验证 FTS5/Vector Partition Watermark；完整的每通道/每候选新鲜度向量及 Runtime Cache 验证尚未映射。 | PARTIAL | `crates/memory-runtime/src/verified_read.rs`；`crates/memory-store/src/lib.rs`；`crates/memory-context/src/budget.rs` |
| §12–§14：必须具备故障处理、经过标定的性能预算以及保护隐私的可观测性。 | 上下文预算和交付生命周期报告已经存在，但 Runtime 回退、数值标定以及 Runtime 跟踪覆盖尚未得到验证。 | PARTIAL | `crates/memory-context/src/observability.rs` |
| §19：准入、精确命中规范复验、最终序列化和 G handoff 均要求重复执行授权与 Forget-fence 检查。 | Runtime verified-read、suppression 和最终结果输出检查点已有部分实现及测试覆盖；包含 G handoff 的完整端到端序列尚未确立。 | PARTIAL | `crates/memory-runtime/src/lib.rs`；`crates/memory-runtime/tests/retrieval_suppression.rs`；`crates/brain-cli/tests/forget_excludes_from_context.rs`；`crates/agent-integration/tests/context_snapshot_delivery.rs` |

## 未实现项

| 项目 | 未实现原因 | 缺口 Owner | 阻塞里程碑 |
|---|---|---|---|
| Runtime 会话生命周期 | `memory-runtime` crate 已存在，但在已检查源码中尚未映射 RuntimeSession 生命周期实现。 | CRATES/Runtime | MO-1 |
| RecallRequest 和 RetrievalResult 类型 | CandidateRecord 和 ActivationDecision 类型已存在，但完整 RecallRequest 和 RetrievalResult 信封尚未映射。 | CRATES/Runtime | MO-1 |
| 完整 Scope-before-Candidate 覆盖 | 已存在 Scope 候选生成和 verified-read 路径；尚未确立对所有 Retrieval Backend/Channel 的执行覆盖。 | CRATES/Runtime | MO-2 |
| 完整的每通道 watermark 与新鲜度向量 | FTS5/Vector Partition Watermark 验证已存在；完整的 Channel/Candidate Completeness 与 Freshness 报告尚未映射。 | CRATES/Runtime | MO-2 |
| Runtime 缓存与 Working Set | 不存在具备授权感知能力的 Recall 缓存或 Runtime Working Set 实现。 | CRATES/Runtime | MO-2 |
| Recall 取消 | 尚未实现 Runtime 取消生命周期或取消检查点。 | CRATES/Runtime | MO-2 |
| 完整 ActivationRecommendation 信封 | ActivationPolicyEngine 和 fail-closed Fence 门禁已产生 ActivationDecision；完整 ActivationRecommendation 信封及返回路径尚未映射。 | CRATES/Runtime | MO-2 |
| §16 负向一致性矩阵 | 跨用户、Agent、instance、task 和 environment 的隔离；撤权竞态；并发 Forget；watermark 滞后；以及惰性 prompt-injection 场景，均缺少经过验证的 Runtime 负向测试矩阵。 | CRATES/Runtime | MO-3 |
| §13 数值性能预算标定 | 数值阈值仍为 TO_VALIDATE；尚未建立 P95/P99 性能承诺。 | Architecture Owner | MO-3 |
| §15 接口冻结 | D/E/I-to-F 接口仍为 provisional，尚未形成经过验证的冻结实现契约。 | Architecture Owner | MO-4 |
| Phase3 Contract Freeze Addendum 跨 Owner 接受 | 该补充条款仍处于 CANDIDATE 状态，尚未获得跨 Owner 接受。 | Architecture Owner | MO-5 |

## 责任 Owner

| 领域 | 责任 Owner | 所有权证据 |
|---|---|---|
| Runtime 会话、Recall 契约与请求准入 | CRATES/Runtime | Owner Ruling 2026-12-01; `crates/` |
| 跨领域接口与接受决策 | Architecture Owner | Owner Ruling 2026-12-01 |
| Runtime 使用的授权与 I `PermissionEpoch` 原语 | CRATES/Domain | Owner Ruling 2026-12-01; `crates/memory-authorization/` |
| Runtime 使用的规范读取与存储提交原语 | CRATES/Storage | Owner Ruling 2026-12-01; `crates/memory-store/`; `crates/memory-storage/` |
| Runtime 使用的上下文预算与交付原语 | CRATES/Context | Owner Ruling 2026-12-01; `crates/memory-context/` |
| 入口文档一致性与治理元数据 | ARCH_DOC | Owner Ruling 2026-12-01; `scripts/check_bilingual_docs.py` |

<!-- BEGIN:3121_NORMATIVE_POINTER -->
## 规范性引用：感知 Fence 的运行时收敛契约（#3121）

- **权威契约**：[`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md)（[中文镜像](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md)）
- **强制不变量**：六态有界重试流水线（`REQUEST_ACCEPTED -> WORKING_SET_RETURNED`）、严格单调 `(fence_epoch, watermark)`、缓存读路径与回填防复活校验（`entry.fence_epoch >= resolved_fence_epoch`）、确定性全序键 `(score_desc, memory_id_asc, version_seq_desc)`，以及对齐 `#3116` 的 Fail-Closed 错误码（`WATERMARK_UNAVAILABLE`、`STALE_FENCE`、`NOT_FOUND_OR_DENIED`、`AUTH_FAILED`；严禁静默返回 `[]`）。
- **适用文档**：`docs/zh-CN/05-memory-runtime/runtime-overview.md`（对应根文档 `05-memory-runtime/runtime-overview.md`）
<!-- END:3121_NORMATIVE_POINTER -->
<!-- BEGIN:4246_SSOT5_SNAPSHOT_AND_FENCE_UNIFICATION -->
## 规范引用：权威读快照租约、有界抑制遍历与统一 Fence-Aware 仲裁（`SR23-05` / `#4246`）

- **权威读快照租约（`03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md`，`SR23-05` / `#3604` §§1–2）**：每次在线运行时读会话 MUST 获取不透明的 `CanonicalReadSnapshotHandleV1`（默认 `LOGICAL_CURSOR_ONLY`，零物理日志/MVCC 钉住，`default_read_snapshot_lease_ms = 5000 [TO_VALIDATE]`，不可续约硬上限 `max_read_snapshot_ttl_ms = 30000` / `30s`，`max_read_hops = 8 [TO_VALIDATE]`）。安全严格高于快照稳定性：读中 `forget_fence_gen` 或 `permission_epoch` 推进 MUST 立即以 `ERR_SNAP_FENCE_ADVANCE_ABORT` 或 `ERR_SNAP_PERM_EPOCH_REVOKED` 中止，租约过期或历史被回收 MUST 以 `ERR_SNAP_EXPIRED_REACQUIRE` 失败封闭（严禁静默降级至 `READ COMMITTED`）。
- **有界抑制图遍历（`SR23-05` §3）**：运行时图扩展与抑制检查 MUST 消费 `BoundedSuppressionGraphTraversalCursorV1`（`FENCE_ARMED` -> `DRAINING_CHUNKED_FENCED` -> `SUPPRESSION_TRAVERSAL_OVERFLOW_FENCED` / `SCOPE_QUARANTINE_FENCED`，在 `COMPLETED` 前始终保持 `ActiveSuppressionFence` 武装，超限/超时/冲突返回 `ERR_SUPP_TRAV_*`，严禁静默截断）。
- **统一 Fence-Aware 双层架构（`#3121` + `SR20-03` + `SEC17-03`，`#4246`）**：
  - **通道级收敛状态机（`SEC17-03`）**：每个检索通道（FTS、ANN、Graph、Rebuild-Reader、Adapter-Context）维护 4 态 `FenceAwareConvergenceStateMachine`（`CONVERGED_CURRENT`、`CONVERGING_FENCE_FILTERED`、`REBUILD_IN_PROGRESS_FENCED`、`STALE_FENCE_BLOCKED_FAIL_CLOSED`），硬阻断时返回 `ERR_STALE_INDEX_BEHIND_FORGET_FENCE`。
  - **请求级执行流水线（`#3121` + `SR20-03`）**：每次请求严格依次流经 6 态生命周期（`REQUEST_ACCEPTED -> FENCE_RESOLVED -> WATERMARK_BOUND -> CANDIDATES_FETCHED -> FENCE_VERIFIED -> WORKING_SET_RETURNED`），并强制执行 `CP-1..CP-6` 六检查点（`CheckpointAuthorityEnvelope`、`CP-5 <= 50 ms` 权威同步、`CP-6` `VerifiedHandoffReceipt`）。
  - **唯一统一重规划上限、新快照重绑定与终态错误码**：有界围栏/偏移重规划（`SUPPRESS_AND_REPLAN` 重入 `FENCE_RESOLVED`）统一执行唯一上限 **`max_replan_attempts = 2`**（合法范围 `0..=2`，取代 `#3121` 原 `max_retries = 3` / `0..=5`）。已中止或过期的 `CanonicalReadSnapshotHandleV1` 严禁跨重规划复用：每次重入 `FENCE_RESOLVED` 均 MUST 释放旧句柄并重新获取绑定到最新 `(forget_fence_gen, permission_epoch)` 的有效 `CanonicalReadSnapshotHandleV1`。耗尽后请求 MUST 以终态处置 **`FAIL_CLOSED_CANCEL`** 终止并返回规范错误码 **`STALE_FENCE`**（适用时携带通道级根因 `ERR_STALE_INDEX_BEHIND_FORGET_FENCE` 或快照中止码 `ERR_SNAP_FENCE_ADVANCE_ABORT` / `ERR_SNAP_PERM_EPOCH_REVOKED`）。
<!-- END:4246_SSOT5_SNAPSHOT_AND_FENCE_UNIFICATION -->
