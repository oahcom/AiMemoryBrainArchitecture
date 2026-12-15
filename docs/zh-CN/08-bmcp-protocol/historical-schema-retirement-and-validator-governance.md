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
      last_verified_date: "2026-12-15"
      last_verification_note: "历史 Schema 退场与校验器收敛治理契约中文镜像（#3132, #3366, #3323）；canonical validator 路径已收敛为规划目标（待 PR #3982 合入）；已锁定 Root blob 67d7662f9acc99a3353209d7eb27c4058cb5f4bd。"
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
- 源版本: 67d7662f9acc99a3353209d7eb27c4058cb5f4bd
- 英文镜像：[Historical Schema Retirement and Validator Convergence Governance](../../en/08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md)

**权威与范围：** 本契约位于 `08-bmcp-protocol/`，追踪 Issue #3132（关联 #1873、#3104、#3122）。本文件**不引入任何并行生命周期状态机**，所有历史 Schema 冻结、退场与校验器收敛规则严格映射至 `08-bmcp-protocol/version-lifecycle-state-machine.md` 定义的权威 **6 状态 BMCP 生命周期**及机检注册表 `08-bmcp-protocol/version-release-policy.yaml`。

## 1. 权威槽位冻结与注册表边界

1. **槽位严格分离：** 依据 `version-lifecycle-state-machine.md`（§2、§4），`Phase 1 Baseline`（当前 `bmcp.coc-jf10-unified-1.2.17`）与 `Canonical Current`（当前 `NOT_DECLARED`，全局至多 1 个）在 `version-release-policy.yaml` 中为独立槽位；实现 MUST NOT 将 `Phase 1 Baseline` 别名为或推断为 `Canonical Current`。
2. **封闭注册表枚举：** 治理契约 MUST NOT 向 `version-release-policy.yaml` 注入未知 YAML 键，或向封闭枚举 `allowed_artifact_statuses`（`CANDIDATE`、`DECIDED`、`SUPERSEDED`、`ARCHIVED`）混入生命周期状态名。
3. **冻结后不可变：** 产物冻结于 `Phase 1 Baseline` 或 `Canonical Current` 后，规范 JSON Schema、线协议错误码与一致性测试向量原地不可变，且在 `version-release-policy.yaml` 固定 SHA-256 摘要；任何破坏性或增量变更 MUST 分配新协议版本。

## 2. 历史 Schema 退场（严格映射至 6 状态生命周期）

所有历史版本（含 `1.2.0`–`1.2.16`）仅受下表权威 6 状态生命周期约束，MUST NOT 依据 SemVer 顺序、文件时间戳或目录列表自动归类为 `Deprecated`、`Superseded` 或 `Archived`（按 `version-lifecycle-state-machine.md` §4 fail-closed）：

| 权威生命周期状态 | Schema 可变性 | 校验器与入口治理规则 | 强制迁移前提（Owner H + Owner A） |
|---|---|---|---|
| `Candidate` | 草案 / 审查中 | 禁止生产入口；仅允许使用规范校验器（禁止独立分叉） | 仅允许联合签署进入 `Phase 1 Baseline` 或 `Canonical Current`（依据 `version-lifecycle-state-machine.md` §3 权威 6×6 迁移矩阵，直接 `Candidate -> Deprecated`、`Candidate -> Superseded` 与 `Candidate -> Archived` 迁移均为禁止） |
| `Phase 1 Baseline` | 冻结（不可变） | 全量一致性、Schema 与负向向量门禁 | 联合弃用公告 + 兼容窗口边界以进入 `Deprecated` |
| `Canonical Current` | 冻结（不可变） | 全量一致性、Schema 与负向向量门禁 | 联合弃用公告（或紧急替代：Admission Close Fence + 零在途证明 + 兼容窗口关闭证明〔从未开启须书面裁决“未开启且已关闭”，曾开启须关闭决议与生效时间〕 + 完整 `supersession_records`） |
| `Deprecated` | 冻结（只读） | 仅由规范校验器做回归兼容；当前尚无获批的 `legacy_compat_grant` schema 与独立校验器，因此当前所有 `Deprecated` 新请求 MUST 一律 fail-closed 拒绝；未来仅在 `version-lifecycle-state-machine.md` §5.1 定义的独立 grant schema、独立校验器与 runtime enforcement 三者均获正式批准并启用，且授权通过 §5.1 全部校验后，方可在兼容窗口内按授权放行 | 激活 Admission Close Fence + 关闭兼容窗口 + 零在途证明 + 完整 `supersession_records`（受保护族含 `equivalence_evidence_refs`）以进入 `Superseded` |
| `Superseded` | 冻结（只读） | 运行时入口 fail-closed 拒绝（`PROTOCOL_VERSION_RETIRED`）；保留替代指针与审计映射 | 审计只读映射与离线归档完整性就绪后进入 `Archived` |
| `Archived` | 冻结终态 | 仅离线溯源完整性检查；零运行时分发；不可逆 | 终态（无出边迁移） |

