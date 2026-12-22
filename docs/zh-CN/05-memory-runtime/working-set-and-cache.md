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
        value: "bfa6e5437a1ae93a5f0c2357d648f8ac85a0bcb0afe56b8601257b0ed6e756d7"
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
      - "s3-fifo"
      - "xfetch"
      - "single-flight"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/working-set-and-cache.md"
    en: "docs/en/05-memory-runtime/working-set-and-cache.md"
    zh-CN: null
---
- 源规范：[05-memory-runtime/working-set-and-cache.md](../../../05-memory-runtime/working-set-and-cache.md)
- 源版本：a8044f2f8bca6a0bc4ac730002b24833362d5f93
# Runtime Working Set 与 Cache

- 文档 ID：F-WORKING-SET-001
- 版本：1.0
- Owner：Session F — MR-03
- 对应英文：[Runtime Working Set and Cache](../../en/05-memory-runtime/working-set-and-cache.md)
- 状态：权威/隔离语义、SR15-04 抗扫描淘汰（`S3-FIFO`/`W-TinyLFU`）、抗击穿协议（`XFetch` + 按 `tenant+key` 隔离的 Single-Flight）及正式 `Cache Fill Publication Gate` 已 DECIDED；缓存拓扑为 CANDIDATE；按家族 TTL 为 TO_VALIDATE。

## 1. 目的

定义有界、可丢弃的 Runtime-local State，用于加速 Recall，但不得成为 Canonical Memory，也不得绕过 Scope、Permission、Forget 或 Version Check。

## 2. 范围

拥有 Runtime Working Set、Session Isolation、Hot-memory/Entity/Query/Index Cache、Key Construction、Invalidation、TTL、抗扫描容量淘汰、抗击穿协议、正式发布门禁和 Cache Observability。不拥有 Canonical Persistence、Index Publication、Context Version、Agent Planning State、Global Authorization Policy 或 Physical Deletion。

## 3. 职责 / 非职责

Working Set 是一个有界集合，包含 Runtime Session 中使用的 Active Reference，以及可选的、经过授权的 Materialized Snippet。它不是完整 Memory Database、持久化 User Profile、Context 或 Agent Plan。

Cache 只是优化：Cache Miss 必须保持正确性；Cache Hit 不能削弱正确性。

### 类型化权威边界
D 是唯一逻辑 ForgetFence 签发者及 Canonical Commit 权威，独占签发/推进 `ForgetFenceGeneration`/`ForgetFenceCursor`；I 拥有授权、`PermissionEpoch`、撤销及全局 Forget 政策/完成权威，MUST NOT 签发/推进 D Fence；E 负责编译和派生索引投影/发布；F 只消费 D/I 权威并维护本地 `IndexWatermark` 与 `runtime-local invalidation generation`；G 独占 `ContextVersion`。这些是按 Owner/Domain 限定的不透明强类型，跨类型/权威比较、转换、递增或替代均 MUST NOT 发生。F 在缓存读取、候选准入、激活输出、队列出队、最终序列化及 G Handoff 前，MUST 分别向 I/D 重新验证当前 PermissionEpoch 与 ForgetFence；通知、取消、驱逐和本地失效仅是优化，不是安全证明。

## 4. 输入 / 输出

