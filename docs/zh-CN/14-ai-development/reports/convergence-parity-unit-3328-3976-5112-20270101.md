---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-parity-unit-3328-3976-5112-20270101.md"
    en: "docs/en/14-ai-development/reports/convergence-parity-unit-3328-3976-5112-20270101.md"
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
        - "14-ai-development/reports/convergence-parity-unit-3328-3976-5112-20270101.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2027-01-01"
      last_verification_note: "Non-retroactive Schema V2 parity-aligned combine verification for unit:issue:3328 (#3976, #5112) onto origin/main (f0dd6344109b) from origin/release/2027-01-01 (7d6df560caab): verified combined final_tree materialization succeeds with 0 unresolved conflicts, 0 net-new governance traceability errors, pytest 27 passed / 38 subtests passed, and 0 carrier production/CI edits."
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
    canonical_scope: "Parity-aligned combine replay verification record for unit:issue:3328 (#3976, #5112) onto origin/main within MAX_COMBINE_UNIT_COMMITS=6."
    canonical_scope_id: "ai-development/convergence-parity-unit-3328-3976-5112-20270101"
    canonical_scope_keywords:
      - "convergence-verification"
      - "parity-combine"
      - "unit-issue-3328"
      - "pr-3976"
      - "pr-5112"
      - "release-2027-01-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 零漂移对齐合并载体核验记录：unit:issue:3328（#3976、#5112）

- **概述**：面向 `release/2027-01-01` 的纯文档零漂移对齐合并载体（完结 `unit:issue:3328`，严格遵守 `MAX_COMBINE_UNIT_COMMITS=6` 上限），覆盖 `#3976`、`#5112`。
- **核验基线**：`origin/main` @ `f0dd6344109b1450ea0fe45bdb17ff4d894d11cb`，`origin/release/2027-01-01` @ `7d6df560caab7545db8acab08229af72b18f4887`
- **合并单元上限**：`2` 个目标提交 + `1` 个载体提交 = `3`（满足 `<= MAX_COMBINE_UNIT_COMMITS=6`）
- **零漂移对齐仿真**：在分离的 `origin/main` 上物化合并后的 `final_tree` 返回 `0` 未解冲突、`0` 新增治理可追溯性错误，且 `pytest tests/merge_group/test_rt_verdict_v2_and_provenance.py` 全部通过（`27 passed, 38 subtests passed`），净推进 9 份文件（`rt_gates_provenance.py`、`rt_verdict_v2.py`、`rt_verdict_v2.schema.json`、`run_gate_mutation_suite.py`、`test_rt_verdict_v2_and_provenance.py` 及 `AID-2027-1025` 四件套）。
- **载体改动范围**：严格仅新增三语收敛核验记录文档（本载体 PR `0` 生产/代码/工作流/规范文件改动，`0` `crates/**` 变更）。

## 合并历史提交清单

- `#3976`（`eb555bcda380231627085ec888e4f026500ebfc3`）——分组 `unit:issue:3328`
- `#5112`（`a3a791e5ebdc1a9dfc238ea501ba7a1636cb49a6`）——分组 `unit:issue:3328`
