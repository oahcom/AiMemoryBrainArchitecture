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
        value: "b67f491279e6cdf58dbdef20a6a10ed88e08234dfa8dd0d64a46e57376fdc8db"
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
    canonical_scope: "Memory Runtime design specification: retrieval-engine"
    canonical_scope_id: "memory-runtime/retrieval-engine"
    canonical_scope_keywords:
      - "recall"
      - "routing"
      - "fusion"
      - "ranking"
      - "completeness"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/retrieval-engine.md"
    en: "docs/en/05-memory-runtime/retrieval-engine.md"
    zh-CN: null
---
# Memory Retrieval Engine（记忆检索引擎）

> - 源文档：`05-memory-runtime/retrieval-engine.md`
> - 源版本：32c6638bd8ff59b76e2f2ba6e4b609b0154b5f38

- 文档 ID：F-RETRIEVAL-001
- 版本：1.0
- Owner：Session F — MR-01
- 源分支：session-f-memory-runtime
- 源 Blob：1fbfc0ff07b66c0ff68c3cea5271261c9d7fc0af
- 对应英文：[Memory Retrieval Engine](../../en/05-memory-runtime/retrieval-engine.md)
- 状态：安全语义已 DECIDED；Routing/Fusion 为 CANDIDATE；Scoring/Latency 为 TO_VALIDATE
- Phase 3.5 契约说明：D/E/I/G/H/C/B 候选契约已存在于各自 Owner Branch，并已为本次 Reprocessing 重新读取。F 消费这些类型化语义，但不冻结跨模块 Schema，也不声称实现已 Conform。

## 1. 目的

从异构表示中检索已授权、当前有效、带 Evidence 的 Memory Candidate。Retrieval 不等于 Vector Similarity，也不会自行激活 Context。

## 2. 范围

包括 Query Interpretation、Channel Routing、受 Scope 约束的 Candidate Generation、Canonical Revalidation、Hybrid Fusion、Deduplication、Evidence-aware Ranking、有界 Graph Expansion 和 Completeness Reporting。

不包括 Canonical Persistence/Lifecycle、Index Construction/Publication、Conflict Adjudication、Context Editing 和 Agent Planning。

## 3. 职责 / 非职责

Runtime 负责执行计划、Retrieval/Activation 编排和 Candidate Response。D 拥有 Canonical Commit Authority，并且是 `ForgetFenceGeneration`/`ForgetFenceCursor` 的唯一逻辑签发/推进者。E 负责编译和 Derived-index Projection/Publication。I 拥有 Identity、Authorization、`PermissionEpoch`、Revocation 和 Global Forget Policy/Completion，且 MUST NOT 签发/推进 D 的 Forget Fence。F 消费 D/I 权威并维护本地 Per-index/Per-partition `IndexWatermark` 与 `runtime-local invalidation generation`；G 独占 `ContextVersion`。Runtime 不能从 Index Metadata 推断授权，也不能解决 Disputed Claim。

### 类型化权威边界
D 是唯一逻辑 ForgetFence 签发者及 Canonical Commit 权威，独占签发/推进 `ForgetFenceGeneration`/`ForgetFenceCursor`；I 拥有授权、`PermissionEpoch`、撤销及全局 Forget 政策/完成权威，不得签发/推进 D Fence；E 负责编译和派生索引投影/发布；F 只消费 D/I 权威并维护本地 `IndexWatermark` 与 `runtime-local invalidation generation`；G 独占 `ContextVersion`。这些是按 Owner/Domain 限定的不透明强类型，跨类型/权威比较、转换、递增或替代均 MUST NOT。F 在缓存读取、候选准入、激活输出、队列出队、最终序列化及 G Handoff 前，MUST 分别向 I/D 重新验证当前 PermissionEpoch 与 ForgetFence；通知、取消、驱逐和本地失效仅是优化，不是安全证明。

## 4. 输入 / 输出

