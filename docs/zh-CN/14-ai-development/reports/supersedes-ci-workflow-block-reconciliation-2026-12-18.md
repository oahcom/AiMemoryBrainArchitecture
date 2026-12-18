---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/supersedes-ci-workflow-block-reconciliation-2026-12-18.md"
    en: "docs/en/14-ai-development/reports/supersedes-ci-workflow-block-reconciliation-2026-12-18.md"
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
        - "14-ai-development/reports/supersedes-ci-workflow-block-reconciliation-2026-12-18.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-18"
      last_verification_note: "针对 release/2026-12-18 上 5 笔 CI Workflow 区块历史提交（PR 4064、PR 4139、PR 4147、PR 4150、PR 4153）的前向收敛 supersedes 调解记录。"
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
    canonical_scope: "针对 release/2026-12-18 上 5 笔 CI Workflow 区块历史提交（PR 4064、PR 4139、PR 4147、PR 4150、PR 4153）的前向收敛 supersedes 调解记录。"
    canonical_scope_id: "ai-development/supersedes-ci-workflow-block-reconciliation-2026-12-18"
    canonical_scope_keywords:
      - "conflict-reconciliation"
      - "supersedes"
      - "ci-workflow-block"
      - "release-2026-12-18"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 前向收敛 Supersedes 调解记录 — CI Workflow 区块（`#4064`、`#4139`、`#4147`、`#4150`、`#4153`）

## 1. 客观核验摘要

- 目标历史提交（均严格位于 70-commit tree-equivalent 前缀 `3fe59d5f1497615d27bf487f44c187a13d528e49` 之后，严格为 `origin/release/2026-12-18` `6e2696d510cd17dc0730ee2ae5dbbb745967ac8f` 的祖先提交，且尚未进入 `origin/main` `bab7e998034a776d323d6f2224fb0c5bb0bb561e`）：
  - `fa4dc538d27907714610c0504e13dacfc867c698`（PR 4064，合入于 `2026-12-13T17:38:21+08:00`）：在 `scripts/ci/check_manifest_base_pointers.py` 与 `AID-2027-1230` 中实现确定性 squash/release 溯源。
  - `2eb476c385780d7b4ba3b63bfcb9ee2a8873b7b0`（PR 4139，合入于 `2026-12-13T18:04:27+08:00`）：将 PR 流水线聚合为 3 个 1-to-1 阻断任务并移除 `retired-rust-contexts-shim.yml`。
  - `21a5cdb93329abb76d74fb3b9d251877d5a929a6`（PR 4147，合入于 `2026-12-13T20:15:39+08:00`）：同步 P0/P1 `pr-gate.yml`、债务台账断言（`test_red_required_merges_debt.py`）与 `pr-issue-lifecycle.yml`（`pull_request_target`）。
  - `78febcaf24700c3fd0e26daef2bafa8063cf7b93`（PR 4150，合入于 `2026-12-13T21:34:06+08:00`）：加固 `pr-gate.yml` base 重定向、阻断式 PR-Issue 关联、并行 `GOV-DOC-001` 与 manifest 指针/blob 校验。
  - `55a7c8be500d5f32b8f4b2b3dee8e8c5a5afc574`（PR 4153，合入于 `2026-12-14T01:53:49+08:00`）：将 Segments 4/5/6 外置至 `scripts/ci/run_pr_gate_segments_456.sh`，保持 `.github/workflows/pr-gate.yml` 小于 1,000 行。
- 上述 5 笔提交的全部核心 CI 工作流与治理语义均已在 `origin/release/2026-12-18`（`6e2696d510cd17dc0730ee2ae5dbbb745967ac8f`）完整保留：
  - `.github/workflows/pr-gate.yml` 当前为 `989` 行（严格满足 `< 1,000` 行契约），并调用 `scripts/ci/run_pr_gate_segments_456.sh`（`310` 行）。
  - `scripts/ci/check_manifest_base_pointers.py` 与 `scripts/ci/test_check_manifest_base_pointers_release_promotion.py` 与 `origin/main` 零差异，且无硬编码 `#4036` 豁免；`14-ai-development/work-items/AID-2027-1230/` 完整保留。
  - `.github/workflows/retired-rust-contexts-shim.yml` 保持移除；相关 CI 单测全部通过（`339 passed, 144 subtests passed`）。
- 注：PR 4081（`a3a16224686d6c91e326f868ec3b62c7a06ffc0b`）已由 PR 4313 单独覆盖，本 PR 刻意不重复声明。
- 本 PR 仅新增 3 份对称双语调解报告文件，零路径冲突，不触碰 `crates/**`、`*.rs`、`Cargo.*` 或 `.github/workflows/pr-gate.yml`。

## 2. Supersedes 声明

- `supersedes_commits`：`fa4dc538d27907714610c0504e13dacfc867c698, 2eb476c385780d7b4ba3b63bfcb9ee2a8873b7b0, 21a5cdb93329abb76d74fb3b9d251877d5a929a6, 78febcaf24700c3fd0e26daef2bafa8063cf7b93, 55a7c8be500d5f32b8f4b2b3dee8e8c5a5afc574`
- 核验基线：`origin/release/2026-12-18`（`6e2696d510cd17dc0730ee2ae5dbbb745967ac8f`）、`origin/main`（`bab7e998034a776d323d6f2224fb0c5bb0bb561e`）。
- 本地实测证据：CI pytest 套件（`339 passed, 144 subtests passed`）、`check_test_reachability.py`（`239/239` 可达，`0` 不可达，`0` 过期）、`gov_doc_fail_closed.py`（`0` 违规）、`check_repository_hygiene.py`（`0` 违规）、`check_bilingual_docs.py`（`0` 新增缺口）。
