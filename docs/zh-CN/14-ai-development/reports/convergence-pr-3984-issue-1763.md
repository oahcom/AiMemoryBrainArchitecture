---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-3984-issue-1763.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-3984-issue-1763.md"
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
        - "14-ai-development/reports/convergence-pr-3984-issue-1763.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Explicit-parent replay for PR #3984 onto main 35c6b43491: 3 conflicts (1/3 exact main/release parity), 0 merge-back conflicts; replay clean and 458 targeted tests passed."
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
    canonical_scope: "Conflict-resolved combine replay verification record for PR #3984 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-3984-issue-1763-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-3984"
      - "issue-1763"
      - "issue-1850"
      - "issue-1855"
      - "release-2026-12-29"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 收敛核验记录：PR #3984（Issue #1763）

- **目标历史 PR**：`#3984`（`ae88ff90e106f7e87d6de8c0b79b514c38554310`）——`fix(ci): harden issue_refs dedupe, live GOV-DOC-001 capture, and batched blob pins (#1763, #1850, #1855)`
- **对应证明 PR**：`#4717`（已合并）
- **关联 Issue**：`#1763`、`#1850`、`#1855`（unit 引用还包括 `#991`、`#1548`、`#1759`、`#1764`、`#1779`、`#1804`、`#1842`、`#1875`）
- **Track 分类**：`cherry_pick_conflict_after_main_hotfix`
- **核验基线**：`origin/main` @ `35c6b4349110cf4fee387dc93c4865f2f19a03d7`；`origin/release/2026-12-29` @ `1c03425c2fdd65b71c10414f4dd5c52feff49e5e`
- **源提交父提交**：`709823d3b2f06f8eac14ce1c7bb0674be2ebbf55`
- **直接 cherry-pick**：退出码 `1`；3 个冲突路径：`.github/workflows/repository-hygiene.yml`、`scripts/ci/manifest_blob_pin_types.py`、`scripts/ci/run_gov_doc_001_step.sh`。
- **冲突路径比较**：main 与 release 在 `3` 个路径中有 `1` 个 `(mode, blob)` 完全一致。两个不一致路径保留当前 main 版本；`manifest_blob_pin_types.py` 完全一致。
- **增量回合合并**：保留三个源冲突路径的 main 版本后，与 `origin/release/2026-12-29` 回合合并冲突数为 `0`。回合树：`17678e3a1303bdec52195769174778e3fe9bc3e6`。
- **main 侧合并净差异**：合成提交 `350f1c3b0a210d3af0ceb108858a3f09c34ca904`，树 `ae70c84d7f5b53148ecdf4614491ad6cf7a8bd30`；14 个文件，新增 `3,138` 行、删除 `2,629` 行。净差异包含 session-evidence validator/helper 更新、测试套件拆分、`run_pr_gate_segments_456.sh` 差异，以及 `red-required-merges.yml` 的一行调整。
- **回放核验**：`git diff origin/main <synthetic-commit> | git apply --check --index` 成功；实际应用后的树与 `ae70c84d7f5b53148ecdf4614491ad6cf7a8bd30` 完全一致；回合合并冲突数为 `0`。
- **定向测试**：315 项 `tests/session_evidence` 测试、30 项 GOV-DOC-001 input 测试、14 项 live-capture 测试、92 项 manifest-blob-pin 测试、7 项 batch 测试全部通过（共 458 项）。
- **文件行数核验**：拆分后的 session-evidence 测试模块均低于仓库 1,000 行上限。
- **承载 PR 范围**：本协调 PR 仅新增本三语核验记录。上述 main 侧合成净差异是回放证据，不是承载 PR 分支中的生产代码修改。
