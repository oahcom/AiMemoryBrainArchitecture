---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "Issue #1946 (AID-2026-552)"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-09"
      last_verification_note: "Append-only branch-protection change records ledger verified against Issue #1946."
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 分支保护变更只增记录台账（PCR-2026-001 至 PCR-2026-004）

本文件以只增（append-only）YAML Frontmatter（`pcr_records`）记录 `oahcom/AiMemoryBrainArchitecture` 的历史与新增分支保护变更，并由 `scripts/governance/check_protection_change_records.py` 执行 fail-closed 机检与双语对等校验。

```yaml pcr-ledger
pcr_records:
  - record_id: PCR-2026-001
    schema_version: 1
    repository: oahcom/AiMemoryBrainArchitecture
    branch: main
    observed_window_utc: "2026-11-28T00:00:00Z..2026-11-30T23:59:59Z"
    change_type: strict_status_checks_drift
    attribution_status: unattributable
    actor: null
    work_item_id: null
    reconciliation_pr: null
    before_state:
      strict: true
    after_state:
      strict: true
      observed_sequence:
        - true
        - false
        - true
    evidence_refs:
      - "Issue #1946: strict drifted true -> false -> true between 2026-11-28 and 2026-11-30"
      - "GET /orgs/oahcom/audit-log returns HTTP 404 on personal account"
    rationale: "Historical live drift recorded honestly as unattributable because GitHub personal accounts do not expose org audit logs."
  - record_id: PCR-2026-002
    schema_version: 1
    repository: oahcom/AiMemoryBrainArchitecture
    branch: main
    observed_window_utc: "2026-11-30T00:00:00Z..2026-12-01T00:00:00Z"
    change_type: required_contexts_expansion
    attribution_status: unattributable
    actor: null
    work_item_id: null
    reconciliation_pr: "#1795"
    before_state:
      required_context_count: 16
    after_state:
      required_context_count: 19
    evidence_refs:
      - "Issue #1946: required contexts grew 16 -> 19 without a pre-change protection record"
      - "PR #1795: post-hoc fingerprint baseline reconciliation"
    rationale: "Historical required-context expansion reconciled after the fact by PR #1795; original protection mutation actor is unattributable."
  - record_id: PCR-2026-003
    schema_version: 1
    repository: oahcom/AiMemoryBrainArchitecture
    branch: main
    observed_window_utc: "2026-11-30T00:00:00Z..2026-12-01T08:00:00Z"
    change_type: required_contexts_expansion
    attribution_status: unattributable
    actor: null
    work_item_id: null
    reconciliation_pr: "#1863"
    before_state:
      required_context_count: 19
    after_state:
      required_context_count: 22
    evidence_refs:
      - "Issue #1946: required contexts grew 19 -> 22 without a pre-change protection record"
      - "PR #1863: post-hoc fingerprint baseline reconciliation"
    rationale: "Historical required-context expansion reconciled after the fact by PR #1863; original protection mutation actor is unattributable."
  - record_id: PCR-2026-004
    schema_version: 1
    repository: oahcom/AiMemoryBrainArchitecture
    branch: main
    observed_window_utc: "2026-12-01T00:00:00Z..2026-12-01T08:23:46Z"
    change_type: required_contexts_expansion
    attribution_status: unattributable
    actor: null
    work_item_id: null
    reconciliation_pr: "#1916"
    before_state:
      required_context_count: 22
    after_state:
      required_context_count: 23
      added_contexts_group:
        - "Required context drift"
        - "Claim authority drift"
        - "Merge group coverage"
        - "Merge group payload dependencies"
    evidence_refs:
      - "Issue #1946: required contexts grew 22 -> 23; Repository hygiene (hard gate) failed until baseline re-sync"
      - "PR #1916: post-hoc fingerprint baseline reconciliation"
    rationale: "Historical required-context expansion reconciled after the fact by PR #1916; original protection mutation actor is unattributable."
```

## 2026-11-30 `main` 分支 `strict=true` 跃迁实证与裁定记录（Issue #1842）

*权威版本声明：本节对应英文记录文件 `README.en.md` 同名章节为权威文本；中文文本与其保持结构对等。*

### 实测观测状态

- 约 `2026-11-30T14:45Z`，`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` 返回 `strict=true`、`enforce_admins=true`、19 项必选状态检查及 `required_pull_request_reviews=null`。
- 观测到的 `strict` 翻转发生于 UTC 区间 `(2026-11-30T07:33:13Z, 2026-11-30T07:48:37Z)` 内。
- 关键旁证：PR `#1685` 在 `behind=22` 状态下持续全绿 24 分钟并成功合入，证实此前窗口内 `strict` 未作为新鲜度门禁生效。
- 归因不可建立：`oahcom` 为个人账号导致 `GET /orgs/oahcom/audit-log` 返回 HTTP 404，且操作工作区无本地分支保护 `PATCH` 记录。

### 量化基线（22 个已合入 PR）

- `0 / 22` 满足 `head == base`；每次合入 `behind` 最小 `0`、最大 `22`、均值 `3.36`；`16 / 22` 含同步合并提交（合计 `57` 次）。
- CI 耗时 `D`（`n=13`）：中位数 `2.90 min`、均值 `3.41 min`、最大 `6.50 min`。
- `main` 推进间隔 `I`：中位数 `4.9 h`、均值 `7.3 h`；满足 `I < D + L` 的合入占比 `33%–40%`（预期 `1.5` 轮重跑）。

### 外部裁定摘要（权威原文见 `README.en.md`）

来源：ChatGPT 会话 `6b0d3afd-c5ec-83ec-82fd-4d55f6004e5b`，回复 SHA-256 `e73b727bc057cbe89652dc3cf6167ea966c457651ac0a1894c7848c324028244`：

1. 两项门禁部分重叠，并非重复项；
2. 将 `strict` 回调为 `false` 属于实质性放宽，不予批准；
3. 保留 `strict=true`；
4. 活锁问题应通过 merge queue 与 CI 优化解决，而非削弱门禁；
5. 任何 `strict` 翻转均须留痕记录。

### 范围边界

本附注仅作观测与裁定留痕，不修改分支保护、仓库 ruleset、必选状态检查或 `scripts/ci/check_branch_freshness.py`。