输入：RuntimeSession Trusted Identity/Scope、准确 Memory Version Ref、已授权 Candidate/Evidence Metadata、I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor`、Index Watermark、Canonical Change Event 和 Invalidation Event。

输出：已授权 Cache Hit/Miss；同一 Session 的 Working Set Snapshot；Invalidation/Eviction Event；Metric。任何 Cache API 都不得返回未经验证的受保护内容。

## 5. 数据模型

WorkingSet：`runtime_session_id`、`session_generation`、`principal_ref`、`normalized_scope_digest`、`environment_scope_id`、`permission_epoch_ref + policy_domain/issuer`、`forget_fence_ref + forget_fence_generation + forget_fence_cursor`、`entries[]`、`byte/entry budget`（受 `runtime-scheduling.md` 中当前硬件档位上限约束：`Edge-Mobile` 为 `48 MiB` / `Edge-Desktop` 为 `256 MiB` / `Server` 为 `1 GiB`）、`created_at`、`expires_at`。

WorkingSetEntry：`memory_id`、`memory_version_id`、`scope_digest`、`permission_epoch_ref + policy_domain/issuer`、`forget_fence_ref/generation/cursor`、适用时的 `source_index_partition/generation`、`lifecycle snapshot`、`provenance refs`、可选的有界 Rendering、`inserted_at`、`last_accessed_at`、`recompute_delta`（供 XFetch 使用）、`expiry`、`F-local invalidation generation`。优先保存 Reference；Materialized Content 是可选项，并需单独 Access Control。

Cache Family：
- Hot Memory Cache：准确 Memory Version Metadata/Rendering；Key 包含 memory_id + version_id + scope + I `PermissionEpoch` + D `ForgetFenceGeneration`/`ForgetFenceCursor`。
- Entity Cache：Canonical Entity Identity/Profile Version 和已授权 Alias；包含 Entity Scope、I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor`。
- Query Cache：Query Fingerprint + Principal/Scope/Environment + I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor` + Retrieval Config + Index Watermark + Consistency Fence。
- Index Cache：Backend-local Posting/Vector/Graph/Temporal Page；必须物理分区，或实施安全的 Scoped Access Semantics。

## 6. Session Isolation

每个 Runtime Session 都有自己的 Working Set Namespace。Agent、Agent Instance、Task、Session 或 Environment 之间不得隐式共享。

只有当低层 Cache Key 完整分区 Principal、Scope、Environment、I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor` 和准确 Version，且每次 Read 都重新授权时，才允许跨 Session 复用。

Session Close 时销毁 Working Set Namespace，或使其不可访问，并等待有界清理。

## 7. Cache Key

Cache Key 必须绑定所有可能改变可见性/语义的维度：
- authenticated principal/tenant；
- ownership/applicability Scope Set（Canonical Sorted ID，不是 Display Name），以及 `action`、`audience` 与 `purpose` 授权维度（含依据 `09-security-governance/scope-and-revocation-policy.md` §1 与 §4.2 绑定的按操作划分的 Permission/obligation 上下文）；
- 需要时的 Agent/Instance/Session/Task/Environment 维度；
- I PermissionEpoch Ref 及其 Policy-domain/Issuer Binding（不透明，由 I 校验）；
- D ForgetFence Ref/Generation 及适用 Target/Lineage Coverage（不透明，由 D 校验）；
- 准确 Memory/Entity Version，或 Index Generation/Watermark；
- Normalized Query Fingerprint 和 Filter；
- Retrieval/Activation Policy Configuration Version；
- 时间改变 Validity 时使用的 Temporal Bucket；
- 缓存 Evidence 时使用的 Evidence Access Class。

缺少任何必需维度时，不得缓存受保护结果。Cache Key 本身不是 Authorization；Hit 必须通过当前 Authorization 和 Canonical/Forget Validation。

受保护的键/命名空间还绑定适用的 Agent/instance/task/session/environment、index+partition+generation+watermark+coverage/schema、查询/过滤指纹（query/filter fingerprint）、检索配置（retrieval configuration）、时间有效性（temporal validity）以及 Evidence 访问等级（Evidence access class）；缺失任一维度即禁止准入。键本身不是授权：每次缓存命中均重新验证 I `PermissionEpoch`、D 围栏/生命周期（fence/lifecycle）以及独立的 Evidence/Provenance 授权。针对部分作用域投影隔离（`#1191` Option C / Issue #3101），每个 `MemoryVersion` 或投影条目的缓存键还 MUST 绑定 `projection_kind`（`CANONICAL` 或 `PARTIAL_SCOPE_PROJECTION`）；当 `projection_kind` 为 `PARTIAL_SCOPE_PROJECTION` 时 MUST 绑定 `authorized_scope_fingerprint`，严禁与 `CANONICAL` 槽位发生别名冲突（`CACHE_KEY_PROJECTION_ALIASING`）或跨授权维度复用（`CACHE_KEY_AUTHORIZATION_DIMENSION_MISMATCH`）——完整失效与衍生细则见 §8 末尾（规范源文件第 117 行）及 `09-security-governance/partial-scope-projection-cache-and-read-port-isolation-contract.md`。
## 8. Invalidation 与 Forget — INT-P0-03

