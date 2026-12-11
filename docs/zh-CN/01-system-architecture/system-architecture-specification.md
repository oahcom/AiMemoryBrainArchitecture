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
- 源版本：f3a29048b829f4cc8e7504d47c849b578cc4a8ba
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

Agent Telemetry（Agent 遥测）→ Protocol Gateway（协议网关）→ Memory Observer（记忆观察器）→ Activation & Retrieval（激活与检索）→ Context Planner / Editor（上下文规划/编辑）→ Versioned Change Set（带版本的变更集）→ Adapter → Next Inference Boundary（下一次推理边界）→ Acknowledgement（确认）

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

Intent 和 Plan 字段描述未来或计划状态，不是结果证据。激活策略由 Brain 拥有；Adapter 将 Agent 原生信号映射到规范 Schema。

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
## 闭枚举元数据兼容性矩阵（#3116 SSOT）

> 纯架构治理规则（`GOV-DOC-002`）：`document_metadata:` 仅允许顶层键 `domain`、`role`、`lifecycle`、`authority`、`bilingual_counterpart`、`steward`。任何 `Draft + DECIDED` 组合或未经例外授权的 `Non-Canonical + Normative` 组合均须（MUST）Fail-Closed，并必须（MUST）一律按 `Non-Normative`（`Informative`）处理。
>
> **闭枚举值域声明（完整笛卡尔空间 = 3 × 5 × 3 × 2 = 90 组合，零未定义单元格）**：
> - `DocumentStatus`（`usage_status`）∈ `{Active, Superseded, Deprecated}`
> - `DecisionStatus`（`decision_status`）∈ `{Draft, Under-Review, Approved, Deprecated, Rejected}`
> - `CanonicalStatus`（`canonical_status`）∈ `{Canonical, Candidate, Non-Canonical}`
> - `Normativity`（`normative_status`）∈ `{Normative, Informative}`
>
> **双语镜像例外条款（`GOV-DOC-002 DM-12`）**：位于 `docs/{en,zh-CN}/` 下且声明了 `bilingual_counterpart.source` 的已登记双语镜像文档，必须（MUST）在保持 `canonical_status: Non-Canonical` 的同时继承根规范文档的 `normative_status`（例如 `Normative`）以满足 `DM-12` 元数据一致性校验；除受 `GOV-DOC-002 DM-12` 约束的 `docs/{en,zh-CN}/` 双语镜像外，任何 `Non-Canonical + Normative` 组合均属非法，必须（MUST）Fail-Closed 为 `Non-Normative`（`Informative`）。
>
> **待重审过渡规则（`GOV-DOC-002` / 治理评审与校验器边界）**：既往已批准的权威规范文档在修订期间尚未记录新的 Owner 批准记录（`APR-YYYY-NNNN`）时，其 frontmatter 过渡为 `usage_status: Active` 与 `decision_status: Under-Review`，并配合 `modification_status: Pending-Reapproval` 与 `approval_applicability: Not-Applicable-To-Current-Version`，同时保留其既往不可变 `APR-YYYY-NNNN` 记录（或既有已批准基线）中的 `approved_version` 锚点。在该待重审过渡期间，根文档保留 `Canonical` + `Normative`（或 `Informative`），其已登记的 `docs/{en,zh-CN}/` 双语镜像按 `DM-12` 继承 `normative_status`；无既往已批准基线的新撰未批准文档不适用此过渡规则。自动化校验边界：`check_document_management.py` 对 `Approved` 文档执行 `DM-01..DM-09`/`DM-12` 及 `DM-10` 版本绑定校验，`check_approved_status_provenance.py` 对 `Approved` 文档执行不可变 `APR-YYYY-NNNN` 溯源校验（并在文档转为 `Under-Review` 时将其既有基线记为 retired）；由于两项校验器目前均未在 `decision_status` 为 `Under-Review` 时强制校验历史 `APR-YYYY-NNNN` 绑定，因此本待重审过渡资格当前通过治理评审核验（将 `approved_version` 与 `APR-YYYY-NNNN` 或基准分支 `Approved` 基线交叉比对），后续由独立 CI 校验器加固任务补齐自动化阻断。

