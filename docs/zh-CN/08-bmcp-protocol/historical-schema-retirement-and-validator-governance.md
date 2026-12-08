---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3132"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "历史 Schema 退场与校验器收敛治理契约中文镜像（#3132）。"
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
    source: "08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md"
    en: "docs/en/08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md"
    zh-CN: null
---
# 历史 Schema 退场与校验器收敛治理契约

- 源规范：[规范性原文](../../../08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md)
- 源版本：a93013d35a4e1c31f08cf6509d588e931f0822ef
- 对应英文：[Historical Schema Retirement and Validator Governance](../../en/08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md)

**权威与范围：** `08-bmcp-protocol/` 下的协议生命周期治理契约，追踪 Issue #3132（关联 #1873、#3104、#3122）。与 #3122 的 6x6 版本生命周期对齐互补，确立 canonical 版本冻结规则、非 canonical 历史 Schema 只读归档/退场周期及校验器收敛标准，防止 `08-bmcp-protocol/` 目录继续无界膨胀。

## 1. Canonical 版本冻结规则

1. **单一活跃 Canonical 基线：** 在任意发布基线上，由 `08-bmcp-protocol/version-release-policy.yaml` 唯一指定当前活跃的 canonical 协议版本。
2. **冻结后不可变性：** 协议版本一旦进入 `Active-Canonical`，其规范性 JSON Schema、线协议错误码与一致性测试向量即原地冻结。任何破坏性或增量 Schema 变更必须分配新协议版本，严禁原地篡改已冻结 Schema 文件。
3. **强制摘要钉固：** 每个 canonical Schema 制品必须在发布策略清单中登记其精确内容 SHA-256 摘要及归属校验器入口。

## 2. 非 Canonical 历史 Schema 生命周期与退场策略

为防止 `08-bmcp-protocol/` 因历史小版本（如 `1.2.0` 至 `1.2.16`）堆积而无界膨胀，所有非 canonical 版本必须按四个确定性阶段推进：

| 阶段 | 可变性 | CI 校验范围 | 保留 / 退场规则 |
|---|---|---|---|
| `Active-Canonical` | 冻结（不可变） | 全量一致性 + Schema + 负向向量门禁 | 新适配器与新测试开发的唯一目标版本。 |
| `Deprecated-ReadOnly` | 冻结（只读；零新特性） | 仅回归兼容性校验 | 后继 canonical 版本晋升时进入；最多保留 2 个小版本发布周期。 |
| `Archived-Frozen` | 冻结（只读归档快照） | 仅校验和完整性检查（不参与活跃校验器扩展） | 弃用窗口到期后移出活跃开发面；严禁为其新增校验器分支。 |
| `Retired` | 从活跃运行时分发移除（策略注册表留墓碑） | 入口直接返回 `PROTOCOL_VERSION_RETIRED` | 当无活跃兼容义务且发布策略登记退场 commit SHA 后执行。 |

## 3. 校验器收敛标准

1. **单一 Canonical 校验器入口：** `08-bmcp-protocol` 必须收敛为单一受维护的 canonical 校验器入口，按声明的协议版本表分发，严禁按版本复制平行校验器脚本。
2. **禁止为历史版本新增独立校验器：** 禁止为任何 `Deprecated-ReadOnly` 或 `Archived-Frozen` 历史版本新增独立校验器脚本。
3. **防膨胀准入门禁：** 任何引入新协议版本的 PR 必须同步在 `version-release-policy.yaml` 中声明被替代版本的弃用或退场目标，并核实零孤立校验器文件。
4. **Fail-Closed 版本分发：** 未知、已退场或未钉固的协议版本必须在入口 Fail-closed 拒绝（`PROTOCOL_VERSION_UNSUPPORTED` 或 `PROTOCOL_VERSION_RETIRED`），严禁静默降级回退至旧历史 Schema。

## 4. 可证伪治理验收向量

| 向量 ID | 场景 | 预期治理 / 运行时结果 |
|---|---|---|
| `BMCP-GOV-01` | 试图原地修改已冻结的 `Deprecated-ReadOnly` 或 `Archived-Frozen` Schema 文件 | 冻结策略拒绝；如需变更必须分配新版本。 |
| `BMCP-GOV-02` | 入站请求声明已处于 `Retired` 状态的历史 Schema 版本 | Fail-closed 拒绝并返回 `PROTOCOL_VERSION_RETIRED`；零静默降级。 |
| `BMCP-GOV-03` | PR 为既有历史版本新增重复的独立校验器脚本 | 依据 §3.2 校验器收敛标准拒绝；必须经由 canonical 版本分发校验器处理。 |