Forget 是异步 Physical Cleanup 之前的 Logical Access Barrier。D 发布持久化 Forget Fence 后：
1. 读取持久化 D ForgetFence Ref/Generation，并将所有覆盖的 Target/Descendant 标记为不可读。只有 D 能推进 ForgetFenceGeneration；F 只能推进自己的 Local Invalidation Generation。
2. 立即阻止该 Target 的 Candidate Generation 和 Cache Return，包括 In-flight Result。
3. 从所有受影响 Working Set 中移除或隔离 Target Reference/Materialized Data。
4. 取消或标记 In-flight Retrieval/Activation Task 为 Stale；Response/G Handoff 前再次检查 Fence。
5. 使 Hot-memory、Entity、Query 和 Index-derived Cache Entry 失效；即使 Physical Purge 延迟，也必须通过 Fence 拒绝 Read。
6. 持久化 Invalidation Progress 并报告逐 Target Status；Runtime 不得声称已完成 Global Physical Erasure。
7. Rebuild/Index Replay 必须检查 Canonical Forget State 和 Tombstone，防止已遗忘内容复活。

Runtime 不拥有 Forget Completion。它向 I 报告 Suppression、Cache/Working Set Invalidation 和 Residual Status。Tombstone Retention 由 I/D 管理，不得违反 Policy 保留被遗忘内容。

通知丢失/重复/恢复：D Fence/Target State 与 I PermissionEpoch/Revocation State 是权威，每次 Read 重验；相同 Owner Namespace+Operation/Event ID+Target Digest 的重复 Invalidation 幂等，同一 Idempotency Identity 配不同 Digest 为 Conflict，Retry 不得恢复内容或回退 Tombstone。Checkpoint 丢失/Gap 或 Authority 不可用时，受影响 Namespace 必须 Quarantine，直到从已验证 Snapshot Base 执行 Contiguous Replay；不得直接重置为 Latest。Reconnect 顺序：Authenticate → 获取 I PermissionEpoch → 获取 D ForgetFence → 协调 G Context Target/Delivery → Invalidate 旧 Working Set → 仅恢复独立授权且未被 Fence 覆盖的准确 Version；禁止 Restore-first/Clean-later。I 拥有 TargetId/Sealed Closed-world Inventory；F 仅报告 Per-index/partition Watermark、Coverage/Schema、Suppression/Invalidation Checkpoint、Scope/Lineage Digest 和本地 Residual Status，不创建 TargetId 或确认 I 的 Global Target/Component。

**部分作用域投影缓存键隔离（`#1191` Option C / Issue #3101）：** 每个 `MemoryVersion` 或投影条目的缓存键还 MUST 绑定 `projection_kind`（`CANONICAL` 或 `PARTIAL_SCOPE_PROJECTION`）；当 `projection_kind` 为 `PARTIAL_SCOPE_PROJECTION` 时，MUST 绑定 `authorized_scope_fingerprint`（覆盖所有影响授权可见成员集维度的规范摘要——依据 `09-security-governance/scope-and-revocation-policy.md` §1/§4.2 至少包含经认证的 `Principal`/`tenant`、已解析的归属/适用 `Scope`、`action`、`audience`、`purpose`、`policy version` 与 `(policy_domain, issuer, PermissionEpoch)`）。`PARTIAL_SCOPE_PROJECTION` 条目 MUST NOT 填充、覆盖或别名为 `CANONICAL` 缓存槽位（别名冲突以 `CACHE_KEY_PROJECTION_ALIASING` 拒绝），MUST NOT 跨不同的 `action`、`audience` 或 `purpose` 复用（不匹配时以 `CACHE_KEY_AUTHORIZATION_DIMENSION_MISMATCH` 拒绝），且其 `entity_refs`、`relation_refs`、`source_refs` 与 `provenance_refs` MUST 严格基于 I 授权可见的 `claim_revision_refs` 子集衍生，严禁直接复制规范数组。当任意 `(policy_domain, issuer)` 的 `PermissionEpoch` 推进或重同步超时（`PERMISSION_EPOCH_RESYNC_FAILED`）时，所有受影响的 `PARTIAL_SCOPE_PROJECTION` 缓存条目 MUST 依据 `09-security-governance/partial-scope-projection-cache-and-read-port-isolation-contract.md` 立即失效。

