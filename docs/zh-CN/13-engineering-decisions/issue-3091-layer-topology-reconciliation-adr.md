---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: decision-record
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3091"
        - "scripts/ci/crate_layers.json at 3bb398e6f0df16377dda100061e5544ecfb274d5"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "基于精确 release 基线、crate layer 清单、Cargo manifests、V3 freeze matrix、Appendix D 与 crate-layering validator 的只读核销；未修改 crate 或 CI 文件。"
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
    canonical_scope: "Issue #3091 agent-integration 与 memory-runtime 层级拓扑裁定"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "13-engineering-decisions/issue-3091-layer-topology-reconciliation-adr.md"
    en: "docs/en/13-engineering-decisions/issue-3091-layer-topology-reconciliation-adr.md"
    zh-CN: null
---

- Source: [Canonical specification](../../../13-engineering-decisions/issue-3091-layer-topology-reconciliation-adr.md)
- Source revision: f54481c3542585ddd47377cf7e4ae9f234663a4e

# ADR-3091 — Agent Integration 与 Memory Runtime 层级拓扑核销

- 决策 ID：ADR-3091-LAYER-TOPOLOGY-001
- 基线：origin/release/2026-12-09 @ 3bb398e6f0df16377dda100061e5544ecfb274d5
- 关联 Issue：#3091
- 状态：规范性核销提案，Under-Review。
- 决策类型：保留已核实基线；任何层级规则退役均推迟至独立、经 Owner 批准的变更。

## 1. 问题陈述与范围

Issue #3091 将 agent-integration 描述为 L3、memory-runtime 描述为 L4，并将 DEP-UP-04 对 agent-integration -> memory-runtime 的例外描述为仍然存在的层级倒置。精确仓库基线还包含其他控制性证据：该依赖边是 V3 目标要求；当前 agent-integration 生产 manifest 并未声明此边；crate-layering validator 明确要求保留唯一例外。

本文在不改变冻结依赖图、CI 层级映射、validator 或 Rust workspace 的前提下消除歧义。本文不声称例外已经删除，而是记录为何不能在本次纯文档变更中安全删除，并定义未来退役的前置条件。

## 2. 证据基线与来源优先级

证据来自上述精确 release commit：

1. scripts/ci/crate_layers.json：CI 层级编号、规则定义和声明的依赖基线。
2. crates/agent-integration/Cargo.toml 与 crates/memory-runtime/Cargo.toml：当前生产依赖声明。
3. 13-engineering-decisions/architecture-freeze-v3-contract.md：V3 决策三和冻结依赖目标。
4. 13-engineering-decisions/architecture-freeze-v3-appendix-d-reconciliation-2026-12-08.md：A1 处置，以及不得从层级标签推导依赖边的明确警告。
5. scripts/ci/check_crate_layering.py：对 DEP-UP-04 和精确例外施加约束的可执行 self-test。

各来源的职责不同。CI JSON 是当前 CI 层级编号和禁止边展开的权威。V3 契约是冻结架构目标。Appendix D 核销历史差异，但不修改上述任一权威。Checker 执行当前 JSON 契约。Cargo manifest 证明已声明依赖，不证明未来目标依赖已实现。

## 3. 精确 crate 清单与层级分配

JSON 声明 rules_version 4 和以下 14 个 crate：

| 层级 | Crate |
|---|---|
| L0 | memory-domain |
| L1 | memory-storage；memory-event-store；memory-authorization；bmcp-protocol |
| L2 | memory-storage-sqlite；memory-context |
| L3 | memory-event-store-sqlite；memory-store；agent-integration |
| L4 | memory-runtime；memory-compiler；brain-cli；bmcp-server |

brain-bench 被明确排除在架构分层之外，是 benchmark-only workspace package，不是第十五个规范 crate。

V3 freeze matrix 将 memory-runtime 指定为 L4，并将 agent-integration 标记为未编号项（—），同时列出 memory-runtime 作为其目标依赖。Appendix D 明确裁定：当前数字层级以 CI 编号为准；不得利用层级标签差异推导或改写依赖边。

## 4. 完整声明的 normal dependency DAG

箭头表示 source crate 依赖 target crate。以下是完整的 baseline.declared_normal_edges 集合：38 条边、零条 optional edge。

