---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
  role: index
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "761163b89d75df5b6d33469f940b269ca4b2bb9761009c75e504fef0ca3f54c9"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-27"
      last_verification_note: "为原本无 front-matter 的镜像补 GOV-DOC-002 分类：仅记录 domain、role、状态与规范源路径（依据正文自述：Publication status: candidate architecture and historical review evidence）；不主张规范权威，也不证明与源语义对等。补元数据前正文 blob：5e669ea1346f0bc6286ebc383e07a699fe3d108e。"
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "06-memory-context/README.md"
    en: "docs/en/06-memory-context/README.md"
    zh-CN: null
---
# Session G — Memory Context 包

**发布状态：**候选架构与历史评审证据；不是已冻结的跨 Owner 契约。

本包包含 G 提出的 Memory Context 架构、由 G 负责的语义决策以及委派评审记录。它作为有界设计基线发布，供后续集成继续使用；它不构成生产实现证据，也不构成全局 Applied/Forget 验收。

## 权限与证据边界

- G 负责期望的 Context 成员关系、排序、资格、预算、不可变 Context 版本、协调以及交付意图。
- D 负责 Canonical Memory 和 ForgetFence；F 负责检索/归档；I 负责身份、权限和全局治理；C 负责最终请求边界和提供方结果；H 负责传输/Adapter 证据；Storage 负责持久化序列化与恢复。
- 本包中的任何 G 文档都不会覆盖其他 Owner 的权限，也不能替代该 Owner 对精确版本所作的验收。
- 基于角色/委派的 G 评审与验收记录，是按照用户指示集中准备的。它们不是独立的人类 Owner 签署，不得被表述为此类签署。
- 部分评审工件固定了历史分支 HEAD 和 Blob SHA。在将某项决策用于当前集成之前，必须刷新对应的精确源分支，并重新评审精确的当前工件。
- Phase 3.8.22 契约仅是规范性设计草案：实现 NOT VERIFIED；崩溃/重启/恢复测试 NOT RUN；C/G/H Applied 冻结 NO；生产出站流量 NOT AUTHORIZED。
- 早先在 main 分支上的三方评审仍作为历史 FAIL 快照保留。后续评审单独存储，不会抹除该历史。

## 当前包的处置状态

**候选状态：可继续进行跨 Owner 集成 — 尚未冻结。** 通用 Scope、跨模块线协议细节、全局 Forget 完成状态、生产 Applied 证据、持久化重放、Storage 线性化以及精确的当前 Owner 验收仍处于开放状态。

## 实现映射

以下内容按 `origin/main` 的 `16682c4f0acdd10f45f1b4fb4ca3ae1719597e35` 实测。各行记录职责写在何处、代码入口在树中何处；它们不构成符合性结论、Owner 验收结论，也不构成任何运行时结果。

| Context 职责 | 文档位置 | 代码入口 | 状态 |
|---|---|---|---|
| 身份、层级、条目、墓碑与快照校验 | `06-memory-context/context-architecture.md:80` | `crates/memory-context/src/lib.rs:15`、`:63`、`:118`、`:141`、`:664` | PRESENT（仅源码） |
| 预算向量与独立用量维度 | `06-memory-context/context-budget-and-sufficiency.md:12` | `crates/memory-context/src/budget.rs:21`、`:39` | PRESENT（仅源码） |
| 预算内选择、覆盖度与丢弃原因 | `06-memory-context/context-budget-and-sufficiency.md:42` | `crates/memory-context/src/lib.rs:1332`、`:1220`、`:1237` | PRESENT（仅源码） |
| Context 构建与遗漏报告 | `06-memory-context/context-architecture.md:70` | `crates/memory-context/src/lib.rs:1582`、`:1779`、`:1543` | PRESENT（仅源码） |
| 充分性评估与四种结果报告 | `06-memory-context/context-budget-and-sufficiency.md:26` | `crates/memory-context/src/lib.rs:564`；`crates/memory-context/src/sufficiency_report.rs` | PRESENT（仅源码） |
| ChangeSet 编辑、版本与提交规划 | `06-memory-context/context-edit-operations.md:14` | `crates/memory-context/src/lib.rs:337`、`:856`、`:1941` | PRESENT（仅源码） |
| 交付意图、尝试账本与交付生命周期 | `06-memory-context/context-manager.md` | `crates/memory-context/src/lib.rs:1789`；`src/delivery_ledger.rs:154`；`src/delivery_lifecycle.rs:116` | PRESENT（仅源码） |
| Forget currentness 消费 | `06-memory-context/context-reconciliation.md` | `crates/memory-context/src/orthogonal/forget_currentness.rs:13`、`:30`、`:47` | PRESENT（仅源码） |
| 文档到代码的覆盖记录 | `06-memory-context/context-implementation-coverage.md:1` | 不适用 | DOCUMENTED（`decision_status: Draft`） |

