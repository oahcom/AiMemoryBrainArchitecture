---
document_metadata:
  domain: memory-runtime
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "1faca23d9bbf2a2b27e3d64b448f9a7bfc7c7769590cbe07581309daabd67852"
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
    canonical_scope: "Memory Runtime design specification: working-set-and-cache"
    canonical_scope_id: "memory-runtime/working-set-and-cache"
    canonical_scope_keywords:
      - "working-set"
      - "cache"
      - "invalidation"
      - "forget"
      - "isolation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/working-set-and-cache.md"
    en: "docs/en/05-memory-runtime/working-set-and-cache.md"
    zh-CN: null
---
# Runtime Working Set 与 Cache

- 文档 ID：F-WORKING-SET-001
- 版本：1.0
- Owner：Session F — MR-03
- 源分支：session-f-memory-runtime
- 源 Blob：a934491950c876701e8ac592a0e6aaea983b44e3
- 对应英文：[Runtime Working Set and Cache](../../en/05-memory-runtime/working-set-and-cache.md)
- 状态：Authority/Isolation Semantics 已 DECIDED；Cache Topology 为 CANDIDATE；Sizing/TTL 为 TO_VALIDATE

## 1. 目的

定义有界、可丢弃的 Runtime-local State，用于加速 Recall，但不得成为 Canonical Memory，也不得绕过 Scope、Permission、Forget 或 Version Check。

## 2. 范围

拥有 Runtime Working Set、Session Isolation、Hot-memory/Entity/Query/Index Cache、Key Construction、Invalidation、TTL、Capacity Eviction 和 Cache Observability。

不拥有 Canonical Persistence、Index Publication、Context Version、Agent Planning State、Global Authorization Policy 或 Physical Deletion。

## 3. 职责 / 非职责

Working Set 是一个有界集合，包含 Runtime Session 中使用的 Active Reference，以及可选的、经过授权的 Materialized Snippet。它不是完整 Memory Database、持久化 User Profile、Context 或 Agent Plan。

Cache 只是优化：Cache Miss 必须保持正确性；Cache Hit 不能削弱正确性。

### 类型化权威边界
D 是唯一逻辑 ForgetFence 签发者及 Canonical Commit 权威，独占签发/推进 `ForgetFenceGeneration`/`ForgetFenceCursor`；I 拥有授权、`PermissionEpoch`、撤销及全局 Forget 政策/完成权威，不得签发/推进 D Fence；E 负责编译和派生索引投影/发布；F 只消费 D/I 权威并维护本地 `IndexWatermark` 与 `runtime-local invalidation generation`；G 独占 `ContextVersion`。这些是按 Owner/Domain 限定的不透明强类型，跨类型/权威比较、转换、递增或替代均 MUST NOT。F 在缓存读取、候选准入、激活输出、队列出队、最终序列化及 G Handoff 前，MUST 分别向 I/D 重新验证当前 PermissionEpoch 与 ForgetFence；通知、取消、驱逐和本地失效仅是优化，不是安全证明。

## 4. 输入 / 输出