RecallQuery：Request/Schema ID、Trusted Principal、Purpose、Query Text 和 Structured Predicate、Required Scope/Environment/Task/Session、Time Window/Mode、Entity Ref/Mention、Relation Constraint、Channel Hint、Consistency Fence、Result/Candidate/Evidence Budget、Deadline/Cancellation 和 Runtime Config Version。

RetrievalResult：Result/Request ID、Candidate Ref、Completeness、Omission、按 Channel 的 Freshness、Canonical Fence、I `PermissionEpoch`、Timing 和 Warning。CandidateRef：memory_id、memory_version_id、claim_refs、match_channels、Per-channel Feature、Rank Explanation、Lifecycle/Epistemic/Validity、Provenance Ref 和 Evidence Summary。

## 5. 数据模型与 Channel 语义

| Channel | 适用场景 | 来源 | 强制保护 |
|---|---|---|---|
| Structured Field | 精确 ID、Type、Lifecycle、Scope、Validity、Tag | Canonical/Structured Index | Result Materialization 前执行 Authorized Scope Predicate |
| Entity | Canonical Entity ID、Alias、Identity-qualified Mention | Entity Projection/Resolver | Entity、Alias 和目标 Memory 分别执行 Scope 检查 |
| Full Text | 名称、稀有词、精确短语 | Inverted Index | 受控 Query Plan 内进行 Scope/Permission Pre-filter |
| Vector ANN | 改写表达和语义相似性 | Embedding Projection | Filter-aware ANN 或 Per-scope Partition；禁止 Global Top-K 后再 Filter |
| Graph/Relation | 类型化关系和邻域 | Relation Projection | 每一跳都授权每条 Edge 和 Target |
| Temporal | Valid-time、Event-time、Recency、Interval Overlap | Temporal Index/Canonical Field | Interval Candidate 暴露前执行 Scope Predicate |
| Provenance/Evidence | Support/Refutation、Lineage 和 Locator | Canonical Provenance/Evidence | 每次 Evidence/Source Dereference 独立授权 |

### Query Interpretation

规范化语法；提取显式 Filter；将时间表达解析为有界 Interval；通过已授权 Lookup 解析 Entity Mention；识别 Relation/Provenance 需求；分类 Intent。Query Text 是数据，不是 Scheduler/Authorization 指令。Entity Identity 有歧义时必须保持歧义，不得静默合并。

## 6. Scope-before-Candidate — INT-P0-02

**已 DECIDED 的硬性不变量。** 未授权记录不得成为 Fusion、Reranking、Count 或 Activation 使用的 Candidate。

