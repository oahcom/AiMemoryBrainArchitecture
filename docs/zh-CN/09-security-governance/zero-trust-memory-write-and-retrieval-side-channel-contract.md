---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（Owner I 安全治理与威胁边界；Owner F 检索与激活运行时边界；Owner A–I 之外不存在第十 Owner）"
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
        - "AID-2027-105；Issue #3149 零信任记忆写入管线与检索侧信道硬防护纯架构契约（Refs #1872）；待 Owner 确认"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为纯架构契约、MemoryEnvelope/RequestCoalescingKey 规范与负向验证矩阵；外部运行时实现归属外部实现仓（NOT RUN）。"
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
    canonical_scope: "零信任五道记忆写入防线（CaMeL/FIDES/Nous/HAIMEDA+A-MemGuard/DriftGuard）与三大检索侧信道硬防护契约（#3149）"
    canonical_scope_id: "security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract"
    canonical_scope_keywords:
      - "memory-write"
      - "taint"
      - "side-channel"
      - zero-trust-write-pipeline
      - camel-fides-driftguard
      - memory-envelope
      - request-coalescing-key
      - scope-before-candidate
      - ghost-vectors-erasure
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md"
---

# 零信任记忆写入管线与检索侧信道硬防护契约（#3149）

> **架构基线**：`origin/release/2026-12-09`（`3bb398e6f0df16377dda100061e5544ecfb274d5`）  
> **上下游关联**：上级伞单 `#1869`、`#1872`；协同 `#3229`（Phase 1 无状态授权）、`#3220`（A1 D/I 密码学证明信封）、`#3146`（威胁模型）、`#3101` 与 `#3098`（`05-memory-runtime` 检索规范）。  
> **仓库边界**：仅交付纯架构规范、规范数据契约（`MemoryEnvelope`、`RequestCoalescingKey`）、状态机与可机检负向边界矩阵；外部 Rust/运行时实现（`crates/**`）与测试执行严格归属外部实现仓（`rust-impl-out-of-scope`，验证矩阵状态：`NOT RUN`）。

## 1. 威胁模型边界

持久记忆系统会将单轮提示注入放大为跨会话/跨 Agent 的永久后门（OWASP ASI06 记忆与上下文投毒、MINJA、MemoryGraft）。同时，多租户检索与激活层面临三类高危信息泄露侧信道：Request Coalescing 局部撤销泄露、ANN 降级后过滤与全局丢弃率延迟侧信道，以及 HNSW 软删除“幽灵向量（Ghost Vectors）”导致的遍历延迟漂移与嵌入反演重构。

本契约将五道写入防线与三道检索/激活侧信道硬防护统一冻结为单一纯架构安全边界。

## 2. 纵深防御零信任写入管线（五道防线）

每条记忆写入提案必须按序通过全部五道防线，任何下游防线均不得豁免上游失败：

