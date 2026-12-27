---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-4226-issue-1185.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-4226-issue-1185.md"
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
        - "14-ai-development/reports/convergence-pr-4226-issue-1185.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-27"
      last_verification_note: "针对 PR #4226 (51f82ab0ffdc9b729c4c1940394b1791b774f9b3) 在 release/2026-12-27 (162917fefaca) 上对照 origin/main (5c665f2abdda) 的非回溯 Schema V2 合并收敛验证：已确认 ori=False，唯一触达路径 14-ai-development/work-items/AID-2027-1068/manifest.yaml 在 release/2026-12-27 上 blob 一致（43003f5c8483）且 origin/main 中不存在该路径（严格无损超集，0 条 main 独有契约或字段删失，净树零漂移，无 crates 变更）。"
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
    canonical_scope: "PR #4226 在 release/2026-12-27 上的合并重放收敛验证记录。"
    canonical_scope_id: "ai-development/convergence-pr-4226-issue-1185"
    canonical_scope_keywords:
      - "convergence-verification"
      - "issue-1185"
      - "pr-4226"
      - "release-2026-12-27"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 合并重放收敛验证 — PR #4226（Issue #1185）

- **跟踪中开放 Issue**: `#1185`
- **关联提交**: PR `#4226`（`51f82ab0ffdc9b729c4c1940394b1791b774f9b3`）
- **目标 Main 基线**: `origin/main`（`5c665f2abdda897021473b83f75f527f1ac1eb96`）
- **目标 Release 分支**: `release/2026-12-27`（`162917fefacae09d9d5ac6ef4e61890e734c1820`）

## 验证摘要

- **Owner 审查与标签核验（`ori=False`）**: 已确认 PR `#4226`（`state=MERGED`，合入时间 `2026-12-15T05:10:16Z`）标签为 `needs-owner-triage` 与 `owner-review-retry`，无 `release-ejected` 标签、无 `owner_reject` 审查记录、无隔离记录。
- **严格无损超集与 Blob 一致性**: PR `#4226` 仅修改 `1` 个路径：`14-ai-development/work-items/AID-2027-1068/manifest.yaml`（`+4/-4`）。该路径在 `origin/main` 中不存在（由 `#3977` 在 `release/2026-12-14` 引入，经 `#4218` 与 `#4226` 更新），且其在 `origin/release/2026-12-27` 上的 blob OID（`43003f5c848328deb47be59e16cb11747d22fa05`）与提交 `51f82ab0ffdc9b729c4c1940394b1791b774f9b3` 逐字节一致。因此 `origin/release/2026-12-27` 在 `#4226` 全部路径上为 `origin/main` 的严格无损超集，`0` 条 main 独有契约、字段或规则删失。
- **发布侧重放一致性**: `git merge-tree --write-tree --merge-base 51f82ab0ffdc9b729c4c1940394b1791b774f9b3^1 -X ours origin/release/2026-12-27 51f82ab0ffdc9b729c4c1940394b1791b774f9b3` 退出码为 `0`，产出与目标发布分支完全一致的树 `b372d8a98dcac900de5dc03b73e98b31f3ff7676`（净树零漂移）。改动范围仅为 `3` 个纯 LF 三语镜像报告文件（`0` 业务文件修改，`0` `crates/**` 变更）。
