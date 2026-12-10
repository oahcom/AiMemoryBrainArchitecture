---
document_metadata:
  steward: "Architecture Governance"
  domain: "architecture"
  role: "decision-record"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: null
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

# ADR-PRODUCT-FIRST-001：产品研究域 Owner 适用边界、处置台账与可复现符合性门禁（CF-016）

- **关联单据：** `#3106`（关联 `#1865`、`docs/architecture-convergence/ARCH-CONVERGENCE-001-CONFLICT-REGISTER.md` 中 `CF-016`）
- **English counterpart:** [adr-product-first-001-owner-boundary.en.md](adr-product-first-001-owner-boundary.en.md)
- **裁决状态：** **候选草案（Candidate / Draft）— 待 Product Owners 与 Architecture Governance 联合签批**（不构成任何外部产品的生产架构批准）
- **范围：** 纯架构治理（`0 crates/**`、`0 scripts/ci/**`）。全量盘点 `docs/research/product-first/` 下 7 份研究文档，并确立产品研究与规范 Brain 架构之间的故障闭锁（fail-closed）准入边界。

## 1. 不可委托权威与适用边界声明

1. **产品研究严格非规范：** `docs/research/product-first/` 下全部 7 份文档（Sessions 01–06 与 `PRODUCT-FIRST-001-INTEGRATION-REVIEW.md`）、已合并但非规范的历史研究 PR `#74`–`#79`（2026-11-17 合并） 及非规范报告 PR `#89` 仅为案头研究输入，不得作为已批准架构、冻结技术选型或 Brain 权威引用。
2. **Brain 语义权威不可委托：** 规范真值（Canonical Truth）、Fact/Claim 溯源、生命周期与 Forget 治理、单调 Fence 权威（Owner D）及安全授权裁决（Owner I）必须由 Brain 自主掌握，不得委托给任何外部产品或适配器。
3. **产品准入故障闭锁规则：** 任何外部产品、库或托管服务在未同时满足以下两项条件前，均不得从 `CANDIDATE` / `DEFERRED` 晋升为 `APPROVED`：
   - 经明确签批的 Owner ADR，精确锁定产品/crate 版本、适用部署配置（`Phase 1 Local-first` 或 `Phase 2+ Server`）、窄接口可替换适配器边界、回退/退出路径与决策理由；以及
   - 绑定 40 位 Git 提交 SHA 的可复现符合性实测证据（见 §3）。

## 2. `docs/research/product-first/` 全量盘点与处置台账（7 份文档）

| 源文档 | 核心研究主题 | 架构处置分类 | 目标边界与签批状态 |
|---|---|---|---|
| `PRODUCT-FIRST-001-INTEGRATION-REVIEW.md` | Sessions 01–06 统一自研/外购整合审查 | **已转化为候选边界（本 ADR）/ 非规范输入** | 保留模块化单体 + 窄适配器原则；本文件不批准任何技术选型（`待签批`）。 |
| `PRODUCT-FIRST-001-SESSION-01-MEMORY-PRODUCTS.md` | 外部 AI 记忆产品与时序图谱（如 Graphiti） | **归档为非规范参考 / 外部图谱延期至 Phase 2+** | 外部记忆工具仅限候选生成器或可选衍生投影，绝不作为规范真值。 |
| `PRODUCT-FIRST-001-SESSION-02-DURABLE-EXECUTION.md` | 持久化执行引擎（SQL Outbox vs Temporal / Restate / DBOS） | **Phase 1：SQL Outbox 边界 / Phase 2+：外部引擎延期** | Phase 1 采用单引擎 SQL 持久化工作队列；Temporal/Restate/DBOS 延期至实测出现跨主机长周期编排需求后评估。 |
| `PRODUCT-FIRST-001-SESSION-03-STORAGE-SEARCH.md` | 主数据库（SQLite vs PostgreSQL）、词法检索（FTS5/PG FTS）、向量检索（pgvector/Qdrant） | **Phase 1 对齐候选 `SQLiteDurabilityProfile-V1`；PostgreSQL 与向量集群延期至 Phase 2+** | Storage L4 引擎选型继续受 `10-storage-consistency/storage-physical-consistency-contract.md`（`CF-007`/`CF-014`）约束；Session 03 不授予任何生产库批准。 |
| `PRODUCT-FIRST-001-SESSION-04-SECURITY-GOVERNANCE.md` | 策略引擎（Cedar / OPA / OpenFGA）与治理控制 | **候选（Cedar）/ 延期（OPA、OpenFGA）— 待安全 Owner I 符合性验证** | 未完成 fail-closed 封装、`PermissionEpoch`/Forget 符合性测试及 Owner I ADR（`CF-013`）前不得采用。 |
| `PRODUCT-FIRST-001-SESSION-05-AGENT-RUNTIME.md` | Agent 运行时（LangGraph）与 MCP 协议边界 | **Agent 运行时延期 / MCP 仅限边缘选择性接入** | 不自建 Brain 归属的 Agent 框架；MCP 仅作边缘传输，BMCP 语义保持 Owner H 权威（`08-bmcp-protocol/`）。 |
| `PRODUCT-FIRST-001-SESSION-06-SIMPLIFICATION.md` | 部署简化与自研边界红线 | **已转化为候选边界（本 ADR）** | Phase 1 Local-first 部署零强制外部缓存、消息总线、图库、向量库或工作流服务。 |

## 3. 可复现符合性证据契约

针对任一拟采用候选产品关闭 `CF-016` 时，提案 Owner 必须附带满足全部 5 项标准的可复现证据包：

1. **精确版本与提交锚定：** 记录上游产品/crate 精确版本、仓库 40 位 Git SHA、适用部署配置（`Phase 1 Local-first` 或 `Phase 2+ Server`）及可确定性复现的构建/测试命令。
2. **规范门禁覆盖：** 提供对应仓库硬门禁的实测通过记录（`rust-workspace-test`、`BMCP conformance suite (hard gate)`、`rt-gates` `RT-01`–`RT-20` 及 `crate-layering`），严禁以案头研究或单次正常路径演示替代。
3. **故障闭锁与故障注入验证：** 在崩溃、超时、依赖不可用、旧版本/旧纪元及 Forget 抑制/对账场景下验证 fail-closed 行为，且不削弱 `00-governance/architecture-invariants.md`。
4. **适配器可替换性证明：** 证明领域语义与规范真值位于窄端口之后，移除或替换外部产品不改变规范数据契约。
5. **联合签批记录：** 在将 `ARCH-CONVERGENCE-001-CONFLICT-REGISTER.md` 中 `CF-016` 从 `BLOCKED` 转为 `CLOSED` 前，必须记录受影响模块 Owner 与 Architecture Governance 的明确签批。

## 4. 非声明边界

- 本 ADR **不批准** Cedar、SQLite、PostgreSQL、Qdrant、Graphiti、Temporal、Restate、DBOS、OPA、OpenFGA、LangGraph 或任何其他外部产品进入生产架构。
- 在人工 Product Owners 与 Architecture Governance 联合签批本 ADR 并完成逐产品实测符合性验证前，`CF-016` 在冲突登记册中继续保持 `BLOCKED`。