## 9. Permission Revocation

I `PermissionEpoch` 撤销变更时，即使 Physical Eviction 尚未完成，受影响 Entry 也必须立即不可读。Cache Hit Return、Working Set Reuse、Evidence Dereference 和 G Handoff 前都要重新验证。如果无法取得当前 I `PermissionEpoch`，则 Fail-closed。

Revocation 可能只影响 Session 的一部分；Invalidation 必须准确识别受影响的 Principal/Scope/Resource Dimension。

## 10. Memory Version Change / Lifecycle

新的 Canonical Version 使依赖旧 Version 的 Exact-version Hot Entry 和 Query Result 失效。只有 Canonical Policy 允许历史读取时，旧不可变 Version 才能继续访问。Lifecycle Transition（Superseded、Retracted、Archived、Forgotten）使 Derived Recommendation 失效；Forget 始终具有 Suppressive Effect。Index Generation 变化会使依赖 Index 的 Query Entry 失效或逐渐过期。
## 11. TTL、抗扫描淘汰与抗击穿协议（SR15-04）
TTL 只是优化边界，不能替代 Revocation 或 Forget。不同 Cache Family 可以有不同候选 TTL 和 Sensitivity；数值 TTL 仍为 TO_VALIDATE。
### 抗扫描容量淘汰（`S3-FIFO` / `W-TinyLFU`）
Runtime Working Set 与共享分区缓存 MUST 默认采用抗扫描污染（Scan-Resistant）淘汰策略：**S3-FIFO**（小容量试用 FIFO 队列、主 FIFO 队列与幽灵队列；Yang et al., SOSP '23）或等价的 **W-TinyLFU**（Einziger et al., arXiv:1512.00727）准入/淘汰策略。MUST NOT 将朴素 LRU 作为 Working Set 默认淘汰策略，因为一次性全表扫描会在端侧受限内存下（`Edge-Mobile` `48 MiB` / `Edge-Desktop` `256 MiB` / `Server` `1 GiB`）冲刷热点工作集。容量淘汰 MUST 绝不淘汰权威数据，因为 F 不拥有权威数据；淘汰后正确性回退到已授权 Source Read。Working Set MUST 执行与 `runtime-scheduling.md` 中硬件档位上限及四态 FSM 对齐的严格 Per-session 与全局 Byte/Entry 限额。
### 缓存抗击穿协议（`XFetch` + 按 `tenant+key` 隔离的 Single-Flight）
为防止热点项同步过期引发的缓存雪崩：
- **XFetch 概率提前刷新（Vattani et al., VLDB '15）**：对即将过期的热点缓存项，运行时 SHOULD 在满足 `time_now - delta * beta * ln(rand()) >= expiry`（其中 `delta` 为最近一次重算耗时、`beta` 为策略有界系数）时触发异步概率提前刷新，并受当前授权与 `ResourceBudgetCoordinator` FSM 状态约束（在 `S2_THROTTLED`/`S3_EMERGENCY` 下 MUST 挂起后台 XFetch 刷新）。
- **按 `tenant+key` 隔离的 Single-Flight**：针对同一缓存键的并发未命中 MUST 通过 Single-Flight 合并回源，且严格按 `(tenant/principal, normalized_scope_digest, environment_scope_id, I PermissionEpoch, D ForgetFenceGeneration/ForgetFenceCursor, full_cache_key)` 分区隔离。Single-Flight MUST NOT 跨租户、跨 Scope、跨环境、跨 PermissionEpoch 或跨 Forget 围栏共享在途回填。单个等待者的取消 MUST NOT 取消其他已授权等待者仍需要的共享工作；每位等待者在接收结果前均 MUST 独立重新验证 I `PermissionEpoch` 与 D `ForgetFence`。
- 每一次 XFetch 刷新与 Single-Flight 回填在对外可见前均 MUST 通过正式的 **Cache Fill Publication Gate（第 20 节）**。