| usage_status | decision_status | canonical_status | normative_status | 兼容性 | Fail-Closed 规则 |
| --- | --- | --- | --- | --- | --- |
| Active | Draft | Non-Canonical / Candidate | Informative | LEGAL | 允许的工作草案或未批准候选稿 |
| Active | Draft | Canonical | 任意（`Normative` / `Informative`） | ILLEGAL | Fail-Closed -> Non-Normative（未批准草案不得（MUST NOT）宣称 `Canonical`） |
| Active | Draft | 任意 | Normative | ILLEGAL | Fail-Closed -> Non-Normative（未批准草案不得（MUST NOT）宣称 `Normative`） |
| Active | Under-Review | Non-Canonical / Candidate | Informative | LEGAL | 允许的待 Owner 批准评审候选稿 |
| Active | Under-Review | Canonical | Normative / Informative | LEGAL（Pending-Reapproval 过渡） | 既往已批准的权威基线处于修订待重审阶段（`modification_status: Pending-Reapproval` + `approval_applicability: Not-Applicable-To-Current-Version`）；无既往批准基线的新撰未批准文档不得（MUST NOT）宣称 `Canonical` 或 `Normative`（Fail-Closed -> Non-Normative） |
| Active | Under-Review | Non-Canonical | Normative | LEGAL（DM-12 + Pending-Reapproval 例外） | 声明了 `bilingual_counterpart.source` 的 `docs/{en,zh-CN}/` 双语镜像在 `Pending-Reapproval` 期间按 `GOV-DOC-002 DM-12` 继承根文档 `normative_status` |
| Active | Under-Review | Non-Canonical | Normative | ILLEGAL（非镜像） | Fail-Closed -> Non-Normative（除 `GOV-DOC-002 DM-12` 双语镜像外禁止 `Non-Canonical + Normative`） |
| Active | Under-Review | Candidate | Normative | ILLEGAL | Fail-Closed -> Non-Normative（未批准 `Candidate` 不得（MUST NOT）宣称 `Normative`） |
| Active | Approved | Canonical | Normative | LEGAL | 权威规范文档 |
| Active | Approved | Canonical | Informative | LEGAL | 权威信息性参考文档 |
| Active | Approved | Non-Canonical | Informative | LEGAL | 独立信息性规范或非规范镜像 |
| Active | Approved | Non-Canonical | Normative | LEGAL（DM-12 例外） | `docs/{en,zh-CN}/` 双语镜像按 `GOV-DOC-002 DM-12` 继承根文档 `normative_status` |
| Active | Approved | Non-Canonical | Normative | ILLEGAL（非镜像） | Fail-Closed -> Non-Normative（除 `GOV-DOC-002 DM-12` 双语镜像外禁止 `Non-Canonical + Normative`） |
| Active | Approved | Candidate | 任意（`Normative` / `Informative`） | ILLEGAL | Fail-Closed -> Non-Normative（已批准文档必须（MUST）将 `Candidate` 收敛为 `Canonical` 或 `Non-Canonical`） |
| Active | Deprecated / Rejected | 任意 | 任意 | ILLEGAL | Fail-Closed -> Non-Normative（`Active` 使用态与 `Deprecated`/`Rejected` 决策态冲突） |
| Superseded | Approved / Deprecated | Non-Canonical | Informative | LEGAL | 已替代归档存根；禁止 `Canonical`、`Candidate` 与 `Normative` |
| Superseded | 任意 | Canonical / Candidate | 任意 | ILLEGAL | Fail-Closed -> Non-Normative（已替代文档必须（MUST）为 `Non-Canonical`） |
| Superseded | 任意 | 任意 | Normative | ILLEGAL | Fail-Closed -> Non-Normative（已替代文档必须（MUST）为 `Informative`） |
| Superseded | Draft / Under-Review / Rejected | Non-Canonical | Informative | ILLEGAL | Fail-Closed -> Non-Normative（已替代文档的决策态必须（MUST）为 `Approved` 或 `Deprecated`） |
| Deprecated | Deprecated / Rejected | Non-Canonical | Informative | LEGAL | 已废弃或已拒绝归档文档；禁止 `Canonical`、`Candidate` 与 `Normative` |
| Deprecated | 任意 | Canonical / Candidate | 任意 | ILLEGAL | Fail-Closed -> Non-Normative（已废弃文档必须（MUST）为 `Non-Canonical`） |
| Deprecated | 任意 | 任意 | Normative | ILLEGAL | Fail-Closed -> Non-Normative（已废弃文档必须（MUST）为 `Informative`） |
| Deprecated | Draft / Under-Review / Approved | Non-Canonical | Informative | ILLEGAL | Fail-Closed -> Non-Normative（已废弃文档的决策态必须（MUST）为 `Deprecated` 或 `Rejected`） |
| Any | Draft + DECIDED（混用） | Any | Any | ILLEGAL | Fail-Closed -> Non-Normative（禁止 `Draft + DECIDED`） |
| 其余任意组合 / 未声明枚举值 | 任意 | 任意 | 任意 | ILLEGAL | 默认 Fail-Closed -> Non-Normative（`Informative`）；严禁存在未定义单元格 |
<!-- END PURE-ARCH-3116-C1:METADATA-MATRIX -->