实测汇总已存在于入口架构文档：`06-memory-context/context-architecture.md:234`、`:270`、`:304`、`:329`；镜像位置为 `docs/en/06-memory-context/context-architecture.md:229`、`:265`、`:299`、`:324` 与 `docs/zh-CN/06-memory-context/context-architecture.md:226`、`:262`、`:296`、`:321`。本页只指向这些表，不复制其内容。

## 偏差登记

`06-memory-context/context-architecture.md:270` 记录了上表所映射参考行为的实测分类 3 NONE / 6 PARTIAL / 0 DIVERGENT（合计见 `:281`）。六个 PARTIAL 类别在 `:283` 列出：

| 编号 | 偏差类别 | 状态 | 依据 |
|---|---|---|---|
| MG-DEV-01 | 环境身份不可用时 fail-closed 的强制 | PARTIAL | `06-memory-context/context-architecture.md:283` |
| MG-DEV-02 | 记忆内容不得成为指令或工具授权的隔离 | PARTIAL | `06-memory-context/context-architecture.md:283` |
| MG-DEV-03 | 持久化的 T2 交付尝试状态 | PARTIAL | `06-memory-context/context-architecture.md:283` |
| MG-DEV-04 | Rust T3 Adapter 应用与 T4 可恢复 saga | PARTIAL | `06-memory-context/context-architecture.md:283` |
| MG-DEV-05 | 持久化 T1 提交与恢复协调 | PARTIAL | `06-memory-context/context-architecture.md:283` |
| MG-DEV-06 | 类型化准入、生产者登记与发布顺序 | PARTIAL | `06-memory-context/context-architecture.md:283` |

PARTIAL 表示符号存在、但同一张表中列出的证据边界仍未建立；它不是通过。

## 未实现事项

`06-memory-context/context-architecture.md:310` 的实测汇总为 `77-row map = 25 NOT IMPLEMENTED / 43 PARTIAL / 9 IMPLEMENTED`。在本页层面仍未关闭的事项：

| 编号 | 事项 | 状态 | 关闭条件 |
|---|---|---|---|
| MG-OPEN-01 | Requirement Graph、候选优化器、Compact、fidelity validator 与 overflow planner | NOT IMPLEMENTED（`context-architecture.md:310`） | 具名实现及其测试 |
| MG-OPEN-02 | 权威协调与状态恢复 | NOT IMPLEMENTED（`context-architecture.md:304` 表） | 已记录的协调触发证据 |
| MG-OPEN-03 | 类型化游标、生产者准入与依赖登记 | NOT IMPLEMENTED（`context-architecture.md:304` 表） | 已记录的准入闸门证据 |
| MG-OPEN-04 | 持久化审计与机器可读 Applied 记录 | NOT IMPLEMENTED（`context-architecture.md:304` 表） | 可恢复证据的持久化记录 |
| MG-OPEN-05 | 本包的精确当前 Owner 验收 | NOT RECORDED（`06-memory-context/README.md:45`、`:59`） | 指明所覆盖工件版本的 Owner 验收 |

## 责任与所有权

以下内容复述 `06-memory-context/context-architecture.md:329`（Owner Ruling 2026-12-01）；所有权不代表符合性已完成。

| 领域 | 责任 Owner | 依据 |
|---|---|---|
| Context 实现与 Context 专属参考行为 | CRATES/Context | `crates/memory-context/` |
| 运行时交付、Adapter 应用与 Applied 证据 | CRATES/Runtime | `crates/agent-integration/` |
| 存储与持久化实现 | CRATES/Storage | `crates/memory-store/` |
| 架构层跨 Owner 决策与闸门 | Architecture Owner | Owner Ruling 2026-12-01 |
| 参考模型所有权与实现边界问责 | CRATES/Context | `06-memory-context/reference-model/` |
| 入口文档治理与双语文档闸门 | ARCH_DOC; META_GOV | `scripts/check_bilingual_docs.py` |

本页只登记存在性与所有权，不宣称符合性、不宣称 Owner 验收、不宣称任何运行时测试结果。

## BMCP 协议版本生命周期兼容义务

Context 消费者必须保留 BMCP 协议版本身份，并遵循[生命周期状态机](../../../08-bmcp-protocol/version-lifecycle-state-machine.md)及[机器登记簿](../../../08-bmcp-protocol/version-release-policy.yaml)。历史审计与恢复必须保留原始协议版本绑定；不得将 BMCP 生命周期与 ContextVersion 混为一谈。运行时仅消费有效 Phase 1 Baseline 或已声明的 Canonical Current。当前针对 `Deprecated` 版本的所有新请求 MUST 严格 Fail-closed（拒绝）：目前尚无获批的 `legacy_compat_grant` schema、独立 validator 或运行时执行路径。只有在 grant schema、验证规则及运行时执行路径均获正式批准并启用后，方可在受控兼容窗口内按授权放行 `Deprecated` 新请求。本义务不修改 ContextVersion 或 ForgetFence。这是文档义务，不代表实现已经完成。