## 12. 故障处理

Invalidation Event 丢失时，通过每次 Read 重新验证 I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor` 修复。Cache Service 故障时降级为 Uncached Retrieval。Stale Cache Entry 必须丢弃；如果可能泄露被禁止内容，不能仅加 Warning 后返回。

Session Identity 不匹配或 Scope 有歧义时，清除访问资格。Partial Invalidation Status 必须可观察；受影响 Target 必须 Fail-closed。

Cache Miss：完整 Key 无 Entry，允许正常授权 Source Read。Stale Entry：Entry 存在但 Authorization/Fence/Scope/Version/Watermark/Schema/Session/Environment 任一维度过期、不匹配、不完整或不可验证；必须 Drop/Quarantine，绝不能 Serve。D/I Authority 不可用时不得将 Stale 降级为 Miss。TTL 仅是优化；F-local Invalidation 不证明 Global Completion/Physical Erasure。

## 13. 性能预算

按 Per-session Bytes/Entries、Global Cache Bytes（遵守 `runtime-scheduling.md` 第 6 节硬件档位上限：`48 MiB` / `256 MiB` / `1 GiB`）、Entry Size、Query Cardinality 和在途 Single-Flight 回填限制内存。避免缓存大型 Evidence Payload。测量 Key Hashing 以及 I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor` Validation 的 CPU 成本；预算 RAM；Disk Cache 可选，但必须按照 I Policy 加密/分区；Runtime Cache 不使用 GPU Memory。各缓存家族 TTL 仍为 TO_VALIDATE，且须满足以下 Phase 1 有限正数边界。

### Phase 1 缓存与 TTL 有限正数边界约束（Local-First 12–16 GB RAM/VRAM；Refs #3912）
所有 Working Set 字节/条目配额、Single-Flight 在途回填上限与各缓存家族 TTL 在配置准入时均 MUST 校验为**严格有限正数（`> 0` 且受有限上限约束）**；`0`、负值、`NaN`/`Inf` 或无界/无限默认值 MUST 被 Fail-closed 拒绝（TTL 仅作优化边界，绝不替代 I `PermissionEpoch` 或 D `ForgetFence`）：
- **按家族 TTL 边界（仅限可缓存条目）**：`cache_ttl_s > 0` 且受 Phase 1 有限上限约束（按敏感度为 `1 s .. 3600 s`）。`RESTRICTED` 与 `SECRET` 分级对象 MUST NOT 使用 `cache_ttl_s = 0`，而 MUST 强制执行显式 `cache_bypass = true`（`NO_CACHE`，与 `SR19-03` 第 3 节对齐），从而保持配置准入对 `cache_ttl_s = 0` 的 Fail-closed 拒绝。
- **Working Set 与 Single-Flight 边界**：`working_set_max_bytes > 0` 与 `max_inflight_fills > 0`（严格受第 6 节硬件档位上限 `48 MiB / 256 MiB / 1 GiB` 约束）。

## 14. 可观测性

