---
document_metadata:
  domain: "ai-development"
  role: "work-record"
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: "Approved"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Applicable-To-Current-Version"
      approved_version:
        scheme: "content-hash"
        value: "c564bf4523fc054aa2204cd784d6a0726a40bf7b1d70acab8bb5e9757f794935"
    evidence_verification:
      verification_status: "Unverified"
      last_verification_note: "Cross-layer architecture arbitration (4 OPEN items) DECIDED 2026-12-02; full runtime implementation closure remains Unverified."
    usage_status: "Active"
    modification_status: "Modified"
  authority:
    canonical_status: "Non-Canonical"
    normative_status: "Informative"
    canonical_conflict_status: "None"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Cognitive Runtime & Authority 跨层架构收敛工作记录

**文档路径：** `14-ai-development/work-items/AID-2026-001/cognitive-runtime-authority-convergence-20261201.md`  
**代码基线：** `oahcom/AiMemoryBrainArchitecture` — `main@416a03cbd0d4de9264b6b001f5c1c260ffa331ae`  
**Owner Rulings：** PR #2078、PR #2081（2026-12-01，均已合并）  
**前序研究材料：** PR #2087 中五份研究初稿  
**文档性质：** Draft / Verified / Active / Non-Canonical / Informative

---

## 0. 目的、范围与状态约定

### 0.1 目的

本文将 L3 Cognitive Runtime、L4 BMCP、D/I 权威投影、Forget 与 Cognitive Lifecycle、Fact-Claim 真值演化、Context 版本固定，以及 FTS5/向量检索一致性统一到一份跨层架构收敛工作记录中。

本文替代 PR #2087 中五份彼此独立的研究初稿作为本 Work Item 的统一研究入口。替代的是研究组织与架构叙述，不意味着旧文档中所有提案已经被代码实现、Owner 接受或规范化。

本文以 `main@416a03c` 的实际代码和已合并 Owner Rulings 为证据边界。设计建议与已实现能力严格分开，不将候选类型、未来接口、文档决策方向写成当前实现。

### 0.2 状态标签

| 标签 | 含义 |
|---|---|
| `[已实现]` | 指定基线代码中存在可定位实现；不自动代表跨层完整或生产验收通过 |
| `[FIXED IN PR #2087]` | 仅用于能由 PR #2087 的实际代码差异证明已修复的缺陷 |
| `[OPEN]` | 已有部分代码或设计依据，但跨层闭环、权威性、并发语义或验收证据尚不完整 |
| `[NOT IMPLEMENTED]` | 指定基线中没有可核实的实现；仅有提案、文档或接口设想不能升级 |

特别约束：

1. `DECIDED` 是 Owner 对特定架构范围作出的裁决，不等于代码已实现。
2. `Verified` 是本工作记录的证据核验状态，不代表所有建议的能力已通过测试。
3. `Strict` / `NonStrict` 是 FTS5 已存在的检索一致性模式，不代表完整的混合检索一致性协议已实现。
4. `ConflictSet`、`ContextVersion`、`DerivedIndexWatermark`、`VerifiedIndexGeneration` 等名称，除非有真实类型定义，否则只能作为架构术语或候选提案，不能伪装成现有 Rust 类型。
5. 本文不创建、不假设 `FactVersion` 类型。

### 0.3 Owner Rulings 的适用边界

PR #2078 落地的 2026-12-01 Owner Rulings 包括：

- 保留现有 13 个物理 Cargo crates；四个逻辑支柱只是架构分组，`brain-cli` 单列为 `E2E-VS-01` 总装入口。
- BMCP `1.2.17` 是 Phase 1 唯一 `DECIDED` 协议基线；超出 `1.2.17` 的 `1.3.0` 演进归 Phase 2。
- Phase 1 禁止静默 reinstatement；允许恢复时必须追加新 Revision/Claim，并携带新 provenance。
- D 是唯一逻辑 Forget Fence / Commit Cursor 签发者；本地 SQLite 自增序列不得形成竞争签发权；FTS5 保持 `TO_VALIDATE`。

PR #2081 对应的存储裁决进一步明确：

- D 唯一签发逻辑 Fence/Cursor。
- FTS5 仅以 external-content index 候选形式准入，并要求并发测试。
- 只有 `SC-04..18`、`TAB-G1..G5` 与 Forget-erasure consistency 全部通过，FTS5 才能从 `TO_VALIDATE` 升格为 `DECIDED`。

以上是范围限定的 Owner 决策，不是实现或测试完成声明。

---

## 1. 总体架构：L3 Cognitive Runtime 与 L4 BMCP 的双路径

### 1.1 收敛结论

**L3 是同进程认知执行边界；L4 是跨边界协议与协调边界。二者协作，但不能相互替代。**

同进程调用不应被强制包装成 BMCP 消息；跨 Owner、跨进程或外部适配器交互也不能借助“同进程 Fast Path”的名义绕过身份、授权、Scope、Forget 和协议验证。

```text
                       Agent / Application
                               |
                   +-----------+-----------+
                   |                       |
                   v                       v
          L3 Cognitive Runtime       L4 BMCP Endpoint
             same-process             cross-boundary
                   |                       |
            typed Rust calls        BMCP 1.2.17 Envelope
                   |                       |
          +--------+--------+        bmcp-server
          |        |        |              |
          v        v        v              v
      memory-   memory-  agent-       Protocol
       store    context integration   validation
          |        |        |              |
          +--------+--------+--------------+
                           |
                    L2 Authority / Store
                           |
                     D / I Authority
```

**[已实现]** `crates/memory-store/src/lib.rs::MemoryStore` 提供类型化存储门面，包括 `read_current`、`read_memory`、`read_revision`、`write_revision`、`prepare_version`、`publish_prepared`、`publication_state`、`forget_memory`、`forget_version`。它通过 `MemoryStorage` Port 编排，不是完整的 Cognitive Runtime。

**[已实现]** `crates/memory-context/src/lib.rs` 提供 Context 候选、快照、变更集和交付相关模型；`ContextSnapshot` 与 `apply_change_set` 支持内存态快照变更及版本检查。

**[已实现]** `crates/agent-integration/src/lib.rs` 提供 Adapter capability tier、RequestAssembler、DeliveryState、AppliedAttestation、ContextDeliveryAdapter，以及内存和文件型参考适配器。

**[已实现]** `crates/bmcp-protocol/src/unified_1_2_17.rs` 提供 BMCP Unified `1.2.17` envelope 校验入口，包括 `validate_unified_1_2_17_envelope` 和校验报告。协议基线由 Owner 明确限定为 Phase 1 的 `1.2.17`。

**[已实现]** `crates/bmcp-server/src/lib.rs` 提供 TCP Server 生命周期、连接并发限制、请求 deadline、请求读取和响应处理骨架。

**[OPEN]** 上述模块尚不能被等同为一个已经闭合的 `CognitiveRuntime`。当前证据显示的是存储门面、Context 模型、Adapter 参考实现和 BMCP 协议/服务器组件；不能据此声称已有完整的统一运行时 Trait、端到端 Fast Path 与 BMCP Path 双路编排、统一授权注入及运行时绑定。

**[OPEN]** `agent-integration` 源码注释明确其不负责模型推理、网络传输、持久化、BMCP negotiation 或生产 telemetry。其 Adapter 能力不能被解释为完整 Agent Runtime。