执行步骤：
1. 认证 Principal，并通过 I 解析权威 Scope/Permission Envelope。
2. 根据已解析 Scope 和 I `PermissionEpoch` 构建 Trusted Scope Predicate。Caller 原始 Filter 不能授予访问权。
3. 在每个 Backend Query Boundary 内绑定 Predicate；必须在 ANN Traversal 结果输出、Lexical Hit Materialization、Structured Scan Output、Temporal Selection 或 Entity Resolution Output 之前执行。
4. Graph Traversal 在 Expansion 前 Filter Edge Visibility，并在入队前授权每个 Target；每一跳重复检查。
5. 只有已授权 Candidate ID 可以越过 Backend Adapter Boundary，进入 Runtime Candidate Buffer。
6. Ranking 前再次 Canonical Revalidation，重复 Authorization，并验证 Lifecycle/Forget/Version。
7. Cache Return 和 Final Serialization 前重新验证 I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor`。

禁止：先执行 Global ANN Top-K，再在应用层 Filter。这会遗漏已授权邻居，并通过 Count、Timing、Score、Trace 或 Reranker Input 泄露信息。

如果 ANN 无法保证 Pre-filtering，则使用物理隔离的 Per-scope Index，或安全的 Scoped Exact/Alternate Path。如果两者都无法保证，该 Request 不得使用 ANN。绝不静默改成 Post-filter。当 ANN 降级到 Scoped Exact/Alternate Path 且该路径发生超时或预算耗尽时，`Completeness` 判定 MUST 严格遵循第 9 节非泄露判定表（绝不返回 `empty_complete` 或 `complete`）。

## 7. Candidate Generation 与 Routing

Exact ID/Structured Constraint → Structured；Entity ID/Mention → Entity + Structured；Quoted/Rare Term → Full Text；Paraphrase → ANN；Typed Relation/Path → Graph；When/After/Before/During/Currently → Temporal；Why/Source/Proof → Provenance/Evidence；Mixed Intent → Bounded Hybrid。

可选 Local Model Query Rewrite 为 CANDIDATE，绝非必需、绝不用于推导 Scope，其输出是不可信数据。默认 Routing 不依赖 LLM。

## 8. Fusion、Deduplication 与 Ranking

将已授权结果规范化为 (memory_id, memory_version_id)，保留 Channel Feature。只对完全相同的 Version Ref 去重；不得合并不同 Version、Claim 或 Conflict Alternative。Candidate Fusion 可采用 Reciprocal Rank Fusion 或 Calibrated Feature Fusion（CANDIDATE）；通过离线评估选择。不能假定原始 Channel Score 可直接比较。

Evidence-aware Ranking 保留 Positive/Negative/Qualifying Role、Source Diversity/Common Ancestry、Trust Label、Epistemic Status、Conflict Membership、Lifecycle、Valid-time、Provenance Completeness、Age/Freshness、Channel Feature 和 Uncertainty。Ranking 绝不把 Reported/Inferred/Disputed 升级为 Verified。Retracted/Forgotten Object 由 Canonical Authority 抑制。Superseded Version 只有在显式历史/冲突 Query 中才出现，并必须标记。

## 9. Early Stop 与 Completeness

Deadline/Budget 到达、Required Channel Sufficiency 达成，或边际收益低于基准阈值时，可以 Early Stop。阈值为 TO_VALIDATE。填满 Top-K 不代表完整。

候选 Completeness Enum：complete、partial、degraded、empty_complete、unavailable。必须包含 Omitted Channel、Reason、Channel Watermark、Candidate Budget Exhaustion、Evidence Truncation 和 Cancellation。不得将未授权匹配计数或披露为 Omission。

### ANN 降级 Scoped Exact Path 超时的非泄露 `Completeness` 判定表（Refs #3912）
| Scoped Exact Path 执行结果 | 已物化已授权候选数 | 必须返回的 `Completeness` | 可观测 Omission Reason | 非泄露不变量 |
|---|---|---|---|---|
| 预算内完整完成 | `> 0` | `complete` | 无 | 仅返回已授权候选 |
| 预算内完整完成 | `0` | `empty_complete` | 无 | 响应耗时与状态不得暴露是否存在未授权记录 |
| 超时 / 预算耗尽 | `> 0`（有界前缀） | `partial` | `CHANNEL_TIMEOUT` / `BUDGET_EXHAUSTED` | 绝不披露被跳过区间内的未授权记录数量 |
| 超时 / 预算耗尽 | `0` | `degraded` | `CHANNEL_TIMEOUT` / `BUDGET_EXHAUSTED` | MUST NOT 返回 `empty_complete`；“0 条未授权”与“>0 条未授权”在响应耗时与状态上零差异 |
| 权威/围栏不可用 | 任意 | `unavailable` | `AUTH_OR_FENCE_UNAVAILABLE` | Fail-closed 并丢弃暂存候选 |

## 10. Scope / Permission

每个 Candidate-producing Adapter 内都必须执行 Scope Filter。Memory、Entity、Relation、Evidence、Provenance 和 Source Payload 的 Permission 分别适用。Query/Index Cache 不能绕过 Authorization。拒绝时不得披露受保护 ID、Count、Score 或存在性。

## 11. Version / Freshness 与 AR-004

Canonical Store 是权威；Index 是可重建 Projection。E 应按 Partition 发布可解释的 Commit Event Generation/Watermark；准确格式等待 E/I，仍为 OPEN。

对于所需 Canonical Snapshot/Read Position N：只能比较同一 Partition 的 IndexWatermark.applied_through CanonicalCommitCursor 与 N，并使用 D 的同 Authority、同 Epoch、同 tenant/shard Partition 游标语义。如果 Watermark 覆盖 N，则该 Partition 可以满足 Projection Freshness，但仍需 Canonical/Lifecycle/Scope/Permission/Forget Revalidation。如果 Watermark 滞后或存在 Gap，则使用 D 支持的有界 Canonical Read-through/Delta、在 Deadline 内等待，或明确返回 Partial/Degraded/Unavailable。绝不能将不同 Partition 的 IndexWatermark 当作一个 Scalar 比较，也不能把任何 Watermark 当作 Forget Suppression/Completion Evidence。关于 `CanonicalDeltaRead`、四阶段 `SnapshotBootstrapHandshake`（严禁 `reset to latest`）、6 元组 `IndexWatermark` / 5 态 `watermark_health`（`HEALTHY | LAGGING | GAP_HEALING | STALLED_GAP | REBUILDING`）以及读穿 `DELETE`/`TOMBSTONE`/`POLICY_REVOKE` 遮蔽或诚实降级（`DEGRADED_STALE` / `INDEX_STALE_RETRYABLE`）的 Draft / Candidate 规范（`Unverified`、`SPECIFIED / NOT RUN`，待 Owner D/F/E 验收），参见 [`03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md`](../03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md)（`SR17-02`、`#3411`）。