| Source | 声明的 normal dependencies |
|---|---|
| agent-integration | memory-context；memory-domain |
| bmcp-server | bmcp-protocol；memory-domain；memory-storage-sqlite；memory-store |
| brain-cli | agent-integration；memory-authorization；memory-compiler；memory-context；memory-domain；memory-event-store；memory-event-store-sqlite；memory-runtime；memory-storage；memory-storage-sqlite；memory-store |
| memory-authorization | memory-domain |
| memory-compiler | memory-context；memory-domain；memory-event-store；memory-store |
| memory-context | memory-domain |
| memory-event-store | memory-domain |
| memory-event-store-sqlite | memory-domain；memory-event-store；memory-storage-sqlite |
| memory-runtime | memory-authorization；memory-domain；memory-store |
| memory-storage | memory-domain |
| memory-storage-sqlite | memory-authorization；memory-domain；memory-event-store；memory-storage |
| memory-store | memory-domain；memory-event-store；memory-storage |

Manifest 记录 38 条 normal edge、0 条 optional edge、19 条 development edge 和 0 条 known violation。声明的 normal graph 不包含 agent-integration -> memory-runtime。当前 crates/agent-integration/Cargo.toml 的生产依赖是 memory-context、memory-domain 和 sha2。当前 crates/memory-runtime/Cargo.toml 的生产依赖是 memory-authorization、memory-domain 和 memory-store。

## 5. Development-only 边不等于生产依赖

完整 baseline.dev_edges 集合包含 19 项：

| Source | 仅开发依赖 |
|---|---|
| bmcp-server | agent-integration；memory-authorization；memory-context；memory-runtime；memory-storage |
| brain-bench | bmcp-server；memory-compiler；memory-domain；memory-storage；memory-storage-sqlite；memory-store |
| brain-cli | bmcp-server |
| memory-compiler | memory-event-store；memory-storage-sqlite |
| memory-event-store-sqlite | memory-storage |
| memory-runtime | memory-authorization；memory-runtime |
| memory-store | memory-event-store-sqlite；memory-storage-sqlite |

memory-compiler -> memory-event-store 的 development edge 激活 testing feature，不属于 default/production graph。不得将 development dependency 描述为 production dependency。声明的 optional baseline 中有零条 optional edge。

## 6. DEP-UP-04：精确规则与例外

DEP-UP-04 是一条从 source layer L3 指向 target layer L4 的层级规则。其理由禁止 L3 integration、persistence-adapter 和 store-composition 组件依赖 L4 entry point。唯一例外精确为：

- from：agent-integration
- to：memory-runtime
- 理由：V3 #2180 freeze decision three 要求此目标依赖；其他所有 L3 -> L4 edge 仍然禁止。

该例外是对禁止边集合的精确单边扣除。它不授权其他 L3 -> L4 edge，不授权绕过 SQLite，也不授权额外依赖。当前 normal dependency DAG 并未声明该边。

Appendix D 将 A1 标记为 SUPERSEDED，仅表示历史规则冲突处置已与 V3 目标完成核销。该标签不会删除 JSON 例外，不表示 Cargo 中存在该边，也不授权移除例外。

## 7. 可执行 Validator 约束

scripts/ci/check_crate_layering.py 的 self_test 明确断言：

1. 允许的 pair 是 agent-integration -> memory-runtime。
2. 该 pair 不得出现在展开后的 forbidden-pair map 中。
3. 其他所有 L3 -> L4 pair 必须继续由 DEP-UP-04 禁止。
4. DEP-UP-04 必须且只能包含一个 exception。
5. 不属于规则所生成 L3 -> L4 pair 的 exception 必须被拒绝。
6. 展开后的 forbidden-pair 数量必须精确为 79。
7. RT-19 adapter prohibition 和其他方向/Port 规则必须保持不变。

因此，单独删除 JSON 例外或单独重新分配层级会与当前可执行 self-test 冲突。本文不得声称无需协调更新 JSON 与 validator 即可退役 DEP-UP-04。这两个文件明确不属于本 PR 范围。

## 8. 核销裁定

当前证据不能证明存在实际生产依赖倒置。证据证明的是：

- 当前 CI 标签：agent-integration 为 L3；memory-runtime 为 L4。
- 当前生产 DAG：agent-integration 不依赖 memory-runtime。
- 冻结架构目标：agent-integration 计划消费 memory-runtime 边界。
- CI 例外：一个精确的 L3 -> L4 目标 pair 被明确允许。
- Validator：该精确例外是硬编码 self-test 的要求。

因此，本基线的决策为：本 PR 不重新分配层级，也不退役 DEP-UP-04。例外继续作为 V3 目标的窄范围表达。当前生产图保持不变。本文不声称未来目标依赖已经实现。

## 9. 退役前置条件与允许的未来路径

只有在单独、明确授权的架构/CI 变更中，并且 Owner 选择和记录以下互斥路径之一后，才允许退役 DEP-UP-04：

