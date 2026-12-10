---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: design-specification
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
      last_verified_date: null
      last_verification_note: "Normative Phase 2+ pure-architecture specification; owner ratification and implementation conformance are separate gates."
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
    canonical_scope: "Model-First Architecture Metamodel, Formal Verification, and Anti-Cheat Gates Contract"
    canonical_scope_id: "architecture/model-first-metamodel-formal-verification-anti-cheat"
    canonical_scope_keywords:
      - "model-first-metamodel"
      - "formal-verification"
      - "anti-cheat-gates"
      - "calm-likec4-quint"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/model-first-metamodel-formal-verification-and-anti-cheat-contract.md"
    en: "docs/en/01-system-architecture/model-first-metamodel-formal-verification-and-anti-cheat-contract.md"
    zh-CN: null
---
# Model-First 架构元模型、形式化验证与反作弊门禁契约
- Source: [`01-system-architecture/model-first-metamodel-formal-verification-and-anti-cheat-contract.md`](../../../01-system-architecture/model-first-metamodel-formal-verification-and-anti-cheat-contract.md)
- Source revision: ccf58ca808b76ee5f4b8a943291578274583c583

- 契约 ID：`ARCH-MFV-001`（v1.0.0）| 面向 Model-First 架构元模型（FINOS CALM / LikeC4）、锁定不变量形式化验证（Alloy 6 / Quint / Quint Connect）与五道反作弊验证门禁（`#3151`）的 Phase 2+ / 研究储备纯架构规范契约。本契约不阻断 Phase 1 Local-first 发布收敛；Owner 批准与实现符合性属于独立门禁。

## 1. 范围、Phase 2+ 定位与纯架构边界
本契约定义伞单 `#1865`（强关联：`#3141`、`#3147`、`#2620`）下 Model-First 架构治理与反作弊形式化验证的架构级规范边界。本契约保留既有不变量 `I-01` 至 `I-24`，且 MUST NOT 引入任何新的不变量编号（`I-25` 及以上）。所有可执行 Rust/SQLite WAL 全确定性仿真台工作（`turmoil`、支持 WAL 的 Custom VFS、`proptest-state-machine` 及 Quint Connect ITF 驱动）均专属归口至 `oahcom/AiMemoryBrain#42`（Category 2B 拆分）；本仓库 MUST NOT 引入 `crates/**` 代码、`.rs:<line>` 绑定或 Phase 1 运行时依赖。

## 2. Model-First 架构元模型（CALM + LikeC4）
当 Phase 2+ Model-First 验证启用时，符合 FINOS CALM JSON Schema 的三层可机检元模型（Pattern、Standard、Control）MUST 作为唯一的机器可读拓扑与策略模型。架构视图 MUST 由该元模型确定性编译派生（如 LikeC4 DSL 视图），不得手工独立维护过期图。声明的架构节点/数据流与已验证元模型之间若存在任何结构或策略漂移，验证阶段 MUST 走 Fail-Closed 拦截。

## 3. 锁定不变量形式化规约与双向契约 Oracle
Phase 2+ 形式化验证 MUST 将关系型安全建模（Alloy 6 负责权限边界、图谱可达性与遗忘防复活）与并发协议状态机（Quint）解耦。符合性验证 MUST 支持双向闭环：正向生成 ITF 轨迹以逐字段校验状态与报错等价性，反向基于运行日志执行 Trace Validation 以消除规约-实现漂移。

### 3.1 首批目标协议与 `invariants_manifest.toml` 契约
Phase 2+ 首批形式化规约目标 MUST 覆盖三类核心协议：
1. **Forget 防回滚与防复活（`I-08`）**：墓碑围栏单调性与跨恢复不可复活保证。
2. **Evidence 异步撤回（`I-07`）**：谱系保留与 Fail-Closed 撤回传播。
3. **投递状态机**：单调状态迁移、幂等性与终态不可逆性。

每条锁定不变量 MUST 在声明式注册表 `invariants_manifest.toml` 中登记 `invariant_id`、`protocol_scope`、`spec_artifact_path`、`ast_signature_sha256` 与 `owner_authority`。自动化代理 MUST NOT 修改锁定不变量定义，也不得在模型检验器配置文件中静默省略不变量。

## 4. 五道反作弊验证门禁
为防止 LLM 在验证环节出现系统性作弊（静默删除不变量、状态空间塌缩、插入 `assume/admit` 证明作弊及空壳断言），Phase 2+ 形式化与仿真验证流水线 MUST 强制执行五道 Fail-Closed 门禁：

| 门禁 | 名称 | 规范性要求 | Fail-Closed 阻断条件 |
|---|---|---|---|
| **门禁 1** | 不变量不可变锁 | 严格从 Owner 锁定的 `invariants_manifest.toml` 注入不变量并执行 AST 签名校验。 | 任何未授权不变量修改、属性缺失或自行覆盖 `.cfg` 的行为 MUST 走 Fail-Closed 失败。 |
| **门禁 2** | 反空洞门禁（Anti-Vacuity） | 强制要求前件可达性 Witness 检查、最小可达状态数下限及负向 Broken Fixture 测试。 | 前件不可达、状态空间塌缩或 Broken Fixture 未报红 MUST 走 Fail-Closed 失败。 |
| **门禁 3** | 反同义反复变异门禁 | 对验证目标执行 PR 增量 diff 级变异测试。 | 锁定不变量上幸存变异体超过零容忍阈值 MUST 走 Fail-Closed 失败。 |
| **门禁 4** | 空壳断言与异构 Critic 审计 | 静态 AST 拦截空壳/无操作断言，并要求异构模型家族独立 Critic 给出 `sound`、`vacuous` 或 `dead_check` 分类。 | 检出空壳断言或 Critic 判定为 `vacuous`/`dead_check` 时 MUST 走 Fail-Closed 失败。 |
| **门禁 5** | 确定性种子与双后端交叉门禁 | PR 阶段运行黄金种子确定性快检，夜间执行大预算随机种子探索与双检验后端交叉校验。 | 固定 `u64` 种子下复现不确定或双后端结论不一致 MUST 走 Fail-Closed 失败。 |

## 5. 非目标与符合性边界
本契约 MUST NOT 被解读为声明 CALM、LikeC4、Alloy 6、Quint 或五道 CI 门禁已在本仓库实现或属于 Phase 1 Local-first 必选发布条件。Rust SQLite WAL 全确定性仿真台、CI 工作流接入与可执行 Quint 驱动均不在 AMBA 范围内，统一由 `oahcom/AiMemoryBrain#42` 承接。