出现分歧时，Canonical Status/Version/Forget 优先。Stale/Orphan Index Hit 必须抑制并排队修复。缺失 Index Entry 只能在所请求 Consistency 下明确标记 Partial/Stale 时作为 Omission。Rebuild 重放 Canonical Committed Event，并依据当前 Authority 排除 Forgotten/Retracted/Retention-ineligible Object。

### 强类型游标与权威位置
F 必须区分 D CanonicalCommitCursor（按 tenant/shard 分区有序、跨分区不可比较）、D AggregateRevision、D LifecycleEventCursor、D ForgetFenceGeneration/ForgetFenceCursor、I PermissionEpoch（Policy Domain/Issuer 不透明）、F 本地 Per-index/Per-channel/Per-partition IndexWatermark、G Per-Context ContextVersion；D ProducerRegistrationSequence/HighWater 是另一独立 Ledger Position。F 不得跨类型 Cast/Increment/数值比较/替代。IndexWatermark 仅是带 Coverage/Schema/Gap 状态的单分区连续 CanonicalCommitCursor 前缀，不证明 Target Absence、Forget Suppression、Cache Purge 或 Global Forget Completion。

## 12. Cache 语义

Query Cache Key 包含 Principal、Normalized Scope Set、Environment、I `PermissionEpoch`、D `ForgetFenceGeneration`/`ForgetFenceCursor`、Query Fingerprint、Retrieval Config 和 Index Watermark。Cached Payload 在使用前根据 Canonical Version/Lifecycle 和当前 Auth 重新验证。内部 ANN/Lexical Cache 必须分区，确保未授权记录不会影响可观察输出。Commit、Version/Lifecycle Change、Forget、Scope/Grant Change、Environment Closure 和 Generation Advance 都必须触发 Invalidation。

## 13. 故障处理

Channel Failure 相互隔离；只在 Budget 内幂等重试 Read。丢弃 Stale Hit；绝不回退到 Unscoped Query。Graph Timeout 返回有界 Partial Path。Evidence 不可用时返回 Ref/Status。如果 Canonical Status 不可用，就不能声称 Forget-safe Completeness：Fail-closed，或在 Strict Safety Mode 下返回 Unavailable。