<!-- BEGIN PURE-ARCH-3116-C1:ERROR-REGISTRY -->
## 规范错误码注册表 SSOT（#3116 — 32 个规范错误码）

> 仅追加与永久墓碑（Append-Only & Tombstone-Forever）：新错误码仅允许追加；退役错误码永久保留其字面量并标注 `DEPRECATED`。`DRIFT_BLOCKED` 属于文档治理门禁状态，不得（MUST NOT）进入本运行时错误码注册表。`CACHE_FENCE_OR_SCOPE_INVALIDATED` 为 `05-memory-runtime` 内部枚举，不纳入本外部 SSOT。

### 外部三级掩码优先级

1. Level 1（最高）：`AUTH_FAILED`（在未认证或凭据无效路径上掩盖所有内部与协议错误码）。
2. Level 2：`NOT_FOUND_OR_DENIED`（在未授权目标上掩盖内部存在性、拓扑或围栏泄漏，如 `SCOPE_CYCLE_DETECTED`、`STALE_FENCE`、`STORAGE_BUSY_RETRYABLE`）。
3. Level 3（最低）：业务 / 协议错误码，仅在身份认证与作用域授权均通过后返回。

### 别名收敛映射

- `CAS_CONFLICT_ABORT` -> `VERSION_CONFLICT`
- `BUDGET_EXCEEDED_FAIL` -> `BUDGET_EXCEEDED`
- `STALE_FENCE_ABORT` -> `STALE_FENCE`
- `INVALID_ARGUMENT` -> `INVALID_REQUEST_SYNTAX`

### 规范错误码表