指标包括：按 Cache Family 区分的 Hit/Miss/Eviction、S3-FIFO/W-TinyLFU 试用队列与主队列淘汰率、XFetch 提前刷新次数、Single-Flight 合并率与回源放大倍数、Invalidation Lag、Stale-entry Suppression、发布门拒绝次数、Working Set Size/Age、Per-session Quota Pressure、Invalidation Failure、Cache Rebuild，以及 I `PermissionEpoch` 或 D `ForgetFenceGeneration`/`ForgetFenceCursor` 不匹配。绝不暴露未授权 Object Count/Content。使用 Correlation ID 和符合 Policy 的 Resource Ref 审计 Forget/Revocation Invalidation State Transition。

## 15. 接口

D 提供 Canonical Version/Lifecycle、Canonical Commit 和唯一权威 ForgetFence；E 提供 Derived-index Generation/Projection/Publication Event；F 消费 D/I 权威并维护本地 IndexWatermark/Invalidation Generation；I 提供 Authorization、PermissionEpoch、Revocation 和 Global Forget Policy/Completion（不签发 D Fence）；G 独占 ContextVersion；Runtime Scheduler（`ResourceBudgetCoordinator`）控制 Session Teardown、FSM 内存收缩与 Cancellation。Event Payload 必须包含 Resource/Scope Ref、I `PermissionEpoch`、D `ForgetFenceGeneration`/`ForgetFenceCursor`、Generation、Idempotency、Schema Version 和 Retry Semantics。
## 16. 测试场景与可证伪 CI 门禁（SR15-04）
常规场景：跨 Session/Environment Key Collision；不同 Principal/I `PermissionEpoch` 下的同一 Query；Cache Fill 后 Permission 被撤销；Query In-flight 时发生 Forget；Cache Service 宕机；Invalidation Event 丢失，但 I `PermissionEpoch` 或 D `ForgetFenceGeneration`/`ForgetFenceCursor` 已推进；Memory Version 改变；Rebuild 后 Stale Index Cache；Session Close；Capacity Eviction；Index Rebuild/Replay 后已遗忘 Memory 不得复现。
测试还 MUST 覆盖 Duplicate Invalidation 幂等/Conflict、Lost Notification、Checkpoint Gap Quarantine、Snapshot+Contiguous Replay、Reconnect 顺序、Cache Miss/Stale Entry 区分、TargetId Owner 报告边界，以及在 Cache Fill Publication Gate（第 20 节）拒绝 T1 校验/T2 推进/T3 发布竞态。
### Gate-SR15-04-B（扫描污染与缓存击穿压测门禁）
CI 压测 MUST 注入 `10x` 工作集大小的一次性全表扫描与 `200` 并发热点失效，并 MUST 断言：
1. 在 S3-FIFO（或等价 W-TinyLFU）下，热点工作集命中率下降严格 `< 5%`。
2. 在按 `tenant+key` 隔离的 Single-Flight + XFetch 下，回源放大倍数 `<= 1.05x`，且零跨租户或跨 Epoch 共享。
### Gate-SR15-04-C（双语安全条款完整性校验门禁）
CI 校验 MUST 断言 `docs/zh-CN/05-memory-runtime/working-set-and-cache.md` 完整包含第 7 节受保护键/命名空间多租户/上下文/水印/版本绑定安全段落的中文等价条款，且 **Cache Fill Publication Gate** 位于正式规范契约章节（第 20 节）而非 `## 18. 开放问题` 之下。

## 17. 依赖

D Canonical Version/Lifecycle/Forget Identifier；E Index Generation/Rebuild Feed；G Context Read-only Hint；H Authenticated Session Identity；I `PermissionEpoch`/Revocation/Forget Contract 和 Storage Protection；`runtime-scheduling.md`（`ResourceBudgetCoordinator` 硬件档位上限与四态 FSM）。

## 18. 开放问题

OPEN：I `PermissionEpoch` 作用域与传播 SLA；D/E Forget Tombstone Format/Retention；G Minimal Context Summary；H Session Identity Semantics。CANDIDATE：In-memory Per-session Working Set + Shared but Strictly Partitioned Read-through Cache。TO_VALIDATE：按家族 TTL、XFetch `beta` 系数标定和目标硬件上的 Hit-rate Benefit。

## 19. Routing / Scheduling

