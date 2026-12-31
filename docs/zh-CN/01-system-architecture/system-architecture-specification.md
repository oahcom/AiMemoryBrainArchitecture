---
document_metadata:
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "oahcom"
      decision_date: "2026-12-04"
      approved_version:
        scheme: content-hash
        value: "a7d3a51e7e92c207975e40a8c677b63e865db7a445b94481ce65854777e4d908"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: "Verified"
      last_verified_date: "2026-12-09"
      last_verification_note: "Verified on 2026-12-09 under Issue #3116 architecture SSOT convergence; Simplified Chinese bilingual mirror synchronized with the canonical system architecture specification and awaiting Owner re-approval (modification_status: Pending-Reapproval)."
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "System architecture specification"
    canonical_scope_id: architecture/system-architecture-specification
    canonical_scope_keywords:
      - architecture
      - specification
      - forget
      - completion
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/system-architecture-specification.md"
    en: "docs/en/01-system-architecture/system-architecture-specification.md"
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# 系统架构规范

- 文档 ID：SYS-ARCH-001
- 版本：1.0
- 源规范：[规范性原文](../../../01-system-architecture/system-architecture-specification.md)
- 源版本：69d0a770c9a3d5e13805649359e9727687002d78
- 对应英文：[System Architecture Specification](../../en/01-system-architecture/system-architecture-specification.md)
- 状态：DECIDED（已决议基线），其中明确标记的候选项和验证项除外

**范围：** 本文定义逻辑系统架构，不定义部署拓扑或代码级设计。

## 1. 产品定义

AI Memory Brain 是一套独立的记忆基础设施，负责捕获经历、编译持久化记忆资产、检索并激活相关知识，以及为跨会话、跨模型、跨环境的 Agent 管理带版本的记忆上下文。

即使 Agent 实现或底层 LLM 发生变化，系统也应保持记忆连续性。

## 2. 目标

- 建立持久化、结构化、可追溯的记忆资产。
- 在明确的 Scope 和 Permission 约束下，实现跨会话、跨 Agent 的记忆复用。
- 从事件、观察、文档和用户提供的信息中形成记忆。
- 结合结构化、词法、语义、时间和关系信号进行检索。
- 根据结构化 Agent/环境遥测主动激活记忆。
- 由 Brain 权威地、带版本地管理 Agent 推理上下文中的专属记忆区域。
- 明确生命周期、冲突、保留、遗忘、审计和恢复语义。
- 采用 Local-first 运行方式，并在需要时使用资源可控的模型辅助组件。

## 3. 非目标

Brain 不负责：

- Agent 规划、任务拆解或行动选择。
- 工具执行、浏览器/终端控制或环境操纵。
- Agent 安全策略、外部动作权限或模型 Guardrail。
- 特定 LLM、Agent 框架、Prompt 模板或专有隐藏推理格式。
- Skill 执行。Skill Library 可以是独立子系统，并引用记忆。

## 4. 逻辑架构

### 4.1 Memory Brain（记忆大脑）

负责权威记忆的身份和生命周期：

- 领域语义与规范标识符。
- 权威记忆持久化和版本历史。
- 实体与关系管理。
- 认知和时间限定。
- 来源链和证据引用。
- Canonical Forget 身份／生命周期／Fence 机制（Owner D）；全局授权、保留／法律保全、外部副本策略、全局目标清单及全局完成标准（Owner I）。

Global Forget Completion 必须由 Owner D 与每一位相关执行 Owner 根据经这些 Owner 接受的完成证据契约共同确定。Owner D 和 Owner I 均不得单方面宣布全局完成。该契约仍有待相关 Owner 接受；本方向性要求本身不构成相关 Owner 已接受该契约的证据。

### 4.2 Memory Compiler（记忆编译器）

将输入转换为候选及巩固后的记忆资产：

- 可靠的事件接收。
- 提取与规范化。
- 实体解析与关系提议。
- 证据和来源链关联。
- 重复检测、巩固与冲突处理。
- 索引更新事件生成。