输入：RuntimeSession Trusted Identity/Scope、准确 Memory Version Ref、已授权 Candidate/Evidence Metadata、I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor`、Index Watermark、Canonical Change Event 和 Invalidation Event。

输出：已授权 Cache Hit/Miss；同一 Session 的 Working Set Snapshot；Invalidation/Eviction Event；Metric。任何 Cache API 都不得返回未经验证的受保护内容。

## 5. 数据模型

WorkingSet：runtime_session_id、session_generation、principal_ref、normalized_scope_digest、environment_scope_id、permission_epoch_ref + policy_domain/issuer、F-local `scope_invalidation_generation` / `scope_generation_vector`（按规范 `ScopeRef` / `normalized_scope_digest` 分区的查找主键维度）、校验水线元数据（`forget_fence_ref` + `observed_d_fence_generation`，非查找主键）、entries[]、byte/entry budget、created_at、expires_at。

WorkingSetEntry：memory_id、memory_version_id、scope_digest、permission_epoch_ref、校验水线元数据（`forget_fence_ref` + `observed_d_fence_generation`，非查找主键）、适用时的 source_index_partition/generation、lifecycle snapshot、provenance refs / `evidence_refs`、可选的有界 Rendering、inserted_at、last_accessed_at、expiry、F-local `scope_invalidation_generation`。优先保存 Reference；Materialized Content 是可选项，并需单独 Access Control。

Cache Family：
- Hot Memory Cache：准确 Memory Version Metadata/Rendering；查找主键包含 memory_id + version_id + scope/auth epochs + F-local `scope_invalidation_generation`（禁止编入 D 全局 `forget_fence_generation`）；条目保留 `forget_fence_ref` + `observed_d_fence_generation` 作为校验水线元数据。
- Entity Cache：Canonical Entity Identity/Profile Version 和已授权 Alias；查找主键包含 Entity Scope、Policy Epoch 和 F-local `scope_invalidation_generation`（禁止编入 D 全局 `forget_fence_generation`）；条目保留 `forget_fence_ref` + `observed_d_fence_generation` 作为校验水线元数据。
- Query Cache：查找主键绑定 Query Fingerprint + Principal/Scope/Environment + I PermissionEpoch + F-local `scope_invalidation_generation` / `scope_generation_vector`（按规范 `ScopeRef` / `normalized_scope_digest` 分区，禁止将 D 全局单调 `forget_fence_generation` 编入跨 Scope 共享查询缓存主键）+ Retrieval Config + Index Watermark + Consistency Fence；条目保留 `forget_fence_ref` + `observed_d_fence_generation` 作为校验水线元数据。
- Index Cache：Backend-local Posting/Vector/Graph/Temporal Page；必须物理分区，或实施安全的 Scoped Access Semantics。

## 6. Session Isolation

每个 Runtime Session 都有自己的 Working Set Namespace。Agent、Agent Instance、Task、Session 或 Environment 之间不得隐式共享。

只有当低层 Cache Key 完整分区 Principal、Scope、Environment、Permission Epoch 和 Scope/分区级失效代次（并辅以独立的 D Forget 栅栏校验）以及准确 Version，且每次 Read 都重新授权时，才允许跨 Session 复用。

Session Close 时销毁 Working Set Namespace，或使其不可访问，并等待有界清理。

## 7. Cache Key

Cache 查找主键必须绑定所有可能改变可见性/语义的维度，同时按 Scope 隔离失效爆炸半径：
- authenticated principal/tenant；
- ownership/applicability Scope Set（Canonical Sorted ID，不是 Display Name）；
- 需要时的 Agent/Instance/Session/Task/Environment 维度；
- I PermissionEpoch Ref 及其 Policy-domain/Issuer Binding（不透明，由 I 校验）；
- F-local 的 Scope/分区级失效代次（`scope_invalidation_generation` / `scope_generation_vector`，按规范 `ScopeRef` / `normalized_scope_digest` 分区）；**禁止**将 D 的全局单调 `forget_fence_generation` 直接编入跨 Scope 共享缓存主键或 WorkingSet 查找主键（防止单 Scope Forget 引发全局缓存雪崩）；
- 准确 Memory/Entity Version，或 Index Generation/Watermark；
- Normalized Query Fingerprint 和 Filter；
- Retrieval/Activation Policy Configuration Version；
- 时间改变 Validity 时使用的 Temporal Bucket；
- 缓存 Evidence 时使用的 Evidence Access Class。

D 的 `forget_fence_ref` + `observed_d_fence_generation` 及适用 Target/Lineage Coverage（不透明，仅由 D 校验）必须保留为**条目/WorkingSet 校验水线元数据**，而非查找主键维度。

缺少任何必需维度时，不得缓存受保护结果。Cache Key 本身不是 Authorization；Hit 必须通过当前 Authorization 和 Canonical/Forget Validation。

## 8. Invalidation 与 Forget — INT-P0-03

Forget 是异步 Physical Cleanup 之前的 Logical Access Barrier。D 发布持久化 Forget Fence 后：

1. 读取持久化 D ForgetFence Ref/Generation，并将所有覆盖的 Target/Descendant 标记为不可读。只有 D 能推进全局单调 `d_fence_generation`（`ForgetFenceGeneration`）；F 只能推进受影响 Scope（含多 Scope 记忆的所有覆盖 Scope）对应的 F-local `scope_invalidation_generation`，无关 Scope 保持不变（零跨 Scope 缓存雪崩）。
2. 立即阻止该 Target 的 Candidate Generation 和 Cache Return，包括 In-flight Result。
3. 从所有受影响 Working Set 中移除或隔离 Target Reference/Materialized Data，并使每个受影响 Scope 的 Query Cache 整体逻辑失效（防止结果条数或排名侧信道）。
4. 取消或标记受影响 Scope/Target 的 In-flight Retrieval/Activation Task 与 In-flight Fill 为 Stale；Response/G Handoff 前再次检查 Fence。
5. 使受影响 Scope 的 Hot-memory、Entity、Query 和 Index-derived Cache Entry 失效；即使 Physical Purge 延迟，也必须通过 Fence 拒绝 Read。
6. 持久化 Invalidation Progress 并报告逐 Target Status；Runtime 不得声称已完成 Global Physical Erasure。
7. Rebuild/Index Replay 必须检查 Canonical Forget State 和 Tombstone，防止已遗忘内容复活。

零漏删命中校验状态机：
- **O(1) 快速放行：** 若全局 `d_fence_generation` 未推进超过条目/WorkingSet 的 `observed_d_fence_generation` 且 `I PermissionEpoch` 有效，直接 O(1) 放行命中。
- **全局栅栏推进（Scope 级隔离）：** 若全局 `d_fence_generation` 已推进，仅受影响 Scope（含多 Scope 记忆的所有覆盖 Scope）推进其 `scope_invalidation_generation`——使受影响 Scope 的 Query Cache 整体逻辑失效以防条数/排名侧信道，并驱逐/隔离受影响的 WorkingSet/Hot/Entity 条目及取消匹配 In-flight Fill——无关 Scope 保持原有代次，零雪崩。
- **定向复验与水线更新：** 命中时若 `observed_d_fence_generation` 落后于当前全局 `d_fence_generation`，必须对条目的 `memory_id`、`memory_version_id` 以及所有绑定的 `provenance`/`evidence_refs` 执行独立的 D target/lineage Forget 栅栏校验；仅在全部校验通过后方可更新本地水线 `observed_d_fence_generation`（否则立即丢弃/隔离并拒绝返回）。
- **权威不可达或检查点断层 Fail-closed：** 若 D/I 权威不可达或检测到检查点断层（checkpoint gap），强制 fail-closed 并隔离受影响命名空间，绝不将 stale 条目降级为有效命中。

Runtime 不拥有 Forget Completion。它向 I 报告 Suppression、Cache/Working Set Invalidation 和 Residual Status。Tombstone Retention 由 I/D 管理，不得违反 Policy 保留被遗忘内容。

通知丢失/重复/恢复：D Fence/Target State 与 I PermissionEpoch/Revocation State 是权威，每次 Read 重验；相同 Owner Namespace+Operation/Event ID+Target Digest 的重复 Invalidation 幂等，同一 Idempotency Identity 配不同 Digest 为 Conflict，Retry 不得恢复内容或回退 Tombstone。Checkpoint 丢失/Gap 或 Authority 不可用时，受影响 Namespace 必须 Quarantine，直到从已验证 Snapshot Base 执行 Contiguous Replay；不得直接重置为 Latest。Reconnect 顺序：Authenticate → 获取 I PermissionEpoch → 获取 D ForgetFence → 协调 G Context Target/Delivery → Invalidate 旧 Working Set → 仅恢复独立授权且未被 Fence 覆盖的准确 Version；禁止 Restore-first/Clean-later。I 拥有 TargetId/Sealed Closed-world Inventory；F 仅报告 Per-index/partition Watermark、Coverage/Schema、Suppression/Invalidation Checkpoint、Scope/Lineage Digest 和本地 Residual Status，不创建 TargetId 或确认 I 的 Global Target/Component。

## 9. Permission Revocation

I `PermissionEpoch` 撤销变更时，即使 Physical Eviction 尚未完成，受影响 Entry 也必须立即不可读。Cache Hit Return、Working Set Reuse、Evidence Dereference 和 G Handoff 前都要重新验证。如果无法取得当前 I `PermissionEpoch`，则 Fail-closed。

Revocation 可能只影响 Session 的一部分；Invalidation 必须准确识别受影响的 Principal/Scope/Resource Dimension。

## 10. Memory Version Change / Lifecycle

新的 Canonical Version 使依赖旧 Version 的 Exact-version Hot Entry 和 Query Result 失效。只有 Canonical Policy 允许历史读取时，旧不可变 Version 才能继续访问。

Lifecycle Transition（Superseded、Retracted、Archived、Forgotten）使 Derived Recommendation 失效；Forget 始终具有 Suppressive Effect。Index Generation 变化会使依赖 Index 的 Query Entry 失效或逐渐过期。

## 11. TTL 与 Capacity Eviction

TTL 只是优化边界，不能替代 Revocation 或 Forget。不同 Cache Family 可以有不同候选 TTL 和 Sensitivity；全部为 CANDIDATE/TO_VALIDATE。

Capacity Eviction 可以采用 LRU/LFU/Segmented Policy，但绝不能 Evict Authoritative Data，因为 F 不拥有 Authoritative Data。Eviction 后正确性回退到已授权 Source Read。

Working Set 必须具有严格的 Per-session/Global Byte/Entry Limit，并实施 Admission Control。

## 12. 故障处理

Invalidation Event 丢失时，通过每次 Read 重新验证 I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor` 修复。Cache Service 故障时降级为 Uncached Retrieval。Stale Cache Entry 必须丢弃；如果可能泄露被禁止内容，不能仅加 Warning 后返回。