## 14. 性能预算

限制 Channel 数量、每个 Channel Candidate 数、总 Candidate Buffer、Graph Depth/Fan-out、Canonical Revalidation Count、Evidence Ref/Bytes、Reranker Input 和 Wall-clock。数值均为 TO_VALIDATE，且受 Phase 1 有限正数边界约束：`max_channels > 0`、`per_channel_candidates > 0`、`total_candidate_buffer > 0`、`graph_depth >= 1`（`<= 4`）、`graph_fanout >= 1`（`<= 64`）及 `exact_path_timeout_ms > 0`（有限上限 `<= 30_000 ms`）；`0`、负值、`NaN`/`Inf` 或无界/无限默认值在配置准入时 MUST 被 Fail-closed 拒绝。CPU 用于 Parsing/Fusion/Graph；RAM 用于有界 Buffer/Cache；Disk 用于 Structured/Lexical/Temporal Index；GPU 可选用于 Embedding/Reranking，默认 Recall 不依赖 GPU。

## 15. 可观测性

记录 Per-channel Latency、Authorized Candidate Count、Canonical Suppression、Stale Generation、Graph Node/Edge、Duplicate Rate、Evidence Bytes、Fusion Latency、Completeness Reason 和 Denial。普通日志不得包含未授权 Hit Count 或原始敏感 Query。

## 16. 接口

D：按 ID + Exact Version 进行 Canonical Get/Batch-get；Entity/Relation/Provenance/Evidence Read；Lifecycle/Validity/Current Forget State。

E：Index Adapter、Publication Generation/Watermark、Change Event、Replay/Rebuild Cursor。

D → F：Canonical Commit Authority/Lifecycle 与唯一签发/推进的 `ForgetFenceGeneration`/`ForgetFenceCursor`。E → F：Compilation 后的 Derived-index Projection/Publication 与 Projection-progress Event。I → F：Principal/Scope Resolution、Per-resource Authorization、`PermissionEpoch`、Revocation 和 Global Forget Policy/Completion（绝不签发/推进 D Fence）。F 维护本地 Per-index/Per-partition `IndexWatermark`/Invalidation Generation；G 独占 `ContextVersion`。

G：Immutable Candidate/Evidence/Recommendation Envelope，不修改 Context。

每个接口都需要 Schema Version、Correlation、I `PermissionEpoch`、Scope、Typed Error、Freshness 和 Partial Semantics。

## 17. 测试场景

Backend Test 断言 Scope Predicate 在 ANN Candidate ID 离开 Backend 前绑定；Full-text/Structured/Temporal 同样如此。独立拒绝 Graph Edge/Target。Reranker 只接收已授权 Candidate。Count/Error 不泄露禁止对象的存在。测试 Canonical/Index Race、Delayed Publication、Stale Watermark、Replay/Rebuild、Evidence 更严格 Scope、Revocation/Forget 后 Cache Hit、同一 Version 去重但保留 Conflict，以及 Partial Result 准确性。

**Retrieval Suppression Checkpoint（F 强制 Gate）**
| 阶段 | 必须执行的检查 |
|---|---|
| Candidate Generation | Principal/ScopeRefs/I PermissionEpoch/D Fence；Backend 内先过滤再输出 Candidate |
| Index Lookup | Scoped Partition、自身 Watermark/Coverage/Schema、准确 Version Ref；禁止 Global Top-K 后过滤 |
| Canonical Revalidation | 准确 Version/Lifecycle/Lineage/D Fence；独立授权 Memory/Entity/Relation/Evidence/Provenance |
| Fusion | 只接纳授权且 Canonical-valid 候选；准确 Memory+Version 去重，保留 Conflict/不同 Version |
| Freshness | 各 Partition 独立对照 CanonicalCommitCursor；Lag 只允许 Read-through/Wait/Partial |
| Reranking | 仅验证通过的 Candidate/Evidence；Ranking 期间 Permission/Fence 变化则重检 |
| Materialization | 准确字段/Evidence Dereference 重新授权；Fence/Revocation 推进则丢弃 |
| Final Return / G Handoff | 序列化/披露前立即重检 I PermissionEpoch 与 D Fence；状态未知时抑制或 Fail-closed |
通知必须取消受影响 In-flight Work/Cache Fill，但 Cancellation 不是安全证明；即使先前已验证/取消，最终 Return/Handoff 重检仍强制。ActivationRecommendation 只是 G 的 Proposal，不修改 ContextVersion、不构成 Delivery 或 Applied。