**严禁自动推断与 `1.2.0`–`1.2.16` 历史治理边界（Issue #3366）：** 依据 `version-lifecycle-state-machine.md`（§3–§4，第 67、85、93 行）权威 6×6 迁移矩阵与全局不变量，直接 `Candidate -> Archived` 迁移为**禁止**，且历史版本 `1.2.0`–`1.2.16` MUST NOT 被自动归类为 `Deprecated`、`Superseded` 或 `Archived`。其废止范围、逐制品处置与生效时间须由 Owner H 与 Owner A 正式联合裁决并登记于 `version-release-policy.yaml`，严禁伪造 `supersession_records` 或突破封闭四值 `allowed_artifact_statuses` 枚举（`CANDIDATE`、`DECIDED`、`SUPERSEDED`、`ARCHIVED`）。Issue `#3366` 提出的未来在 `version-release-policy.yaml` 中引入 `archival_records` 或制品级 `sha256` 钉死的方案目前处于未激活状态，须待 `#3184` 合入后的协同 PR 在 Owner H + Owner A 联合签署下同步修订 `version-lifecycle-state-machine.md` 并升级 `08-bmcp-protocol/scripts/check_version_release_policy.py` 后方可生效；在此之前，`version-release-policy.yaml` 保持既有已通过校验的 schema，且仅适用 `version-lifecycle-state-machine.md` §3 允许的 8 条合法迁移。已生效基线迁入 `Deprecated` 或 `Superseded` 仍须具备 Owner H 与 Owner A 正式联合裁决、持续生效的 Admission Close Fence、零在途证明、兼容窗口关闭证明及有效 `supersession_records`。

## 3. 校验器收敛与 Fail-Closed 入口

1. **单一规范校验器（零历史分叉；规划目标入口）：** `08-bmcp-protocol` MUST 收敛至单一按声明协议版本分发的规范校验器入口。该入口**仅为规划目标**：目标路径 `08-bmcp-protocol/validators/canonical_validator.py` 由 Issue `#3323` 跟踪，且须待前提实现 PR `#3982` 合入后方可落地。因此本文对该路径在当前分支上的存在性**不作任何声明**，亦刻意以纯代码片段（而非链接目标）呈现，且在实现 PR 合入前 MUST NOT 将其视为已可用制品或门禁输入；禁止为任何 `Deprecated`、`Superseded` 或 `Archived` 版本新增独立校验器脚本。
2. **防膨胀准入、`1.2.17 -> 1.3.0` 晋升门禁与 Fail-Closed 分发：** 新增协议版本的 PR MUST 在 `version-release-policy.yaml` 注册元数据（并在 `#3184` 合入后校验器/注册表 schema 升级激活后补齐实测 `sha256`）、严格按 `version-lifecycle-state-machine.md` §3–§4 通过有效 `supersession_records` 记录被替代前驱、强制满足 `JSON Schema Draft 2020-12` + `unevaluatedProperties: false` 并显式区分 `#3184` 的三条版本轴（`schema_artifact_revision` / `schema_version` / `protocol_version`），且引入零孤立校验器脚本。未知、`Superseded` 或 `Archived` 版本 MUST 在入口 fail-closed 拒绝（`PROTOCOL_VERSION_UNSUPPORTED` 或 `PROTOCOL_VERSION_RETIRED`），严禁静默降级。

## 4. 可证伪治理验收向量

| 向量 ID | 场景 | 预期结果 | 状态 |
|---|---|---|---|
| `BMCP-GOV-01` | 尝试修改冻结的 `Phase 1 Baseline`/`Deprecated`/`Superseded`/`Archived` Schema（§1.3） | 冻结策略 fail-closed 拒绝；须分配新版本 | `NOT RUN` |
| `BMCP-GOV-02` | 未经 Owner H + A 联合裁决与 `supersession_records` 将 `1.2.0`–`1.2.16` 标为 `Superseded`（§2） | fail-closed 拒绝；零 SemVer 自动推断 | `NOT RUN` |
| `BMCP-GOV-03` | 入口请求声明 `Superseded` 或 `Archived` 历史版本（§3.2） | fail-closed 返回 `PROTOCOL_VERSION_RETIRED`；零静默降级 | `NOT RUN` |
| `BMCP-GOV-04` | PR 为 `Deprecated`/`Superseded`/`Archived` 版本新增独立校验器（§3.1） | 拒绝；必须经由规范按版本分发校验器路由 | `NOT RUN` |
