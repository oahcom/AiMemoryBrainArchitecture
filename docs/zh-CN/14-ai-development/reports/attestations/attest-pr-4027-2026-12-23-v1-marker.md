---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/attestations/attest-pr-4027-2026-12-23-v1-marker.md"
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
        - "14-ai-development/reports/attestations/attest-pr-4027-2026-12-23-v1-marker.md"
        - "14-ai-development/reports/attestations/attest-pr-4027-2026-12-21.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-23"
      last_verification_note: "Non-empty 1-to-1 canonical v1 retroactive attestation for historical commit 9743196158394f449e2545ee8b7e347fe1545ab4 (PR #4027) on release/2026-12-23 (base 6c61713342f82e72e6b9b47b798c9c8deb91ef8b), replacing empty merge commit #4490 (fb23cf6e8734)."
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
    canonical_scope: "Non-empty 1-to-1 canonical v1 retroactive attestation for PR #4027 on release/2026-12-23."
    canonical_scope_id: "ai-development/retroactive-attestation-pr-4027-2026-12-23-v1-marker"
    canonical_scope_keywords:
      - "retroactive-attestation"
      - "pr-4027"
      - "release-2026-12-23"
      - "release-train"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 追溯认证标记替换记录 — PR `#4027`（`release/2026-12-23`）

## 1. 基线校验

- 关联 Issue：无（`no-issue-required`）
- 基线分支：`release/2026-12-23`
- 已验证基线 HEAD：`6c61713342f82e72e6b9b47b798c9c8deb91ef8b`
- 目标历史 PR：`#4027`（修复 release/2026-12-12 基线的 27 项 provenance 问题及 `#3954` 的 DM-02/DM-12 与 DM-14 白名单修复）
- 目标历史提交 SHA：`9743196158394f449e2545ee8b7e347fe1545ab4`
- 历史合入时间：`2026-12-12T03:52:29Z`
- 前序空合入认证 PR：`#4490`（`fb23cf6e87348c703a1f2cdaa61587c4fdfbd723`，`2026-12-22T10:58:13Z`，已标记 `release-ejected`）
- 认证粒度：**单 PR 严格绑定 1 个历史提交**（遵循 `#4432` 一对一认证边界）。

## 2. 替换原因

前序认证 PR `#4490`（`fb23cf6e87348c703a1f2cdaa61587c4fdfbd723`，现已标记 `release-ejected`）因其目标文件（`attest-pr-4027-2026-12-21.md` 及其 EN/zh-CN 镜像）已存在于基线分支，最终产生了空合入提交（0 个变更文件）。本单提交增补记录相对于 `origin/main` 与 `origin/release/2026-12-23` 均新增 3 个全新的三语文件，确保非空 cherry-pick，同时在 git 提交信息正文（`%B`）、PR 正文及认证文档中承载严格 1 对 1 标准 v1 JSON 标记。

## 3. 认证的严格祖先提交（1）

| 目标 SHA | 历史 PR | `6c617133` 严格祖先 | 改动文件数 / 后续叠加提交数 | 变更范围摘要 |
| :--- | :--- | :--- | :--- | :--- |
| `9743196158394f449e2545ee8b7e347fe1545ab4` | `#4027` | 是 | 50 个文件 / 456 次后续提交 | 按 C22 修复 27 项 `APPROVED_WITHOUT_PROVENANCE` 条目，合入 `#3954` 的 DM-02/DM-12 与 DM-14 白名单修复（含 `scripts/dm14_metadata_repair.py` 与 `tests/test_dm14_metadata_repair.py`），并新增 `14-ai-development/work-items/AID-2027-1149` 及 EN/zh-CN 镜像。 |

## 4. 边界声明

- 零修改既有文件、`crates/**`、`scripts/**`、`14-ai-development/work-items/INDEX.md` 或 `.github/workflows/**`。
- 不触碰 `main`，不声称 Owner 批准。
- 标准 v1 JSON 追溯认证标记同时承载于提交信息正文、PR 正文及本三语认证记录中（位于代码块与行内反引号之外，严格 1 对 1 范围）。

<!-- aimba-retroactive-attestation: {"version":1,"attested_commits":["9743196158394f449e2545ee8b7e347fe1545ab4"],"reason":"Replace empty merge commit #4490 (fb23cf6e8734) with non-empty 1-to-1 retroactive attestation for PR #4027 (974319615839) on release/2026-12-23"} -->