**路径 A——保留 V3 目标依赖。** Owner A 与 Agent Integration、Runtime 的责任 Owner 必须批准修订后的层级模型，使目标依赖无需特殊例外即可合法存在。提案必须证明对全部 14 个 crate、38 条 normal edge、19 条 development edge、完整 forbidden-pair 展开和 cycle detection 的影响。JSON 与 check_crate_layering.py self-test 必须在专门 CI PR 中原子更新。新的 self-test 必须拒绝所有非预期 edge，并验证目标 edge 的精确位置。不得只修改层级映射。

**路径 B——撤回 V3 目标依赖。** Owner A 与 Agent Integration、Runtime 的责任 Owner 必须正式 supersede 相关 V3 决策，并定义替代 Port/API 边界。随后生产 manifest 和完整 normal DAG 必须证明 agent-integration 不依赖 memory-runtime，且没有替代路径重新形成相同倒置。只有架构决策、manifest、JSON 和 validator 全部一致后，才允许删除例外。

两条路径都必须满足以下退役门禁：

1. 存在针对精确版本签署的 Owner 决策，明确选择路径并 supersede 适用的 V3 目标或层级规则。
2. 从 workspace 重新推导完整 14-crate 图，并与 JSON baseline 核对。
3. 核销全部 38 条 normal edge、0 条 optional edge 和 19 条 development edge；不得静默将 development edge 提升为生产依赖。
4. forbidden-pair 展开和 cycle detector 通过，包括精确替换 DEP-UP-04 self-test。
5. 精确新 head 上的 6 项必选 CI 全部通过。
6. 独立架构审查确认没有新的向上依赖、adapter bypass 或 authority inversion。
7. Release 分支和 PR overlap 核验确认专门 CI 变更隔离且已获授权。

在所有前置条件通过之前，DEP-UP-04 必须保持不变；任何不确定的拓扑主张都必须 fail-closed。

## 10. 明确非目标与变更边界

本文不修改 scripts/ci/crate_layers.json、scripts/ci/check_crate_layering.py、任何 Cargo.toml、任何 Rust 源码、任何 architecture-freeze V3 决策或其他既有文档。本文不将 memory-runtime 移至 L3，不为 agent-integration 分配新的数字层级，不声称未来生产依赖已存在，也不关闭任何实现或运行时符合性门禁。

10 层物理存储权威由 STOR-EVENT-BOUNDARY-001 单独建立。本 ADR 不重新分配 Storage 或 EventStore 所有权。

## 11. 七问工程门禁

| 问题 | 决策与证据 |
|---|---|
| 问题边界 | 区分 CI 层级编号、V3 目标依赖、实际 Cargo 生产 edge 和 validator 强制的例外。 |
| 单权威源 | CI JSON 拥有当前层级编号；V3 拥有架构目标；Cargo manifest 拥有已声明依赖事实；validator 执行 JSON 契约。 |
| Fail-closed 边界 | edge 证据未知或冲突时阻断退役；不得从层级标签或 development edge 推断。 |
| 状态/口径消歧 | 目标 edge 不等于已实现 edge；Appendix D 的 SUPERSEDED 不等于删除 JSON；dev 不等于 production；层级标签不等于依赖边。 |
| 净复杂度降解 | 不进行推测性层级交换；保留一条例外，直到获批可测试的替代方案存在。 |
| 零文件重叠 | 仅新增 ADR 及其两个镜像；不编辑任何 OPEN PR 在途路径。 |
| 校验脚本契合度 | 保留当前 79-pair 规则展开和唯一例外 self-test；任何退役均属于单独协调的 CI 变更。 |

## 12. 验收与负向向量

| 向量 | 场景 | 必需结果 |
|---|---|---|
| ADR-3091-01 | 解析精确层级映射 | L0-L4 共 14 个 crate；brain-bench 仍在范围外 |
| ADR-3091-02 | 统计 normal/optional/dev/known-violation | 38 / 0 / 19 / 0 |
| ADR-3091-03 | 在 normal production edge 中搜索 agent-integration -> memory-runtime | 声明的 normal DAG 中不存在该边 |
| ADR-3091-04 | 检查 DEP-UP-04 exceptions | 仅有一条例外，from/to 精确匹配 |
| ADR-3091-05 | 尝试添加其他 L3 -> L4 edge | 仍然禁止 |
| ADR-3091-06 | 不更新 validator 就删除例外 | 拒绝；当前 self-test 要求保留例外 |
| ADR-3091-07 | 将 dev dependency 当作 production | 拒绝该分类 |
| ADR-3091-08 | 从 V3 矩阵未编号项推断新层级 | 拒绝；当前编号以 CI JSON 为准 |
| ADR-3091-09 | 仅提议修改 layer map | 在 Owner 决策、完整 DAG 核销和 validator 协调变更前拒绝 |
| ADR-3091-10 | 当前 PR diff | 仅三个新 ADR 文档；零 crates/** 和零 scripts/ci/** 修改 |