### 1.2 L3 Fast Path 的职责边界

L3 Fast Path 应承担：

1. 同进程类型化调用和低开销数据传递。
2. 复用已验证的身份、Scope 与授权上下文。
3. 调用 `memory-store` / `memory-context` 的领域能力。
4. 在读取、发布和交付边界执行适用的 D/I 权威投影检查。
5. 让本地并发、版本冲突和失效结果显式返回。
6. 不把临时工作集当成持久化权威数据。

**[已实现]** `MemoryStore` 已提供 Scope 参数校验及存储 Port 调用；`MemoryStore::forget_memory` 和 `forget_version` 将 Forget 请求下沉到 Storage。

**[已实现]** `agent-integration::DeliveryRecord::transition` 要求进入 `Applied` 前存在匹配目标 Context Version 的 `AppliedAttestation`。`Received`、`Accepted`、`Applied` 是分离的证据阶段，不能由前一阶段自动推导后一阶段。

**[OPEN]** L3 统一执行入口尚未证明所有 Fast Path 都在每次读取和发布时重新验证 D Fence 与 I PermissionEpoch。不得仅凭 Storage API 接收 `scope` 参数，就宣称完整的 principal/tenant 身份绑定和权限门禁已在所有调用路径落实。

### 1.3 L4 BMCP Path 的职责边界

L4 适用于：

- 跨 Owner 或跨进程的请求与响应。
- 需要明确协议 Envelope、消息类型和分支约束的交互。
- 需要区分传输接收、业务接受、实际应用和回执的交付流程。
- 需要持久化协议证据并在故障后恢复的场景。

**[已实现]** BMCP `1.2.17` 校验器基于 branch spec 对消息类型、必填字段、枚举、声明字段和条件约束进行验证。

**[已实现]** `agent-integration::EvidenceStage` 和 Delivery 生命周期区分 `Received`、`Accepted`、`Applied`；`AppliedAttestation` 绑定目标 Context Version 和 Adapter/Agent/Boundary 标识。

**[OPEN]** BMCP Server 当前实现不能单独证明已建立完整的 BMCP 业务处理、Owner 权威决策、持久化回执与崩溃恢复链路。传输成功不等于 Memory Commit 成功，也不等于 Context 已被 Adapter 应用。

### 1.4 双路径共同约束

| 约束 | L3 Fast Path | L4 BMCP Path |
|---|---|---|
| 身份 | 使用已验证的强类型身份上下文 | 验证跨边界身份与协议主体 |
| Scope | 每次操作执行 Scope 约束 | 协议主体与请求 Scope 必须绑定 |
| D Fence | 读取和发布均不能绕过 | 请求处理和回执不能绕过 |
| I PermissionEpoch | 使用当前权威 Epoch | 跨边界验证当前授权 Epoch |
| 完成语义 | 返回本地业务结果 | 区分 Received / Accepted / Applied |
| 失败处理 | 显式冲突或拒绝 | 显式拒绝、未知状态和恢复对账 |
| 数据权威 | 不把缓存或索引作为权威 | 不把协议 Envelope 作为 Canonical Store |

**[OPEN]** 两条路径尚需共享同一套可验证的六维安全不变量，不能各自维护互不兼容的授权和 Forget 判断。

---

## 2. L3 多实例隔离与 D/I 权威投影

### 2.1 权威职责

跨层收敛必须明确两个不同的逻辑权威：

- **D：** 唯一签发逻辑 Forget Fence Generation 与 Commit Cursor，并拥有 Canonical Commit / Forget 的逻辑顺序。
- **I：** 唯一签发 PermissionEpoch，并拥有授权与全局安全策略权威。

Storage、L3 Runtime、FTS5 和未来向量索引均是消费者或物理执行者，不得自行发明 D/I 的逻辑权威值。

**[已实现]** `crates/memory-event-store-sqlite/src/authoritative_fence.rs` 与 `crates/memory-storage-sqlite/src/authoritative_fence.rs` 存在存储侧权威 Fence 投影实现。

**[已实现]** `AuthoritativeFenceProjection` 包含 `namespace_key`、`d_fence_generation`、`d_commit_cursor`、`i_permission_epoch` 和 `reason_digest`；`AuthorityWatermarks` 表达 D Fence Generation 与 I PermissionEpoch 的观测水位。

**[已实现]** `crates/memory-compiler/src/authoritative_fence.rs::AuthoritativeCompilerFenceGate::evaluate_scopes` 提供按 Scope 和权威水位评估编译门禁的实现。

**[OPEN]** 当前存储侧投影存在，并不意味着 D/I 的所有生产签发、持久化、投影、读取和恢复链路已经闭合。Owner Ruling 已明确禁止 Storage 本地序列形成竞争逻辑 Fence/Cursor 签发权；实现与裁决之间仍需持续核对。

### 2.2 六维安全不变量

L3 的每次读取、写入、Context 发布和检索结果交付，都必须能够绑定并验证以下六个维度：

| 维度 | 权威或来源 | 安全含义 | 当前状态 |
|---|---|---|---|
| 1. Resolved Principal | 已验证身份上下文 | 明确当前调用主体，不接受仅凭字符串自报身份 | `[PARTIAL]` 运行时读取上下文类型；可信身份解析及生产全路径接入 `[OPEN]` |
| 2. Resolved Scope | `ScopeRef` 与授权范围 | 操作对象必须处于主体获准访问的 Scope 内 | `[已实现]` 运行时上下文建模及测试；生产全路径授权门禁 `[OPEN]` |
| 3. I PermissionEpoch | I | 权限或策略更新后旧授权不得继续生效 | `[PARTIAL]` 运行时上下文建模及测试；持久化权威存储与全路径复核 `[OPEN]` |
| 4. D ForgetFenceGeneration | D | 撤销后旧工作集、索引、缓存和派生数据不得继续服务 | `[PARTIAL]` 运行时上下文建模及测试；持久化撤销权威与完整生产闭环 `[OPEN]` |
| 5. D CommitCursor | D | 证明所读数据处于可接受的 Canonical Commit 位置 | `[PARTIAL]` 运行时上下文建模及测试；统一生产消费者门禁 `[OPEN]` |
| 6. VerifiedIndexGeneration | F/索引验证流程 | 只有经验证且未失效的索引代次才可提供候选结果 | `[PARTIAL]` 运行时读取上下文建模及测试；完整索引代次证明、发布验证及 TEC-007 向量后端接入 `[OPEN]` |

六维安全判断可以表示为：

```text
ServeAllowed =
    PrincipalResolved
 && ScopeAuthorized
 && PermissionEpochCurrent
 && ForgetFenceCurrent
 && CommitCursorSufficient
 && IndexGenerationVerified
```

该表达式是架构验收不变量，不是声称仓库已经存在名为 `ServeAllowed` 的 Rust API。

### 2.3 多实例隔离规则

L3 多实例隔离的建议边界：

- 不同 Principal/Tenant 不共享可变工作集。
- 同一 Principal/Tenant 下不同 Scope 的缓存条目必须隔离。
- 工作集条目必须绑定装载时的 D Fence Generation 和 I PermissionEpoch。
- 读取前检查当前权威值；读取期间若发生代次变化，结果不得未经复核直接发布。
- 旧代次整体失效是安全保障；逐条缓存删除只能作为回收手段。
- Runtime 生命周期结束时释放私有工作集和 scratch buffer。
- 工作集、缓存或索引都不能替代 L2 权威存储。