Session Identity 不匹配或 Scope 有歧义时，清除访问资格。Partial Invalidation Status 必须可观察；受影响 Target 必须 Fail-closed。

Cache Miss：完整 Key 无 Entry，允许正常授权 Source Read。Stale Entry：Entry 存在但 Authorization/Fence/Scope/Version/Watermark/Schema/Session/Environment 任一维度过期、不匹配、不完整或不可验证；必须 Drop/Quarantine，绝不能 Serve。D/I Authority 不可用时不得将 Stale 降级为 Miss。TTL 仅是优化；F-local Invalidation 不证明 Global Completion/Physical Erasure。

## 13. 性能预算

按 Per-session Bytes/Entries、Global Cache Bytes、Entry Size、Query Cardinality 和 In-flight Fill 限制内存。避免缓存大型 Evidence Payload。测量 Key Hashing 以及 I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor` Validation 的 CPU 成本；预算 RAM；Disk Cache 可选，但必须按照 I Policy 加密/分区；Runtime Cache 不使用 GPU Memory。数值限制/TTL 为 TO_VALIDATE。

## 14. 可观测性

指标包括：按 Cache Family 区分的 Hit/Miss/Eviction、Invalidation Lag、Stale-entry Suppression、Working Set Size/Age、Per-session Quota Pressure、Invalidation Failure、Cache Rebuild，以及 I `PermissionEpoch` 或 D `ForgetFenceGeneration`/`ForgetFenceCursor` 不匹配。

绝不暴露未授权 Object Count/Content。使用 Correlation ID 和符合 Policy 的 Resource Ref 审计 Forget/Revocation Invalidation State Transition。

## 15. 接口

D 提供 Canonical Version/Lifecycle、Canonical Commit 和唯一权威 ForgetFence；E 提供 Derived-index Generation/Projection/Publication Event；F 消费 D/I 权威并维护本地 IndexWatermark/Invalidation Generation；I 提供 Authorization、PermissionEpoch、Revocation 和 Global Forget Policy/Completion（不签发 D Fence）；G 独占 ContextVersion；Runtime Scheduler 控制 Session Teardown/Cancellation。

Event Payload 必须包含 Resource/Scope Ref、I `PermissionEpoch`、D `ForgetFenceGeneration`/`ForgetFenceCursor`、Generation、Idempotency、Schema Version 和 Retry Semantics。

## 16. 测试场景

跨 Session/Environment Key Collision；不同 Principal/I `PermissionEpoch` 下的同一 Query；Cache Fill 后 Permission 被撤销；Query In-flight 时发生 Forget；Cache Service 宕机；Invalidation Event 丢失，但 I `PermissionEpoch` 或 D `ForgetFenceGeneration`/`ForgetFenceCursor` 已推进；Memory Version 改变；Rebuild 后 Stale Index Cache；Session Close；Capacity Eviction；Index Rebuild/Replay 后已遗忘 Memory 不得复现。
测试还必须覆盖 Duplicate Invalidation 幂等/Conflict、Lost Notification、Checkpoint Gap Quarantine、Snapshot+Contiguous Replay、Reconnect 顺序、Cache Miss/Stale Entry 区分及 TargetId Owner 报告边界。

## 17. 依赖

D Canonical Version/Lifecycle/Forget Identifier；E Index Generation/Rebuild Feed；G Context Read-only Hint；H Authenticated Session Identity；I I `PermissionEpoch`/Revocation/Forget Contract 和 Storage Protection。

## 18. 开放问题

OPEN：I `PermissionEpoch` 作用域与传播 SLA；D/E Forget Tombstone Format/Retention；G Minimal Context Summary；H Session Identity Semantics。

CANDIDATE：In-memory Per-session Working Set + Shared but Strictly Partitioned Read-through Cache。

TO_VALIDATE：TTL、Eviction Algorithm、Memory Limit 和目标硬件上的 Hit-rate Benefit。

### Cache Fill Publication Gate（缓存回填发布门）

在缓存回填发布前（即 Source Read/Materialization 完成后、Entry 对其他读取可见或可复用前），F MUST 分别向 I 重新验证当前 `PermissionEpoch`，并向 D 重新验证当前 `ForgetFenceGeneration`/`ForgetFenceCursor`。若任一值已推进、目标/Lineage 已被 Fence 覆盖、任一权威不可用，或无法取得权威验证结果，F MUST 丢弃本次回填并 Fail-closed；不得发布、披露或在之后复用该 Entry。Read-time 的先前检查、Cancellation、Notification 或 F-local Invalidation 均不能替代此 Publication-time Check。 回填发布 MUST 采用绑定权威版本的条件/线性化发布边界：将已验证的 I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor` 绑定到 Entry 对外可见的原子状态转换。若在校验与对外可见发布之间任一权威值推进（T1 校验 → T2 推进 → T3 发布），或无法建立原子条件，F MUST 拒绝发布、隔离或丢弃暂存 Entry 并 Fail-closed；禁止先独立校验、后无条件发布。

## 19. Routing / Scheduling

Working Set Admission 只能发生在 Request Authorization 和 Session Binding 之后。Retrieval 只能将通过 Scope-before-Candidate 和 Canonical/Forget Revalidation 的 Candidate 放入 Working Set。

Scheduler 在插入前强制执行 Per-session/Global Entry/Byte Budget；Interactive Work 优先于 Background Warming；Session Close、Revocation 或 Forget 时取消 Fill。

只有在完整 Authorization/Freshness Key 匹配时，才允许 Coalesce Cache Fill；否则必须在隔离 Namespace 中执行请求。
