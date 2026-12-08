---
document_metadata:
  domain: ai-development
  role: index
  steward: USER-PRINCIPAL-DELEGATED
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
        - "14-ai-development/work-items/AID-2026-2857/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Register index and retrospective unattributed records authored under AID-2026-2857; independent review and Owner acceptance are not asserted."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 分支保护变更追责登记簿

**中文正本**：本文件
**英文对照**：[`README.en.md`](README.en.md)
**工作项**：`AID-2026-2857`（追踪 Issue `#1946`）

## 目的与背景

仓库历史上曾发生四次未留痕的分支保护漂移事件：`strict` 在 2026-11-28 至 2026-11-30 间发生 `true -> false -> true` 漂移，且必需检查项（required contexts）先后从 `16 -> 19 -> 22 -> 23` 增长。由于个人账号无法访问 `GET /orgs/oahcom/audit-log`（返回 404），执行者结构上不可知。

本目录维护仅追加（append-only）的分支保护变更追责记录，与 `scripts/ci/check_branch_protection_drift.py` 及 `scripts/ci/check_branch_protection_change_records.py` 配合，确保：

1. **任何漂移均 Fail-Closed**：无论是放松（loosened）还是未登记的收紧（tightened），REST 与 GraphQL 两条全量校验路径均返回退出码 `1`；降级或凭据不足时维持退出码 `2`。
2. **仅追加不可篡改**：基线引用（`--base-ref`）中已存在的 `PCR-*.yaml` 记录不得修改或删除。
3. **诚实归因**：历史不可归因事件必须标记 `change_type: retrospective_unattributed`、`attribution: unattributable`、`actor: null`、`changed_at: null`，不得伪造执行者或时间戳；`completeness: partial` 记录不得伪造完整 `fingerprint`。
4. **基线更新强制伴随记录**：修改 `scripts/ci/baselines/protection-fingerprint.json` 必须伴随一条新建的、有有效 `AID-*` manifest 支撑且与新基线一致的 `attributable` + `complete` 变更记录。

## 记录格式与校验

- 结构规范：[`schema.json`](schema.json)
- 记录目录：`records/PCR-YYYY-NNN.yaml`
- 漂移校验器：`scripts/ci/check_branch_protection_drift.py`
- 登记簿校验器：`scripts/ci/check_branch_protection_change_records.py`

## 历史补录清单

| 记录编号 | 变更类型 | 归因状态 | 完整性 | 关联事后对齐 PR | 摘要 |
|---|---|---|---|---|---|
| [`PCR-2026-001`](records/PCR-2026-001.yaml) | `retrospective_unattributed` | `unattributable` | `partial` | 无 | `strict` 在 2026-11-28 至 2026-11-30 发生 `true -> false -> true` 漂移 |
| [`PCR-2026-002`](records/PCR-2026-002.yaml) | `retrospective_unattributed` | `unattributable` | `partial` | `#1795` | 必需检查项由 16 增至 19（未留保护写入记录） |
| [`PCR-2026-003`](records/PCR-2026-003.yaml) | `retrospective_unattributed` | `unattributable` | `partial` | `#1863` | 必需检查项由 19 增至 22（未留保护写入记录） |
| [`PCR-2026-004`](records/PCR-2026-004.yaml) | `retrospective_unattributed` | `unattributable` | `partial` | `#1916` | 必需检查项由 22 增至 23（未留保护写入记录） |
