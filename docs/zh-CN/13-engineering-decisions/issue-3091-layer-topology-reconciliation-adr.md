---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: decision-record
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3091"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "针对 #3091 的纯逻辑架构分层拓扑 ADR；不修改任何实现清单或 CI 校验器。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Issue #3091 逻辑分层拓扑裁定与 DEP-UP-04 退役谓词"
    canonical_scope_id: "architecture/issue-3091-layer-topology-reconciliation"
    canonical_scope_keywords:
      - issue-3091
      - layer-topology
      - dep-up-04
      - dependency-dag
      - agent-integration
      - memory-runtime
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: "13-engineering-decisions/issue-3091-layer-topology-reconciliation-adr.md"
    en: "docs/en/13-engineering-decisions/issue-3091-layer-topology-reconciliation-adr.md"
    zh-CN: null
---
- Source: [Normative source specification](../../../13-engineering-decisions/issue-3091-layer-topology-reconciliation-adr.md)
- Source revision: 0643a0a55046d4cf04b994ce434ab4180e9bbbe7
# ADR-3091 — 逻辑分层拓扑收敛（`agent-integration` 与 `memory-runtime`）
- 决策 ID：ADR-3091-LAYER-TOPOLOGY-001
- 关联 Issue：#3091
- 状态：拟议规范目标；Path A 为本 ADR 选定的目标，待 Owner 批准及协同治理变更落地（Under-Review）。本 ADR 仅在获批后具有约束力；在此之前，可执行分层映射与校验器保持权威。本 ADR 在 Under-Review 期间分类为 `Informative`，不具有约束力；获批后将晋升为 `Normative`。
- 决策结论：选定 Path A（将 `agent-integration` 归入 `L4` 与 `memory-runtime` 同层并保留 V3 目标依赖）；否决 Path B。
## 1. 问题陈述与权威优先级
Issue `#3091` 指出 `agent-integration` 处于 `L3` 而 `memory-runtime` 处于 `L4` 的分层倒置，被迫保留单边向上依赖例外 `DEP-UP-04`（`agent-integration -> memory-runtime`）。
三类架构权威分别治理该边界，彼此不得混为一谈：
1. 架构冻结 V3 契约（`13-engineering-decisions/architecture-freeze-v3-contract.md`）拥有冻结目标依赖，要求 `agent-integration` 消费 `memory-runtime` 的经验证读边界。
2. 附录 D（`13-engineering-decisions/architecture-freeze-v3-appendix-d-reconciliation-2026-12-08.md`）协调历史差异并裁定：不得依据层级标签差异推定或改写依赖边。
3. 可执行分层治理映射与校验器在协同原子更新前，继续拥有当前数字层级（`L0`–`L4`）及禁止边门禁权威。
## 2. 逻辑 L0–L4 组件拓扑
架构将受管模块划分为五个逻辑层级（`L0`–`L4`），离线基准测试套件明确排除在规范分层之外：
| 层级 | 逻辑架构职责 |
|---|---|
| `L0` | 核心领域模型（纯类型、身份与领域不变量） |
| `L1` | 引擎无关 Port 与协议契约（Storage、EventStore、Authorization、BMCP） |
| `L2` | 持久化适配器与上下文投影模块 |
| `L3` | EventStore 持久化适配器、Memory Store 组合 Facade 及（当前）`agent-integration` |
| `L4` | 应用/运行时入口：`memory-runtime`、`memory-compiler`、CLI 与协议服务端 |
目标依赖、已声明生产依赖与测试/开发依赖属于严格区分的类别。仅用于测试或开发的边不得归类为生产依赖；V3 目标依赖在完成生产验证前不得宣称为已实现。
## 3. `DEP-UP-04` 语义与终局裁定（选定 Path A）
`DEP-UP-04` 禁止一切 `L3 -> L4` 向上依赖，仅对 `agent-integration -> memory-runtime` 保留单一窄例外，作为 V3 冻结决策三的预先策略许可。它不授权任何其他 `L3 -> L4` 边或持久化层绕过。
**选定目标拓扑 — Path A：** `agent-integration` 属于 `L4` 集成入口组件，而非 `L3` 持久化适配器或存储组合 Facade。将 `agent-integration` 归入 `L4` 与 `memory-runtime` 同层后，保留的 V3 目标依赖转为合法同层依赖（`L4 -> L4`），且不削弱 `memory-runtime` 的经验证读权威边界。
**否决方案 — Path B：** 撤回 V3 `agent-integration -> memory-runtime` 目标依赖会破坏既定冻结的经验证读边界，并迫使另行修订 V3 冻结契约与替代权威接口。因此否决 Path B。
## 4. `DEP-UP-04` 原子退役谓词
本纯文档 ADR 不孤立退役 `DEP-UP-04`。该例外的退役必须在单一原子、另行授权的治理变更中完成，且同一提交上全部五项谓词同时成立：
1. 权威分层映射将 `agent-integration` 移入 `L4` 并从 `L3` 移除，`memory-runtime` 保持在 `L4`。
2. `DEP-UP-04` 例外列表清空为 `[]`，实现零 `L3 -> L4` 例外。
3. 同一提交内原子更新分层校验器自测：断言 `DEP-UP-04` 例外数为零，按新映射重算禁止边集合，并继续拦截其余全部 `L3 -> L4` 边。
4. 全量依赖图核对通过：正常边、可选边与开发边分列统计，零环路且零未声明边。
5. 全部平台必选 CI 门禁在该精确提交上全绿，并完成独立架构审查与 Owner 批准。
任何部分修改（仅改映射、仅改校验器、或未迁入 `L4` 即删例外）均必须 fail-closed 拒绝。
## 5. 验收与负向向量（`ADR-3091-01`–`08`）
| 向量 | 场景 | 必需结果 |
|---|---|---|
| `ADR-3091-01` | 检查规范层级 `L0`–`L4` | 基准测试套件保持在范围之外 |
| `ADR-3091-02` | 区分生产边与测试/开发边 | 测试边不得计作生产边 |
| `ADR-3091-03` | 协同退役前检查 `DEP-UP-04` | 恰好保留唯一例外（`agent-integration -> memory-runtime`） |
| `ADR-3091-04` | 尝试引入其他 `L3 -> L4` 边 | 作为禁止边拒绝 |
| `ADR-3091-05` | 未同步更新校验器即删除 `DEP-UP-04` 例外 | fail-closed 拒绝 |
| `ADR-3091-06` | 仅凭层级标签推定依赖边 | 依据附录 D 优先级拒绝 |
| `ADR-3091-07` | 提议 Path B 撤回 V3 目标依赖 | 拒绝；Path A 为唯一选定目标 |
| `ADR-3091-08` | 在全部 5 项谓词下原子落地 Path A | `agent-integration` 位于 `L4`，`DEP-UP-04` 例外为空，DAG 无环 |
## 6. 变更控制与非目标
对本 ADR 的任何规范性修订均必须同步更新中英文镜像。本 ADR 不修改实现代码、CI 分层映射、校验器、工作项索引或 V3 冻结文档，亦不重新分配存储所有权（由 `10-storage-consistency` 治理）。
本议题拆分出的三份 Phase 1 存储契约闭合了本决策的跨契约拓扑：`STOR-AUTH-BOUNDARY-001`（`10-storage-consistency/phase-1-storage-authority-and-boundary-contract.md`，存储权威分工的 `Candidate` 权威）、`STOR-OUTBOX-WM-001`（`10-storage-consistency/phase-1-eventstore-outbox-and-watermark-contract.md`）与 `STOR-FORGET-REC-001`（`10-storage-consistency/phase-1-forget-projection-and-recovery-contract.md`）。本 ADR 仅裁定分层拓扑，不得被解读为存储权威。上述三份契约均不替代 `02-domain-model/phase-1-sqlite-adapter-contract.md` 或 `04-memory-compiler/phase-1-event-store-contract.md`，亦不得在缺少单独批准的替代裁定的情况下晋升为 `Canonical`。
三份契约均已存在于目标分支，处于 Under-Review、Unverified、Candidate/Informative 状态；它们的存在不构成批准、不豁免评审门槛，也不授予 `Canonical` 权威。PR #3429、#3430、#3431 均已关闭但未合并，因此既不是批准证据，也不构成待完成的落地次序依赖。本 ADR 与三份契约仍须经独立评审与正式批准，任何无法解析的引用在合入时仍必须 fail-closed。Issue #3091 的关闭仅为跟踪结果，不等于本 ADR 获批；Issue #1865 所跟踪的更广泛架构工作仍为 OPEN。