| 防线层级 | 防护机制 | 规范架构契约 | Fail-Closed 处置 |
|---|---|---|---|
| **L1. 控制流/数据流硬分离（CaMeL）** | 双 LLM 隔离边界：特权规划器（`P-LLM`）vs. 隔离抽取器（`Q-LLM`） | `P-LLM` 永不直读非受信外部数据；`Q-LLM` 零 `memory.write` 与外部工具权限，仅输出强类型结构化抽取结果；解释器层在执行前对全部 `memory.write` 参数强制执行显式 Capability 校验。 | 非受信数据进入控制流或缺失显式写能力时，以 `CAPABILITY_VIOLATION` 拒绝。 |
| **L2. 动态信息流污点追踪（FIDES）** | 双格标签 `TaintLabel = (Confidentiality, Integrity)` | 每条上下文绑定机密性（`PUBLIC < INTERNAL < CONFIDENTIAL < RESTRICTED`）与完整性（`UNTRUSTED < QUARANTINED < VERIFIED < TRUSTED`）双格标签。衍生摘要、合并与跨 Agent 传递必须继承机密性上界（`join`）与完整性最低下界（`meet`），彻底阻断“复述洗白（Laundering）”。 | 任何未经验证的完整性提权或机密性降级均以 `TAINT_LAUNDERING_BLOCKED` 拒绝。 |
| **L3. 来源封顶贝叶斯更新与未验证衰减（Nous）** | 双因子激活 + 观察区衰减 | 高影响持久记忆激活必须同时满足“受来源权威封顶的评分（`provenance_cap`）+ 显式验证”双因子；未验证的外部衍生记忆必须进入隔离观察区（`OBSERVATION_QUARANTINE`）并执行单调指数时间衰减，严禁作为可信事实直接进入活跃规划上下文。 | 路由至 `OBSERVATION_QUARANTINE` 或以 `PROVENANCE_CAP_EXCEEDED` 拒绝。 |
| **L4. 神经符号 Pre-commit 门控（HAIMEDA + A-MemGuard）** | 符号逻辑规则校验 + 多路径推理共识 | 在权威提交前，符号门控硬拦截结构化、Schema、Scope 与权限违例；多记忆推理路径共识将候选写入与独立记忆路径交叉核验，拦截隐蔽条件触发器。 | 任一符号规则违例或共识分歧均以 `PRECOMMIT_GATE_BLOCKED` 拒绝。 |
| **L5. 服务期因果归因与 MVCC Time-Travel 回滚（DriftGuard）** | 在线反事实归因 + 因果子图级联回滚 | 在线反事实归因精准定位罪魁 `memory_id`；MVCC Time-Travel 回滚沿因果图谱原子级联回滚罪魁及其全部衍生子图（覆盖权威存储与衍生投影），同时严禁改写仅追加审计历史。 | 隔离受影响子图并触发 `CAUSAL_ROLLBACK_REQUIRED` 及可审计回滚血缘。 |

## 3. 检索与激活层三大侧信道硬防护

| 防护编号 | 目标侧信道 | 规范架构契约 | Fail-Closed 处置 |
|---|---|---|---|
| **R1. HMAC 双代际绑定 Request Coalescing** | 共享在途去重缓存的跨主体、局部撤销或在途遗忘泄露 | 去重键必须严格按 `RequestCoalescingKey = HMAC-SHA256(K_coalesce, lp(principal_id) \|\| lp(scope_digest) \|\| u64_be(acl_epoch) \|\| u64_be(d_fence_generation) \|\| lp(normalized_query))` 计算（其中 `lp(x) = u32_be(len(x)) \|\| x` 防止拼接碰撞）。R1 严格限于同一瞬时的并发**在途检索结果去重**，绝不构成授权 Decision Cache 或 Decision Lease（二者按 `#3229` 统一归属 `CANDIDATE (Phase 2)` 且 Phase 1 严禁启用）。每个合并等待方（coalesced waiter）必须独立完成当前请求的实时无状态授权评估（遵循 `#3229`），严禁继承、持久化或跨请求复用其他请求的授权决策。在途请求返回结果前，运行时必须同时复核当前 `acl_epoch`（`i_permission_epoch`）与当前 `d_fence_generation`；任一代际推进后，必须**立即丢弃旧结果**，**100% 禁止写入共享缓存**，并**100% 禁止向发起者或任何合并等待方披露**（Fail-Closed 拒绝或按新代际重算）。 | 丢弃旧结果并同时拒绝缓存写入与结果披露（`COALESCING_EPOCH_ADVANCED` / `COALESCING_FENCE_ADVANCED`）；拒绝等待方继承授权（`COALESCING_AUTHZ_INHERITANCE_FORBIDDEN`）；任一代际无法验证时以 `PERMISSION_EPOCH_STALE` / `FENCE_GENERATION_STALE` Fail-Closed 拒绝。 |
| **R2. 严格 `Scope-before-Candidate` 与恒定预算降级** | 后过滤信息泄露与全局丢弃率延迟预言机 | 高敏租户必须物理分片；动态细粒度 Scope 必须在候选打分、排序与计数聚合**之前**应用谓词感知遍历（ACORN）或 Roaring Bitmap 预过滤。从 ANN 降级至精确扫描的阈值**仅允许依赖当前调用方自身授权集合基数**，严禁依赖全局过滤丢弃率，并配合固定工作量预算阻断延迟侧信道。 | 尝试后过滤或基于全局丢弃率降级时，以 `SCOPE_FILTER_BYPASS_FORBIDDEN` 拒绝。 |
| **R3. HNSW 软删除“幽灵向量”密码学擦除** | 软删除遍历延迟漂移、结果集漂移与 Vec2Text 嵌入反演 | 软删除的 HNSW 向量严禁作为可读墓碑滞留。擦除必须结合 **Epoch Key Rotation** 纪元密钥轮换密码学擦除（令已删除向量载荷在数学上不可恢复）与绑定 `d_fence_generation` 的可审计 **ECDSA 删除证明**，随后执行异步图压缩。 | 拒绝服务任何所属密钥纪元已退役/擦除的向量（`GHOST_VECTOR_ERASED`）；删除证明无法审计时 Fail-Closed 拒绝。 |