**[已实现]** `ScopeRef`、`ActorRef` 和单调 `Epoch` 是 Phase 1 强类型基线，已在 Owner Ruling 中确认。

**[PARTIAL]** `memory-runtime` 已有 `VerifiedReadContext` 运行时上下文实现，并通过 `verified_read_context.rs` 的 15 个集成测试及 3 个 doctest；这证明了运行时类型与相应测试范围，不等于生产全路径已接入。

**[OPEN]** 多实例生产隔离、完整工作集代次绑定、生产读取路径的原子检查及 Reader Drain 屏障仍须分别取得实现证据；持久化权威存储也尚未闭环。不得将研究文本或局部测试结果表述为生产全路径完成。

### 2.4 Fail-Closed 与 anti-rollback

以下情形必须拒绝受影响数据的读取、发布或交付：

- Principal 无法解析或授权凭证不可信。
- Scope 缺失、为空或与数据不匹配。
- I PermissionEpoch 缺失、回退或过期。
- D Fence Generation / Commit Cursor 缺失、回退或投影不完整。
- 索引代次未经验证、校验失败或无法证明覆盖当前 Fence。
- 恢复、重放或备份切换尚未完成 D/I 权威状态复核。

**[已实现]** `MemoryStore` 对空 Scope 执行拒绝；存储实现对 Memory/Version Forget Fence 有读取隐藏及写入拒绝路径。

**[OPEN]** 从所有运行时入口到所有派生索引、Context 发布、Delivery 和恢复路径的统一 Fail-Closed 证明尚未完成。

---

## 3. 双轨分离：Authoritative Forget 与 Cognitive Lifecycle

### 3.1 两条轨道不能合并为一个生命周期

Authoritative Forget 是安全和授权撤销；Cognitive Lifecycle 是认知价值、激活程度和归纳组织。二者的权威来源、完成语义和恢复规则不同。

| 维度 | Authoritative Forget | Cognitive Lifecycle |
|---|---|---|
| 目的 | 禁止继续使用被撤销数据 | 调整认知优先级与组织方式 |
| 权威 | D 的 Forget 状态，I 的授权/策略 | Activation Policy |
| 影响 | 读取、派生、索引、交付及恢复 | 激活、归档、归纳、排序 |
| 可逆性 | 不允许普通流程恢复 | 可按策略重新激活 |
| Fence | 必须遵守 | 不得自行创建或推进 |
| 物理擦除 | 按适用治理策略处理 | 不因降权或归档而触发 |

### 3.2 现有实现锚点

**[已实现]** `crates/memory-domain/src/lib.rs::MemoryLifecycle` 定义记忆生命周期状态，其中包含 `Forgotten`、`Superseded` 等状态。

**[已实现]** `crates/memory-storage/src/lib.rs` 定义 `PublicationState`，用于区分准备隐藏与已发布状态；`MemoryStore::publication_state` 读取持久化准备/发布状态。

**[已实现]** `crates/memory-store/src/lib.rs::forget_memory` 和 `forget_version` 提供 Memory 级和 Version 级 Forget 门面。

**[已实现]** `crates/memory-storage-sqlite/src/authoritative_fence.rs` 和 `crates/memory-event-store-sqlite/src/authoritative_fence.rs` 提供存储侧 Fence 投影能力。

**[已实现]** `crates/memory-compiler/src/authoritative_fence.rs` 存在编译门禁评估。

**[已实现]** `05-memory-runtime/activation-policy-engine.md` 定义 Cognitive Lifecycle 策略边界。

**[OPEN]** 不能将 `MemoryLifecycle::Superseded` 当成跨对象、强类型、可追溯的 Fact/Claim `Supersedes` 关系。泛化 Memory 生命周期状态不等于语义真值替代关系。

**[OPEN]** `PublicationState` 是发布过程状态，不是 Forget 权威状态，也不是认知激活状态。

### 3.3 Authoritative Forget 闭环

目标链路：

```text
Authorized Forget Request
          |
          v
D-owned Forget Operation
          |
          v
D Fence Generation + Commit Cursor
          |
          v
Storage Projection / Read Gate
          |
          +------> L3 Working Set
          |
          +------> FTS5 / Vector Index
          |
          +------> Context / Delivery
          |
          +------> Replay / Restore
          |
          v
Revocation Closure + Erasure Evidence
```

**[已实现]** Memory/Version 级 Forget 已存在；已有 E2E 覆盖部分 Forget、Sibling Version 隔离、Forget 后提交拒绝及 Restore 防复活行为。

**[OPEN]** 跨派生图的完整撤销闭包、独立来源重新归纳、全部缓存与索引撤销、跨节点恢复后的全局完成证明仍需独立验收。

**[OPEN]** Storage 投影必须消费 D 提供的权威 generation/cursor；禁止把本地 SQLite 自增序列解释为 D 逻辑权威。相关物理一致性契约指出的本地序列分叉风险，必须以实际代码整改和恢复证据关闭。

### 3.4 Cognitive Lifecycle 闭环

认知生命周期可包含：

```text
Active
  |
  v
Activation Evaluation
  |
  +------> Remain Active
  |
  +------> Decay / Lower Priority
  |
  +------> Archive
  |
  +------> Consolidation Candidate
                 |
                 v
          Semantic Derivation
                 |
                 v
          Provenance Linking
```

**[已实现]** `MemoryLifecycle` 提供部分生命周期状态表达。

**[OPEN]** `activation-policy-engine.md` 定义的是认知策略边界；不能据此声称激活评分、时间衰减、自动归档和归纳状态机已在当前 Rust 代码中完整实现。

**[PARTIAL]** `crates/memory-runtime/src/activation_policy.rs` 已实现 `ActivationPolicyEngine`、`ActivationGateContext`、`ActivationDecision` 与 `ActivationAuditRecord`。硬门禁按候选身份、Authority verification、索引完整性、候选 Fence proof、Forget Fence、Permission Epoch、Scope、Commit Cursor、Lifecycle 和 Freshness 的顺序 fail closed。

