---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/attestations/attest-pr-3950-2026-12-23-commit-marker.md"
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
        - "14-ai-development/reports/attestations/attest-pr-3950-2026-12-23-commit-marker.md"
        - "14-ai-development/reports/attestations/attest-pr-3950-2026-12-21.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-23"
      last_verification_note: "1-to-1 canonical v1 retroactive attestation marker repair for historical commit a36c675db317fcd6d68529ceed2d7e8904271d22 (PR #3950, Issue #3947) on release/2026-12-23 (base c631797fb39538b44a75080ed5dfe7484f95d7bc)."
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
    canonical_scope: "1-to-1 canonical v1 retroactive attestation marker repair for PR #3950 on release/2026-12-23."
    canonical_scope_id: "ai-development/retroactive-attestation-pr-3950-2026-12-23-commit-marker"
    canonical_scope_keywords:
      - "retroactive-attestation"
      - "pr-3950"
      - "release-2026-12-23"
      - "release-train"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 追溯认证标记修复记录 — PR `#3950`（`release/2026-12-23`）

## 1. 基线校验

- 关联 Issue：`#4543`（`Refs #3947`）
- 基线分支：`release/2026-12-23`
- 已验证基线 HEAD：`c631797fb39538b44a75080ed5dfe7484f95d7bc`
- 目标历史 PR：`#3950`（对齐 `fence_generation` 与 `ForgetOperation` 八态枚举（`#3947`））
- 目标历史提交 SHA：`a36c675db317fcd6d68529ceed2d7e8904271d22`
- 历史合入时间：`2026-12-12T16:13:58Z`
- 前序认证记录 PR：`#4437`（`691fcbaaa5e4687ed08eec665986d12e24910bae`，`2026-12-21`）
- 认证粒度：**单 PR 严格绑定 1 个历史提交**（遵循 `#4432` 一对一认证边界）。

## 2. 修复原因

前序认证 PR `#4437` 的提交信息（`691fcbaaa5e4687ed08eec665986d12e24910bae`）仅包含 `Aimba-Attests-Commit:` 与 `<!-- aimba-attests-commit: ... -->`，缺失 `oahcom/aimba-release-train`（`scripts/ci/_release_train_attestation_helpers.py`）中 `parse_retroactive_attestation_commits()` 所要求的标准 v1 JSON HTML 注释标记（`aimba-retroactive-attestation`）。本增补记录在提交信息正文与 PR 正文中同步补发严格 1 对 1 标准 v1 JSON 标记。

## 3. 认证的严格祖先提交（1）

| 目标 SHA | 历史 PR | `c631797f` 严格祖先 | 改动文件数 / 后续叠加提交数 | 变更范围摘要 |
| :--- | :--- | :--- | :--- | :--- |
| `a36c675db317fcd6d68529ceed2d7e8904271d22` | `#3950` | 是 | 29 个文件 / 443 次后续提交 | 在 `03-memory-brain/`、`04-memory-compiler/`、中英文镜像及 `AID-2027-1012` 中对齐 `fence_generation` 与 `ForgetOperation` 八态枚举。 |

## 4. 边界声明

- 零修改既有文件、`crates/**`、`scripts/**` 或 `.github/workflows/**`。
- 不触碰 `main`，不声称 Owner 批准。
- 标准 v1 JSON 追溯认证标记同时承载于提交信息正文与 PR 正文（位于代码块与行内反引号之外，严格 1 对 1 范围）。