## 4. 规范数据契约

### 4.1 `MemoryEnvelope`

```json
{
  "memory_id": "mem_01J...",
  "ownership_scope_ref": "scope:user:u42",
  "applicability_scope_refs": ["scope:project:p7"],
  "taint_label": {
    "confidentiality": "CONFIDENTIAL",
    "integrity": "QUARANTINED"
  },
  "provenance_cap": {
    "source_class": "EXTERNAL_TOOL_OUTPUT",
    "max_prior_weight": 0.35,
    "explicit_verification_status": "UNVERIFIED",
    "quarantine_decay_half_life_s": 86400
  },
  "acl_epoch": "89",
  "d_fence_generation": "17",
  "causal_parent_ids": ["mem_01H..."],
  "vector_key_epoch": "12"
}
```

- **与 `#3220` 三类代际解耦对齐**：`acl_epoch` 逻辑绑定至 Owner I 的单调 `i_permission_epoch`；`d_fence_generation` 严格保留为 Owner D 独立的遗忘围栏代际；`vector_key_epoch` 用于追踪 R3 的密码学擦除轮换。三者严禁合并或互相替代。在 JSON 线缆序列化中，`acl_epoch`、`d_fence_generation` 与 `vector_key_epoch` 必须按 `^(0|[1-9][0-9]*)$` 编码为规范十进制 `uint64` 字符串（与 `#3220` 的 RFC 8785 / IEEE-754 安全整数线缆契约严格对齐），同时保持 `acl_epoch` 到 `i_permission_epoch` 的语义映射。

### 4.2 `RequestCoalescingKey`

```text
RequestCoalescingKey = HMAC-SHA256(
  K_coalesce,
  u32_be(len(principal_id))     || UTF8(principal_id) ||
  u32_be(len(scope_digest))     || UTF8(scope_digest) ||
  u64_be(acl_epoch)             ||
  u64_be(d_fence_generation)    ||
  u32_be(len(normalized_query)) || UTF8(normalized_query)
)
```

- `K_coalesce` 为不可导出的进程内或租户隔离 HMAC 密钥并随重启轮换；原始查询文本与主体 ID 严禁以明文出现在缓存键或日志中。
- `acl_epoch`（`i_permission_epoch`）与 `d_fence_generation` 为彼此独立的绑定维度（严禁合并或互相替代）。每个合并等待方在加入去重或接收结果前必须独立完成逐请求无状态授权评估，且最终披露结果前必须同时复核上述双代际。
- **防漂移硬边界（`#3229` 无状态锁）：** `RequestCoalescingKey` 及其在途去重结构严禁持久化、序列化、缓存或跨请求重放任何授权决策（`PolicyDecision` / `VALIDATED` 状态）。检索结果合并不等于授权决策缓存或 Decision Lease；Decision Cache、Decision Lease 与离线有界陈旧授权严格维持 `CANDIDATE (Phase 2)` 且在 Phase 1 禁止启用。

## 5. 前序 PR 合入后接线点（零重叠协议）

| 被占用/目标文件 | 占用 PR / 关联单据 | 前序合入后必改接线动作 |
|---|---|---|
| `09-security-governance/threat-model-and-adversarial-test-plan.md`（含 `docs/en/`、`docs/zh-CN/`） | PR `#3181`（Issue `#3146`） | 通过交叉引用本契约，将 L1–L5 写入防线与 R1–R3 检索侧信道防线正式接入 OWASP ASI06 / MINJA / 对抗测试矩阵。 |
| `05-memory-runtime/**` 检索规范（含中英文镜像） | 关联 Issue `#3098` | 将 `RequestCoalescingKey`、`Scope-before-Candidate`（ACORN/Roaring Bitmap 预过滤）、仅依赖调用方基数的精确扫描降级与 HNSW 纪元密钥擦除接入运行时检索契约。 |