**[PARTIAL]** `crates/brain-cli/src/main.rs::gate_candidates_with_activation_policy` 已将 FTS5 候选接入 `build_context` 前的推荐门禁。`run_compile` 通过 `read_cli_authority_snapshot` 读取两个持久化来源：`SqliteMemoryStorage::open(storage_database_path)` 提供 `canonical_authority_watermarks`、`max_canonical_commit_cursor` 及 `authoritative_canonical_fences` 中的 Memory/Version target 状态；`AuthoritativeForgetFence::open(event_database_path)` 提供 EventStore namespace projection、namespace fence 状态及 Memory/Version target 状态。`read_cli_authority_snapshot` 按 `ScopeRef.namespace_key` 查询 namespace projection/fence，并以同一 namespace key 匹配候选 Scope。两侧读取的 Fence generation、Commit Cursor 和 Permission Epoch 取最大值，target-fenced Memory ID 取并集。只有两侧存储均成功打开且全部请求读取成功后，CLI 才传递 `authority_verified = true`。候选 Memory/Version 命中任一存储的 target fence，或命中 EventStore namespace fence，都会进入 `fenced_memory_ids`。候选级配置明确为 `require_candidate_fence_proof: true`、`forget_fence_cursor: Some(active_forget_fence_cursor)`；CLI 继续强制候选级 Fence 证明，并从批次级 active Fence Cursor 合成该证明。候选 `permission_epoch` 使用 `PermissionEpoch::new(0)` 表示尚无持久化历史；当 `required_permission_epoch > 0` 时按 `PermissionEpochMismatch` fail closed，直至逐候选 epoch 持久化接线完成。Forget 排除依赖双存储查询形成的候选级 `fenced_memory_ids`。适配器要求非空 `identity.scope_refs`，并使用 `scope_set_contains_all(&identity.scope_refs, &candidate.scope_refs)` 拒绝包含未授权额外 Scope 的候选。两个 SQLite 数据库分别读取，不构成原子跨存储快照；读取之间及读取完成后仍存在并发写入导致的残余竞态。`run_compile` 在写出 Context 文件前、以及调用 delivery adapter 前重新读取双存储 authority snapshot，并比较 Fence generation、Commit Cursor、Permission Epoch，且拒绝已被 fence 的 retained Memory；这缩小 TOCTOU 窗口，但双库读取仍非原子，检查与后续动作之间仍有残余竞态。

**[PARTIAL]** CLI 从 `epistemic_qualifiers` 中的 `disputed` / `conflicting` 派生 unresolved-conflict 标记，并从空 `evidence_refs` 派生 explicit-recall 要求。冲突警告会保留到被推荐候选的 `epistemic_qualifiers`。每次 compile 将激活决策 JSONL 追加到 `<output>.activation-audit.jsonl`。`persist_activation_audit` 使用 `OpenOptions::new().create(true).append(true)` 写入，并不截断既有记录；字段包括 policy identity、candidate identity、outcome、JSON 数组 `reason_codes`、score、conflict warning、token estimate、`permission_epoch`、`forget_fence_cursor` 和 evaluation timestamp。**该实现只是 append-only JSONL 写入，不是防篡改审计存储，不保证 fsync 持久化，也没有多进程记录帧原子性或不可变存储保证。**

**[OPEN]** Storage-side `apply_authoritative_forget_fence` 的 D issuance authentication，以及 `scope_allowed` 与 `scope_set_contains_all` 的 Scope 语义 harmonization，尚未完成；每个候选独立持久化的历史 Forget Fence Cursor 与 Canonical Commit Cursor 尚未接入；不得将批次级 Authority Cursor、占位值或双存储当前最大值表述为候选自己的历史证明。`brain-cli` 当前通过批次级 active Fence Cursor 合成候选 Fence proof（逐候选历史 Fence proof 仍未实现），并通过 `RequireCommittedWithinSnapshot` 在已验证 `commit_log` 快照内校验候选提交序号。双存储 authority read 不是原子跨库快照，存在残余并发竞态。多层 `memory-context` / `bmcp-server` 生产调用链接线及规范化权重校准仍为 `[OPEN]`；候选派生的 provisional `ActivationFeatures` 不是实测校准结果。

**[PARTIAL]** `apply_uninitialized_store_compat_for_compile` 已从 `brain-cli` 完全移除。`read_authority_snapshot` 除读取 `canonical_authority_watermarks` 与 `max_canonical_commit_cursor` 外，还调用 `SqliteMemoryStorage::max_commit_sequence()` 直接读取 `commit_log`，并独立记录 `commit_log_max_sequence`；该值只作为已验证 commit-log snapshot 的上界，不再合并进 `required_commit_cursor`。`required_commit_cursor` 保持来自 `max_canonical_commit_cursor`（以及适用 namespace projection）的权威要求。`collect_lexical_candidates` 按排序后的候选顺序保留每个候选的 `record.commit_sequence.0`，`run_compile` 通过 `gate_candidates_with_activation_policy_and_cursors` 将真实提交序号传入 `ActivationPolicyEngine`。只有 `authority_verified == true`、`commit_log_max_sequence == 0` 且全部三个权威水位线为零时才授予 `KnownEmptyInitialStore`；当候选 Cursor 可用且 commit-log snapshot 上界为正数时，使用 `RequireCommittedWithinSnapshot { snapshot_cursor: CanonicalCommitCursor(commit_log_max_sequence) }`，严格要求 `required_commit_cursor <= candidate.canonical_cursor <= snapshot_cursor`（低于 `required_commit_cursor`、高于 `snapshot_cursor` 或为零均以 `CommitCursorLag` fail closed），同时允许多个 Memory 在同一已验证 commit_log snapshot 内以不同的正数提交序号保持准入；其他情况使用 `RequirePositive`，零 Cursor 仍 fail closed。Authority revalidation 比较 `commit_log_max_sequence`，两条失败路径调用 `cleanup_compile_artifacts` 清理 output 与 sidecar。
### 3.5 不可破坏的不变量

1. Forget Fence 优先于任何认知激活、排序、归档和归纳操作。
2. 归档不构成安全隔离，不得使记录脱离 Forget 检查。
3. 降权、归档和 Consolidation 不得隐式触发 Authoritative Forget。
4. 被撤销来源的派生结果必须重新验证来源合法性。
5. Forget 后不得静默 reinstatement。
6. 获准恢复时，必须追加带新 provenance 的新 Revision/Claim；不得复活或重写原撤销 Revision/Claim。

第 5、6 项属于 PR #2078 的 Phase 1 Owner Ruling：`DECIDED`。它们不代表所有恢复代码路径已经通过验证。

---

## 4. Fact-Claim 真值演化、ConflictSet 与不可变 Context Pinning

### 4.1 Owner 决策与职责边界

`OWNER-DECISION-FACT-CLAIM-001.md` 的 Option A + I1 是本议题的 Owner 决策依据。其收敛方向应保持以下职责分离：

- E / Compiler：候选提取、规范化、证据关联、冲突候选检测及写入门禁。
- D：Canonical Fact/Claim 身份、Revision 及 ConflictSet 生命周期的权威裁定。
- G / Context：固定某一已提交状态的上下文版本与精确引用。
- L3 Runtime：按既定版本和安全约束读取、过滤、呈现，不自行改写真值。

**[已实现]** `crates/memory-domain/src/lib.rs` 包含 `ClaimRevision`、`FactRevision`、`EpistemicStatus::Disputed`、`FactOutcome` 等领域类型。

**[已实现]** `ClaimRevision` 提供 Claim Revision 表达及其时间/后继关系；`FactRevision` 包含 Claim Revision 引用、FactOutcome、修正或撤销理由及 Canonical Commit 相关引用。

**[OPEN]** E 侧候选抽取与规范化流程不等于 D 已经完成 ConflictSet 的权威创建、更新、裁决和关闭。

**[已实现]** `memory-domain` 已有正式 Rust `ConflictSet` 与 `CandidateProposition` 类型；`conflict_set_and_supersedes.rs` 的 12 个集成测试及相关单元测试为其领域行为提供了测试证据。

**[OPEN]** `ConflictSet` 与 `CandidateProposition` 的领域实现不代表持久化权威存储或跨层生产全路径接入已完成，仍须在存储与编译链路分别核实。