事件接收确认不应依赖同步 LLM 推理。可靠接收与语义巩固是两个独立阶段。

### 4.3 Memory Runtime（记忆运行时）

在交互期间提供记忆服务：

- 检索路由与候选生成。
- 激活策略评估。
- 有界运行时工作集和缓存。
- 上下文规划与充分性评估。
- 上下文编辑、版本管理、协调与同步。

### 4.4 Agent Integration（Agent 集成）

定义由 Brain 拥有的契约及 Agent 侧执行机制：

- 将结构化遥测映射到规范 Schema。
- 上下文包投递和能力协商。
- Adapter 在推理边界进行校验和应用。
- 明确的确认、拒绝和版本协调。

### 4.5 横切基础设施

- 存储与索引基础设施。
- Scope 和 Permission 强制执行。
- 一致性、幂等性、事件重放和恢复。
- 审计、可观测性和性能测量。

## 5. 逻辑数据路径

### 5.1 从经历到记忆

Agent / Environment → Event Ingress（事件接收）→ Durable Event Log（持久化事件日志）→ Memory Compiler（记忆编译器）→ Canonical Memory Store（权威记忆存储）→ Index Updates（索引更新）→ Runtime Availability（运行时可检索）

### 5.2 从记忆到推理上下文

Agent Telemetry（Agent 遥测）→ Protocol Gateway（协议网关）→ Memory Observer（Owner F 子组件 / 记忆观察器）→ Activation & Retrieval（激活与检索）→ Context Planner / Editor（上下文规划/编辑）→ Versioned Change Set（带版本的变更集）→ Adapter → Next Inference Boundary（下一次推理边界）→ Acknowledgement（确认）

### 5.3 治理路径

Authorized Request（已授权请求）→ Scope & Permission Check（作用域与权限检查）→ Governance Policy（治理策略）→ Canonical / Derived Data Actions（权威/派生数据操作）→ Index & Cache Reconciliation（索引与缓存协调）→ Audit Record（审计记录）

## 6. 记忆与上下文分离

- Canonical Memory 是持久化权威。
- Memory Context 是针对特定 Agent Instance、任务和环境构建的、有 Scope 和版本的视图。
- Applied Context 记录 Adapter 确认已在约定边界安装的上下文。
- 记忆可以存在，但尚未被激活到任何上下文。
- 同一条权威记忆可以通过不同的任务化呈现，出现在多个上下文中。
- 移除 Context Entry 不会删除其 Canonical Memory。
- Brain 不得假设修改受管记忆区域就能擦除模型已经处理过的内容。

## 7. 观察与激活模型

Brain 使用结构化遥测作为判断任务状态和潜在记忆需求的证据，不要求完整的隐藏思维链（Chain of Thought）。

规范遥测可以包含 Task State、Intent、Plan Summary、Active Entities、Pending Actions、Observations、Outcomes、Uncertainty、Risk Signals 和 Environment State Deltas。

Intent 和 Plan 字段描述未来或计划状态，不是结果证据。激活策略由 Brain 拥有；Adapter 将 Agent 原生信号映射到规范 Schema。依据 Owner 裁定 D-9（`#1181`），**Memory Observer** 是 **Owner F（Memory Runtime）** 的命名子组件（既非独立 Owner，亦非仅供图示使用的简称），消费规范化遥测、观察到的状态变更、检索/激活触发及新鲜度/不确定性信号，并仅向 F 的排序/激活路径（瞬时信号）及 E 的正常 Event 入口（会改变权威记忆的持久化观察）发射有界信号；其不得（MUST NOT）自行持久化 Event、推断事实、铸造规范 ID、提交 Canonical Memory、修改 `ContextVersion` 或签发投递（`observer_emits_no_canonical_write`）。

**CANDIDATE（候选）：** 在 Agent 工作期间进行异步预激活，并在高影响或不可逆动作前进行同步检查。触发阈值和评分权重仍需验证。

