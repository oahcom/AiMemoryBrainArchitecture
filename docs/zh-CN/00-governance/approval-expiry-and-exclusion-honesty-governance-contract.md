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
- Source revision: de384a2668f641e6d493001d7bbc9fc516dcf692

- 契约编号：GOV-APR-001（对应 Issue `#3423` / `PG4-01`）
- 状态：**规范性——零碰撞第一阶段契约**
- 责任人：A — Principal Integration / Architecture Governance
- 上游回链（第二阶段延后折叠）：`00-governance/architecture-document-management-policy.md`（L106、L199-201、L243-255、L282）

## 1. DM-14 排除诚实性治理规范

`00-governance/document-scope-registry.yaml` 中 `excluded` 下的每条排除登记都必须使用封闭的五值枚举 `exclusion_category` 声明有界且可审计的理由：

1. `EXTERNAL_VENDOR_ARTIFACT`：非本架构编写的第三方厂商产物。
2. `GENERATED_READONLY_MIRROR`：由规范源确定性生成的只读构建镜像。
3. `HISTORICAL_IMMUTABLE_ARCHIVE`：已封存、禁止事后改写的历史不可变归档。
4. `THIRD_PARTY_STANDARD_EXCERPT`：外部标准组织的逐字摘录文本。
5. `REGULATORY_LEGAL_VERBATIM`：字节不可更改的法律法规逐字文本。

每条排除记录必须携带全部必填字段：`exclusion_id`（`EXC-YYYY-NNNN`）、`target_path`（精确路径或单目录前缀，严禁 `**` 通配符）、`exclusion_category`、`rationale_en`、`rationale_zh`、`expiry_date`（距 `granted_at` 不超过 `90` 天；仅 `HISTORICAL_IMMUTABLE_ARCHIVE` 与 `REGULATORY_LEGAL_VERBATIM` 可改为年度 `review_milestone`）、`compensating_control`、`approving_owner`（实名人类责任人）与 `granted_at`（RFC 3339 UTC）。严禁敷衍性理由（`not done yet`、`wip`、`todo`、`tbd`、`temporary`、`暂未完成`）。

排除比例必须遵守单调棘轮上限：`R_ceiling = min(R_baseline, 5.0%)`（占仓库 Markdown 文件总数）。任何导致排除率超过 `R_ceiling` 的变更必须 fail-closed 阻断。

## 2. Pending-Reapproval 严重度矩阵与发布阻断规则

受治理文档在既有批准后发生变更时，必须同时记录 `reapproval_severity` 三级分类与 `stale_age_days`：

| `reapproval_severity` | 规范范围变更判定 | `stale_age_days` 阈值 | 发布列车影响 |
| --- | --- | --- | --- |
| `COSMETIC_NON_NORMATIVE` | 仅拼写、标点或排版调整 | `<= 30` 天告警 | 不阻断 |
| `CLARIFICATION` | 非破坏性示例或解释性文字 | `> 14` 天告警 | 升级至 Steward |
| `NORMATIVE_BREAKING` | 触及 RFC 2119 关键词、契约表、门禁或 `canonical_status` | `> 14` 天或跨越冻结期 | `RELEASE_TRAIN_BLOCKING` |

凡触及 RFC 2119 规范词、契约表格、门禁定义或 `canonical_status` 的修改，必须强制升级为 `NORMATIVE_BREAKING`。对于 `Canonical` 文档，当 `NORMATIVE_BREAKING` 超过 14 天或跨越发布冻结窗口时，必须触发 `RELEASE_TRAIN_BLOCKING`，同时保持第 3 层约束力且严禁静默豁免。

## 3. 机器校验与 Owner 批准的正交分离

文档自动校验与人类治理批准必须保持严格正交的双状态机：

- **`machine_verified`**：`{PASS, FAIL, NOT_RUN}`，附带 `verified_commit_sha`、`verified_at` 与 `verifier_id`；自动化 CI 仅可写入本字段。
- **`owner_ratified`**：`{RATIFIED, PENDING_REAPPROVAL, REVOKED}`，附带 `ratified_scope_digest`、`ratified_by`（实名人类 Owner）、`ratified_at` 与 `approval_evidence_ref`。

严禁任何 Bot、CI 工作流或合并脚本写入 `owner_ratified = RATIFIED`；自动化检查通过绝不得自动将 `PENDING_REAPPROVAL` 晋升为 `RATIFIED`。

## 4. 机器可验证验收门禁（`GATE-GOV-APR-01..06`）

| 门禁编号 | 校验规则 | 失败处置 |
| --- | --- | --- |
| `GATE-GOV-APR-01` | 每条排除登记使用五值枚举、合法 `EXC-YYYY-NNNN` 且禁用 `**` 通配符。 | 硬失败 |
| `GATE-GOV-APR-02` | 拒绝敷衍理由并强制 `expiry_date <= 90d` 或年度 `review_milestone`。 | 硬失败 |
| `GATE-GOV-APR-03` | 强制排除率棘轮 `R_current <= min(R_baseline, 5.0%)`。 | 硬失败 |
| `GATE-GOV-APR-04` | 触及 RFC 2119/表格/门禁/`canonical_status` 的编辑自动升级为 `NORMATIVE_BREAKING`。 | 硬失败 |
| `GATE-GOV-APR-05` | `Canonical` + `NORMATIVE_BREAKING` 超 14 天或跨冻结期时阻断发布晋升。 | `RELEASE_TRAIN_BLOCKING` |
| `GATE-GOV-APR-06` | 拒绝 Bot/CI 写入 `owner_ratified = RATIFIED` 或混淆双轴状态。 | 硬失败 |

不变量边界：顶层架构不变量严格冻结于 `I-01..I-24`，禁止新增任何未登记的第 25 号不变量。