**[OPEN]** `EpistemicStatus::Disputed` 是认识状态，不是 ConflictSet 实体；不能用它替代多方冲突成员、证据、作用域和裁决历史。

### 4.2 Fact 与 Claim 的语义关系

Claim 表示某来源提出的断言；Fact 表示经过领域规范化与权威提交的事实修订。

```text
Source / Evidence
       |
       v
 ClaimRevision
       |
       +------ supports / references ------+
       |                                    |
       v                                    v
Claim lineage                         FactRevision
                                            |
                                  Canonical D Commit
                                            |
                                            v
                                     Context Pin
```

多个 Claim Revision 可以支持或反驳事实判断。Claim 的最新录入时间不自动决定 Fact 的真值；Fact 的新 Revision 也不自动意味着旧 Fact 被跨对象 Supersede。

**[已实现]** `FactRevision::claim_revision_refs` 表达 Fact Revision 与 Claim Revision 的引用关系。

**[OPEN]** 对 Claim 证据的语义归类、ConflictSet 成员关系和裁决证明，需要在 D 的权威生命周期模型中形成完整闭环。

### 4.3 真值演化：Correction、Revocation、Supersedes

必须区分三种语义：

| 语义 | 作用 | 不应混淆为 |
|---|---|---|
| Correction | 修正同一逻辑事实的既有认知或错误内容 | 任意新事实覆盖旧事实 |
| Revocation | 撤回断言或撤销数据使用授权 | 普通历史版本替代 |
| Supersedes | 新的有效事实在明确语义身份和时间范围内替代旧版本 | 单纯时间戳较新 |

**[已实现]** `FactOutcome` 包含 `Corrected` 等结果表达；`FactRevision` 可携带修正/撤销理由及 Claim Revision 引用。

**[OPEN]** 现有 `FactRevision` 的 successor/revision 结构不能自动代表跨对象的 typed `Supersedes` 关系。必须明确替代双方、作用域、有效时间、裁定来源和理由。

**[OPEN]** `MemoryLifecycle::Superseded` 不能代替 Fact/Claim 的语义替代关系。

**[OPEN]** 对“同一 Subject + Predicate + 不同 Object”的记录，不能简单采用 latest-write-wins。应先判断是历史变化、并存事实、不同 Scope，还是未解决冲突。

### 4.4 四类时间语义

跨层模型必须避免混用以下时间：

| 时间 | 含义 | 当前代码锚点 |
|---|---|---|
| Occurrence Time | 事件在现实中发生的时间 | `[已实现]` `Event.occurred_at` |
| Recorded Time | 系统记录事件/信息的时间 | `[已实现]` `Event.recorded_at` |
| Valid Time | Claim/事实在现实世界中有效的时间 | `[已实现]` `ClaimRevision.valid_time` |
| Commit Time | 权威提交形成的时间 | `[已实现]` `CanonicalCommitData.issued_at` |

**[OPEN]** Fact Attestation Time 尚未发现独立、明确的 Fact Revision 字段。Attestor 凭证的 `issued_at` 不等于 Fact 被证明或签署的时间，不得偷换。

**[OPEN]** 对迟到信息，系统必须同时保留“事实何时成立”和“系统何时获知/提交”的差异；不能将 `recorded_at` 直接当作 `valid_time`。

### 4.5 ConflictSet 的候选生命周期

建议的逻辑流程：

```text
Incoming ClaimRevision
         |
         v
E Normalize / Candidate Detection
         |
         v
D Semantic Identity Resolution
         |
         v
Conflict Candidate
         |
         v
D ConflictSet Lifecycle
         |
         +------> Independent / Coexisting
         |
         +------> Corrected
         |
         +------> Supersedes
         |
         +------> Disputed / Unresolved
         |
         v
Canonical Commit
```

**[PARTIAL]** Conflict Candidate / ConflictSet 的 Rust 领域模型及运行时契约已落地。`CandidateProposition`、`ConflictSet` 和相关状态转换 API 已实现，并有测试覆盖成员添加、裁决、关闭、反序列化不变量及状态约束。上述实现证明的是领域模型与运行时契约，不代表 D 权威持久化存储或生产全路径接入已经完成；这两项仍为 `[OPEN]`。

**[OPEN]** 冲突未解决时，应保留竞争证据，不得由 Runtime 排序分数静默选择唯一真值。

**[OPEN]** 冲突裁定必须留下可追溯的主体、Scope、证据、有效时间、裁定理由和 Canonical Commit 关联。

### 4.6 不可变 Context Pinning

当前 Context 代码已经具有候选、条目、快照、变更集及版本标识，但必须区分“内存快照更新”与“持久化不可变 Context Version”。

**[已实现]** `crates/memory-context/src/lib.rs` 包含 `ContextCandidate`、`ContextEntry`、`ContextSnapshot`、`ChangeSet`、`apply_change_set`、`ContextEntryVersion`、`ContextVersionId`、`ContextHead` 和 `CanonicalWatermark`。

**[已实现]** `ContextCandidate`、`ContextEntry`、`ContextEntryVersion` 通过 `memory_id` 与 `memory_version_id` 绑定 Memory 版本；`ContextEntryVersion` 还包含通用 `source_refs`、`evidence_refs`、`content_hash`、`valid_time`、`temporal_ref` 等字段。

**[OPEN]** 现有 Context Entry 对 Memory ID/Version ID 的固定，不等于对精确 `FactRevisionRef`、`ClaimRevisionRef` 或 ConflictSet Revision 的强类型 pinning。

**[OPEN]** `ContextSnapshot` 与 `apply_change_set` 的 clone-based successor、base version 检查及 context version 递增，不等于持久化、不可变、可恢复的 Context Version 聚合。

**[PARTIAL]** SQLite 持久化层已实现 `ContextVersion` 聚合：`crates/memory-storage-sqlite/src/context_version_store.rs` 提供 `SqliteContextVersionStore`、不可变 `ImmutableContextVersion`，并通过 `PinnedTruthRef` 固定精确的 `FactRevisionRef`、`ClaimRevisionRef` 与 `ConflictSetId`。实现包含 parent-chain 与 cursor 单调性约束、Forget-Fence 防复活，以及对损坏版本 fail-closed 的 `CorruptedVersion` 处理；`crates/memory-storage-sqlite/tests/context_version_persistence.rs` 包含 16 个集成测试（含 `canonical_commit_id` 持久化非空标识符——注：尚待与 `canonical_commits` 权威表联验、强制 `conflict_set_version` 精确版本、`permission_epoch` 单调性及 5 列元信息交叉校验）。**生产调用链尚未收敛**：`memory-context` / `memory-compiler` / `brain-cli` 的调用点接线仍待完成，因此不能据此认定端到端 ContextVersion 生产路径已实现。

**[OPEN]** `06-memory-context/context-version-immutability-decision.md` 记录了不可变 Context Version 的方向，但精确版本 Owner Acceptance / Normative Approval 仍待完成。

目标 Context Version 至少应固定：

- 自身 ID、父版本、单调序号。
- 有序 Entry 集合及其内容摘要。
- 精确 Memory Version / Fact Revision / Claim Revision 引用。
- 适用 D Forget Fence Generation 与 Commit Cursor。
- 编译和裁决策略版本。
- Canonical Commit 身份及时间。
- 可验证的创建者/提交者身份。