## 8. 上下文应用边界

Brain 是其管理记忆上下文的逻辑权威。Adapter 是实际应用上下文包或变更集的执行点。

必须明确界定受管记忆区域，不得覆盖 System/Developer 指令、用户原始输入或 Agent 安全策略。变更在下一次推理上下文组装时应用，而不是假设可以改写正在执行的推理。

## 9. 隔离模型

Scope 与 Permission 相互独立：

- Scope 定义所有权/命名空间，例如 User、Project、Agent、Agent Instance、Session 和 Environment。
- Permission 决定对该 Scope 内资源允许执行哪些操作。
- Environment 标识符必须区分可能发生状态冲突的不同世界、存档、租户或模拟环境。
- 共享 Canonical Memory 不意味着共享工作上下文，也不意味着可以不受限制地访问。

## 10. 部署与实现中立性

**DECIDED（已决议）：** 逻辑子系统不自动意味着独立进程、服务或 Rust Crate。

**CANDIDATE（候选）：** 首期采用内部契约清晰的模块化单体；只有在隔离、扩展、可靠性或部署证据足以支持时才拆分进程。

## 11. 主要质量属性

- 正确性与来源链完整性。
- Scope 和 Permission 隔离。
- Context 版本一致性与可恢复性。
- 低且可预测的检索/同步延迟。
- CPU、内存、磁盘及可选 GPU 消耗有界。
- Adapter 互操作性和协议演进能力。
- 可观察、可复现的 Agent 层面收益。

在代表性工作负载和硬件基线确定前，量化目标均为 **OPEN（未决）**。

## 12. 开放的架构问题

1. 什么样的 Canonical Memory 粒度最适合支持 Event、Claim 和 Evidence 版本管理？
2. 对每个 Adapter 能力等级，哪些遥测字段必须提供，哪些可以选填？
3. 如何跨任务衡量 Context Sufficiency，同时避免对单一 Agent 过拟合？
4. Event Log、Canonical Store 和索引之间需要什么一致性保证？
5. 在 12–16 GB VRAM 本地设备上，最小且安全、有用的模型辅助编译流水线是什么？
6. 在代表性的混合检索负载下，哪种存储/索引候选方案更合适？
7. 派生记忆、缓存和备份的保留及物理擦除保证是什么？