| 错误码 | 归属模块 | 可重试性 | HTTP / BMCP 边界 | Fail-Closed 语义 |
| --- | --- | --- | --- | --- |
| `AUTH_FAILED` | `09-security-governance` | `NO` | `401 / CLOSE_SESSION` | Level-1 外部掩码；未认证或凭据无效 |
| `NOT_FOUND_OR_DENIED` | `09-security-governance` | `NO` | `404 or 403 / REJECT_FRAME` | Level-2 外部防探测掩码；未授权或隐藏目标 |
| `SCOPE_INVALID` | `09-security-governance` | `NO` | `400 / REJECT_FRAME` | 作用域标识符格式错误或未知 |
| `SCOPE_DENIED` | `09-security-governance` | `NO` | `403 / REJECT_FRAME` | 已认证主体缺少作用域权限（对外按需掩码） |
| `SCOPE_CYCLE_DETECTED` | `09-security-governance` | `NO` | `409 / REJECT_FRAME` | 检测到内部层级环路；对外由 Level-1/2 掩码 |
| `LEASE_EPOCH_STALE` | `10-storage-consistency` | `NO` | `409 / REJECT_FRAME` | SQLiteDurabilityProfile-V1 租约纪元不匹配或已过期 |
| `ALREADY_COMMITTED` | `10-storage-consistency` | `NO` | `200 (idempotent) or 409 / REJECT_FRAME` | 负载摘要一致的终态 COMMITTED 幂等重入 |
| `STORAGE_BUSY_RETRYABLE` | `10-storage-consistency` | `YES_WITH_BACKOFF` | `503 / THROTTLE` | 有界 5000ms `busy_timeout` 后仍遇 `SQLITE_BUSY`；零部分写入 |
| `IDEMPOTENCY_KEY_INVALID` | `04-memory-compiler` | `NO` | `400 / REJECT_FRAME` | 幂等键或命名空间格式非法或缺失 |
| `IDEMPOTENCY_CONFLICT` | `04-memory-compiler` | `NO` | `409 / REJECT_FRAME` | 幂等键复用但负载摘要不匹配 |
| `IDEMPOTENCY_WINDOW_EXPIRED` | `04-memory-compiler` | `NO` | `409 / REJECT_FRAME` | 幂等重放窗口已过且无保留回执 |
| `FORGOTTEN_TOMBSTONE` | `03-memory-brain` | `NO` | `410 or 404 / REJECT_FRAME` | 目标已按 AID-2026-089 墓碑永久遗忘 |
| `CRYPTO_PROFILE_UNAVAILABLE` | `09-security-governance` | `NO` | `503 / CLOSE_SESSION` | 必需的 Phase 1 密码学配置不可用 |
| `SIGNATURE_INVALID` | `09-security-governance` | `NO` | `401 / CLOSE_SESSION` | 密码学签名校验失败 |
| `GRANT_INVALID` | `09-security-governance` | `NO` | `403 / REJECT_FRAME` | 能力授权格式错误、已过期或不受信任 |
| `GRANT_REVOCATION_UNAVAILABLE` | `09-security-governance` | `YES_WITH_BACKOFF` | `503 / CLOSE_SESSION` | 无法校验授权吊销状态；Fail-Closed |
| `VERSION_DENIED` | `06-memory-context` | `NO` | `403 / REJECT_FRAME` | 调用方无权读取或修改目标 MVCC 版本 |
| `VERSION_CONFLICT` | `06-memory-context` | `NO` | `409 / ABORT_TX` | 规范 MVCC CAS 冲突（吸收 `CAS_CONFLICT_ABORT`） |
| `WATERMARK_UNAVAILABLE` | `05-memory-runtime` | `YES_AFTER_RESYNC` | `503 / REQUIRE_RESYNC` | 已扫描水位线不可用或未验证 |
| `STALE_FENCE` | `05-memory-runtime` | `YES_AFTER_RESYNC` | `409 or 412 / REQUIRE_RESYNC` | 规范读写围栏纪元过期（吸收 `STALE_FENCE_ABORT`） |
| `CURSOR_OUT_OF_RANGE` | `07-agent-integration` | `YES_AFTER_RESYNC` | `416 or 409 / REQUIRE_RESYNC` | 重放游标超出保留流边界 |
| `CURSOR_INVALID_OR_EXPIRED` | `07-agent-integration` | `YES_AFTER_RESYNC` | `410 or 409 / REQUIRE_RESYNC` | 重放游标格式非法或已被 `ForgetFence` 失效 |
| `RESYNC_REQUIRED` | `07-agent-integration` | `YES_AFTER_RESYNC` | `409 / REQUIRE_RESYNC` | 增量流已失效；强制执行全量 Context Snapshot 重同步 |
| `RESYNC_LIMIT_EXCEEDED` | `07-agent-integration` | `NO` | `429 / CLOSE_SESSION` | 有界重同步重试次数耗尽；会话 Fail-Closed 关闭 |
| `BUDGET_EXCEEDED` | `06-memory-context` | `NO` | `422 / ABORT_TX` | 规范预算超限失败（吸收 `BUDGET_EXCEEDED_FAIL`） |
| `INVALID_REQUEST_SYNTAX` | `01-system-architecture` | `NO` | `400 / REJECT_FRAME` | 规范请求或参数错误（吸收 `INVALID_ARGUMENT`） |
| `RECONCILE_UNRESOLVABLE_CONFLICT` | `06-memory-context` | `NO` | `409 / ABORT_TX` | 三向对账遇到不可比冲突；禁止 LWW |
| `COMMIT_OUTCOME_UNKNOWN` | `10-storage-consistency` | `YES_AFTER_RESYNC` | `503 / REQUIRE_RESYNC` | 提交或 `fsync` 期间发生崩溃或 I/O 错误；需执行 WAL 恢复 |
| `CAUSAL_ORDER_VIOLATION` | `07-agent-integration` | `NO` | `409 / CLOSE_SESSION` | 违反 9 族因果偏序约束 |
| `SESSION_CLOSED` | `07-agent-integration` | `NO` | `410 / CLOSE_SESSION` | 对已关闭的投递会话发起操作 |
| `PHASE_2_CAPABILITY_DISABLED` | `01-system-architecture` | `NO` | `501 / REJECT_FRAME` | 对 `NOT_ACTIVE_IN_PHASE_1` / `deferred-phase-2` 能力的确定性拒绝 |
| `AUDIT_UNAVAILABLE` | `07-agent-integration` | `YES_WITH_BACKOFF` | `503 / ABORT_TX` | 必需的已生效证据审计汇不可用；Fail-Closed |

### 负向拒绝向量（规范性）

1. **未注册错误码**：任何下游规范或线协议契约若引用本 32 码 SSOT 之外的错误码，必须（MUST）在治理评审中予以拒绝，并按 Fail-Closed 映射为 `INVALID_REQUEST_SYNTAX` / `REJECT_FRAME`。
2. **`Draft + DECIDED` 冲突**：任何同时包含 `decision_status: Draft` 与正文 `Status: DECIDED` 的文档均必须（MUST）Fail-Closed 视为 `Non-Normative`，不得晋升为 `Canonical`。
3. **`Non-Canonical + Normative` 冲突**：除受 `GOV-DOC-002 DM-12` 继承例外约束的 `docs/{en,zh-CN}/` 已登记双语镜像外，任何同时声明 `canonical_status: Non-Canonical` 与 `normative_status: Normative` 的独立文档或存根均必须（MUST）Fail-Closed 视为 `Non-Normative`。
<!-- END PURE-ARCH-3116-C1:ERROR-REGISTRY -->
