---
document_metadata:
  domain: architecture
  role: normative-standard
  steward: "Owner A (System Architecture / Release Governance)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-524/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "中文镜像与根规范正本 blob SHA e85d164ad263a1b5fba92ef92458ec199723c684 1:1 语义同步，对应 Issue #3728 (AID-2027-524)。"
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md"
    en: "docs/en/00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md"
    zh-CN: null
---

# 治理注册表只追加锚点刷新、对象级对账与 6 态认识论迁移契约

- Source: [Normative source specification](../../../00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md)
- 源版本：e85d164ad263a1b5fba92ef92458ec199723c684
- **工作项：** `AID-2027-524`（关联 `#3728`，Wave `PG7-05`）
- **主责 Owner：** Owner A（系统架构 / 发布治理）；会签 Owners B–I
- **关联不变量：** `I-05`、`I-14`、`I-15`、`I-22`、`I-23`、`I-24`（严格限定于 `I-01`–`I-24`；零 `I-01`–`I-24` 之外的不变量）
- **委托边界：** `PG3 #3396`（治理元数据总纲与基础注册表目录结构）；`PG5 #3480`（验证生命周期与校准审批门禁）

## 1. 背景与基线实证缺陷

1. `00-governance/reports/f06-object-reconciliation.md`（对账报告章节）记录了 Issue `#266` 的真实 `body_sha256` 漂移（`d9841460... -> aaa599cc...`）且缺少只追加锚点刷新账本、存在 7 组共 25 行 `msg_sha256` 哈希碰撞，以及撤回“14 个未分配 PR”陈旧断言改为 12 个 `PROPOSED` PR（`#48`、`#271-#281`）。
2. `00-governance/bilingual-governance-migration-register.md`（迁移债务章节）对迁移债务与豁免边界界定模糊。
3. `00-governance/registry-migration/policy.md`（认识论迁移规则章节）缺少针对 6 态认识论迁移模型的防静默降级与防注释反推字段禁令。

## 2. 只追加锚点刷新账本（`anchor_refresh_entry`）

1. 历史锚点摘要严禁 (MUST NOT) 原地覆写；任何 Issue 或文档锚点变化（如 `#266` `body_sha256` 漂移）必须 (MUST) 作为只追加 `anchor_refresh_entry` 写入。
2. 每条 `anchor_refresh_entry` 必须 (MUST) 保留 `prior_body_sha256`、`new_body_sha256` 以及全部 4 个 RFC 3339 UTC 时间戳（`observed_at_utc`、`effective_at_utc`、`recorded_at_utc`、`adjudicated_at_utc`，守 `I-15`）。
3. 每条记录必须 (MUST) 声明封闭分类隔离枚举 `UNCHANGED | REFERRED_OUT`，且严禁 (MUST NOT) 在刷新锚点时偷渡分类变更（`ERR-PG705-A01..A04`）。

## 3. Git 对象级对账与不可变撤回（`ObjectReconciliationRecord`）

1. `ObjectReconciliationRecord` 的唯一主键必须 (MUST) 为 40 位十六进制 Git commit/object `sha`；严禁 (MUST NOT) 使用 `msg_sha256` 执行记录连接或归并。
2. 状态迁移必须 (MUST) 遵循 `UNASSIGNED -> PROPOSED -> REGISTERED`，且晋升至 `REGISTERED` 必须 (MUST) 具备 Owner A 签批并满足 `Accountable_Owner != NOT_ASSIGNED`。
3. 历史断言严禁 (MUST NOT) 原地删除；撤回必须 (MUST) 追加包含 `retracts_record_id`、`retraction_reason_code`、`evidence_ref` 与 `retracted_at_utc` 的不可变 `retraction_record`。
4. 每条对账记录必须 (MUST) 强制执行 `MIGRATION_DEBT_NOT_EXEMPTION`（`ERR-PG705-B01..B04`）；迁移债务可以 (MAY) 被跟踪用于排期整改，但严禁 (MUST NOT) 被视为规则豁免。

## 4. 6 态认识论迁移封闭契约（`epistemic_migration_contract`）

1. 迁移批次必须 (MUST) 保持封闭 6 态认识论集合（`KNOWN`、`KNOWN_EMPTY`、`UNKNOWN`、`UNDECIDED`、`UNCONFIRMED`、`NOT_APPLICABLE`），且严禁 (MUST NOT) 执行以下 6 类静默失真（`ERR-PG705-E01..E07`）：
2. `UNKNOWN` 严禁 (MUST NOT) 静默转换为 `NOT_APPLICABLE`，且 `UNCONFIRMED` 严禁 (MUST NOT) 静默降级为 `UNKNOWN`。
3. `ARCH/R3` 联合记录严禁 (MUST NOT) 未经显式裁决私自拆分，且 `executed_prompt_sha256` 严禁 (MUST NOT) 伪装为其他构件摘要别名。
4. 显式 `Accountable_Owner` 严禁 (MUST NOT) 被 `attribution` 推断回退替代，且结构化治理字段严禁 (MUST NOT) 从 YAML 尾随 `#` 注释反推重构。

## 5. Fail-Closed 错误码表

| 错误码 | 触发条件 | 强制处置 |
| --- | --- | --- |
| `ERR-PG705-A01..A04` | 原地覆写锚点 / 缺失 4 轴 UTC 时间戳 / 非法分类越权变更 / 链头断裂 | 拒绝写入锚点账本 |
| `ERR-PG705-B01..B04` | 非 40-hex `sha` 主键或 `msg_sha256` 连接 / `NOT_ASSIGNED` 晋升 `REGISTERED` / 无 `retraction_record` 删除 / 债务当豁免 | 阻断对账入库 |
| `ERR-PG705-E01..E07` | 违反封闭 6 态集合或命中任一 6 类静默篡改禁令 | Fail-Closed 拒绝迁移批次 |

## 6. 可证伪验收门禁（`GATE-PG7-05-01..06`）

1. `GATE-PG7-05-01`：只追加锚点刷新与 4 轴 RFC 3339 UTC 时间戳完整性校验（复现 `#266` 漂移）。
2. `GATE-PG7-05-02`：40-hex Git `sha` 主键唯一性与 `msg_sha256` 连接禁令测试（覆盖 7 组 25 行碰撞基线）。
3. `GATE-PG7-05-03`：`PROPOSED -> REGISTERED` Owner A 签批与非 `NOT_ASSIGNED` 强制阻断校验。
4. `GATE-PG7-05-04`：不可变 `retraction_record` 审计链路与 `MIGRATION_DEBT_NOT_EXEMPTION` 断言校验。
5. `GATE-PG7-05-05`：全部 6 类静默篡改禁令负向向量覆盖（必须 (MUST) 返回 `ERR-PG705-E01..E07`）。
6. `GATE-PG7-05-06`：双语镜像 1:1:1 一致性校验（`I-23`/`I-24`）。
