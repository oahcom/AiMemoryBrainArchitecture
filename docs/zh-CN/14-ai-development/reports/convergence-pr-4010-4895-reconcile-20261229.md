---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-4010-4895-reconcile-20261229.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-4010-4895-reconcile-20261229.md"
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
        - "14-ai-development/reports/convergence-pr-4010-4895-reconcile-20261229.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "针对 PR #4010 (4e5c18d1bb47aa31ada2279ea08dd5410911709d) 与既有 combiner PR #4895 (f5e193ff9e2f24ec1a1ecd93ac1901fb8c77a073) 对齐 origin/main (0ddc325d3376) 的后续 Schema V2 合并重放协调记录：release/2026-12-29 上全部 5 个冲突的 02-domain-model 路径已与 origin/main 逐字节一致，无业务文档改动且无 crates 变更。"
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
    canonical_scope: "PR #4010 与 PR #4895 合入 origin/main 的后续合并重放一致性协调记录。"
    canonical_scope_id: "ai-development/convergence-pr-4010-4895-reconcile-20261229"
    canonical_scope_keywords:
      - "convergence-verification"
      - "issue-1866"
      - "pr-4010"
      - "pr-4895"
      - "release-2026-12-29"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 合并重放一致性协调 — PR #4010 + PR #4895（Issue #1866）

- **跟踪中开放 Issue**: `#1866`
- **关联目标提交**: PR `#4010`（`4e5c18d1bb47aa31ada2279ea08dd5410911709d`）
- **既有 Combiner 提交**: PR `#4895`（`f5e193ff9e2f24ec1a1ecd93ac1901fb8c77a073`，已合入 `release/2026-12-27`）
- **目标 Main 基线**: `origin/main`（`0ddc325d33760f9c863a07938922958ec06d9444`）
- **目标 Release 分支**: `release/2026-12-29`（`e9daece63d09f409519829e12d09fd2d702a0ab2`）

## 根因与一致性验证

- **`#4010` + `#4895` 触发 `combine_with_commit_head_conflict` 的原因**: `#4895` 合入 `release/2026-12-27` 时，`docs/en/02-domain-model/relationships-and-provenance.md`（`2bcde391a6`）与 `docs/zh-CN/02-domain-model/relationships-and-provenance.md`（`9378621de1`）早于后续同步落入 `origin/main` 与 `origin/release/2026-12-29` 的更新。由于 `_try_parity_aligned_merge` 校验 `origin/main` 与最新已验证 combiner 提交（`last_sha`）的 `(mode, blob_oid)` 一致性，`#4895` 在上述 2 个路径上未能通过一致性校验。
- **`origin/release/2026-12-29` 当前一致性**: 全部 `5` 个冲突的 `02-domain-model` 路径（`02-domain-model/core-entities.md` `97846eb1e2`、`docs/en/02-domain-model/core-entities.md` `68e0c48f64`、`docs/zh-CN/02-domain-model/core-entities.md` `d201eb3ede`、`docs/en/02-domain-model/relationships-and-provenance.md` `f5a8f80abb`、`docs/zh-CN/02-domain-model/relationships-and-provenance.md` `00b7b43d20`）在 `origin/main` 与 `origin/release/2026-12-29` 上已实现 `(mode, blob_oid)` 逐字节一致。
- **改动范围**: 仅新增 `3` 个纯 LF 三语协调报告文件（`0` 业务文档修改，`0` `crates/**` 变更）。
