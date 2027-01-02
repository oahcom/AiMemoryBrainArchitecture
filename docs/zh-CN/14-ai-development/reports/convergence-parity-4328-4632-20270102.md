---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-parity-4328-4632-20270102.md"
    en: "docs/en/14-ai-development/reports/convergence-parity-4328-4632-20270102.md"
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
        - "14-ai-development/reports/convergence-parity-4328-4632-20270102.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2027-01-02"
      last_verification_note: "Non-retroactive Schema V2 parity-aligned combine verification for #4328 (44d2dba6f2d1) and #4632 (2d0c15ef4b2d) onto origin/main (0c6efa519705) from origin/release/2027-01-02 (67ac4f8b3c96): aligns .github/workflows/fast-track-automerge.yml (4 pinned Actions SHAs) to origin/main parity so combined final_tree materializes cleanly with 0 unresolved conflicts and 0 net-new errors across all 6 governance/hygiene/pointer/manifest/bilingual gates."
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
    canonical_scope: "Parity-aligned combine replay verification record for #4328 and #4632 onto origin/main within MAX_COMBINE_UNIT_COMMITS=6."
    canonical_scope_id: "ai-development/convergence-parity-4328-4632-20270102"
    canonical_scope_keywords:
      - "convergence-verification"
      - "parity-combine"
      - "pr-4328"
      - "pr-4632"
      - "release-2027-01-02"
    canonical_conflict_status: None
    normative_status: Informative
---

# 对齐合并载体校验记录：PR #4328 + PR #4632

## 范围

- 目标基准分支：`release/2027-01-02`（`67ac4f8b3c963488901c4857eee7a65ef90bb69c`）
- 实时 `origin/main`：`0c6efa519705f3e4dcbc4ecadb51871fdfabdb94`
- 合并提交组（单元规模 `3 <= MAX_COMBINE_UNIT_COMMITS=6`）：
  - `#4328`：`44d2dba6f2d1b199198571110e393292e5c7d7cd`
  - `#4632`：`2d0c15ef4b2d47faaccac0edf4e3a3c8c4d0a965`
  - 本次 `release/2027-01-02` 载体 PR

## 根因与修复

- `#4328` + `#4632` 合并重放到 `origin/main` 时仅在 `.github/workflows/fast-track-automerge.yml` 触发 `combine_with_commit_head_conflict`：原因在于 `#4632` 将 `_DECISION_REVIEW_STATES` 重命名为 `decision_review_states`，而 `origin/main` 与 `release/2027-01-02` 均保留 `_DECISION_REVIEW_STATES = frozenset(...)`，且 `release/2027-01-02`（`1ded51ad0f`）与 `origin/main`（`1660679f35`）仅在 4 行固定 GitHub Actions SHA 上存在差异（`actions/checkout`、`actions/download-artifact`、`actions/setup-python`、`actions/upload-artifact`）。
- 本载体将 `.github/workflows/fast-track-automerge.yml` 对齐至 `origin/main`（`1660679f358d9880cf8fd89c14ff77b835af2969`，+4/-4 不可变 40 位 SHA 固定），完整保留 `#4328` 的决策态评审过滤与 `ack_channel` fail-closed 拒绝逻辑，零门禁回退、零测试删减。

## 验证结果

- `validate_auto_merge_combine_and_supersedes`：通过（`None`）。
- 基于实时 `origin/main`（`0c6efa519705`）执行 `_compute_combined_final_tree`：通过（`err=None`，0 未解冲突）。
- 物化 `final_tree` 在全部 6 项治理追溯、文档管理、仓库卫生、源版本指针、工作项清单/文档链接与双语检查门禁上均为 0 净新增错误。