<!-- BEGIN PURE-ARCH-3116-C1:METADATA-MATRIX -->
## 封闭枚举元数据兼容性矩阵（#3116 SSOT；#4242 SSOT-1 校准）
> `GOV-DOC-002`：`document_metadata:` 仅允许 `domain`、`role`、`lifecycle`、`authority`、`bilingual_counterpart`、`steward`。封闭枚举空间（`3×5×3×2 = 90` 组合，`0` 未定义单元）：`usage_status`∈`{Active, Superseded, Deprecated}`、`decision_status`∈`{Draft, Under-Review, Approved, Deprecated, Rejected}`、`canonical_status`∈`{Canonical, Candidate, Non-Canonical}`、`normative_status`∈`{Normative, Informative}`。任何 `Draft + DECIDED` 或越权 `Draft + Canonical` 均 MUST fail-closed。
> **DM-12、Pending-Reapproval 与 Stage-1 暂行规范校准（#4242 SSOT-1）：** 声明 `bilingual_counterpart.source` 的 `docs/{en,zh-CN}/` 双语镜像 MUST 保持 `canonical_status: Non-Canonical` 并依 `DM-12` 继承根文档 `normative_status`。根目录 Stage-1/评审中规范契约（`Active + Draft/Under-Review + Candidate/Non-Canonical + Normative`）为 **LEGAL（暂行规范候选）**（在 Owner `APR` 批准前作为有约束力的架构设计契约生效，MUST NOT 宣称 `Approved` 或 `Canonical`）。已批准规范文档修订且尚无新 `APR-YYYY-NNNN` 时转入 `Active + Under-Review` 并配 `modification_status: Pending-Reapproval`、`approval_applicability: Not-Applicable-To-Current-Version` 及保留历史 `approved_version`。
| usage_status | decision_status | canonical_status | normative_status | 兼容性 | Fail-Closed 规则 |
| --- | --- | --- | --- | --- | --- |
| Active | Draft / Under-Review | Non-Canonical / Candidate | Informative | LEGAL | 允许的工作草案或待批准信息性评审候选 |
| Active | Draft / Under-Review | Candidate / Non-Canonical | Normative | LEGAL（暂行规范，#4242） | 待 Owner 批准的 Stage-1 或评审中规范设计契约；MUST NOT 宣称 `Approved` 或 `Canonical` |
| Active | Under-Review | Canonical | Normative / Informative | LEGAL (Pending-Reapproval) | 既有已批准规范基线修订过渡；规范性标准正文 MUST 声明 `Normative`（`Canonical + Informative` 反向矛盾依 `#4242` 校准为 `Normative`） |
| Active | Approved | Canonical | Normative / Informative | LEGAL | 已批准规范性标准文档或规范参考文档 |
| Active | Approved | Non-Canonical | Informative | LEGAL | 独立信息性文档或非规范镜像 |
| Active | Approved | Non-Canonical | Normative | LEGAL（DM-12 镜像或已批准配套规范，#4242） | 继承根文档 `normative_status` 的 `docs/{en,zh-CN}/` 镜像（机检非空 `bilingual_counterpart.source`），或锚定领域权威根文档的已批准配套规范（机检非空 `lifecycle.approval.evidence_reference` + `canonical_scope_id`） |
| Active | Draft / Approved | 非法组合（`Draft+Canonical`、`Approved+Candidate`） | Any | ILLEGAL | Fail-Closed -> 将 `Draft+Canonical` 降级为 `Candidate`（非规范权威）或 `Non-Normative`（`Informative`）直至批准 |
| Active | Deprecated / Rejected | Any | Any | ILLEGAL | Fail-Closed -> `Non-Normative`（`Informative`）（`Active` 与 `Deprecated`/`Rejected` 冲突） |
| Superseded | Approved / Deprecated | Non-Canonical | Informative | LEGAL | 已替代归档存根；其余 `Superseded` 组合均 ILLEGAL（Fail-Closed -> `Informative`） |
| Deprecated | Deprecated / Rejected | Non-Canonical | Informative | LEGAL | 已退役/拒绝归档；其余 `Deprecated` 组合均 ILLEGAL（Fail-Closed -> `Informative`） |
| Any | `Draft + DECIDED` / 未声明枚举 | Any | Any | ILLEGAL | 默认 Fail-Closed -> `Non-Normative`（`Informative`）；严禁未定义单元 |
<!-- END PURE-ARCH-3116-C1:METADATA-MATRIX -->
<!-- BEGIN PURE-ARCH-3116-C1:ERROR-REGISTRY -->
## 规范错误码注册表 SSOT（#3116 + #4242 SSOT-1 分层注册表 — 32 个 Tier-1 核心码 + 26 个 Tier-2 域扩展码）
> 仅追加与永久墓碑：退役错误码永久保留字面量并标注 `DEPRECATED`。`DRIFT_BLOCKED` 属文档治理门禁状态 MUST NOT 进入本表；`CACHE_FENCE_OR_SCOPE_INVALIDATED` 属 `05-memory-runtime` 内部枚举不纳入外部 SSOT。依 `#4242` SSOT-1 仲裁，封闭 SSOT 由 **Tier-1 核心协议/治理错误码（32）** 与 **Tier-2 域作用域规范扩展错误码（26）** 共同构成；网关 MUST 保留 Tier-2 可重试性与 HTTP/BMCP 状态码，严禁误判折算为 `INVALID_REQUEST_SYNTAX`。
### 外部三级掩码优先级
1. Level 1：`AUTH_FAILED`（未认证/凭证无效路径掩盖全部错误码）。2. Level 2：`NOT_FOUND_OR_DENIED`（未授权目标上掩盖 `SCOPE_CYCLE_DETECTED`、`STALE_FENCE`、`CROSS_TENANT_CUT_MISMATCH`、`STORAGE_BUSY_RETRYABLE` 等存在性/拓扑/围栏泄漏）。3. Level 3：仅在认证与作用域授权通过后发射业务/协议错误码。
### 别名收口映射（#3116 + #4242 同义分叉收口）
- `CAS_CONFLICT_ABORT` -> `VERSION_CONFLICT` | `BUDGET_EXCEEDED_FAIL` -> `BUDGET_EXCEEDED` | `STALE_FENCE_ABORT` -> `STALE_FENCE` | `ERR_STALE_FORGET_FENCE` -> `STALE_FENCE` | `ERR_CTX_VER_FENCE_STALE` -> `STALE_FENCE` | `ERR_IDEMPOTENCY_PAYLOAD_CONFLICT` -> `IDEMPOTENCY_CONFLICT` | `INVALID_ARGUMENT` -> `INVALID_REQUEST_SYNTAX`
### Tier-1 规范核心错误码表（32 码）
| 归属模块 | 规范错误码（可重试性 / HTTP-BMCP 边界 / Fail-Closed 语义） |
| --- | --- |
| `01-system-architecture` (2) | `INVALID_REQUEST_SYNTAX`（`NO`，`400/REJECT_FRAME`，吸收 `INVALID_ARGUMENT`）；`PHASE_2_CAPABILITY_DISABLED`（`NO`，`501/REJECT_FRAME`，`NOT_ACTIVE_IN_PHASE_1`） |
| `03-memory-brain` (1) | `FORGOTTEN_TOMBSTONE`（`NO`，`410 or 404/REJECT_FRAME`，AID-2026-089 永久遗忘墓碑） |
| `04-memory-compiler` (3) | `IDEMPOTENCY_KEY_INVALID`（`NO`，`400/REJECT_FRAME`）；`IDEMPOTENCY_CONFLICT`（`NO`，`409/REJECT_FRAME`，摘要冲突，吸收 `ERR_IDEMPOTENCY_PAYLOAD_CONFLICT`）；`IDEMPOTENCY_WINDOW_EXPIRED`（`NO`，`409/REJECT_FRAME`，重放窗口过期） |
| `05-memory-runtime` (2) | `WATERMARK_UNAVAILABLE`（`YES_AFTER_RESYNC`，`503/REQUIRE_RESYNC`）；`STALE_FENCE`（`YES_AFTER_RESYNC`，`409 or 412/REQUIRE_RESYNC`，吸收 `STALE_FENCE_ABORT`、`ERR_STALE_FORGET_FENCE`、`ERR_CTX_VER_FENCE_STALE`） |
| `06-memory-context` (4) | `VERSION_DENIED`（`NO`，`403/REJECT_FRAME`）；`VERSION_CONFLICT`（`NO`，`409/ABORT_TX`，吸收 `CAS_CONFLICT_ABORT`）；`BUDGET_EXCEEDED`（`NO`，`422/ABORT_TX`，吸收 `BUDGET_EXCEEDED_FAIL`）；`RECONCILE_UNRESOLVABLE_CONFLICT`（`NO`，`409/ABORT_TX`，禁止 LWW） |
| `07-agent-integration` (7) | `CURSOR_OUT_OF_RANGE`（`YES_AFTER_RESYNC`，`416 or 409/REQUIRE_RESYNC`）；`CURSOR_INVALID_OR_EXPIRED`（`YES_AFTER_RESYNC`，`410 or 409/REQUIRE_RESYNC`）；`RESYNC_REQUIRED`（`YES_AFTER_RESYNC`，`409/REQUIRE_RESYNC`）；`RESYNC_LIMIT_EXCEEDED`（`NO`，`429/CLOSE_SESSION`）；`CAUSAL_ORDER_VIOLATION`（`NO`，`409/CLOSE_SESSION`）；`SESSION_CLOSED`（`NO`，`410/CLOSE_SESSION`）；`AUDIT_UNAVAILABLE`（`YES_WITH_BACKOFF`，`503/ABORT_TX`） |
| `09-security-governance` (9) | `AUTH_FAILED`（`NO`，`401/CLOSE_SESSION`，L1 掩码）；`NOT_FOUND_OR_DENIED`（`NO`，`404 or 403/REJECT_FRAME`，L2 掩码）；`SCOPE_INVALID`（`NO`，`400/REJECT_FRAME`）；`SCOPE_DENIED`（`NO`，`403/REJECT_FRAME`）；`SCOPE_CYCLE_DETECTED`（`NO`，`409/REJECT_FRAME`）；`CRYPTO_PROFILE_UNAVAILABLE`（`NO`，`503/CLOSE_SESSION`）；`SIGNATURE_INVALID`（`NO`，`401/CLOSE_SESSION`）；`GRANT_INVALID`（`NO`，`403/REJECT_FRAME`）；`GRANT_REVOCATION_UNAVAILABLE`（`YES_WITH_BACKOFF`，`503/CLOSE_SESSION`） |
| `10-storage-consistency` (4) | `LEASE_EPOCH_STALE`（`NO`，`409/REJECT_FRAME`，SQLiteDurabilityProfile-V1）；`ALREADY_COMMITTED`（`NO`，`200 or 409/REJECT_FRAME`，幂等重入）；`STORAGE_BUSY_RETRYABLE`（`YES_WITH_BACKOFF`，`503/THROTTLE`，5000ms busy_timeout）；`COMMIT_OUTCOME_UNKNOWN`（`YES_AFTER_RESYNC`，`503/REQUIRE_RESYNC`，需 WAL 恢复） |
### Tier-2 域作用域规范扩展错误码表（#4242 SSOT-1 — 26 码）
| 归属域 | 已注册 Tier-2 规范错误码（可重试性 / HTTP-BMCP 边界 / 语义） |
| --- | --- |
| `01-system-architecture`（`CM19-06` 边界与遥测，8） | `ERR_CM19_06_INTROSPECTION_FORBIDDEN`（`NO`，`403/REJECT_FRAME`）；`ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED`（`YES_WITH_BACKOFF`，`429/THROTTLE`）；`ERR_CM19_06_ENV_STATE_STALE`（`YES_AFTER_RESYNC`，`409 or 503/REQUIRE_RESYNC`）；`ERR_CM19_06_DIRECT_CANONICAL_WRITE_DENIED`（`NO`，`403/REJECT_FRAME`）；`ERR_CM19_06_PROSPECTIVE_PROMOTION_DENIED`（`NO`，`422/REJECT_FRAME`）；`ERR_CM19_06_UNTRUSTED_DATA_ELEVATION`（`NO`，`403/REJECT_FRAME`，`I-12`）；`ERR_CM19_06_ENV_ISOLATION_VIOLATION`（`NO`，`403/REJECT_FRAME`）；`ERR_CM19_06_GOVERNANCE_FAIL_CLOSED`（`NO`，`503 or 403/REJECT_FRAME`，`AXIS-07`） |
| `01-system-architecture`（`SYS-QA` 与背压，7） | `ERR_SYS_QA_ATTENTION_BUDGET_EXCEEDED`（`NO`，`422/REJECT_FRAME`）；`ERR_SYS_QA_DISTRACTION_PENALTY_DEGRADED`（`YES_WITH_BACKOFF`，`503 or 200-DEGRADED/THROTTLE`）；`ERR_SYS_QA_AUDIT_BACKEND_UNAVAILABLE_FAIL_CLOSED`（`YES_WITH_BACKOFF`，`503/ABORT_TX`，`AU-5(4)`）；`ERR_SYS_QA_AUDIT_WAL_OVERFLOW`（`YES_WITH_BACKOFF`，`503/ABORT_TX`，`AU-5(4)`）；`ERR_SYS_QA_SLO_PROFILE_UNDECLARED`（`NO`，`400/REJECT_FRAME`，`I-22`）；`ERR_SYS_QA_VRAM_QUOTA_PREEMPTED`（`YES_WITH_BACKOFF`，`503/THROTTLE`）；`CRITICAL_LANE_CAPACITY_EXHAUSTED`（`YES_WITH_BACKOFF`，`503/ABORT_TX`，豁免通道零磁盘/预留耗尽） |
| `01/03/04/05` 因果切面与游标域（6） | `CAUSALITY_CUT_STALE`（`YES_AFTER_RESYNC`，`409/REQUIRE_RESYNC`）；`FENCE_GENERATION_REGRESSED`（`YES_AFTER_RESYNC`，`409/REQUIRE_RESYNC`）；`PERMISSION_EPOCH_STALE`（`YES_AFTER_RESYNC`，`409 or 403/REQUIRE_RESYNC`）；`WATERMARK_DISCONTINUITY`（`YES_AFTER_RESYNC`，`409/REQUIRE_RESYNC`）；`CROSS_TENANT_CUT_MISMATCH`（`NO`，`403/REJECT_FRAME`，未授权目标 L2 掩码）；`CROSS_PARTITION_CURSOR_NOT_COMPARABLE`（`NO`，`400 or 409/REJECT_FRAME`，5 元组 `CanonicalCommitCursor`） |
| `05-memory-runtime` 预检（1） | `ERR_PREFLIGHT_CURSOR_REGRESSION`（`YES_AFTER_RESYNC`，`409/REQUIRE_RESYNC`，`L2`/`L3` `HARD_FAIL_CLOSED_BLOCK`） |
| `06-memory-context` 增量/版本（4） | `ERR_CTX_VER_GAP_COMPACTED`（`YES_AFTER_RESYNC`，`409/REQUIRE_RESYNC`）；`ERR_CTX_VER_GAP_DETECTED`（`YES_AFTER_RESYNC`，`409/REQUIRE_RESYNC`）；`ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED`（`YES_AFTER_RESYNC`，`409/REQUIRE_RESYNC`）；`ERR_CTX_VER_FALLBACK_BUDGET_EXHAUSTED`（`YES_WITH_BACKOFF`，`429 or 503/THROTTLE`） |
### 负向拒绝向量（规范性）
1. **未注册错误码：** 任何超出 **Tier-1（32）+ Tier-2（26）+ 别名收口** 统一 SSOT 的错误码 MUST 在治理审查中拒绝并 fail-closed 映射为 `INVALID_REQUEST_SYNTAX` / `REJECT_FRAME`。
2. **`Draft + DECIDED` 冲突：** 混合 `decision_status: Draft` 与正文 `Status: DECIDED` MUST fail-closed 为 `Non-Normative` 且禁止晋升 `Canonical`。
3. **越权 `Canonical` / `Approved` 宣称：** 任何 `Draft + Canonical` 或 `Approved + Candidate` 组合均 MUST fail-closed；Stage-1/评审中暂行规范文档（`Draft/Under-Review + Candidate/Non-Canonical + Normative`）依 `#4242` 校准矩阵维持 `Normative`。
<!-- END PURE-ARCH-3116-C1:ERROR-REGISTRY -->

## 伞状议题 #3908 收敛台账指针（信息性）

- `01-system-architecture` 伞状议题 `#3908`（`release/2026-12-11` -> `release/2026-12-13`）20 个纯架构 PR / 24 个子议题追溯与晋升门禁台账：`01-system-architecture/system-architecture-umbrella-3908-convergence-and-promotion-ledger.md`（中文姊妹稿：`01-system-architecture/system-architecture-umbrella-3908-convergence-and-promotion-ledger.zh-CN.md`）。