这些是目标契约，不是当前已实现字段清单。

### 4.7 Forget successor 与历史版本

Forget 不应被 Context 版本化绕过。

- 历史 Context Version 不得因新版本生成而失去 Forget 过滤。
- Forget 后，旧 Context 引用必须在适用读取边界被重新验证。
- 允许恢复时，必须创建新的 Revision/Claim 和新的 provenance。
- 不得直接恢复被撤销 Revision/Claim 的原状态。
- Context successor 只能固定新的权威状态，不能自行撤销 D Fence。

**[已实现]** 当前 Memory/Version 级 Forget 及部分 Context anti-resurrection E2E 已存在。

**[OPEN]** 完整 Context Version 持久化、精确 Fact/Claim 引用 pinning、Forget successor 与跨恢复 anti-resurrection 的端到端闭环尚未证明。

---

## 5. 混合检索：FTS5、TEC-007 与自愈闭环

### 5.1 当前事实与准入状态

**[已实现]** `crates/memory-storage-sqlite/src/fts5.rs` 定义：

- `IndexWatermark`
- `Fts5ConsistencyMode::{Strict, NonStrict}`
- `Fts5SearchCompleteness::{Complete, Partial}`
- `Fts5SearchRequest`
- `Fts5SearchHit`
- `Fts5SearchResponse`

其中 `IndexWatermark` 当前字段为：

```rust
pub struct IndexWatermark {
    pub partition_id: String,
    pub generation: i64,
    pub applied_canonical_cursor: i64,
    pub applied_lifecycle_cursor: i64,
    pub schema_version: String,
}
```

**[已实现]** FTS5 已有 schema 初始化、条目写入、水位线推进/读取、索引重建和检索入口。

**[已实现]** `advance_fts5_watermark` 对 generation、canonical cursor 和 lifecycle cursor 执行非负与单调性检查。

**[已实现]** `search_fts5` 已有 `Strict` / `NonStrict` 行为：Strict 在判断为 stale 时返回 `StaleVersion`；NonStrict 可以返回结果，并将完整性标记为 `Partial`。

**[PARTIAL]** TEC-007 已有 SQLite 向量索引后端实现：`crates/memory-storage-sqlite/src/vector_index.rs` 提供 `SqliteVectorIndex`、`VectorWatermark`、`VectorDocument` 与 `VectorSearchQuery`。实现包含 Scope-before-LIMIT、Forget-Fence suppression 与防复活、六维水位线约束、snapshot upper-bound filtering，以及对损坏条目 fail-closed 的 `CorruptedEntry` 处理；`crates/memory-storage-sqlite/tests/vector_index_contract.rs` 包含 10 个集成测试（含单调水位线防回退/未验证清 gap 拒绝、防旧版本覆盖及维度不匹配 fail-closed）。**生产调用链尚未收敛**：`memory-context` / `memory-compiler` / `brain-cli` 的调用点接线及跨索引生产门禁仍待完成，因此不能将其表述为已接入生产路径的完整混合检索后端。

**[PARTIAL]** `DerivedIndexWatermark`、`VerifiedIndexGeneration` 及 FTS5 / Vector 双分区验证的 Rust 运行时契约已落地。`VerifiedReadContext` 已覆盖隔离身份、Scope、Permission Epoch、Forget Fence、Canonical Commit 和 Index Generation 六个维度，并验证 FTS5 与 Vector 分区的水位及代际一致性。上述实现证明的是运行时类型与验证契约，不代表 D 权威持久化存储、TEC-007 向量后端或生产全路径接入已经完成；这些能力仍为 `[OPEN]`。

### 5.2 FTS5 水位线缺陷与收敛修复

在 `main@416a03c` 基线中，`search_fts5` 的 stale 判断存在将 `applied_canonical_cursor` 与 `authority.max_d_fence_generation` 比较、将 `applied_lifecycle_cursor` 与 `authority.max_i_permission_epoch` 比较的跨维度错位。

正确收敛方向是分别保存、比较和验证各自权威来源的维度：

```text
D Commit Cursor          <-> Index applied commit cursor
D ForgetFenceGeneration  <-> Index applied D fence generation
I PermissionEpoch        <-> Index applied I permission epoch
Index Generation         <-> Verified generation registry
```

