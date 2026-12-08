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
- 源版本：2acc4cd47889cec83e2725306300a791cc57da9a
- 对应英文：[Historical Schema Retirement and Validator Governance](../../en/08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md)

**权威与范围：** `08-bmcp-protocol/` 下的协议目录治理契约，追踪 Issue #3132（关联 #1873、#3104、#3122）。本文件**不引入第二套平行生命周期状态机**，而是将历史 Schema 冻结、退场与校验器收敛规则严格投影至 `08-bmcp-protocol/version-lifecycle-state-machine.md` 定义的权威 **六态 BMCP 生命周期** 与机器登记簿 `08-bmcp-protocol/version-release-policy.yaml`。

## 1. Canonical 与 Phase 1 基线冻结规则

1. **权威槽位严格分离：** 依据 `version-lifecycle-state-machine.md`（§2、§4），`Phase 1 Baseline`（当前为 `bmcp.coc-jf10-unified-1.2.17`）与 `Canonical Current`（当前为 `NOT_DECLARED`，全局至多一个）是 `version-release-policy.yaml` 中两个独立语义槽位，严禁将 `Phase 1 Baseline` 别名化或推断为 `Canonical Current`。
2. **保留登记簿封闭枚举：** 本治理契约不得向 `version-release-policy.yaml` 添加未知顶层键，也不得将六态标签混入其封闭的 `allowed_artifact_statuses`（`CANDIDATE`、`DECIDED`、`SUPERSEDED`、`ARCHIVED`）。
3. **冻结后不可变性与摘要钉固：** 一旦制品冻结为 `Phase 1 Baseline` 或 `Canonical Current`，其规范性 JSON Schema、线协议错误码与一致性测试向量原地冻结，并在 `version-release-policy.yaml` 中钉固精确 SHA-256 摘要。任何破坏性或增量 Schema 变更必须分配新协议版本。

## 2. 投影至权威六态生命周期的历史 Schema 退场治理

为防止 `08-bmcp-protocol/` 无界膨胀且不与 `version-lifecycle-state-machine.md` 冲突，所有历史版本（含 `1.2.0`–`1.2.16`）均严格受权威六态生命周期及 Owner H + Owner A 联合裁决前置条件约束：

| 权威六态生命周期 | Schema 可变性 | 校验器与目录治理规则 | 强制迁移前置条件（依据 `version-lifecycle-state-machine.md`） |
|---|---|---|---|
| `Candidate` | 草拟 / 评审中 | 禁止承载生产新请求；必须接入 canonical 校验器框架（禁止独立分叉） | 须 Owner H + Owner A 联合签署决议方可进入 `Phase 1 Baseline` 或 `Canonical Current` |
| `Phase 1 Baseline` | 冻结（不可变） | 全量一致性 + Schema + 负向向量门禁 | 须 Owner H + Owner A 联合签署弃用公告与兼容窗口边界方可进入 `Deprecated` |
| `Canonical Current` | 冻结（不可变） | 全量一致性 + Schema + 负向向量门禁 | 须 Owner H + Owner A 联合签署弃用公告（或紧急替代：须同时具备 Admission Close Fence + 栅栏持续生效期零在途证明 + 兼容窗口关闭证明〔从未开启须书面裁决“未开启且已关闭”，曾开启须关闭决议与生效时间〕 + 完整 `supersession_records`） |
| `Deprecated` | 冻结（只读；零新特性） | 仅回归兼容性校验；禁止新增独立校验器；缺少已批 `legacy_compat_grant` 时新请求一律 Fail-closed | 须激活并保持 Admission Close Fence + 关闭兼容窗口 + 证明零在途请求 + 写入完整 Owner H + A `supersession_records`（受保护 family 另须 `equivalence_evidence_refs`）方可进入 `Superseded` |
| `Superseded` | 冻结（只读；禁止运行时准入） | 运行时入口 Fail-closed 拒绝；移出活跃校验器扩展面；仅保留替代指向与历史审计只读映射 | 历史审计只读映射与离线归档完整性校验就绪后方可进入 `Archived` |
| `Archived` | 冻结只读终态归档 | 仅离线审计/溯源完整性校验；零运行时分发；严禁重新激活或回退 | 终态（无出边迁移） |

**严禁对 `1.2.0`–`1.2.16` 自动推断退场：** 依据 `version-lifecycle-state-machine.md` §4，严禁仅凭 SemVer 大小、文件时间或目录排序将 `1.2.0`–`1.2.16` 自动判为 `Deprecated`、`Superseded` 或 `Archived`。将历史制品迁入 `Deprecated` 须由 Owner H 与 Owner A 联合签署弃用公告并明确兼容窗口条件（不要求也不自动创建 supersession 记录）；迁入 `Superseded` 则必须具备 Owner H 与 Owner A 正式联合裁决、持续生效的 Admission Close Fence、零在途证明、兼容窗口关闭证明，以及写入 `version-release-policy.yaml` 的有效 `supersession_records`。

## 3. 校验器收敛标准

1. **单一 Canonical 校验器入口：** `08-bmcp-protocol` 必须收敛为单一受维护的 canonical 校验器入口，按声明的协议版本分发，严禁按版本复制平行校验器脚本。
2. **禁止为历史版本新增独立校验器：** 禁止为任何 `Deprecated`、`Superseded` 或 `Archived` 历史版本新增独立校验器脚本。
3. **防膨胀准入门禁：** 任何引入新协议版本的 PR 必须在 `version-release-policy.yaml` 中登记制品元数据，涉及替代前驱时按 `supersession_records` 登记 Owner H + A 裁决引用，且零孤立校验器脚本。
4. **Fail-Closed 版本分发：** 未知、`Superseded` 或 `Archived` 协议版本必须在入口 Fail-closed 拒绝（`PROTOCOL_VERSION_UNSUPPORTED` 或 `PROTOCOL_VERSION_RETIRED`），严禁静默降级回退至旧历史 Schema。

## 4. 可证伪治理验收向量

| 向量 ID | 场景 | 预期治理 / 运行时结果 |
|---|---|---|
| `BMCP-GOV-01` | 试图原地修改已冻结的 `Phase 1 Baseline`、`Deprecated`、`Superseded` 或 `Archived` Schema 文件 | 冻结策略拒绝；如需变更必须分配新版本。 |
| `BMCP-GOV-02` | 未经 Owner H + A 联合裁决与有效 `supersession_records` 即试图将 `1.2.0`–`1.2.16` 标为 `Superseded` | 依据 `version-lifecycle-state-machine.md` §4 Fail-closed 拒绝；严禁按 SemVer 自动推断。 |
| `BMCP-GOV-03` | 入站请求声明处于 `Superseded` 或 `Archived` 状态的历史 Schema 版本 | Fail-closed 拒绝并返回 `PROTOCOL_VERSION_RETIRED`；零静默降级。 |
| `BMCP-GOV-04` | PR 为 `Deprecated`/`Superseded`/`Archived` 历史版本新增重复独立校验器脚本 | 依据 §3.2 校验器收敛标准拒绝；必须经由 canonical 版本分发校验器处理。 |
