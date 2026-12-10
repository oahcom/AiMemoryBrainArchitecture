---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: security-governance
  role: normative-standard
  bilingual_counterpart:
    source: "00-governance/approval-expiry-and-exclusion-honesty-governance-contract.md"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Initial normative contract authored for release/2026-12-10; awaiting owner ratification."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Governance: approval expiry, DM-14 exclusion honesty, and machine-vs-owner ratification separation"
    canonical_scope_id: "security-governance/approval-expiry-exclusion-honesty"
    canonical_scope_keywords:
      - approval-expiry
      - exclusion-honesty
      - ratification-separation
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
---

# 审批过期、排除诚实性与人类批准分离治理契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [00-governance/approval-expiry-and-exclusion-honesty-governance-contract.md](../../../00-governance/approval-expiry-and-exclusion-honesty-governance-contract.md)
- Source revision: 94a2fa95e8dd985c4282ad3e89c7b138a761abde

- 契约编号：GOV-APR-001（对应 Issue `#3423` / `PG4-01`）
- 状态：**规范性——零碰撞第一阶段契约**（`canonical_status: Non-Canonical`，待第二阶段负责人批准）
- 责任人：A — Principal Integration / Architecture Governance
- 上游合入（第二阶段延后）：`00-governance/architecture-document-management-policy.md`（审批生命周期、DM-14 排除与人类批准章节）

## 1. DM-14 排除诚实性治理

`00-governance/document-scope-registry.yaml` 中 `excluded` 下的每一条记录 MUST 使用封闭五值 `exclusion_category` 枚举声明有界、可审计的排除理由：

1. `EXTERNAL_VENDOR_ARTIFACT`：非本架构编写的第三方供应商载荷。
2. `GENERATED_READONLY_MIRROR`：从规范源确定性重新生成的只读构建投影。
3. `HISTORICAL_IMMUTABLE_ARCHIVE`：已封存、禁止事后改写的历史不可变归档。
4. `THIRD_PARTY_STANDARD_EXCERPT`：来自外部标准组织的逐字摘录。
5. `REGULATORY_LEGAL_VERBATIM`：字节不可更改的法规或法律逐字文本。

每条排除记录 MUST 携带全部九个必填字段：`exclusion_id`（`EXC-YYYY-NNNN`）、`target_path`（精确路径或单目录前缀；通配符 `**` 被 FORBIDDEN 禁止）、`exclusion_category`、`rationale_en`、`rationale_zh`、`expiry_date`（自 `granted_at` 起 `<= 90` 天，唯 `HISTORICAL_IMMUTABLE_ARCHIVE` 与 `REGULATORY_LEGAL_VERBATIM` 除外，二者 MUST 声明年度 `review_milestone`）、`compensating_control`、`approving_owner`（具名人类治理负责人）及 `granted_at`（RFC 3339 UTC）。偷懒或回避式理由（`not done yet`、`wip`、`todo`、`tbd`、`temporary`、`暂未完成`）一律严格 FORBIDDEN。

排除覆盖率 MUST 遵守基于受治理文档的单调棘轮：`R_current = active_exclusions / total_governed_docs <= R_ceiling = min(R_baseline, 5.0%)`。任何导致 `active_exclusions / total_governed_docs` 超过 `R_ceiling` 的 PR MUST fail-closed 失败。

## 2. 待重审严重度矩阵与发布列车阻断

受治理文档在先前批准后发生修改时，MUST 将 `reapproval_severity` 连同 `stale_age_days` 精确归类至三个等级之一：

| `reapproval_severity` | 规范性范围变更 | `stale_age_days` 阈值 | 发布列车 / 晋升效应 |
| --- | --- | --- | --- |
| `COSMETIC_NON_NORMATIVE` | 仅拼写、标点、排版修正 | `<= 30` 天告警 | 非阻断 |
| `CLARIFICATION` | 非破坏性示例或解释性文字 | `> 14` 天告警 | 升级至 Steward |
| `NORMATIVE_BREAKING`（`Canonical`） | 任何触及 RFC 2119 关键词、表格、门禁或 `canonical_status` 的修改 | `> 14` 天或跨越冻结线 | `RELEASE_TRAIN_BLOCKING` |
| `NORMATIVE_BREAKING`（`Candidate`） | 任何触及 RFC 2119 关键词、表格、门禁或 `canonical_status` 的修改 | `> 30` 天 | `PROMOTION_BLOCKED` |

任何触及 RFC 2119 规范性关键词、契约表格、门禁定义或 `canonical_status` 的修改 MUST 自动将 `reapproval_severity` 提升为 `NORMATIVE_BREAKING`。对于 `Canonical` 文档，`NORMATIVE_BREAKING` 且 `stale_age_days > 14` 或跨越发布冻结边界 MUST 触发 `RELEASE_TRAIN_BLOCKING`，同时保持 Layer-3 约束力且禁止静默豁免。对于 `Candidate` 文档，`NORMATIVE_BREAKING` 且 `stale_age_days > 30` MUST 触发 `PROMOTION_BLOCKED`，直至完成负责人重新批准。

## 3. 正交机器验证与人类负责人批准分离

文档机器验证与人类治理批准 MUST 保持严格正交的状态机：

- **`machine_verified`**：`{PASS, FAIL, NOT_RUN}`，记录 `verified_commit_sha`、`verified_at` 与 `verifier_id`。自动化 CI 任务 MAY 仅写入 `machine_verified`。
- **`owner_ratified`**：`{RATIFIED, PENDING_REAPPROVAL, REVOKED}`，记录 `ratified_scope_digest`、`ratified_by`（具名人类负责人）、`ratified_at` 与 `approval_evidence_ref`。

自动化机器人、CI 工作流与合并脚本 MUST NEVER 写入 `owner_ratified = RATIFIED`。自动化检查通过 MUST NOT 将 `PENDING_REAPPROVAL` 自动提升为 `RATIFIED`。

## 4. 机器可验证验收门禁（`GATE-GOV-APR-01..06`）

| 门禁编号 | 验证规则 | 失败处置 |
| --- | --- | --- |
| `GATE-GOV-APR-01` | 每条排除记录使用 5 值枚举、全部 9 个必填字段、合法 `EXC-YYYY-NNNN` 并禁止 `**` 通配符。 | 硬失败 |
| `GATE-GOV-APR-02` | 拒绝偷懒理由短语并强制 `expiry_date <= 90d` 或年度 `review_milestone`。 | 硬失败 |
| `GATE-GOV-APR-03` | 强制排除棘轮 `active_exclusions / total_governed_docs <= min(R_baseline, 5.0%)`。 | 硬失败 |
| `GATE-GOV-APR-04` | 自动将触及 RFC 2119/表格/门禁/`canonical_status` 的修改提升为 `NORMATIVE_BREAKING`。 | 硬失败 |
| `GATE-GOV-APR-05` | 当 `Canonical` + `NORMATIVE_BREAKING` 超过 14 天或跨越冻结线时阻断发布（`RELEASE_TRAIN_BLOCKING`），且当 `Candidate` + `NORMATIVE_BREAKING` 超过 30 天时阻断晋升（`PROMOTION_BLOCKED`）。 | `RELEASE_TRAIN_BLOCKING` / `PROMOTION_BLOCKED` |
| `GATE-GOV-APR-06` | 拒绝任何机器人/CI 身份写入 `owner_ratified = RATIFIED` 或混淆双轴状态。 | 硬失败 |

不变量边界：顶层架构不变量严格冻结在 `I-01..I-24`，严禁注册任何第 25 号不变量 ID。
