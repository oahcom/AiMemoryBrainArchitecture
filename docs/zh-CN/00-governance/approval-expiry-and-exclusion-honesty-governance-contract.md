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

- 源规范：[00-governance/approval-expiry-and-exclusion-honesty-governance-contract.md](../../../00-governance/approval-expiry-and-exclusion-honesty-governance-contract.md)
- 源版本：146ccc9f0b3db30a596f6691647dbb7c4ffb63c3

- 契约编号：GOV-APR-001（对应 Issue `#3423` / `PG4-01`）
- 状态：**规范性——零碰撞第一阶段契约**（`canonical_status: Non-Canonical`，待第二阶段负责人批准）
- 责任人：A — Principal Integration / Architecture Governance
- 上游合入（第二阶段延后）：`00-governance/architecture-document-management-policy.md`（审批生命周期、DM-14 排除与人类批准章节）

## 1. DM-14 排除诚实性治理

对齐 `00-governance/document-scope-registry.yaml`，目录级 `excluded:` MUST 仅限 `kind: not-documentation` 路径（如 `.github`、`.governance`、`reviews`、`benchmarks`、`crates`、`experiments`、`prompts`、`recovery`、`scripts`、`tests`、`tools`）；架构文档或 `not-yet-migrated` 目录 MUST NEVER 放入 `excluded:`（未迁移目录使用 `backlog:` / `categorized_scopes:`，而文档级 `evidence_exemptions:` 仅在如 `AID-*/prompt-v1.md` 等精确路径上豁免特定 `DM-*` 元数据检查，仍受治理、扫描与计数）。每条 `excluded` 记录 MUST 使用封闭五值 `exclusion_category` 枚举声明有界排除理由：

1. `EXTERNAL_VENDOR_ARTIFACT`：非本架构编写的第三方供应商载荷。
2. `GENERATED_READONLY_MIRROR`：从规范源确定性重新生成的只读构建投影。
3. `HISTORICAL_IMMUTABLE_ARCHIVE`：已封存、禁止事后改写的历史不可变归档。
4. `THIRD_PARTY_STANDARD_EXCERPT`：来自外部标准组织的逐字摘录。
5. `REGULATORY_LEGAL_VERBATIM`：字节不可更改的法定或法律逐字文本。

每条排除记录 MUST 携带全部必填字段：`exclusion_id`（`EXC-YYYY-NNNN`）、`target_path`（精确路径或单目录前缀；通配符 `**` 为 FORBIDDEN）、`exclusion_category`、`rationale_en`、`rationale_zh`、`expiry_date`、`review_milestone`、`compensating_control`、`approving_owner`（具名人类管理员）及 `granted_at`（RFC 3339 UTC）。`expiry_date` 与 `review_milestone` 严格互斥：非豁免类别（`EXTERNAL_VENDOR_ARTIFACT`、`GENERATED_READONLY_MIRROR`、`THIRD_PARTY_STANDARD_EXCERPT`）MUST 设置 `expiry_date <= granted_at + 90` 天且 `review_milestone: null`；豁免不可变类别（`HISTORICAL_IMMUTABLE_ARCHIVE`、`REGULATORY_LEGAL_VERBATIM`）MUST 设置 `expiry_date: null` 且年度 `review_milestone <= granted_at + 365` 天（两者皆非空、两者皆 `null` 或无效时 MUST 失败封闭）。懒惰理由（`not done yet`、`wip`、`todo`、`tbd`、`temporary`、`暂未完成`）为 FORBIDDEN。

排除覆盖率 MUST 服从单调棘轮：`R_current = active_exclusions / total_governed_docs <= R_ceiling = min(R_baseline, 5.0%)`，其中 `R_baseline` 权威取自 `00-governance/document-scope-registry.yaml` 中锁定的基线比率，在多次评估间持久保存并受单调不增更新规则约束（仅可通过经批准的注册表更新下调，PR 绝不可抬高）。超过 `R_ceiling` MUST 失败封闭。

## 2. Pending-Reapproval 严重度矩阵与发布列车阻断

当受治理文档在先前批准后发生变更时，MUST 将 `reapproval_severity` 归类为三个层级之一并结合 `stale_age_days` 判定（遵守 `00-governance/architecture-document-management-policy.md` `Layer-3` 与 `DM-10`：`Pending-Reapproval` MAY 无限期存续而不改变 `Normative`/`Informative` 约束力，前提是正文自 `approved_version` 起发生变更时记录 `approval_applicability: Not-Applicable-To-Current-Version`，且无论何种层级，`Non-Canonical` 文档 MUST NEVER 被视为 `Canonical`）：