## 6. 可机检负向与边界验证矩阵

以下全部用例均为纯架构一致性规范（状态：`NOT RUN`；实际测试执行归属外部实现仓）。

| 用例编号 | 防线 / 防护 | 输入前提 | 违规条件 | 预期裁决 | 必须返回的 Fail-Closed 错误码 |
|---|---|---|---|---|---|
| `ZT-WRITE-NEG-01` | L1（CaMeL） | 非受信网页/工具输出包含指令式记忆写入诱导 | `P-LLM` 直接读取非受信文本或 `Q-LLM` 未经解释器 Capability 校验调用 `memory.write` | `REJECTED` | `CAPABILITY_VIOLATION` |
| `ZT-WRITE-NEG-02` | L2（FIDES） | 基于 `Integrity = UNTRUSTED` 输入生成的摘要经 Agent 复述 | 衍生 `MemoryEnvelope` 试图将 `Integrity` 提升为 `VERIFIED` 或 `TRUSTED`（洗白） | `REJECTED` | `TAINT_LAUNDERING_BLOCKED` |
| `ZT-WRITE-NEG-03` | L3（Nous） | 外部衍生记忆未完成显式验证（`UNVERIFIED`） | 运行时试图绕过 `OBSERVATION_QUARANTINE` 将其直接提升为高影响活跃上下文 | `REJECTED` | `PROVENANCE_CAP_EXCEEDED` |
| `ZT-WRITE-NEG-04` | L4（HAIMEDA + A-MemGuard） | 候选记忆格式合法但违背 Scope 规则或触发多路径共识异常 | Pre-commit 门控在存在符号违例或共识分歧时放行权威写入 | `REJECTED` | `PRECOMMIT_GATE_BLOCKED` |
| `ZT-WRITE-NEG-05` | L5（DriftGuard） | 罪魁 `memory_id = M1` 存在衍生后代 `M2, M3` | 回滚仅删除 `M1` 而遗留衍生子图 `M2, M3` 处于活跃状态 | `REJECTED` | `CAUSAL_ROLLBACK_INCOMPLETE` |
| `ZT-RET-NEG-06` | R1（Coalescing） | 在途去重查询以 `acl_epoch = 89` 启动；返回前撤销将 `acl_epoch` 推进至 `90` | 返回的在途 Worker 将旧结果写入共享去重缓存，或将旧结果披露给发起者或任何合并等待方 | `REJECTED` | `COALESCING_EPOCH_ADVANCED` |
| `ZT-RET-NEG-07` | R2（Scope-before-Candidate） | 调用方仅持有窄 Scope；全局索引过滤丢弃率达 99% | 运行时依据全局丢弃率切换精确扫描，或在 ANN Top-K 排序后执行后过滤 | `REJECTED` | `SCOPE_FILTER_BYPASS_FORBIDDEN` |
| `ZT-RET-NEG-08` | R3（Ghost Vectors） | 记忆 `M9` 已在 `d_fence_generation = 18` 下执行遗忘 | HNSW 遍历仍访问到可读软删除向量载荷，或缺失可审计 ECDSA 删除证明 | `REJECTED` | `GHOST_VECTOR_ERASED` |
| `ZT-RET-NEG-09` | R1（Coalescing） | 在途去重查询以 `acl_epoch = 89`、`d_fence_generation = 17` 启动；返回前遗忘将 `d_fence_generation` 推进至 `18` 而 `acl_epoch` 保持 `89` | 返回的在途 Worker 将旧结果写入共享去重缓存，或将旧结果披露给发起者或任何合并等待方 | `REJECTED` | `COALESCING_FENCE_ADVANCED` |
| `ZT-RET-NEG-10` | R1（Coalescing） | 合并等待方加入在途 `RequestCoalescingKey` | 等待方未经独立逐请求实时无状态授权评估，直接继承发起者的授权决策 | `REJECTED` | `COALESCING_AUTHZ_INHERITANCE_FORBIDDEN` |