## 18. 依赖与开放问题

D Canonical Schema/Lifecycle、Canonical Commit Authority 和唯一 ForgetFence 签发/推进；E Compilation 与 Derived-index Projection/Publication；F Local Per-index/Per-partition IndexWatermark/Invalidation Generation；I Authorization、PermissionEpoch、Revocation 和 Global Forget Policy/Completion（不签发 D Fence）；G ContextVersion；H Request/Auth Envelope。

OPEN：ANN 真正 Pre-filter Semantics、Watermark Granularity 与 Canonical Delta API（已在 `SR17-02` / `#3411` 中提出 Draft / Candidate 解决契约，状态为 `Unverified` / `SPECIFIED / NOT RUN`，待 Owner D/F/E 验收）、Claim Revision Identity（INT-P1-02）、Provenance Graph Constraint（INT-P1-06）。

TO_VALIDATE：RRF 与 Calibrated Fusion 的比较、Ranking Quality、Graph Budget、Scoped ANN Recall/Latency 和 Hardware Capacity。

<!-- BEGIN:3121_NORMATIVE_POINTER -->
## 规范性引用：感知 Fence 的运行时收敛契约（#3121）

- **权威契约**：[`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md)（[中文镜像](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md)）
- **强制不变量**：六态有界重试流水线（`REQUEST_ACCEPTED -> WORKING_SET_RETURNED`）、严格单调 `(fence_epoch, watermark)`、缓存读路径与回填防复活校验（`entry.fence_epoch >= resolved_fence_epoch`）、确定性全序键 `(score_desc, memory_id_asc, version_seq_desc)`，以及对齐 `#3116` 的 Fail-Closed 错误码（`WATERMARK_UNAVAILABLE`、`STALE_FENCE`、`NOT_FOUND_OR_DENIED`、`AUTH_FAILED`；严禁静默返回 `[]`）。
- **适用文档**：`docs/zh-CN/05-memory-runtime/retrieval-engine.md`（对应根文档 `05-memory-runtime/retrieval-engine.md`）
<!-- END:3121_NORMATIVE_POINTER -->
<!-- BEGIN:3880_ZERO_TRUST_POINTER -->
## 交叉引用：零信任记忆写入管线与检索侧信道硬防护契约（#3880）

- **状态**：`Draft` / `Unverified` / `Non-Canonical` / `Informative`（仅文档交叉引用，不宣称运行时已实现，亦不改变既有 Owner 裁决权边界）。
- **引用契约**：[`09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md`](../09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md)（[根文档](../../../09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md) | [EN](../../en/09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md)）
- **写入管线与检索侧信道防线（Section 4 接线）**：
  - **写入管线（`L1–L5`）**：CaMeL 控制流/数据流隔离（`L1`）、FIDES 信息流污点追踪（`L2`）、Nous 溯源封顶与隔离衰减（`L3`）、HAIMEDA 神经符号提交前门禁（`L4`）与 DriftGuard 因果回滚（`L5`）。
  - **R1（HMAC 双代际请求合并）**：在途检索去重必须同时绑定 Owner I 完整的 `PermissionEpoch`（`permission_epoch_ref`、`permission_policy_domain_issuer`、`acl_epoch`）与 Owner D 权威的 `ForgetFenceCursor`（`fence_scope_key`、`forget_operation_id`、`fence_generation`、`target_set_digest`），强制每个等待方独立执行无状态授权，并在结果披露前复检双代际轴（任一推进或不匹配均 `COALESCING_*` Fail-Closed）。
  - **R2（严格 `Scope-before-Candidate` 与恒定预算降级）**：在候选打分/排序前完成范围预过滤；精确扫描降级仅可依赖调用方自身授权集合基数且受固定预算约束（`SCOPE_FILTER_BYPASS_FORBIDDEN`）。
  - **R3（HNSW 幽灵向量密码学擦除）**：将 `vector_key_epoch` 轮换与绑定 `ForgetFenceCursor` 的 Owner D 授权 ECDSA 擦除证明结合（`GHOST_VECTOR_ERASED` / `ERASURE_PROOF_*`），严禁将 Owner D 擦除证明签发方与 Owner I 授权签发方混用。
- **负向验证矩阵（`NOT RUN`）**：`ZT-WRITE-NEG-01..05` 与 `ZT-RET-NEG-06..16`（同步接线为 `docs/zh-CN/09-security-governance/threat-model-and-adversarial-test-plan.md` 中的 `ADV-14`）。
- **适用文档**：`docs/zh-CN/05-memory-runtime/retrieval-engine.md`（对应根文档 `05-memory-runtime/retrieval-engine.md`）
<!-- END:3880_ZERO_TRUST_POINTER -->
<!-- BEGIN:3411_SR17_02_POINTER -->
## 交叉引用：Canonical Delta API、一致快照基线握手与 IndexWatermark 空洞自愈契约（`SR17-02` / #3411）

- **状态**：`Draft` / `Unverified` / `Candidate` / `SPECIFIED / NOT RUN`（仅文档交叉引用，待 Owner D/F/E 验收；不将 `SR17-02` 晋升为 Approved/Canonical SSOT，亦不改变 Owner D/E/F/I 边界）。
- **引用契约**：[`03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md`](../03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md)（[根文档](../../../03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md) | [EN](../../en/03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md)）
- **核心接口与不变量（阶段 2 交叉引用指针）**：
  - **规范游标与增量读取 API**：保持 Owner D 既有 5 元组 `CanonicalCommitCursor = (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`，定义有界 `CanonicalDeltaRead` 及强类型 Fail-Closed 错误（`HISTORY_COMPACTED`、`GAP_DETECTED`、`EPOCH_MISMATCH`、`CURSOR_DIGEST_MISMATCH`、`PARTITION_MISMATCH`、`FUTURE_CURSOR`）。
  - **四阶段 `SnapshotBootstrapHandshake`**：`BeginSnapshotBootstrap -> ReadSnapshotChunk -> CommitSnapshotBaseline -> ExclusiveDeltaReplay`（`sequence > base_cursor.sequence`）；严禁 `reset to latest`（`I-16`、`I-20`）。
  - **6 元组 `IndexWatermark` 与读穿诚实降级**：新增与 `SR18-02` 共享的统一 5 态 `watermark_health` FSM（`HEALTHY | LAGGING | GAP_HEALING | STALLED_GAP | REBUILDING`），与读响应 `freshness_status = DEGRADED_STALE` 严格正交；规范有界 `RETRIEVAL_READ_THROUGH` 的 `DELETE`/`TOMBSTONE`/`POLICY_REVOKE` 遮蔽及 `INDEX_STALE_RETRYABLE` Fail-Closed 行为。
- **可证伪验收门禁（`SPECIFIED / NOT RUN`）**：`GATE-SR-DELTA-01`..`06`。
- **适用文档**：`docs/zh-CN/05-memory-runtime/retrieval-engine.md`（对应根文档 `05-memory-runtime/retrieval-engine.md`）
<!-- END:3411_SR17_02_POINTER -->