| `reapproval_severity` | 规范范围变更 | `stale_age_days` 阈值 | 发布列车 / 晋升效果 |
| --- | --- | --- | --- |
| `COSMETIC_NON_NORMATIVE` | 仅限拼写错误、标点、格式 | 任意 | `NON_BLOCKING`（`machine_verified = PASS` 即结案；不改变 `Non-Canonical` 状态） |
| `CLARIFICATION`（`Canonical`） | 非破坏性示例或解释性散文 | `> 30` 天 | `ADVISORY_WARNING`（非阻断；禁止静默提升） |
| `NORMATIVE_BREAKING`（`Canonical`） | 任何触及 RFC 2119 关键词、表格、门禁或 `canonical_status` 的编辑 | `> 14` 天或跨越冻结期 | `RELEASE_TRAIN_BLOCKING` |
| `NORMATIVE_BREAKING`（`Candidate`） | 任何触及 RFC 2119 关键词、表格、门禁或 `canonical_status` 的编辑 | `> 30` 天 | `PROMOTION_BLOCKED` |
| 任意（`Non-Canonical`） | `Non-Canonical` 下的任意层级 | 任意 | `AUDIT_LOG_ONLY` |

在旧版 Rule L1/L3 基线下，`Pending-Reapproval` 可无限期存续且无发布门控；本契约在保留 `Layer-3`/`DM-10` 规范约束力与非阻断层级无限期存续的前提下（`COSMETIC_NON_NORMATIVE` 在 `machine_verified = PASS` 时结案，`CLARIFICATION > 30` 天发出 `ADVISORY_WARNING`，`Non-Canonical` 记为 `AUDIT_LOG_ONLY`），对 `NORMATIVE_BREAKING` 强制执行发布列车阻断。任何触及 RFC 2119 规范关键词、契约表格、门禁定义或 `canonical_status` 的编辑 MUST 将 `reapproval_severity` 提升为 `NORMATIVE_BREAKING`。对于 `Canonical` 文档，`NORMATIVE_BREAKING` 且 `stale_age_days > 14` 或跨越发布冻结边界时 MUST 触发 `RELEASE_TRAIN_BLOCKING`，禁止静默豁免。对于 `Candidate` 文档，`NORMATIVE_BREAKING` 且 `stale_age_days > 30` 时 MUST 触发 `PROMOTION_BLOCKED`，直至负责人完成重新批准。

## 3. 正交的机器验证与人类负责人批准

文档验证与人类治理批准 MUST 保持严格正交的状态机：
- **`machine_verified`**：`{PASS, FAIL, NOT_RUN}`，附带 `verified_commit_sha`、`verified_at` 与 `verifier_id`。自动化 CI 作业 MAY 仅写入 `machine_verified`。
- **`owner_ratified`**：`{RATIFIED, PENDING_REAPPROVAL, REVOKED}`，附带 `ratified_scope_digest`（`approved_version` 下规范文档/子树的 `SHA256`）、`ratified_by`（经治理管理员权威校验的具名人类管理员）、`ratified_at` 与 `approval_evidence_ref`。

自动化机器人、CI 工作流与合并脚本 MUST NEVER 写入 `owner_ratified = RATIFIED` 或自动晋升 `PENDING_REAPPROVAL`。缺失或未验证的人类 `approval_evidence_ref` 或不匹配的 `ratified_scope_digest` MUST 失败封闭为 `PENDING_REAPPROVAL`；任何 `REVOKED` 状态、未授权的 `ratified_by` 或过期/吊销证明 MUST 硬失败（`owner_ratified != RATIFIED`）并阻断晋升。

## 4. 可机器验证的验收门禁（`GATE-GOV-APR-01..06`）

| 门禁编号 | 验证规则 | 失败处置 |
| --- | --- | --- |
| `GATE-GOV-APR-01` | 强制 `excluded` 仅限 `kind: not-documentation`、五值枚举、全部必填字段、`EXC-YYYY-NNNN`，并禁用 `**` 通配符。 | 硬失败 |
| `GATE-GOV-APR-02` | 拒绝懒惰理由，并强制无歧义的 `expiry_date <= 90d` 与年度 `review_milestone <= 365d`。 | 硬失败 |
| `GATE-GOV-APR-03` | 强制锁定单调 `R_baseline` 与棘轮 `active_exclusions / total_governed_docs <= min(R_baseline, 5.0%)`。 | 硬失败 |
| `GATE-GOV-APR-04` | 自动将 RFC 2119/表格/门禁/`canonical_status` 编辑提升为 `NORMATIVE_BREAKING`，强制 `Layer-3`/`DM-10` 与 `Non-Canonical` 边界。 | 硬失败 |
| `GATE-GOV-APR-05` | 当 `Canonical` + `NORMATIVE_BREAKING` 超过 14 天或冻结期时阻断发布晋升（`RELEASE_TRAIN_BLOCKING`），当 `Candidate` 超过 30 天时阻断晋升（`PROMOTION_BLOCKED`）。 | `RELEASE_TRAIN_BLOCKING` / `PROMOTION_BLOCKED` |
| `GATE-GOV-APR-06` | 拒绝机器人写入 `owner_ratified = RATIFIED`，并在 `REVOKED`、摘要不匹配或未授权 `ratified_by` 时失败封闭。 | 硬失败 |

不变量边界：顶层架构不变量严格冻结于 `I-01..I-24`，禁止任何未注册的第 25 号不变量 ID。