**[FIXED IN PR #2087]** `crates/memory-storage-sqlite/src/fts5.rs` 已移除上述跨维度错误比较，并新增回归测试 `idx_01_cursor_not_compared_to_fence_generation` 与 `idx_02_lifecycle_not_compared_to_permission_epoch`。

### 5.3 Scope-before-LIMIT 缺陷与收敛修复

在 `main@416a03c` 基线中，FTS5 SQL 先执行 `LIMIT ?2`，随后才在 Rust 循环中调用 `scope_allowed(&scope_json, scope)`，导致非目标 Scope 命中占用候选窗口。

目标规则：

```text
FTS MATCH
   |
   v
Join canonical memory metadata
   |
   v
Apply Scope predicate
   |
   v
Apply Forget / lifecycle visibility
   |
   v
ORDER / LIMIT
   |
   v
Return candidates
```

**[FIXED IN PR #2087]** `crates/memory-storage-sqlite/src/fts5.rs::search_fts5` 已将 Scope、Lifecycle (`<> 'Forgotten'`) 与 Forget Fence 过滤下推至 SQLite `LIMIT` 之前，并新增回归测试 `idx_03_scope_before_limit_preserves_in_scope_hits`。

### 5.4 共享水位线与 L3 自愈目标

目标的逻辑水位线必须表达至少四类独立信息：

1. D Canonical Commit Cursor。
2. D ForgetFenceGeneration。
3. I PermissionEpoch。
4. Index Generation 及其验证状态。

**[PARTIAL]** `DerivedIndexWatermark` 与 `VerifiedIndexGeneration` 已在 `crates/memory-runtime/src/verified_read.rs` 落地运行时双分区（`Fts5` / `Vector`）校验契约与测试；这不等于生产跨索引自愈闭环与发布验证已完整实现。TEC-007 向量后端及其生产接入仍为 `[OPEN]`。

**[已实现]** FTS5 自身有 `IndexWatermark`，但它只有 generation、canonical cursor、lifecycle cursor、partition 和 schema version；不能被误认为完整的 D/I 四维水位线。

**[OPEN]** `CanonicalWatermark`（Context 中）与 FTS5 `IndexWatermark` 不是同一个共享水位线契约，不能因名称相似而视为已统一。

### 5.5 自愈闭环的目标状态机

```text
ACTIVE
  |
  v
DETECT DRIFT
  |
  +----> CATCH-UP
  |         |
  |         v
  |      VERIFY
  |         |
  |         +----> ACTIVE
  |
  +----> QUARANTINE
             |
             v
         REBUILD
             |
             v
          VERIFY
             |
             v
      ATOMIC GENERATION SWITCH
             |
             v
           ACTIVE
```

**[PARTIAL]** `IndexHealingController` 已实现并通过 13 项 `e2e18_*` 测试覆盖统一 quarantine、完整分区清单校验、catch-up、shadow rebuild、验证及 generation 单调递增的控制器级原子切换；`conflict_set_persistence.rs` 现有 10 项集成测试，覆盖持久化、并发、图损坏及读取路径损坏。生产调用点接线、真实索引后端的 shadow rebuild 与物理原子切换，以及持续重试机制，尚未得到当前代码证明。

---

## 6. 跨层统一 E2E-01..18 验收矩阵

| ID | 验收主题 | 核心断言 | 当前证据/状态 |
|---|---|---|---|
| E2E-01 | L3 同进程 Fast Path | 同进程类型化调用不依赖 BMCP 序列化，并保留授权与 Scope 检查 | `PARTIAL` — `MemoryStore`、Context 与 Adapter 组件已存在；统一 Runtime 未闭合 |
| E2E-02 | L4 BMCP 1.2.17 | Envelope 按唯一 Phase 1 基线校验，未知/非法分支拒绝 | `EXISTING` — `unified_1_2_17.rs` 校验器 |
| E2E-03 | Fast Path / Protocol Path 语义分离 | 传输 Accepted 不等于 Canonical Commit 或 Applied | `PARTIAL` — Adapter 阶段区分存在；跨 Owner 完整回执链待验 |
| E2E-04 | 多实例 Principal/Tenant 隔离 | 不同主体不能读取或共享对方工作集 | `PARTIAL` — `IsolationKey` 与运行时读取上下文已有测试；多实例生产隔离及全路径门禁未证明 |
| E2E-05 | Scope 隔离 | Scope 不匹配时读、写、发布和检索均拒绝 | `PARTIAL` — Store 与 FTS5 有局部 Scope 校验；全路径闭环待验 |
| E2E-06 | I PermissionEpoch | Epoch 更新后旧授权/旧工作集不得继续服务 | `PARTIAL` — 权威投影字段存在；运行时全路径复核待验 |
| E2E-07 | D ForgetFenceGeneration | Forget 后旧代次不可读取、发布或重新生成 | `PARTIAL` — Memory/Version Fence 与 Target 投影已存在；派生闭包待验 |
| E2E-08 | D Commit Cursor | 读取和索引水位线不得回退，且与 D 权威提交位置一致 | `PARTIAL` — 局部水位线单调性存在；统一 D Cursor 契约待验 |
| E2E-09 | 六维安全组合 | Principal、Scope、PermissionEpoch、FenceGeneration、CommitCursor、VerifiedIndexGeneration 全部满足才允许服务 | `PARTIAL` — `VerifiedReadContext` 运行时实现及测试已通过；生产全路径接入与权威存储闭环未证明 |
| E2E-10 | Forget 与 Cognitive Lifecycle 分离 | 归档、降权、归纳不触发 Forget；Forget 优先于激活 | `PARTIAL` — MemoryLifecycle 与 Fence 有实现；Activation Policy 执行闭环待验 |
| E2E-11 | Forget anti-resurrection | Forget 后提交、重放、恢复不得静默恢复旧 Revision/Claim | `PARTIAL` — Forget 相关 E2E 已有；Fact/Claim 全链路待验 |
| E2E-12 | Fact/Claim Revision | Claim Revision、Fact Revision 与来源证据保持可追溯 | `PARTIAL` — 领域类型存在；跨对象权威裁定待验 |
| E2E-13 | ConflictSet 生命周期 | D 管理冲突集合成员、状态、证据和裁定历史 | `PARTIAL` — `memory-domain` `ConflictSet` 领域模型及测试已实现；`memory-storage-sqlite::SqliteConflictStore` 已提供 `IMMEDIATE` 事务、乐观 `version` 锁、加载/保存时 fail-closed `validate()` 和 10 项持久化集成测试；生产调用点接入及 D 权威全路径闭环仍待验 |
| E2E-14 | Correction / Supersedes | 修正与跨对象替代区分；不能按最新录入时间自动覆盖 | `PARTIAL` — `ConflictSet` / `TypedSupersedes` 领域实现及测试已通过；`SqliteConflictStore::record_supersedes` 已实现 BFS 环检测并有持久化集成测试；`verified_suppression_pipeline` 已组合六维验证、候选准入、抑制检查点与结果交付；生产调用点接入及全路径闭环仍待验 |
| E2E-15 | Context Version Pinning | Context 固定精确 Fact/Claim Revision 与 Canonical Commit | `PARTIAL` — SQLite `ContextVersion` 持久化、精确 Fact/Claim Revision 与 ConflictSet pinning、parent-chain/cursor 单调性及 Forget-Fence 防复活已实现，并有 16 个集成测试（含 `canonical_commit_id` 非空标识符——尚待 `canonical_commits` 权威表联验、强制 `conflict_set_version`、`permission_epoch` 单调性及列一致性校验）；`memory-context` / `memory-compiler` / `brain-cli` 生产调用点接线仍待完成 |
| E2E-16 | FTS5 Scope-before-LIMIT | Scope 与 Forget 过滤在 LIMIT 前作用于候选集合 | `EXISTING` — PR #2087 已修复并附带 `idx_03` 回归测试 |
| E2E-17 | 混合检索共享水位线 | FTS5/TEC-007 分别满足 D Cursor、D Fence、I Epoch 与已验证 Generation | `PARTIAL` — `DerivedIndexWatermark` 与 `VerifiedIndexGeneration` 运行时双分区校验已落地；TEC-007 SQLite 向量索引后端及其 Scope、Forget-Fence、六维水位线和 snapshot upper-bound 约束已有 10 个集成测试（含单调水位线、防旧写覆盖与维度校验）；生产调用点接线与跨索引生产门禁仍待完成 |
| E2E-18 | 索引自愈与恢复 | 漂移检测、隔离、追赶、重建、验证、原子切换且无 Forget 复活 | `PARTIAL` — `IndexHealingController` 已实现漂移检测、追赶、shadow rebuild、验证及原子代次切换状态转换，并强制 Forget Fence / PermissionEpoch anti-resurrection；13 项 `e2e18_*` 测试已覆盖；生产调用点接入、真实索引后端编排及生产恢复证据仍待验 |

---

## 7. 证据锚点索引

| 主题 | 代码/文档锚点 |
|---|---|
| Memory Store | `crates/memory-store/src/lib.rs::MemoryStore` |
| Context Snapshot | `crates/memory-context/src/lib.rs::ContextSnapshot`, `apply_change_set` |
| Agent Adapter | `crates/agent-integration/src/lib.rs::ContextDeliveryAdapter`, `AppliedAttestation`, `DeliveryRecord` |
| BMCP Protocol | `crates/bmcp-protocol/src/unified_1_2_17.rs::validate_unified_1_2_17_envelope` |
| BMCP Server | `crates/bmcp-server/src/lib.rs::RunningServer`, `ServerConfig` |
| Domain Revision | `crates/memory-domain/src/lib.rs::ClaimRevision`, `FactRevision`, `FactOutcome`, `MemoryLifecycle` |
| D/I Fence Projection | `crates/memory-event-store-sqlite/src/authoritative_fence.rs` (`AuthoritativeTargetFenceProjection`, `df_02`, `df_05`) |
| Storage Fence Projection | `crates/memory-storage-sqlite/src/authoritative_fence.rs` |
| Compiler Fence Gate | `crates/memory-compiler/src/authoritative_fence.rs::AuthoritativeCompilerFenceGate::evaluate_scopes` |
| FTS5 | `crates/memory-storage-sqlite/src/fts5.rs::IndexWatermark`, `search_fts5`, `idx_01..03` |
| Forget / Lifecycle | `crates/memory-domain/src/lib.rs::MemoryLifecycle`; `05-memory-runtime/activation-policy-engine.md` |
| Fact/Claim Owner Decision | `14-ai-development/adr/OWNER-DECISION-FACT-CLAIM-001.md`（Option A + I1） |
| Context Immutability Direction | `06-memory-context/context-version-immutability-decision.md` |
| Phase 1 Owner Rulings | PR #2078、PR #2081；`13-engineering-decisions/decision-register.md` |
| FTS5 Admission / D Authority | `10-storage-consistency/storage-physical-consistency-contract.md` |
| Existing E2E | `crates/brain-cli/tests/f_tc_contract_matrix.rs`; `e2e_vs_01_five_layer_vertical_slice.rs`; `e2e_full_pipeline.rs` |
| ConflictSet Domain | `crates/memory-domain/src/conflict_set.rs::ConflictSet`, `ConflictMember`, `TypedSupersedes`; `crates/memory-domain/tests/conflict_set_and_supersedes.rs` |
| ConflictSet SQLite Persistence | `crates/memory-storage-sqlite/src/conflict_store.rs::SqliteConflictStore`, `record_supersedes`; `crates/memory-storage-sqlite/tests/conflict_set_persistence.rs`（10 项集成测试） |
| Verified Suppression Pipeline | `crates/memory-runtime/src/lib.rs::verified_suppression_pipeline` 及其 4 项测试；组合 `VerifiedReadContext::verify_with_partitions`、`admit_candidates`、`apply_suppression_checkpoint`、`emit_results` |
| Index Healing Runtime | `crates/memory-runtime/src/index_healing.rs::IndexHealingController`, `IndexHealthState`, `detect_drift`, `begin_catching_up`, `mark_caught_up`, `begin_shadow_rebuilding`, `record_shadow_index`, `begin_verifying`, `atomic_switch`；13 项 `e2e18_*` 测试 |
| ContextVersion SQLite Persistence | `crates/memory-storage-sqlite/src/context_version_store.rs::SqliteContextVersionStore`, `ImmutableContextVersion`, `PinnedTruthRef`; `crates/memory-storage-sqlite/tests/context_version_persistence.rs`（16 项集成测试） |
| TEC-007 Vector Index SQLite Backend | `crates/memory-storage-sqlite/src/vector_index.rs::SqliteVectorIndex`, `VectorWatermark`, `VectorDocument`, `VectorSearchQuery`; `crates/memory-storage-sqlite/tests/vector_index_contract.rs`（10 项集成测试） |
| Wave 4 — Activation Policy Engine | `crates/memory-runtime/src/activation_policy.rs::ActivationPolicyEngine`, `ActivationGateContext`, `ActivationDecision`, `ActivationAuditRecord`; `crates/memory-runtime/tests/activation_policy_contract.rs` (Authority、Missing/behind/equal/ahead Fence cursor、candidate identity、threshold boundary 与 zero-token budget 契约测试)；`crates/brain-cli/src/main.rs::gate_candidates_with_activation_policy_and_cursors` (非空 identity Scope、完整 candidate Scope-set containment、`require_candidate_fence_proof: true`、`forget_fence_cursor: Some(active_forget_fence_cursor)`、从批次级 active Fence Cursor 合成候选级 Fence proof（逐候选历史 Fence proof 仍为 `[OPEN]`）；通过双存储 `fenced_memory_ids` 执行候选 Forget exclusion；FTS5 completeness gap、conflict/explicit-recall flags 与 warning propagation)。`read_authority_snapshot`、`validate_candidate_fences`、`merge_authority_snapshot` 分别读取 `SqliteMemoryStorage` 和 `AuthoritativeForgetFence`，合并 Fence/Commit/Epoch 最大值及 fenced Memory ID 并集；双存储读取不是原子跨库快照，存在残余并发竞态。Namespace projection/fence 按 `ScopeRef.namespace_key` 查询；`run_compile` 在输出写入和 delivery 前分别重读并校验双存储 authority snapshot（缩小 TOCTOU，但不构成原子跨库快照）。`is_canonical_target_fenced` 同时检查 `canonical_forget_fences` 与 `authoritative_canonical_fences`。provisional `ActivationFeatures` 从候选 `evidence_refs`、`epistemic_qualifiers` 和 `rendered_content` 派生，完整校准仍为 `[OPEN]`。候选 `permission_epoch` 固定为 `PermissionEpoch::new(0)`，无逐候选持久化 epoch 时对正数 required epoch fail closed。Storage-side `apply_authoritative_forget_fence` D-issuance authentication 与 `scope_allowed` / `scope_set_contains_all` harmonization 仍为 `[OPEN]`。`persist_activation_audit` 使用 `OpenOptions::create(true).append(true)` 追加 JSONL；该文件不具备防篡改、fsync 或多进程帧原子性保证。多层 `memory-context` / `bmcp-server` 生产接线及规范化权重校准仍为 `[OPEN]`；optimistic feature defaults 不是实测事实。`read_authority_snapshot` 读取 `max_commit_sequence()` 并记录 `commit_log_max_sequence` 作为已验证 snapshot 上界，而不将其并入 `required_commit_cursor`；候选真实 `record.commit_sequence.0` 满足 `required_commit_cursor <= candidate.canonical_cursor <= commit_log_max_sequence` 时使用 `RequireCommittedWithinSnapshot`（低于 required、高于 snapshot 或为零均以 `CommitCursorLag` fail closed），支持多个 Memory 以不同正数提交序号同时准入。`KnownEmptyInitialStore` 仅在 `authority_verified && commit_log_max_sequence == 0 && 0/0/0` 时授予；无候选 Cursor 或无有效 snapshot 上界时仍使用 `RequirePositive`。两条 revalidation 失败路径比较 `commit_log_max_sequence` 并由 `cleanup_compile_artifacts` 清理 output/sidecar，报告非 `NotFound` 清理错误。 |

**最终状态：** Draft / Verified / Active / Modified / Non-Canonical / Informative。本文是统一跨层收敛工作记录，不将尚未实现的架构提案提升为规范或生产能力。

## Cross-Layer Architecture Arbitration — DECIDED (2026-12-02)

1. **D Issuance:** D is the sole FenceToken issuer. Storage MUST authenticate D-issued signed tokens, validate monotonic ForgetFenceGeneration and Principal/Scope binding, and MUST NOT locally mint authoritative fences.
2. **Scope:** Runtime/Activation/Storage MUST enforce strict set containment, explicit Deny precedence, and empty/missing/invalid Scope Fail-Closed semantics.
3. **Fact Time:** `valid_time`, `recorded_at`, `attested_at`, and `credential.issued_at` are distinct immutable semantics. Late-arriving facts MUST preserve both valid and recorded times.
4. **Watermarks:** `CanonicalWatermark` and `IndexWatermark` retain independent identities. `VerifiedReadContext` MUST jointly validate provenance and monotonicity at the read gate; invalid or regressing watermarks MUST Fail-Closed or explicitly downgrade to non-authoritative reads.

**Governance:** All four OPEN items are DECIDED. Design approval does not imply implementation verification or canonicalization.