Working Set Admission 只能发生在 Request Authorization 和 Session Binding 之后。Retrieval 只能将通过 Scope-before-Candidate 和 Canonical/Forget Revalidation 的 Candidate 放入 Working Set。Scheduler（`ResourceBudgetCoordinator`）在插入前强制执行 Per-session/Global Entry/Byte Budget，Interactive Work 优先于 Background Warming，在 `S2_THROTTLED`/`S3_EMERGENCY` 下挂起后台 XFetch 刷新，并在 Session Close、Revocation 或 Forget 时取消 Fill。只有在完整 Authorization/Freshness Key 匹配时，才允许通过 Single-Flight 合并 Cache Fill；否则必须在隔离 Namespace 中执行请求。
## 20. Cache Fill Publication Gate（缓存回填发布门，正式规范契约）
在任何缓存回填发布前（包括 Single-Flight 回填与 XFetch 提前刷新，即 Source Read/Materialization 完成后、Entry 对其他读取可见或可复用前），F MUST 分别向 I 重新验证当前 `PermissionEpoch`，并向 D 重新验证当前 `ForgetFenceGeneration`/`ForgetFenceCursor`。若任一值已推进、目标/Lineage 已被 Fence 覆盖、任一权威不可用，或无法取得权威验证结果，F MUST 丢弃本次回填并 Fail-closed；其 MUST NOT 发布、披露或在之后复用该 Entry。Read-time 的先前检查、Cancellation、Notification 或 F-local Invalidation 均不能替代此 Publication-time Check。回填发布 MUST 采用绑定权威版本的条件/线性化发布边界：将已验证的 I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor` 绑定到 Entry 对外可见的原子状态转换。若在校验与对外可见发布之间任一权威值推进（T1 校验 -> T2 推进 -> T3 发布），或无法建立原子条件，F MUST **直接丢弃**暂存 Entry、拒绝发布并 Fail-closed；禁止先独立校验、后无条件发布。**禁止无界重试**：发生任何原子发布冲突时，F MUST NOT 执行无界重试（对陈旧暂存载荷的发布重试次数上限 `publication_retry_on_conflict = 0`）；后续读取必须受 `ResourceBudgetCoordinator` 预算约束重新发起独立授权的 Source Read。
## 21. 外部一手参考基准
- Yang et al., *FIFO Queues are All You Need for Cache Eviction (SOSP '23, S3-FIFO)*（`https://www.cs.cmu.edu/~rvinayak/papers/s3-fifo-sosp-2023-fifo-queues-are-all-you-need-for-cache-eviction.pdf`）。
- Einziger et al., *TinyLFU: A Highly Efficient Cache Admission Policy (arXiv:1512.00727)*（`https://arxiv.org/pdf/1512.00727`）。
- Vattani et al., *Optimal Probabilistic Cache Stampede Prevention (VLDB '15, XFetch)*（`https://cseweb.ucsd.edu/~avattani/papers/cache_stampede.pdf`）。

<!-- BEGIN:3121_NORMATIVE_POINTER -->
## 规范性引用：感知 Fence 的运行时收敛契约（#3121）

- **权威契约**：[`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md)（[中文镜像](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md)）
- **强制不变量**：六态有界重试流水线（`REQUEST_ACCEPTED -> WORKING_SET_RETURNED`）、严格单调 `(fence_epoch, watermark)`、缓存读路径与回填防复活校验（`entry.fence_epoch >= resolved_fence_epoch`）、确定性全序键 `(score_desc, memory_id_asc, version_seq_desc)`，以及对齐 `#3116` 的 Fail-Closed 错误码（`WATERMARK_UNAVAILABLE`、`STALE_FENCE`、`NOT_FOUND_OR_DENIED`、`AUTH_FAILED`；严禁静默返回 `[]`）。
- **适用文档**：`docs/zh-CN/05-memory-runtime/working-set-and-cache.md`（对应根文档 `05-memory-runtime/working-set-and-cache.md`）
<!-- END:3121_NORMATIVE_POINTER -->
