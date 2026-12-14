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
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Companion validator/workflow/test deliverables (scripts/governance/check_protection_change_records.py, .github/workflows/protection-change-records.yml, tests/test_check_protection_change_records.py) are not yet landed in main."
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

# 分支保护变更只增台账（Protection Change Records）

本目录落实 Issue #1946（Work Item `AID-2026-552`）的治理记录层契约：为 `oahcom/AiMemoryBrainArchitecture` 的 GitHub 分支保护配置变更建立**只增（append-only）、可机检、诚实归因**的台账规范与历史基线。

> **Implementation Status Note**：下文提及的伴生校验脚本、工作流与测试（`scripts/governance/check_protection_change_records.py`、`.github/workflows/protection-change-records.yml` 与 `tests/test_check_protection_change_records.py`）为尚未合入 `main` 的规划伴生交付物；在相关切片合入并启用前，本目录仅承载只增台账记录规范与历史基线。

## 1. 设计意图与范围边界

- **为什么需要只增台账**：个人账号下 `GET /orgs/oahcom/audit-log` 返回 `404`，历史上 `strict` 状态漂移（`true -> false -> true`）以及必选检查项数量由 `16 -> 19 -> 22 -> 23` 的多次变更均未留下事前记录，仅靠事后 PR（`#1795`、`#1863`、`#1916`）被动同步指纹基线。
- **诚实归因原则**：
  - 凡新发起并被接受的分支保护基线更新，**必须**标记 `attribution_status: attributable`，并填写有效的 `actor` 与 `work_item_id`（`^AID-\d{4}-\d+$`）。
  - 仅允许对历史既成漂移（`PCR-2026-001` 至 `PCR-2026-004`）标记 `attribution_status: unattributable`，且**严禁**伪造 `actor`（必须为 `null`），同时必须在 `rationale` 与 `evidence_refs` 中说明不可归因的客观依据。
- **与 `scripts/ci/**` 门禁接线的切片边界**：
  - 为严守 `0 crates/**` 与 `0 scripts/ci/**` 零冲突域边界并满足 `Repository hygiene` 新文件白名单准入，本切片将只增记录统一存放在 `records/README.md` 与 `records/README.en.md` 的 ```` ```yaml pcr-ledger ```` 围栏代码块（`pcr_records`）中；规划中的独立校验器 `scripts/governance/check_protection_change_records.py`（内嵌 `PCR_RECORD_SCHEMA`）、`.github/workflows/protection-change-records.yml` 与 10 项单元测试 `tests/test_check_protection_change_records.py` 尚未合入 `main`。
  - `scripts/ci/check_protection_fingerprint.py` 在 REST/GraphQL 路径上对“任何变更（含收紧）均失败”及强制校验本台账的 CI 接线，留作后续独立的 `scripts/ci/**` 切片完成。

## 2. 目录结构与本地校验

- `records/README.md` 与 `records/README.en.md`：按单调递增编号归档的只增变更记录台账（通过 ```` ```yaml pcr-ledger ```` 围栏代码块中的 `pcr_records` 列表承载结构化字段，严格拒绝重复 YAML 键）。
- `scripts/governance/check_protection_change_records.py`（尚未合入 `main`）：规划中内嵌 `PCR_RECORD_SCHEMA` 的 fail-closed 校验器。
- 规划校验命令（待上述伴生切片合入 `main` 后可用）：`python3 scripts/governance/check_protection_change_records.py`
- 规划单元测试（待上述伴生切片合入 `main` 后可用）：`python3 -m unittest -v tests/test_check_protection_change_records.py`
